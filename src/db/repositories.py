"""CRUD repositories for database tables."""

import json
import sqlite3
from datetime import datetime
from typing import Optional

import structlog

from .database import Database

logger = structlog.get_logger()


class ProspectRepository:
    """CRUD for prospects table."""

    def __init__(self, db: Database):
        self.db = db

    def create(self, company_name: str, **kwargs) -> int:
        conn = self.db.connect()
        cols = ["company_name"] + [k for k, v in kwargs.items() if v is not None]
        placeholders = ", ".join(["?"] * len(cols))
        col_names = ", ".join(cols)
        values = [company_name] + [v for v in kwargs.values() if v is not None]
        cursor = conn.execute(
            f"INSERT INTO prospects ({col_names}) VALUES ({placeholders})", values
        )
        conn.commit()
        return cursor.lastrowid

    def get(self, prospect_id: int) -> Optional[dict]:
        conn = self.db.connect()
        row = conn.execute(
            "SELECT * FROM prospects WHERE id = ?", (prospect_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_by_company(self, company_name: str) -> Optional[dict]:
        conn = self.db.connect()
        row = conn.execute(
            "SELECT * FROM prospects WHERE company_name = ? ORDER BY created_at DESC",
            (company_name,),
        ).fetchone()
        return dict(row) if row else None

    def list_all(self, limit: int = 50) -> list[dict]:
        conn = self.db.connect()
        rows = conn.execute(
            "SELECT * FROM prospects ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


class MessageRepository:
    """CRUD for messages table."""

    def __init__(self, db: Database):
        self.db = db

    def create(self, prospect_id: int, **kwargs) -> int:
        conn = self.db.connect()
        cols = ["prospect_id"] + [k for k, v in kwargs.items() if v is not None]
        placeholders = ", ".join(["?"] * len(cols))
        col_names = ", ".join(cols)
        values = [prospect_id] + [v for v in kwargs.values() if v is not None]
        cursor = conn.execute(
            f"INSERT INTO messages ({col_names}) VALUES ({placeholders})", values
        )
        conn.commit()
        return cursor.lastrowid

    def get(self, message_id: int) -> Optional[dict]:
        conn = self.db.connect()
        row = conn.execute(
            "SELECT * FROM messages WHERE id = ?", (message_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_by_prospect(self, prospect_id: int) -> list[dict]:
        conn = self.db.connect()
        rows = conn.execute(
            "SELECT * FROM messages WHERE prospect_id = ? ORDER BY created_at DESC",
            (prospect_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def update_status(self, message_id: int, status: str):
        conn = self.db.connect()
        conn.execute(
            "UPDATE messages SET status = ? WHERE id = ?", (status, message_id)
        )
        conn.commit()

    def mark_sent(self, message_id: int):
        conn = self.db.connect()
        conn.execute(
            "UPDATE messages SET status = 'sent', sent_at = ? WHERE id = ?",
            (datetime.now().isoformat(), message_id),
        )
        conn.commit()

    def list_recent(self, limit: int = 20) -> list[dict]:
        conn = self.db.connect()
        rows = conn.execute(
            """SELECT m.*, p.company_name, p.contact_name
               FROM messages m
               JOIN prospects p ON m.prospect_id = p.id
               ORDER BY m.created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


class CampaignRepository:
    """CRUD for campaigns table."""

    def __init__(self, db: Database):
        self.db = db

    def create(self, name: str, total_prospects: int = 0) -> int:
        conn = self.db.connect()
        cursor = conn.execute(
            "INSERT INTO campaigns (name, total_prospects) VALUES (?, ?)",
            (name, total_prospects),
        )
        conn.commit()
        return cursor.lastrowid

    def get(self, campaign_id: int) -> Optional[dict]:
        conn = self.db.connect()
        row = conn.execute(
            "SELECT * FROM campaigns WHERE id = ?", (campaign_id,)
        ).fetchone()
        return dict(row) if row else None

    def update_progress(self, campaign_id: int, completed: int, failed: int):
        conn = self.db.connect()
        conn.execute(
            """UPDATE campaigns
               SET completed_prospects = ?, failed_prospects = ?
               WHERE id = ?""",
            (completed, failed, campaign_id),
        )
        conn.commit()

    def complete(self, campaign_id: int):
        conn = self.db.connect()
        conn.execute(
            """UPDATE campaigns
               SET status = 'completed', completed_at = ?
               WHERE id = ?""",
            (datetime.now().isoformat(), campaign_id),
        )
        conn.commit()

    def list_recent(self, limit: int = 10) -> list[dict]:
        conn = self.db.connect()
        rows = conn.execute(
            "SELECT * FROM campaigns ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


class PortfolioRepository:
    """CRUD for portfolio_projects table."""

    def __init__(self, db: Database):
        self.db = db

    def upsert(self, project_key: str, project_name: str, **kwargs) -> int:
        conn = self.db.connect()
        cursor = conn.execute(
            """INSERT INTO portfolio_projects (project_key, project_name, description, stack, lead_with_when, file_path, raw_content)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(project_key) DO UPDATE SET
                   project_name=excluded.project_name,
                   description=excluded.description,
                   stack=excluded.stack,
                   lead_with_when=excluded.lead_with_when,
                   file_path=excluded.file_path,
                   raw_content=excluded.raw_content""",
            (
                project_key,
                project_name,
                kwargs.get("description"),
                kwargs.get("stack"),
                kwargs.get("lead_with_when"),
                kwargs.get("file_path"),
                kwargs.get("raw_content"),
            ),
        )
        conn.commit()
        return cursor.lastrowid

    def get(self, project_key: str) -> Optional[dict]:
        conn = self.db.connect()
        row = conn.execute(
            "SELECT * FROM portfolio_projects WHERE project_key = ?", (project_key,)
        ).fetchone()
        return dict(row) if row else None

    def list_all(self) -> list[dict]:
        conn = self.db.connect()
        rows = conn.execute(
            "SELECT * FROM portfolio_projects ORDER BY project_name"
        ).fetchall()
        return [dict(r) for r in rows]

    def search(self, keyword: str) -> list[dict]:
        conn = self.db.connect()
        rows = conn.execute(
            """SELECT * FROM portfolio_projects
               WHERE project_name LIKE ? OR description LIKE ? OR stack LIKE ?""",
            (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"),
        ).fetchall()
        return [dict(r) for r in rows]


class ResearchCacheRepository:
    """Cache for research results."""

    def __init__(self, db: Database):
        self.db = db

    def get(self, company_name: str) -> Optional[dict]:
        conn = self.db.connect()
        row = conn.execute(
            """SELECT * FROM research_cache
               WHERE company_name = ? AND (expires_at IS NULL OR expires_at > ?)""",
            (company_name, datetime.now().isoformat()),
        ).fetchone()
        if row:
            return json.loads(row["research_data"])
        return None

    def set(self, company_name: str, data: dict, ttl_hours: int = 72):
        from datetime import timedelta
        conn = self.db.connect()
        expires = datetime.now() + timedelta(hours=ttl_hours)
        conn.execute(
            """INSERT OR REPLACE INTO research_cache (company_name, research_data, expires_at)
               VALUES (?, ?, ?)""",
            (company_name, json.dumps(data), expires.isoformat()),
        )
        conn.commit()
