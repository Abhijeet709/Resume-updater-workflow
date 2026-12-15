"""Parse resume text into ResumeCanonical."""

from __future__ import annotations

from resume_updater.adapters import llm
from resume_updater.adapters.resume_io import read_resume
from resume_updater.pipeline import PipelineContext
from resume_updater.prompts import load_prompt
from resume_updater.schemas.resume import ResumeCanonical


def run(ctx: PipelineContext) -> None:
    raw = read_resume(ctx.resume_path)
    ctx.resume_raw_text = raw

    parsed = llm.chat_json(
        system=load_prompt("parse_resume.md"),
        user=f"Resume text:\n{raw[:50000]}",
        response_model=ResumeCanonical,
        model=ctx.model,
    )
    parsed.raw_text = raw
    ctx.resume = parsed
