"""Analyze gaps and produce rewrite plan."""

from __future__ import annotations

from pydantic import BaseModel, Field

from resume_updater.adapters import llm
from resume_updater.pipeline import PipelineContext
from resume_updater.prompts import load_prompt
from resume_updater.schemas.company import CompanyIntel
from resume_updater.schemas.gaps import GapReport, RewritePlan


class _GapBundle(BaseModel):
    gaps: GapReport = Field(default_factory=GapReport)
    rewrite_plan: RewritePlan = Field(default_factory=RewritePlan)


def run(ctx: PipelineContext) -> None:
    if ctx.job is None or ctx.resume is None:
        raise RuntimeError("job and resume required before analyze_gaps")
    company = ctx.company or CompanyIntel()

    user = (
        "JobSpec:\n"
        f"{ctx.job.model_dump_json(indent=2)}\n\n"
        "CompanyIntel:\n"
        f"{company.model_dump_json(indent=2)}\n\n"
        "ResumeCanonical (omit raw_text):\n"
        f"{ctx.resume.model_dump_json(indent=2, exclude={'raw_text'})}"
    )

    bundle = llm.chat_json(
        system=load_prompt("analyze_gaps.md"),
        user=user,
        response_model=_GapBundle,
        model=ctx.model,
    )
    ctx.gaps = bundle.gaps
    ctx.rewrite_plan = bundle.rewrite_plan

    # Enforce forbidden includes job skills not in resume
    original = {_norm(s) for s in ctx.resume.skills}
    aliases = {_norm(k) for k in ctx.resume.skill_aliases}
    alias_targets = {_norm(v) for v in ctx.resume.skill_aliases.values()}
    allowed = original | aliases | alias_targets
    job_skills = list(ctx.job.must_haves) + list(ctx.job.nice_to_haves) + list(ctx.job.domain_keywords)
    extra_forbidden = []
    for skill in job_skills:
        if _norm(skill) and _norm(skill) not in allowed and not _fuzzy_in(skill, allowed):
            extra_forbidden.append(skill)
    merged = list(dict.fromkeys([*ctx.rewrite_plan.forbidden, *extra_forbidden]))
    ctx.rewrite_plan.forbidden = merged


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def _fuzzy_in(skill: str, allowed: set[str]) -> bool:
    n = _norm(skill)
    if not n:
        return True
    for a in allowed:
        if n in a or a in n:
            return True
    return False
