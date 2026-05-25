"""Pydantic models for API requests and responses."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class StatsResponse(BaseModel):
    total_prospects: int
    total_messages: int
    approved_messages: int
    avg_dm_score: Optional[float] = None
    avg_email_score: Optional[float] = None


class ProspectSummary(BaseModel):
    id: int
    company_name: str
    company_url: Optional[str] = None
    contact_name: Optional[str] = None
    created_at: Optional[str] = None
    latest_message_id: Optional[int] = None
    latest_dm_score: Optional[float] = None
    latest_email_score: Optional[float] = None
    latest_status: Optional[str] = None


class FounderInfo(BaseModel):
    name: str
    background: Optional[str] = None


class RecentSignal(BaseModel):
    type: str
    summary: str
    date: Optional[str] = None
    source: Optional[str] = None


class ResearchData(BaseModel):
    name: str
    location: Optional[str] = None
    funding_stage: Optional[str] = None
    funding_amount: Optional[str] = None
    employee_count: Optional[str] = None
    founders: list[FounderInfo] = []
    tech_stack: list[str] = []
    core_problem: Optional[str] = None
    product_description: Optional[str] = None
    recent_signals: list[RecentSignal] = []
    india_connection: Optional[str] = None
    best_contact_name: Optional[str] = None
    best_contact_role: Optional[str] = None
    research_quality: str = "low"


class MessageResponse(BaseModel):
    id: int
    prospect_id: int
    linkedin_dm: Optional[str] = None
    cold_email_subject: Optional[str] = None
    cold_email_body: Optional[str] = None
    project_used: Optional[str] = None
    hook_used: Optional[str] = None
    dm_word_count: int = 0
    email_word_count: int = 0
    dm_score: Optional[float] = None
    email_score: Optional[float] = None
    status: str = "draft"
    created_at: Optional[str] = None


class ProspectDetail(BaseModel):
    id: int
    company_name: str
    company_url: Optional[str] = None
    contact_name: Optional[str] = None
    contact_role: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None
    messages: list[MessageResponse] = []


class MessageUpdate(BaseModel):
    linkedin_dm: Optional[str] = None
    cold_email_subject: Optional[str] = None
    cold_email_body: Optional[str] = None
    status: Optional[str] = None


class OutreachRunRequest(BaseModel):
    company_name: str
    company_url: Optional[str] = None
    contact_name: Optional[str] = None
    contact_role: Optional[str] = None
    notes: Optional[str] = None


class OutreachRunResponse(BaseModel):
    job_id: str
    status: str = "started"


class JobStatusResponse(BaseModel):
    job_id: str
    status: str  # running, completed, failed
    current_stage: Optional[str] = None
    error: Optional[str] = None
    prospect_id: Optional[int] = None
    message_id: Optional[int] = None
