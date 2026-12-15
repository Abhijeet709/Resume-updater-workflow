"""Research company and role hiring signals via Tavily + LLM."""

from __future__ import annotations

import json

from rich.console import Console

from resume_updater.adapters import llm, search
from resume_updater.config import has_tavily_key
from resume_updater.pipeline import PipelineContext
from resume_updater.prompts import load_prompt
from resume_updater.schemas.company import CompanyIntel, SourceRef

console = Console(stderr=True)


def run(ctx: PipelineContext) -> None:
    if ctx.job is None:
        raise RuntimeError("normalize_job must run before research_company")

    if ctx.skip_research:
        ctx.company = CompanyIntel(
            company_summary="Research skipped (--skip-research).",
            sources=[],
        )
        return

    company = ctx.job.company or "the company"
    title = ctx.job.title or "the role"

    hits = []
    if not has_tavily_key():
        console.print(
            "[yellow]TAVILY_API_KEY not set — synthesizing company intel from the job "
            "description only (no web search).[/yellow]"
        )
        payload: list[dict] = []
        user = (
            f"Company: {company}\nRole: {title}\n"
            f"No web search results are available. Infer cautious hiring-pattern signals "
            f"only from this job posting (do not invent specific company facts):\n\n"
            f"{ctx.job.model_dump_json(indent=2)}\n\n"
            f"Job raw text excerpt:\n{ctx.job.raw_text[:8000]}"
        )
    else:
        queries = [
            f"{company} company about products engineering",
            f"{company} {title} hiring what they look for",
            f"{company} engineering blog tech stack culture",
        ]

        seen_urls: set[str] = set()
        for q in queries:
            for hit in search.search(q, max_results=4):
                if hit.url and hit.url not in seen_urls:
                    seen_urls.add(hit.url)
                    hits.append(hit)

        payload = [
            {
                "title": h.title,
                "url": h.url,
                "content": h.content[:1200],
                "published_date": h.published_date,
            }
            for h in hits[:12]
        ]
        user = (
            f"Company: {company}\nRole: {title}\n"
            f"Job must-haves: {ctx.job.must_haves}\n"
            f"Domain keywords: {ctx.job.domain_keywords}\n\n"
            f"Search results JSON:\n{json.dumps(payload, indent=2)}"
        )

    ctx.company = llm.chat_json(
        system=load_prompt("research.md"),
        user=user,
        response_model=CompanyIntel,
        model=ctx.model,
    )

    # Ensure at least the search hits are represented if model omitted sources
    if not ctx.company.sources and hits:
        ctx.company.sources = [
            SourceRef(url=h.url, snippet=h.content[:400], date=h.published_date)
            for h in hits[:8]
            if h.url
        ]
