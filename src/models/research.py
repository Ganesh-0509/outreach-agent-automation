"""Research output models — matches the flat JSON schema from research_system.jinja2."""

from typing import Optional

from pydantic import BaseModel, Field


class FounderInfo(BaseModel):
    """Information about a company founder."""

    name: str
    background: Optional[str] = None
    linkedin_hint: Optional[str] = None


class RecentSignal(BaseModel):
    """A recent signal about the company."""

    type: str = Field(description="launch/funding/blog/hiring/tweet")
    summary: str
    date: Optional[str] = None
    source: Optional[str] = None


class ResearchResult(BaseModel):
    """Complete research output — flat structure matching research_system.jinja2 schema."""

    name: str
    location: Optional[str] = None
    founding_year: Optional[str] = None
    funding_stage: Optional[str] = None
    funding_amount: Optional[str] = None
    total_funding: Optional[str] = None
    employee_count: Optional[str] = None
    founders: list[FounderInfo] = Field(default_factory=list)
    yc_batch: Optional[str] = None
    tech_stack: list[str] = Field(default_factory=list)
    core_problem: Optional[str] = None
    product_description: Optional[str] = None
    recent_signals: list[RecentSignal] = Field(default_factory=list)
    github_org: Optional[str] = None
    github_recent_activity: Optional[str] = None
    engineering_blog: Optional[str] = None
    india_connection: Optional[str] = None
    best_contact_name: Optional[str] = None
    best_contact_role: Optional[str] = None
    hiring_signals: Optional[str] = None
    research_quality: str = Field(default="low")

    # Computed helper properties
    @property
    def best_contact(self) -> Optional[dict]:
        if self.best_contact_name:
            return {"name": self.best_contact_name, "role": self.best_contact_role or "unknown"}
        if self.founders:
            return {"name": self.founders[0].name, "role": "founder"}
        return None

    @property
    def signal_summary(self) -> str:
        """Return a string summary of recent signals for prompts."""
        if not self.recent_signals:
            return "none found"
        return " | ".join(
            f"{s.type}: {s.summary} ({s.date})" for s in self.recent_signals
        )

    @property
    def founders_summary(self) -> str:
        """Return a string summary of founders for prompts."""
        if not self.founders:
            return "unknown"
        return ", ".join(f.name for f in self.founders)
