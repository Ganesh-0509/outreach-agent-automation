"""Writer Agent — generates personalized LinkedIn DMs and cold emails."""

import structlog

from .base import BaseAgent
from ..models.message import MessageDraft
from ..models.research import ResearchResult

logger = structlog.get_logger()


class WriterAgent(BaseAgent):
    """Generates hyper-personalized outreach messages."""

    name = "writer"

    async def run(
        self,
        research: ResearchResult,
        selected_project: str,
        hook: str,
        projects: dict,
        user_config: dict,
        mapper_result: dict = None,
        verification_feedback: str = None,
    ) -> MessageDraft:
        """Generate LinkedIn DM and cold email."""
        logger.info(
            "writer_started",
            company=research.name,
            project=selected_project,
        )

        project_info = projects.get(selected_project, {})
        mapper = mapper_result or {}

        # Get contact info
        contact = research.best_contact
        contact_name = contact["name"] if contact else "the founder"
        recent_signal = mapper.get("recent_signal_to_reference") or research.signal_summary
        india_angle = mapper.get("india_angle") or research.india_connection

        # Add verification feedback if rewriting
        if verification_feedback:
            hook = f"{hook}\n\nPREVIOUS VERSION HAD ISSUES — FIX THESE:\n{verification_feedback}"

        result = await self.call_llm_json(
            "writer",
            company_name=research.name,
            research=research,
            selected_project_name=project_info.get("name", selected_project),
            selected_project_description=project_info.get("description", ""),
            hook=hook,
            recent_signal=recent_signal if recent_signal != "none found" else None,
            contact_name=contact_name,
            india_angle=india_angle,
        )

        draft = MessageDraft(
            linkedin_dm=result.get("linkedin_dm", ""),
            cold_email_subject=result.get("cold_email_subject", ""),
            cold_email_body=result.get("cold_email_body", ""),
            project_used=selected_project,
            hook_used=hook,
            signal_referenced=recent_signal or "",
        )

        logger.info(
            "writer_complete",
            company=research.name,
            dm_words=draft.dm_word_count,
            email_words=draft.email_word_count,
        )

        return draft
