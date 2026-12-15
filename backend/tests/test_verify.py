"""Verifier unit tests (no live LLM)."""

from pathlib import Path
from unittest.mock import patch

import pytest

from resume_updater.pipeline import PipelineContext
from resume_updater.schemas.gaps import RewritePlan
from resume_updater.schemas.resume import (
    ExperienceBullet,
    ExperienceRole,
    ResumeCanonical,
    TailoredResume,
)
from resume_updater.stages import verify
from resume_updater.stages.verify import VerificationResult, VerifyError


def _ctx(**kwargs) -> PipelineContext:
    ctx = PipelineContext(
        job_input="job",
        resume_path=Path("resume.md"),
        out_dir=Path("output"),
    )
    for k, v in kwargs.items():
        setattr(ctx, k, v)
    return ctx


def _resume() -> ResumeCanonical:
    return ResumeCanonical(
        skills=["Python", "SQL", "JavaScript"],
        skill_aliases={"JS": "JavaScript"},
        experience=[
            ExperienceRole(
                id="exp1",
                bullets=[ExperienceBullet(id="exp1-b1", text="Built Python APIs")],
            )
        ],
    )


def test_verify_rejects_invented_skills() -> None:
    ctx = _ctx(
        resume=_resume(),
        rewrite_plan=RewritePlan(forbidden=["Kubernetes"]),
        tailored=TailoredResume(
            markdown="# Alex\n\nSkills: Python, Kubernetes\n",
            skills_used=["Python", "Kubernetes"],
            evidence_map={"api": ["exp1-b1"]},
        ),
    )
    with patch(
        "resume_updater.stages.verify.llm.chat_json",
        return_value=VerificationResult(ok=False, invented_skills=["Kubernetes"]),
    ):
        with pytest.raises(VerifyError, match="Invented skills"):
            verify.run(ctx)


def test_verify_accepts_aliases() -> None:
    ctx = _ctx(
        resume=_resume(),
        rewrite_plan=RewritePlan(forbidden=["Kubernetes"]),
        tailored=TailoredResume(
            markdown="# Alex\n\nSkills: Python, JS, SQL\n",
            skills_used=["Python", "JS", "SQL"],
            evidence_map={"api": ["exp1-b1"]},
        ),
    )
    with patch(
        "resume_updater.stages.verify.llm.chat_json",
        return_value=VerificationResult(ok=True, invented_skills=[]),
    ):
        verify.run(ctx)  # should not raise


def test_verify_rejects_unknown_evidence_ids() -> None:
    ctx = _ctx(
        resume=_resume(),
        rewrite_plan=RewritePlan(),
        tailored=TailoredResume(
            markdown="# Alex\n",
            skills_used=["Python"],
            evidence_map={"api": ["exp9-b9"]},
        ),
    )
    with patch(
        "resume_updater.stages.verify.llm.chat_json",
        return_value=VerificationResult(ok=True, invented_skills=[]),
    ):
        with pytest.raises(VerifyError, match="Unknown evidence"):
            verify.run(ctx)
