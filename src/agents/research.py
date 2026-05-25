"""Research Agent — deep company research with parallel web search."""

import asyncio
from typing import Optional

import structlog

from .base import BaseAgent
from ..models.research import ResearchResult, FounderInfo, RecentSignal
from ..utils.web_search import (
    search_company,
    search_person,
    search_github,
    search_recent_signals,
)

logger = structlog.get_logger()


class ResearchAgent(BaseAgent):
    """Researches a company deeply using web search + LLM synthesis."""

    name = "research"

    async def run(
        self,
        company_name: str,
        company_url: Optional[str] = None,
        contact_name: Optional[str] = None,
        contact_role: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> ResearchResult:
        """Run parallel web searches and synthesize with LLM."""

        logger.info("research_started", company=company_name)

        # Phase 1: Parallel web searches
        search_tasks = [
            search_company(company_name, company_url),
            search_recent_signals(company_name),
        ]
        if contact_name:
            search_tasks.append(search_person(contact_name, company_name))
        if company_url:
            search_tasks.append(search_github(company_name))

        search_results = await asyncio.gather(*search_tasks, return_exceptions=True)

        # Build structured search results for the prompt
        structured_results = []
        queries = [
            f"{company_name} company funding founders tech stack",
            f"{company_name} recent news 2026",
        ]
        if contact_name:
            queries.append(f'"{contact_name}" {company_name} LinkedIn')
        if company_url:
            queries.append(f"site:github.com {company_name}")

        for i, result in enumerate(search_results):
            query = queries[i] if i < len(queries) else "general"
            if isinstance(result, list):
                structured_results.append({"query": query, "results": result})
            elif isinstance(result, Exception):
                logger.warning("search_task_failed", error=str(result))
                structured_results.append({"query": query, "results": []})

        # Phase 2: LLM synthesis
        research_data = await self.call_llm_json(
            "research",
            company_name=company_name,
            company_url=company_url,
            search_results=structured_results,
        )

        # Phase 3: Defensive parse into model
        try:
            result = self._parse_research(research_data, company_name)
            logger.info(
                "research_complete",
                company=company_name,
                quality=result.research_quality,
                signals=len(result.recent_signals),
                founders=len(result.founders),
            )
            return result
        except Exception as e:
            logger.error("research_parse_failed", error=str(e), data=str(research_data)[:500])
            return self._minimal_result(company_name)

    def _parse_research(self, data: dict, company_name: str) -> ResearchResult:
        """Parse LLM JSON output into ResearchResult model with defensive parsing."""

        # Defensive parse: founders
        raw_founders = data.get("founders") or []
        clean_founders = []
        for f in raw_founders:
            if isinstance(f, dict):
                clean_founders.append(FounderInfo(**f))
            elif isinstance(f, str):
                clean_founders.append(FounderInfo(name=f))

        # Defensive parse: recent_signals (THE CRITICAL FIX)
        raw_signals = data.get("recent_signals") or []
        clean_signals = []
        for s in raw_signals:
            if isinstance(s, dict):
                clean_signals.append(RecentSignal(**s))
            elif isinstance(s, str):
                clean_signals.append(RecentSignal(
                    type="unknown",
                    summary=s,
                    date=None,
                    source=None,
                ))
        data["recent_signals"] = clean_signals

        # Defensive parse: tech_stack (ensure list of strings)
        raw_stack = data.get("tech_stack") or []
        if isinstance(raw_stack, str):
            raw_stack = [s.strip() for s in raw_stack.split(",")]
        clean_stack = [str(s) for s in raw_stack if s]

        # Build result
        return ResearchResult(
            name=data.get("name", company_name),
            location=data.get("location"),
            founding_year=data.get("founding_year"),
            funding_stage=data.get("funding_stage"),
            funding_amount=data.get("funding_amount"),
            total_funding=data.get("total_funding"),
            employee_count=data.get("employee_count"),
            founders=clean_founders,
            yc_batch=data.get("yc_batch"),
            tech_stack=clean_stack,
            core_problem=data.get("core_problem"),
            product_description=data.get("product_description"),
            recent_signals=clean_signals,
            github_org=data.get("github_org"),
            github_recent_activity=data.get("github_recent_activity"),
            engineering_blog=data.get("engineering_blog"),
            india_connection=data.get("india_connection"),
            best_contact_name=data.get("best_contact_name"),
            best_contact_role=data.get("best_contact_role"),
            hiring_signals=data.get("hiring_signals"),
            research_quality=data.get("research_quality", "low"),
        )

    def _minimal_result(self, company_name: str) -> ResearchResult:
        """Create a minimal result when parsing fails."""
        return ResearchResult(
            name=company_name,
            core_problem="Could not determine from research",
            research_quality="low",
        )
