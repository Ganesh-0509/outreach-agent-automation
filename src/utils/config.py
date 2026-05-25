"""Configuration loading from config.yaml and .env."""

from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

CONFIG_PATH = Path("config.yaml")
ENV_PATH = Path(".env")


class LLMConfig(BaseModel):
    provider: str = "anthropic"  # "anthropic", "bytez", "openai", or "ollama"
    base_url: Optional[str] = None  # Override base URL
    primary_model: str = "claude-haiku-4-5-20251001"
    quality_model: str = "claude-sonnet-4-6"
    fallback_model: str = "claude-haiku-4-5-20251001"
    max_retries: int = 3
    writing_temperature: float = 0.9
    analysis_temperature: float = 0.1
    max_tokens: int = 1500


class UserConfig(BaseModel):
    name: str = "Ganesh"
    github: str = "github.com/Ganesh-0509"
    location: str = "Chennai, Tamil Nadu, India"
    role: str = "CS student"
    looking_for: str = "internship (summer/fall 2026)"
    open_to: str = "Bangalore relocation or remote"
    projects: dict = Field(default_factory=dict)


class OutreachConfig(BaseModel):
    linkedin_dm_max_words: int = 120
    cold_email_max_words: int = 200
    quality_threshold: int = 60
    max_retries: int = 3
    banned_phrases: list[str] = Field(default_factory=list)


class PortfolioConfig(BaseModel):
    intelligence_dir: str = "./data/intelligence"


class AppConfig(BaseModel):
    llm: LLMConfig = Field(default_factory=LLMConfig)
    user: UserConfig = Field(default_factory=UserConfig)
    outreach: OutreachConfig = Field(default_factory=OutreachConfig)
    portfolio: PortfolioConfig = Field(default_factory=PortfolioConfig)


def load_config(config_path: Optional[Path] = None) -> AppConfig:
    """Load config from YAML file and .env."""
    load_dotenv(ENV_PATH)

    path = config_path or CONFIG_PATH
    if path.exists():
        with open(path, "r") as f:
            data = yaml.safe_load(f) or {}
        return AppConfig(**data)

    return AppConfig()
