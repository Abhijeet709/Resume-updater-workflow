"""Golden-path pipeline test with mocked LLM (no live API)."""

from pathlib import Path
from unittest.mock import patch

from resume_updater.pipeline import PipelineContext, run_pipeline
from resume_updater.schemas.gaps import GapReport, MatchItem, RewritePlan
from resume_updater.schemas.resume import (
    ExperienceBullet,
    ExperienceRole,
    ResumeCanonical,
    TailoredResume,
)
from resume_updater.stages import DEFAULT_STAGES
from resume_updater.stages.analyze_gaps import _GapBundle
from resume_updater.stages.normalize_job import _JobExtract
from resume_updater.stages.verify import VerificationResult

FIXTURES = Path(__file__).parent / "fixtures"


def test_golden_path_mocked(tmp_path: Path) -> None:
    job_path = FIXTURES / "sample_job.md"
    resume_path = FIXTURES / "sample_resume.md"

    job_extract = _JobExtract(
        title="Senior Backend Engineer",
        company="Northwind Analytics",
        seniority="senior",
        must_haves=["Python", "SQL", "PostgreSQL", "AWS", "CI/CD"],
        nice_to_haves=["Kafka"],
        domain_keywords=["analytics", "B2B"],
        responsibilities=["Build APIs"],
    )
    resume = ResumeCanonical(
        skills=["Python", "SQL", "PostgreSQL", "AWS", "REST APIs", "Docker", "pytest", "CI/CD"],
        experience=[
            ExperienceRole(
                id="exp1",
                company="Acme",
                title="Engineer",
                bullets=[
                    ExperienceBullet(id="exp1-b1", text="Built Python REST APIs on AWS"),
                    ExperienceBullet(
                        id="exp1-b2",
                        text="Wrote SQL against PostgreSQL and pytest in CI",
                    ),
                ],
            )
        ],
        raw_text=resume_path.read_text(encoding="utf-8"),
    )
    gaps = GapReport(
        strong_matches=[
            MatchItem(requirement="Python", evidence_ids=["exp1-b1"], strength="strong"),
            MatchItem(requirement="SQL", evidence_ids=["exp1-b2"], strength="strong"),
            MatchItem(requirement="AWS", evidence_ids=["exp1-b1"], strength="strong"),
            MatchItem(requirement="PostgreSQL", evidence_ids=["exp1-b2"], strength="strong"),
            MatchItem(requirement="CI/CD", evidence_ids=["exp1-b2"], strength="strong"),
        ],
        missing_nice=["Kafka"],
        seniority_fit=0.85,
        domain_alignment=0.7,
        keyword_overlap=0.8,
    )
    plan = RewritePlan(forbidden=["Kafka"], emphasis_keywords=["Python", "AWS", "PostgreSQL"])
    tailored = TailoredResume(
        markdown=(
            "# Jordan Lee\n\n## Skills\nPython, SQL, PostgreSQL, AWS, CI/CD\n\n"
            "## Experience\n- Built Python REST APIs on AWS\n"
        ),
        skills_used=["Python", "SQL", "PostgreSQL", "AWS", "CI/CD"],
        evidence_map={"api": ["exp1-b1"], "sql": ["exp1-b2"]},
        summary="Emphasized backend analytics-aligned skills already on resume",
    )

    # skip_research=True → research stage does not call the LLM
    queue = [
        job_extract,
        resume,
        _GapBundle(gaps=gaps, rewrite_plan=plan),
        tailored,
        VerificationResult(ok=True, invented_skills=[]),
    ]

    def fake_chat_json(**_kwargs):
        return queue.pop(0)

    ctx = PipelineContext(
        job_input=str(job_path),
        resume_path=resume_path,
        out_dir=tmp_path,
        skip_research=True,
        output_format="md",
    )

    with (
        patch("resume_updater.stages.normalize_job.llm.chat_json", side_effect=fake_chat_json),
        patch("resume_updater.stages.parse_resume.llm.chat_json", side_effect=fake_chat_json),
        patch("resume_updater.stages.analyze_gaps.llm.chat_json", side_effect=fake_chat_json),
        patch("resume_updater.stages.rewrite_resume.llm.chat_json", side_effect=fake_chat_json),
        patch("resume_updater.stages.verify.llm.chat_json", side_effect=fake_chat_json),
    ):
        run_pipeline(ctx, DEFAULT_STAGES)

    assert ctx.report is not None
    assert (tmp_path / ctx.run_id / "tailored_resume.md").exists()
    assert (tmp_path / ctx.run_id / "selection_report.json").exists()
    assert (tmp_path / ctx.run_id / "job.json").exists()
    assert (tmp_path / ctx.run_id / "company.json").exists()
    assert ctx.report.confidence_pct > 0
    assert not queue
