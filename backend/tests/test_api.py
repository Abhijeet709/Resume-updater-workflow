"""API health and validation tests (pipeline mocked)."""

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from resume_updater.api import app
from resume_updater.pipeline import PipelineContext
from resume_updater.schemas.job import JobSpec
from resume_updater.schemas.report import FactorScore, SelectionReport, SkillImprovement
from resume_updater.schemas.resume import TailoredResume

client = TestClient(app)
FIXTURES = Path(__file__).parent / "fixtures"


def test_health() -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_run_rejects_unsupported_type() -> None:
    res = client.post(
        "/api/run",
        data={"job": "https://example.com/job"},
        files={"resume": ("resume.exe", b"MZ", "application/octet-stream")},
    )
    assert res.status_code == 400
    assert "Unsupported" in res.json()["detail"]


def test_run_success_mocked(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("resume_updater.api.OUTPUT_ROOT", tmp_path)

    def fake_pipeline(ctx: PipelineContext, stages):
        ctx.job = JobSpec(id="jd-1", title="Engineer", company="Acme", must_haves=["Python"])
        ctx.tailored = TailoredResume(markdown="# Jordan\n\nPython engineer\n", skills_used=["Python"])
        ctx.report = SelectionReport(
            confidence_pct=72.0,
            summary="Solid fit",
            factors=[FactorScore(name="critical_must_have", weight=0.45, raw=0.8, weighted=0.36)],
            skill_improvements=[
                SkillImprovement(skill="Kafka", priority="medium", reason="Nice-to-have missing")
            ],
            risk_flags=[],
        )
        ctx.ensure_artifacts_dir()
        return ctx

    resume_bytes = (FIXTURES / "sample_resume.md").read_bytes()
    with patch("resume_updater.api.run_pipeline", side_effect=fake_pipeline):
        res = client.post(
            "/api/run",
            data={"job": "https://example.com/jobs/1", "skip_research": "true"},
            files={"resume": ("sample_resume.md", resume_bytes, "text/markdown")},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["confidence_pct"] == 72.0
    assert "Jordan" in body["tailored_resume_md"]
    assert body["job"]["title"] == "Engineer"
