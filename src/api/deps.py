"""Dependency injection for FastAPI."""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.db.database import Database
from src.db.repositories import ProspectRepository, MessageRepository
from src.utils.config import load_config, AppConfig

_db: Database = None
_config: AppConfig = None


def get_db() -> Database:
    global _db
    if _db is None:
        _db = Database()
        _db.initialize()
    return _db


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = load_config()
    return _config


def get_prospect_repo() -> ProspectRepository:
    return ProspectRepository(get_db())


def get_message_repo() -> MessageRepository:
    return MessageRepository(get_db())
