"""Mapper Agent — selects the best project to lead with and finds technical hooks."""

import structlog

from .base import BaseAgent
from ..models.research import ResearchResult

logger = structlog.get_logger()


class MapperAgent(BaseAgent):
    """Selects the best project from portfolio for a given prospect."""

    name = "mapper"

    async def run(
        self,
        research: ResearchResult,
        projects: dict,
    ) -> dict:
        """Select best project and find a technical hook.

        Returns:
            {
                "selected_project": str,
                "selection_reason": str,
                "hook": str,
                "hook_confidence": str,
                "hook_confidence_reason": str,
                "company_domain": str,
                "india_angle": str or None,
                "recent_signal_to_reference": str or None
            }
        """
        logger.info("mapper_started", company=research.name)

        result = await self.call_llm_json(
            "mapper",
            research=research,
            projects=projects,
        )

        selected = result.get("selected_project", "campusync")
        hook = result.get("hook", "")
        hook_confidence = result.get("hook_confidence", "low")

        # Validate selection is a known project
        if selected not in projects:
            logger.warning(
                "mapper_unknown_project",
                selected=selected,
                falling_back="campusync",
            )
            selected = "campusync"
            hook = f"I noticed {research.name} is doing interesting technical work and wanted to connect"

        logger.info(
            "mapper_complete",
            company=research.name,
            selected_project=selected,
            hook_confidence=hook_confidence,
        )

        return {
            "selected_project": selected,
            "selection_reason": result.get("selection_reason", ""),
            "hook": hook,
            "hook_confidence": hook_confidence,
            "hook_confidence_reason": result.get("hook_confidence_reason", ""),
            "company_domain": result.get("company_domain", "other"),
            "india_angle": result.get("india_angle"),
            "recent_signal_to_reference": result.get("recent_signal_to_reference"),
        }
