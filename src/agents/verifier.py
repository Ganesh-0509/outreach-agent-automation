"""Verifier Agent — strict quality checks with real signal cross-referencing."""

import structlog

from .base import BaseAgent
from ..models.message import MessageDraft
from ..models.research import ResearchResult
from ..utils.validators import MessageValidator

logger = structlog.get_logger()


class VerifierAgent(BaseAgent):
    """Verifies message quality using rule-based checks and LLM analysis."""

    name = "verifier"

    def __init__(self, llm_client, prompt_manager, banned_phrases: list[str] = None):
        super().__init__(llm_client, prompt_manager)
        self.validator = MessageValidator(banned_phrases=banned_phrases or [])

    async def run(
        self,
        draft: MessageDraft,
        research: ResearchResult,
        selected_project: str,
        hook: str,
    ) -> dict:
        """Verify message quality with cross-referencing against real research data.

        Returns:
            {
                "passed": bool,
                "dm_score": float,
                "email_score": float,
                "dm_issues": list[str],
                "email_issues": list[str],
                "critical_failures": list[dict],
                "suggestions": list[str],
                "feedback_for_rewrite": str or None
            }
        """
        logger.info("verifier_started", company=research.name)

        # Phase 1: Rule-based validation (fast, deterministic)
        dm_result = self.validator.validate_linkedin_dm(draft.linkedin_dm)
        email_result = self.validator.validate_cold_email(
            draft.cold_email_subject, draft.cold_email_body
        )

        # Phase 2: LLM-based quality analysis with real signal cross-referencing
        real_signals = [s.summary for s in research.recent_signals] if research.recent_signals else []
        llm_feedback = await self._llm_review(
            draft=draft,
            company_name=research.name,
            research_quality=research.research_quality,
            real_signals=real_signals,
            selected_project=selected_project,
            hook=hook,
        )

        # Merge LLM results with rule-based results
        dm_issues = dm_result.issues + llm_feedback.get("dm_issues", [])
        email_issues = email_result.issues + llm_feedback.get("email_issues", [])
        critical_failures = llm_feedback.get("critical_failures", [])

        # Use LLM scores if available, otherwise fall back to rule-based
        dm_score = llm_feedback.get("dm_score", dm_result.score)
        email_score = llm_feedback.get("email_score", email_result.score)

        # If rule-based checks failed hard, cap the score
        if not dm_result.passed:
            dm_score = min(dm_score, 50)
        if not email_result.passed:
            email_score = min(email_score, 50)

        # Critical failures force score below 40
        if critical_failures:
            dm_score = min(dm_score, 40)
            email_score = min(email_score, 40)

        overall_passed = dm_score >= 60 and email_score >= 60

        # Build feedback for rewrite if needed
        feedback_for_rewrite = None
        if not overall_passed:
            feedback_for_rewrite = llm_feedback.get("rewrite_instructions", "")
            if not feedback_for_rewrite:
                feedback_for_rewrite = self._build_rewrite_feedback(
                    dm_issues, email_issues, critical_failures
                )

        result = {
            "passed": overall_passed,
            "dm_score": dm_score,
            "email_score": email_score,
            "dm_issues": dm_issues,
            "email_issues": email_issues,
            "critical_failures": critical_failures,
            "dm_strengths": llm_feedback.get("dm_strengths", []),
            "email_strengths": llm_feedback.get("email_strengths", []),
            "suggestions": llm_feedback.get("rewrite_instructions", "").split("\n") if llm_feedback.get("rewrite_instructions") else [],
            "feedback_for_rewrite": feedback_for_rewrite,
        }

        logger.info(
            "verifier_complete",
            company=research.name,
            passed=overall_passed,
            dm_score=dm_score,
            email_score=email_score,
            critical_failures=len(critical_failures),
        )

        return result

    async def _llm_review(
        self,
        draft: MessageDraft,
        company_name: str,
        research_quality: str,
        real_signals: list[str],
        selected_project: str,
        hook: str,
    ) -> dict:
        """Get LLM-based quality review with real signal cross-referencing."""
        try:
            return await self.call_llm_json(
                "verifier",
                company_name=company_name,
                research_quality=research_quality,
                real_signals=real_signals,
                selected_project=selected_project,
                hook=hook,
                linkedin_dm=draft.linkedin_dm,
                dm_word_count=draft.dm_word_count,
                email_subject=draft.cold_email_subject,
                cold_email=draft.cold_email_body,
            )
        except Exception as e:
            logger.warning("llm_review_failed", error=str(e))
            return {}

    def _build_rewrite_feedback(
        self, dm_issues, email_issues, critical_failures
    ) -> str:
        """Build actionable feedback for the writer to fix issues."""
        parts = []
        if critical_failures:
            parts.append("CRITICAL FAILURES:")
            for cf in critical_failures:
                rule = cf.get("rule", "unknown")
                evidence = cf.get("evidence", "")
                parts.append(f"  - {rule}: {evidence}")
        if dm_issues:
            parts.append("DM ISSUES:")
            for issue in dm_issues[:5]:
                parts.append(f"  - {issue}")
        if email_issues:
            parts.append("EMAIL ISSUES:")
            for issue in email_issues[:5]:
                parts.append(f"  - {issue}")
        return "\n".join(parts)
