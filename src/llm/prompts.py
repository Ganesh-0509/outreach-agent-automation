"""Prompt management — loads .jinja2 templates from data/prompts/ and renders with Jinja2."""

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader

PROMPTS_DIR = Path("data/prompts")


class PromptManager:
    """Loads and renders .jinja2 prompt templates."""

    def __init__(self, prompts_dir: Path = None):
        self.prompts_dir = prompts_dir or PROMPTS_DIR
        self.env = Environment(
            loader=FileSystemLoader(str(self.prompts_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def get_system_prompt(self, agent_name: str, **kwargs: Any) -> str:
        """Load system prompt for an agent."""
        template = self.env.get_template(f"{agent_name}_system.jinja2")
        return template.render(**kwargs)

    def render_user_prompt(self, agent_name: str, **kwargs: Any) -> str:
        """Render user prompt template with variables."""
        template = self.env.get_template(f"{agent_name}_user.jinja2")
        return template.render(**kwargs)

    def get_messages(
        self, agent_name: str, **kwargs: Any
    ) -> list[dict]:
        """Get full message list (system + user) for an agent."""
        system = self.get_system_prompt(agent_name, **kwargs)
        user = self.render_user_prompt(agent_name, **kwargs)
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
