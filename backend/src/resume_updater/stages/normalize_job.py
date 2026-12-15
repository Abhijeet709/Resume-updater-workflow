"""Normalize job input into JobSpec."""

from __future__ import annotations

import hashlib

from pydantic import BaseModel, Field

from resume_updater.adapters import llm
from resume_updater.adapters.resume_io import load_job_text
from resume_updater.pipeline import PipelineContext
from resume_updater.prompts import load_prompt
from resume_updater.schemas.job import JobSpec


class _JobExtract(BaseModel):
    title: str = ""
    company: str = ""
    location: str = ""
    seniority: str = ""
    must_haves: list[str] = Field(default_factory=list)
    nice_to_haves: list[str] = Field(default_factory=list)
    domain_keywords: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)


def run(ctx: PipelineContext) -> None:
    raw_text, source = load_job_text(ctx.job_input)
    ctx.job_raw_text = raw_text

    if source == "url":
        job_id = ctx.job_input.strip()
    else:
        job_id = "jd-" + hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:16]

    extracted = llm.chat_json(
        system=load_prompt("normalize_job.md"),
        user=f"Job source: {source}\n\nJob posting text:\n{raw_text[:50000]}",
        response_model=_JobExtract,
        model=ctx.model,
    )

    ctx.job = JobSpec(
        id=job_id,
        title=extracted.title,
        company=extracted.company,
        location=extracted.location,
        seniority=extracted.seniority,
        must_haves=extracted.must_haves,
        nice_to_haves=extracted.nice_to_haves,
        domain_keywords=extracted.domain_keywords,
        responsibilities=extracted.responsibilities,
        raw_text=raw_text,
        source=source,
    )
