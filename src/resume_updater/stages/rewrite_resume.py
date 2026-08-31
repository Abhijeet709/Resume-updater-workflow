"""Constrained resume rewrite."""

from __future__ import annotations

from resume_updater.adapters import llm
from resume_updater.pipeline import PipelineContext
from resume_updater.prompts import load_prompt
from resume_updater.schemas.resume import TailoredResume


def run(ctx: PipelineContext) -> None:
    if ctx.job is None or ctx.resume is None or ctx.rewrite_plan is None:
        raise RuntimeError("job, resume, and rewrite_plan required before rewrite")

    gaps_json = ctx.gaps.model_dump_json(indent=2) if ctx.gaps else "{}"
    company_json = ctx.company.model_dump_json(indent=2) if ctx.company else "{}"

    user = (
        f"JobSpec:\n{ctx.job.model_dump_json(indent=2)}\n\n"
        f"CompanyIntel:\n{company_json}\n\n"
        f"GapReport:\n{gaps_json}\n\n"
        f"RewritePlan:\n{ctx.rewrite_plan.model_dump_json(indent=2)}\n\n"
        f"ResumeCanonical:\n{ctx.resume.model_dump_json(indent=2, exclude={'raw_text'})}"
    )

    tailored = llm.chat_json(
        system=load_prompt("rewrite.md"),
        user=user,
        response_model=TailoredResume,
        model=ctx.model,
        temperature=0.3,
    )
    ctx.tailored = tailored
