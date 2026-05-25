"""LangGraph shared state — the state object that flows through the workflow."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from .prospect import Prospect
from .research import ResearchResult
from .message import MessageDraft


class OutreachState(BaseModel):
    """Shared state for the LangGraph outreach workflow."""

    # Input
    prospect: Prospect

    # Agent outputs (populated as workflow progresses)
    research: Optional[ResearchResult] = None
    selected_project: Optional[str] = Field(
        default=None, description="Project key: campusync, credifi, mediassistai"
    )
    hook: Optional[str] = Field(
        default=None, description="The technical hook connecting prospect to project"
    )
    draft: Optional[MessageDraft] = None
    verification: Optional[dict] = Field(
        default=None, description="Verification results from verifier agent"
    )

    # Human-in-the-loop
    human_approved: bool = False
    human_edits: Optional[dict] = Field(
        default=None, description="Any edits made by human reviewer"
    )
    final_messages: Optional[MessageDraft] = None

    # Workflow tracking
    current_stage: str = Field(default="pending")
    errors: list[str] = Field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3

    # Timestamps
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    # Cost tracking
    total_tokens_used: int = 0
    estimated_cost_usd: float = 0.0
