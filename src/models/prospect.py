"""Prospect model — input for a single outreach target."""

from typing import Optional

from pydantic import BaseModel, Field


class Prospect(BaseModel):
    """A company/person to reach out to."""

    company_name: str = Field(description="Company name")
    company_url: Optional[str] = Field(default=None, description="Company website URL")
    linkedin_url: Optional[str] = Field(default=None, description="Company LinkedIn URL")
    contact_name: Optional[str] = Field(
        default=None, description="Best person to contact"
    )
    contact_role: Optional[str] = Field(
        default=None,
        description="Role of contact: founder, cto, eng_lead, hiring_manager",
    )
    contact_linkedin: Optional[str] = Field(
        default=None, description="Contact's LinkedIn profile URL"
    )
    contact_email: Optional[str] = Field(
        default=None, description="Contact's email if known"
    )
    notes: Optional[str] = Field(
        default=None, description="Any extra context or notes from the user"
    )
