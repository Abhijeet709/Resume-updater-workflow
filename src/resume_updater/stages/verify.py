"""Verify tailored resume does not invent skills."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

from resume_updater.adapters import llm
from resume_updater.pipeline import PipelineContext
from resume_updater.prompts import load_prompt


class VerificationResult(BaseModel):
    ok: bool = True
    invented_skills: list[str] = Field(default_factory=list)
    notes: str = ""


class VerifyError(RuntimeError):
    """Raised when tailored resume invents skills or lacks evidence."""


def run(ctx: PipelineContext) -> None:
    if ctx.resume is None or ctx.tailored is None:
        raise RuntimeError("resume and tailored required before verify")

    allowed = _allowed_skills(ctx.resume.skills, ctx.resume.skill_aliases)
    invented = _deterministic_skill_check(ctx.tailored.skills_used, allowed)

    # Scan markdown for obvious tool-like tokens vs allowed set (conservative)
    md_hits = _scan_markdown_for_forbidden(
        ctx.tailored.markdown,
        forbidden=(ctx.rewrite_plan.forbidden if ctx.rewrite_plan else []),
        allowed=allowed,
    )
    invented = list(dict.fromkeys([*invented, *md_hits]))

    # Light LLM assist
    llm_result = llm.chat_json(
        system=load_prompt("verify.md"),
        user=(
            f"Original skills: {ctx.resume.skills}\n"
            f"Aliases: {ctx.resume.skill_aliases}\n"
            f"Forbidden: {ctx.rewrite_plan.forbidden if ctx.rewrite_plan else []}\n"
            f"Tailored skills_used: {ctx.tailored.skills_used}\n"
            f"Tailored markdown (excerpt):\n{ctx.tailored.markdown[:8000]}"
        ),
        response_model=VerificationResult,
        model=ctx.model,
        temperature=0.0,
    )
    if llm_result.invented_skills:
        for s in llm_result.invented_skills:
            if not _is_allowed(s, allowed):
                invented.append(s)
        invented = list(dict.fromkeys(invented))

    # Evidence map: every value id should exist on original resume
    known_ids = _all_bullet_ids(ctx.resume)
    missing_evidence: list[str] = []
    for key, ids in ctx.tailored.evidence_map.items():
        for eid in ids:
            if eid not in known_ids:
                missing_evidence.append(f"{key}->{eid}")

    if invented or missing_evidence:
        parts = []
        if invented:
            parts.append(f"Invented skills: {invented}")
        if missing_evidence:
            parts.append(f"Unknown evidence ids: {missing_evidence}")
        raise VerifyError("Verification failed. " + " | ".join(parts))


def _allowed_skills(skills: list[str], aliases: dict[str, str]) -> set[str]:
    allowed = {_norm(s) for s in skills}
    for k, v in aliases.items():
        allowed.add(_norm(k))
        allowed.add(_norm(v))
    return {a for a in allowed if a}


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def _is_allowed(skill: str, allowed: set[str]) -> bool:
    n = _norm(skill)
    if n in allowed:
        return True
    for a in allowed:
        if n in a or a in n:
            return True
    return False


def _deterministic_skill_check(skills_used: list[str], allowed: set[str]) -> list[str]:
    bad = []
    for s in skills_used:
        if not _is_allowed(s, allowed):
            bad.append(s)
    return bad


def _scan_markdown_for_forbidden(
    markdown: str,
    *,
    forbidden: list[str],
    allowed: set[str],
) -> list[str]:
    found = []
    lower_md = markdown.lower()
    for skill in forbidden:
        s = skill.strip()
        if len(s) < 3:
            continue
        if _is_allowed(s, allowed):
            continue
        # word-ish match
        pattern = re.compile(rf"(?<![a-z0-9]){re.escape(s.lower())}(?![a-z0-9])")
        if pattern.search(lower_md):
            found.append(s)
    return found


def _all_bullet_ids(resume) -> set[str]:
    ids: set[str] = set()
    for role in resume.experience:
        ids.add(role.id)
        for b in role.bullets:
            ids.add(b.id)
    return ids
