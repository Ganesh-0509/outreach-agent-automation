"""Campaign model — batch outreach tracking."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from .prospect import Prospect
from .message import MessageDraft


class CampaignStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class CampaignEntry(BaseModel):
    """A single entry in a campaign — one prospect and their generated messages."""

    prospect: Prospect
    draft: Optional[MessageDraft] = None
    status: str = Field(default="pending")
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


class Campaign(BaseModel):
    """A batch outreach campaign."""

    id: Optional[int] = None
    name: str = Field(description="Campaign name or description")
    entries: list[CampaignEntry] = Field(default_factory=list)
    status: CampaignStatus = CampaignStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    total_prospects: int = 0
    completed_prospects: int = 0
    failed_prospects: int = 0
