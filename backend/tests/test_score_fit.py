"""Deterministic scorer tests."""

from pathlib import Path

from resume_updater.pipeline import PipelineContext
from resume_updater.schemas.gaps import GapReport, MatchItem
from resume_updater.schemas.job import JobSpec
from resume_updater.schemas.resume import ResumeCanonical
from resume_updater.scoring.weights import SCORER_VERSION, WEIGHTS
from resume_updater.stages import score_fit


def test_score_fit_known_fixture() -> None:
    ctx = PipelineContext(
        job_input="job",
        resume_path=Path("resume.md"),
        out_dir=Path("output"),
        job=JobSpec(
            id="jd-1",
            title="Backend Engineer",
            company="Northwind",
            must_haves=["Python", "SQL", "AWS", "PostgreSQL"],
            nice_to_haves=["Kafka", "Terraform"],
        ),
        resume=ResumeCanonical(skills=["Python", "SQL", "AWS", "PostgreSQL"]),
        gaps=GapReport(
            strong_matches=[
                MatchItem(requirement="Python", evidence_ids=["exp1-b1"], strength="strong"),
                MatchItem(requirement="SQL", evidence_ids=["exp1-b2"], strength="strong"),
                MatchItem(requirement="AWS", evidence_ids=["exp1-b1"], strength="strong"),
            ],
            soft_matches=[
                MatchItem(requirement="PostgreSQL", evidence_ids=["exp1-b2"], strength="soft"),
            ],
            missing_critical=[],
            missing_nice=["Kafka", "Terraform"],
            seniority_fit=0.8,
            domain_alignment=0.7,
            keyword_overlap=0.75,
        ),
    )

    score_fit.run(ctx)
    assert ctx.report is not None
    assert ctx.report.scorer_version == SCORER_VERSION
    assert len(ctx.report.factors) == 5

    # critical: (3 + 0.5*1) / 4 = 0.875
    # nice: 0/2 = 0
    # seniority 0.8, domain 0.7, keyword 0.75
    expected = (
        WEIGHTS["critical_must_have"] * 0.875
        + WEIGHTS["nice_to_have"] * 0.0
        + WEIGHTS["seniority_fit"] * 0.8
        + WEIGHTS["domain_alignment"] * 0.7
        + WEIGHTS["keyword_overlap"] * 0.75
    ) * 100.0
    assert abs(ctx.report.confidence_pct - round(expected, 1)) < 0.2
    assert any(s.skill == "Kafka" for s in ctx.report.skill_improvements)


def test_missing_critical_applies_penalty() -> None:
    ctx = PipelineContext(
        job_input="job",
        resume_path=Path("resume.md"),
        out_dir=Path("output"),
        job=JobSpec(id="jd-2", must_haves=["Python", "Kubernetes"]),
        resume=ResumeCanonical(skills=["Python"]),
        gaps=GapReport(
            strong_matches=[MatchItem(requirement="Python", evidence_ids=["e1"], strength="strong")],
            missing_critical=["Kubernetes"],
            seniority_fit=0.5,
            domain_alignment=0.5,
            keyword_overlap=0.5,
        ),
    )
    score_fit.run(ctx)
    assert ctx.report is not None
    assert any("Kubernetes" in f for f in ctx.report.risk_flags)
    assert ctx.report.confidence_pct < 70
