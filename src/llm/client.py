"""LLM client — supports Anthropic Claude, Bytez, Ollama, and OpenAI."""

import json
import os
from typing import Optional

import structlog

logger = structlog.get_logger()

# Provider base URLs
BYTEZ_BASE_URL = "https://api.bytez.com/models/v2/openai"
OLLAMA_BASE_URL = "http://localhost:11434/v1"
OPENAI_BASE_URL = "https://api.openai.com/v1"


class LLMClient:
    """Base LLM client interface."""

    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self.total_tokens = 0
        self.total_cost = 0.0

    async def call(self, messages: list[dict], temperature: float = 0.7, max_tokens: int = 1500) -> str:
        raise NotImplementedError

    async def call_json(self, messages: list[dict], temperature: float = 0.2) -> dict:
        response = await self.call(messages, temperature=temperature)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
            raise

    def get_usage_summary(self) -> dict:
        return {
            "total_tokens": self.total_tokens,
            "estimated_cost_usd": round(self.total_cost, 4),
        }


class AnthropicClient(LLMClient):
    """Anthropic Claude client using the native SDK."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-haiku-4-5-20251001",
        temperature: float = 0.7,
        max_tokens: int = 1500,
        max_retries: int = 3,
    ):
        super().__init__(max_retries=max_retries)
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def _get_client(self):
        import anthropic
        return anthropic.Anthropic(api_key=self.api_key)

    async def call(self, messages: list[dict], temperature: float = None, max_tokens: int = None) -> str:
        """Call Claude and return response text."""
        import asyncio

        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens or self.max_tokens

        # Extract system message
        system_text = ""
        user_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_text = msg["content"]
            else:
                user_messages.append(msg)

        client = self._get_client()

        for attempt in range(self.max_retries):
            try:
                # Run sync client in thread pool
                response = await asyncio.to_thread(
                    client.messages.create,
                    model=self.model,
                    max_tokens=tokens,
                    temperature=temp,
                    system=system_text,
                    messages=user_messages,
                )
                raw = response.content[0].text.strip()

                # Track usage
                if hasattr(response, "usage") and response.usage:
                    self.total_tokens += response.usage.input_tokens + response.usage.output_tokens
                    # Cost estimation for Claude models
                    if "haiku" in self.model.lower():
                        self.total_cost += (response.usage.input_tokens * 0.80 + response.usage.output_tokens * 4.00) / 1_000_000
                    elif "sonnet" in self.model.lower():
                        self.total_cost += (response.usage.input_tokens * 3.00 + response.usage.output_tokens * 15.00) / 1_000_000

                return raw

            except Exception as e:
                logger.warning(
                    "anthropic_call_failed",
                    model=self.model,
                    attempt=attempt + 1,
                    error=str(e),
                )
                if attempt == self.max_retries - 1:
                    raise

        raise RuntimeError("Anthropic call failed after all retries")

    async def call_json(self, messages: list[dict], temperature: float = None) -> dict:
        """Call Claude and parse JSON response, stripping markdown fences."""
        response = await self.call(messages, temperature=temperature)
        raw = response.strip()

        # Strip markdown fences if present
        if raw.startswith("```"):
            parts = raw.split("```")
            raw = parts[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(raw[start:end])
            raise


class OpenAICompatClient(LLMClient):
    """OpenAI-compatible client for Bytez, Ollama, OpenAI."""

    def __init__(
        self,
        primary_model: str = "qwen2.5-coder:7b",
        fallback_model: str = "llama3.2:1b",
        max_retries: int = 3,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        provider: str = "ollama",
    ):
        super().__init__(max_retries=max_retries)
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        self.provider = provider

        if provider == "ollama":
            self.api_key = api_key or "ollama"
            self.base_url = base_url or OLLAMA_BASE_URL
        elif provider == "bytez":
            self.api_key = api_key or os.getenv("BYTEZ_API_KEY", "")
            self.base_url = base_url or BYTEZ_BASE_URL
        else:
            self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
            self.base_url = base_url or OPENAI_BASE_URL

        if not self.api_key and provider != "ollama":
            logger.warning("no_api_key_set", provider=provider)

    def _get_async_client(self):
        from openai import AsyncOpenAI
        return AsyncOpenAI(api_key=self.api_key, base_url=self.base_url)

    async def call(
        self,
        messages: list[dict],
        model: Optional[str] = None,
        temperature: float = 0.7,
        response_format: Optional[dict] = None,
        max_tokens: int = 1500,
    ) -> str:
        target_model = model or self.primary_model
        client = self._get_async_client()

        for attempt in range(self.max_retries):
            try:
                kwargs = {
                    "model": target_model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                if response_format:
                    kwargs["response_format"] = response_format

                response = await client.chat.completions.create(**kwargs)
                self._track_usage(response)
                content = response.choices[0].message.content
                if content is None:
                    raise ValueError("Empty response from LLM")
                return content

            except Exception as e:
                logger.warning(
                    "llm_call_failed",
                    model=target_model,
                    attempt=attempt + 1,
                    error=str(e),
                )
                if attempt == self.max_retries - 1:
                    if target_model != self.fallback_model:
                        logger.info("trying_fallback_model", model=self.fallback_model)
                        target_model = self.fallback_model
                        continue
                    raise

        raise RuntimeError("LLM call failed after all retries")

    async def call_json(self, messages: list[dict], model: Optional[str] = None, temperature: float = 0.2) -> dict:
        response = await self.call(messages, model=model, temperature=temperature)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
            raise

    def _track_usage(self, response):
        usage = getattr(response, "usage", None)
        if usage:
            prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
            completion_tokens = getattr(usage, "completion_tokens", 0) or 0
            self.total_tokens += prompt_tokens + completion_tokens

            if self.provider == "ollama":
                cost = 0.0
            else:
                model = getattr(response, "model", "")
                if "gpt-4o-mini" in model:
                    cost = (prompt_tokens * 0.15 + completion_tokens * 0.60) / 1_000_000
                elif "gpt-4o" in model:
                    cost = (prompt_tokens * 2.50 + completion_tokens * 10.00) / 1_000_000
                else:
                    cost = 0.0
            self.total_cost += cost


def get_llm_client(config: dict, agent_type: str = "research") -> LLMClient:
    """
    Factory function to create the right LLM client based on config.

    Args:
        config: LLM config dict from config.yaml
        agent_type: "research" | "mapper" | "writer" | "verifier"
                   writer and verifier use quality_model, others use primary_model
    """
    provider = config.get("provider", "groq")

    if provider == "anthropic":
        model = config.get("quality_model", "claude-sonnet-4-6") if agent_type in ("writer", "verifier") else config.get("primary_model", "claude-haiku-4-5-20251001")
        temperature = config.get("writing_temperature", 0.9) if agent_type == "writer" else config.get("analysis_temperature", 0.1)
        return AnthropicClient(
            api_key=os.getenv("ANTHROPIC_API_KEY", ""),
            model=model,
            temperature=temperature,
            max_tokens=config.get("max_tokens", 1500),
            max_retries=config.get("max_retries", 3),
        )
    else:
        # Groq, Bytez, OpenAI, Ollama — all OpenAI-compatible
        model = config.get("quality_model") if agent_type in ("writer", "verifier") else config.get("primary_model")
        if not model:
            model = config.get("primary_model", "llama-3.3-70b-versatile")

        # Resolve API key per provider
        api_key = None
        if provider == "groq":
            api_key = os.getenv("GROQ_API_KEY", "")
        elif provider == "bytez":
            api_key = os.getenv("BYTEZ_API_KEY", "")

        return OpenAICompatClient(
            primary_model=model,
            fallback_model=config.get("fallback_model", "llama-3.1-8b-instant"),
            max_retries=config.get("max_retries", 3),
            base_url=config.get("base_url"),
            api_key=api_key,
            provider=provider,
        )
