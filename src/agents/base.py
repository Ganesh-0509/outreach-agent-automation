"""Base agent class with shared LLM call logic."""

from typing import Any, Optional

import structlog

from ..llm.client import LLMClient
from ..llm.prompts import PromptManager

logger = structlog.get_logger()


class BaseAgent:
    """Base class for all agents. Provides LLM access and prompt management."""

    name: str = "base"

    def __init__(self, llm_client: LLMClient, prompt_manager: PromptManager):
        self.llm = llm_client
        self.prompts = prompt_manager

    async def call_llm(
        self,
        prompt_name: str,
        temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> str:
        """Call LLM with the agent's prompt template."""
        messages = self.prompts.get_messages(prompt_name, **kwargs)
        temp = temperature or 0.7
        logger.info("agent_llm_call", agent=self.name, prompt=prompt_name)
        return await self.llm.call(messages, temperature=temp)

    async def call_llm_json(
        self,
        prompt_name: str,
        temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> dict:
        """Call LLM and parse JSON response."""
        messages = self.prompts.get_messages(prompt_name, **kwargs)
        temp = temperature or 0.2
        logger.info("agent_llm_call_json", agent=self.name, prompt=prompt_name)
        return await self.llm.call_json(messages, temperature=temp)
