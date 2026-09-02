"""Tavily web search adapter (no-op / empty when key missing)."""

from __future__ import annotations

from dataclasses import dataclass

from rich.console import Console

from resume_updater.config import get_settings, has_tavily_key

console = Console(stderr=True)


@dataclass
class SearchHit:
    title: str
    url: str
    content: str
    published_date: str | None = None


def search(query: str, *, max_results: int = 5) -> list[SearchHit]:
    settings = get_settings()
    if not has_tavily_key(settings):
        return []

    from tavily import TavilyClient

    client = TavilyClient(api_key=settings.tavily_api_key)
    response = client.search(
        query=query,
        max_results=max_results,
        include_answer=False,
        search_depth="basic",
    )
    hits: list[SearchHit] = []
    for item in response.get("results", []):
        hits.append(
            SearchHit(
                title=item.get("title") or "",
                url=item.get("url") or "",
                content=item.get("content") or "",
                published_date=item.get("published_date"),
            )
        )
    return hits


def tavily_available() -> bool:
    return has_tavily_key()
