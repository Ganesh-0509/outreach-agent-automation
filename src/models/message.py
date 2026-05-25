"""Message draft model — generated outreach messages."""

from typing import Optional

from pydantic import BaseModel, Field


class MessageDraft(BaseModel):
    """A generated outreach message (LinkedIn DM + cold email)."""

    linkedin_dm: str = Field(description="LinkedIn DM text, max 120 words")
    cold_email_subject: str = Field(description="Email subject line")
    cold_email_body: str = Field(description="Cold email body, max 200 words")
    project_used: str = Field(
        description="Which project was led with: campusync, credifi, mediassistai"
    )
    hook_used: str = Field(
        description="The specific technical connection/hook used"
    )
    signal_referenced: str = Field(
        description="The specific recent signal referenced in the message"
    )
    dm_word_count: int = Field(default=0)
    email_word_count: int = Field(default=0)

    def model_post_init(self, __context) -> None:
        """Auto-calculate word counts."""
        if not self.dm_word_count:
            self.dm_word_count = len(self.linkedin_dm.split())
        if not self.email_word_count:
            self.email_word_count = len(self.cold_email_body.split())
