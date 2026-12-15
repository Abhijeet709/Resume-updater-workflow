"""Schema validation tests."""

from resume_updater.schemas.company import CompanyIntel, SourceRef
from resume_updater.schemas.gaps import GapReport, MatchItem, RewritePlan
from resume_updater.schemas.job import JobSpec
from resume_updater.schemas.report import SelectionReport
from resume_updater.schemas.resume import ExperienceBullet, ExperienceRole, ResumeCanonical, TailoredResume


def test_job_spec_round_trip() -> None:
    job = JobSpec(
        id="jd-abc",
        title="Engineer",
        company="Acme",
        must_haves=["Python"],
        nice_to_haves=["Kafka"],
        raw_text="...",
        source="file",
    )
    restored = JobSpec.model_validate(job.model_dump())
    assert restored.title == "Engineer"
    assert restored.must_haves == ["Python"]


def test_resume_canonical_requires_bullet_ids() -> None:
    resume = ResumeCanonical(
        skills=["Python", "SQL"],
        skill_aliases={"JS": "JavaScript"},
        experience=[
            ExperienceRole(
                id="exp1",
                company="Acme",
                title="Eng",
                bullets=[ExperienceBullet(id="exp1-b1", text="Built APIs")],
            )
        ],
    )
    assert resume.experience[0].bullets[0].id == "exp1-b1"


def test_report_bounds() -> None:
    report = SelectionReport(confidence_pct=62.5, summary="ok")
    assert 0 <= report.confidence_pct <= 100


def test_company_intel_sources() -> None:
    intel = CompanyIntel(
        company_summary="Analytics SaaS",
        sources=[SourceRef(url="https://example.com", snippet="about")],
    )
    assert len(intel.sources) == 1


def test_gap_and_tailored_shapes() -> None:
    gaps = GapReport(
        strong_matches=[MatchItem(requirement="Python", evidence_ids=["exp1-b1"], strength="strong")],
        missing_critical=["Kafka"],
        seniority_fit=0.8,
        domain_alignment=0.7,
        keyword_overlap=0.6,
    )
    plan = RewritePlan(forbidden=["Kafka"], emphasis_keywords=["Python", "AWS"])
    tailored = TailoredResume(
        markdown="# Name\n",
        skills_used=["Python"],
        evidence_map={"api": ["exp1-b1"]},
    )
    assert gaps.missing_critical == ["Kafka"]
    assert plan.forbidden == ["Kafka"]
    assert tailored.skills_used == ["Python"]
