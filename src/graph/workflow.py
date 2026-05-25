"""LangGraph workflow — orchestrates the full outreach pipeline."""

from datetime import datetime
from typing import Optional

import structlog

from ..models.state import OutreachState
from ..models.prospect import Prospect
from ..models.message import MessageDraft
from ..agents.research import ResearchAgent
from ..agents.mapper import MapperAgent
from ..agents.writer import WriterAgent
from ..agents.verifier import VerifierAgent
from ..llm.client import get_llm_client
from ..llm.prompts import PromptManager
from ..utils.config import AppConfig

logger = structlog.get_logger()


class OutreachWorkflow:
    """Orchestrates the full outreach pipeline: research → map → write → verify → review.

    This is a sequential pipeline with retry logic on the writer/verifier loop.
    Uses simple Python orchestration (not LangGraph state graph) for reliability.
    """

    def __init__(self, config: AppConfig):
        self.config = config
        self.prompts = PromptManager()

        # Create per-agent LLM clients (writer/verifier get quality_model)
        llm_config = config.llm.model_dump()
        self.llm_research = get_llm_client(llm_config, "research")
        self.llm_mapper = get_llm_client(llm_config, "mapper")
        self.llm_writer = get_llm_client(llm_config, "writer")
        self.llm_verifier = get_llm_client(llm_config, "verifier")

        # Initialize agents with their respective clients
        self.research_agent = ResearchAgent(self.llm_research, self.prompts)
        self.mapper_agent = MapperAgent(self.llm_mapper, self.prompts)
        self.writer_agent = WriterAgent(self.llm_writer, self.prompts)
        self.verifier_agent = VerifierAgent(
            self.llm_verifier, self.prompts, banned_phrases=config.outreach.banned_phrases
        )

    async def run(
        self,
        prospect: Prospect,
        on_stage_change: Optional[callable] = None,
    ) -> OutreachState:
        """Run the full outreach pipeline for a single prospect.

        Args:
            prospect: The prospect to research and write for
            on_stage_change: Optional callback for stage changes (for CLI progress)

        Returns:
            Completed OutreachState with all results
        """
        state = OutreachState(prospect=prospect)

        try:
            # Stage 1: Research
            self._notify(on_stage_change, "research", state)
            state.current_stage = "research"
            state.research = await self.research_agent.run(
                company_name=prospect.company_name,
                company_url=prospect.company_url,
                contact_name=prospect.contact_name,
                contact_role=prospect.contact_role,
                notes=prospect.notes,
            )

            # Data quality gate — warn if research found nothing
            if state.research and state.research.research_quality == "none":
                logger.warning("research_quality_none", company=prospect.company_name)
                from rich.console import Console
                from rich.panel import Panel
                from rich.prompt import Prompt
                _console = Console()
                _console.print(Panel(
                    f"[yellow]Warning: No search results found for '{prospect.company_name}'.\n"
                    "The generated messages will be generic and not company-specific.\n"
                    "Try adding --url with their actual website URL, or try a different company name spelling.[/yellow]"
                ))
                action = Prompt.ask("Continue anyway?", choices=["yes", "no"], default="no")
                if action == "no":
                    state.current_stage = "failed"
                    state.errors.append("Aborted: no search results found")
                    return state

            # Stage 2: Project Mapping
            self._notify(on_stage_change, "mapping", state)
            state.current_stage = "mapping"
            projects = self.config.user.projects
            mapper_result = await self.mapper_agent.run(state.research, projects)
            state.selected_project = mapper_result["selected_project"]
            state.hook = mapper_result["hook"]

            # Stage 3-4: Write → Verify loop (with retries)
            feedback = None
            for attempt in range(self.config.outreach.max_retries):
                # Write
                self._notify(on_stage_change, "writing", state)
                state.current_stage = "writing"
                state.draft = await self.writer_agent.run(
                    research=state.research,
                    selected_project=state.selected_project,
                    hook=state.hook,
                    projects=projects,
                    user_config=self.config.user.model_dump(),
                    mapper_result=mapper_result,
                    verification_feedback=feedback,
                )

                # Verify
                self._notify(on_stage_change, "verifying", state)
                state.current_stage = "verifying"
                verification = await self.verifier_agent.run(
                    draft=state.draft,
                    research=state.research,
                    selected_project=state.selected_project,
                    hook=state.hook,
                )
                state.verification = verification
                state.retry_count = attempt

                if verification["passed"]:
                    logger.info(
                        "verification_passed",
                        company=prospect.company_name,
                        attempt=attempt + 1,
                    )
                    break

                # Failed — get feedback for rewrite
                feedback = verification.get("feedback_for_rewrite")
                logger.info(
                    "verification_failed_retrying",
                    company=prospect.company_name,
                    attempt=attempt + 1,
                    dm_score=verification.get("dm_score"),
                    email_score=verification.get("email_score"),
                )
            else:
                # Max retries reached — proceed to human review anyway
                logger.warning(
                    "max_retries_reached",
                    company=prospect.company_name,
                )

            # Stage 5: Human Review (set state, actual review happens in CLI)
            state.current_stage = "pending_review"
            self._notify(on_stage_change, "pending_review", state)

            # Track usage (aggregate from all clients)
            total_tokens = (
                self.llm_research.total_tokens
                + self.llm_mapper.total_tokens
                + self.llm_writer.total_tokens
                + self.llm_verifier.total_tokens
            )
            total_cost = (
                self.llm_research.total_cost
                + self.llm_mapper.total_cost
                + self.llm_writer.total_cost
                + self.llm_verifier.total_cost
            )
            state.total_tokens_used = total_tokens
            state.estimated_cost_usd = total_cost

        except Exception as e:
            logger.error("workflow_error", company=prospect.company_name, error=str(e))
            state.errors.append(str(e))
            state.current_stage = "failed"

        return state

    async def run_batch(
        self,
        prospects: list[Prospect],
        on_progress: Optional[callable] = None,
    ) -> list[OutreachState]:
        """Run pipeline for multiple prospects sequentially."""
        results = []
        for i, prospect in enumerate(prospects):
            logger.info("batch_progress", current=i + 1, total=len(prospects))
            state = await self.run(prospect)
            results.append(state)
            if on_progress:
                on_progress(i + 1, len(prospects), state)
        return results

    def _notify(self, callback, stage: str, state: OutreachState):
        """Notify stage change."""
        if callback:
            callback(stage, state)


def create_workflow(config: AppConfig) -> OutreachWorkflow:
    """Factory function to create a workflow."""
    return OutreachWorkflow(config)
