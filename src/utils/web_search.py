"""Web search wrapper — Tavily primary with DuckDuckGo fallback."""

import os
from typing import Optional

import httpx
import structlog

logger = structlog.get_logger()


async def tavily_search(query: str, max_results: int = 5) -> list[dict]:
    """Search via Tavily API. Returns list of {title, url, content}."""
    api_key = os.getenv("TAVILY_API_KEY", "")
    if not api_key:
        return []

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": api_key,
                    "query": query,
                    "search_depth": "advanced",
                    "max_results": max_results,
                    "include_answer": True,
                },
                timeout=15.0,
            )
            data = resp.json()
            results = []
            if data.get("answer"):
                results.append({"title": "Summary", "url": "", "content": data["answer"]})
            for r in data.get("results", []):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", "")[:400],
                })
            logger.info("tavily_search_complete", query=query, results=len(results))
            return results
    except Exception as e:
        logger.warning("tavily_search_failed", query=query, error=str(e))
        return []


def ddg_search(query: str, max_results: int = 5) -> list[dict]:
    """Search via DuckDuckGo. Returns list of {title, url, snippet}."""
    try:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS

        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", r.get("url", "")),
                    "snippet": r.get("body", ""),
                })
        logger.info("ddg_search_complete", query=query, results=len(results))
        return results
    except Exception as e:
        logger.warning("ddg_search_failed", query=query, error=str(e))
        return []


async def search_web(query: str, max_results: int = 5) -> list[dict]:
    """Search the web — try Tavily first, fall back to DuckDuckGo."""
    # Try Tavily first
    results = await tavily_search(query, max_results)
    if results:
        return [{"title": r["title"], "url": r["url"], "snippet": r["content"]} for r in results]

    # Fallback to DuckDuckGo
    import asyncio
    results = await asyncio.to_thread(ddg_search, query, max_results)
    return results


async def search_company(company_name: str, company_url: Optional[str] = None) -> list[dict]:
    """Search for company information."""
    queries = [
        f"{company_name} company funding founders tech stack",
        f"{company_name} engineering blog GitHub",
        f"{company_name} recent news 2026",
    ]
    all_results = []
    for q in queries:
        results = await search_web(q, max_results=3)
        all_results.extend(results)
    return all_results


async def search_person(name: str, company: str) -> list[dict]:
    """Search for information about a person at a company."""
    queries = [
        f'"{name}" {company} LinkedIn',
        f'"{name}" {company} founder CTO background',
    ]
    all_results = []
    for q in queries:
        results = await search_web(q, max_results=3)
        all_results.extend(results)
    return all_results


async def search_github(org_or_user: str) -> list[dict]:
    """Search for GitHub repositories."""
    query = f"site:github.com {org_or_user}"
    return await search_web(query, max_results=5)


async def search_recent_signals(company_name: str) -> list[dict]:
    """Search for recent company signals (last 60 days)."""
    queries = [
        f"{company_name} product launch 2026",
        f"{company_name} funding announcement 2026",
        f"{company_name} hiring job posting 2026",
    ]
    all_results = []
    for q in queries:
        results = await search_web(q, max_results=3)
        all_results.extend(results)
    return all_results
