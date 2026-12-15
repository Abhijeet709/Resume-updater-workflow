"""FastAPI HTTP API for the resume updater pipeline."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from resume_updater.pipeline import PipelineContext, run_pipeline
from resume_updater.stages import DEFAULT_STAGES
from resume_updater.stages.verify import VerifyError

OUTPUT_ROOT = Path("output")
ALLOWED_RESUME_SUFFIXES = {".txt", ".md", ".markdown", ".docx", ".pdf"}

app = FastAPI(title="Resume Updater", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunResponse(BaseModel):
    run_id: str
    confidence_pct: float
    scorer_version: str
    summary: str
    tailored_resume_md: str
    selection_report: dict = Field(default_factory=dict)
    job: dict = Field(default_factory=dict)
    company: dict = Field(default_factory=dict)
    gaps: dict = Field(default_factory=dict)
    risk_flags: list[str] = Field(default_factory=list)
    skill_improvements: list[dict] = Field(default_factory=list)
    factors: list[dict] = Field(default_factory=list)
    artifacts_dir: str = ""


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/run", response_model=RunResponse)
async def run_updater(
    job: str = Form(..., description="Job posting URL or pasted job description"),
    resume: UploadFile = File(..., description="Resume file (.txt, .md, .docx, .pdf)"),
    skip_research: str = Form("false"),
    model: str | None = Form(None),
    output_format: str = Form("md"),
) -> RunResponse:
    job_text = (job or "").strip()
    if not job_text:
        raise HTTPException(status_code=400, detail="Job URL or description is required.")

    filename = resume.filename or "resume.md"
    suffix = Path(filename).suffix.lower() or ".md"
    if suffix not in ALLOWED_RESUME_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported resume type '{suffix}'. Use .txt, .md, .docx, or .pdf.",
        )

    skip = skip_research.strip().lower() in {"1", "true", "yes", "on"}
    model_value = (model or "").strip() or None

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="resume-upload-"))
    resume_path = tmp_dir / f"upload{suffix}"

    try:
        with resume_path.open("wb") as fh:
            shutil.copyfileobj(resume.file, fh)

        ctx = PipelineContext(
            job_input=job_text,
            resume_path=resume_path,
            out_dir=OUTPUT_ROOT,
            model=model_value,
            skip_research=skip,
            output_format=output_format if output_format in {"md", "docx"} else "md",
        )
        try:
            run_pipeline(ctx, DEFAULT_STAGES)
        except VerifyError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        if ctx.tailored is None or ctx.report is None:
            raise HTTPException(status_code=500, detail="Pipeline completed without results.")

        report = ctx.report
        return RunResponse(
            run_id=ctx.run_id,
            confidence_pct=report.confidence_pct,
            scorer_version=report.scorer_version,
            summary=report.summary,
            tailored_resume_md=ctx.tailored.markdown,
            selection_report=report.model_dump(mode="json"),
            job=ctx.job.model_dump(mode="json") if ctx.job else {},
            company=ctx.company.model_dump(mode="json") if ctx.company else {},
            gaps=ctx.gaps.model_dump(mode="json") if ctx.gaps else {},
            risk_flags=list(report.risk_flags),
            skill_improvements=[s.model_dump(mode="json") for s in report.skill_improvements],
            factors=[f.model_dump(mode="json") for f in report.factors],
            artifacts_dir=str(ctx.artifacts_dir) if ctx.artifacts_dir else "",
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


@app.get("/api/runs/{run_id}/tailored_resume.md")
def get_tailored_resume(run_id: str) -> FileResponse:
    path = OUTPUT_ROOT / run_id / "tailored_resume.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Tailored resume not found.")
    return FileResponse(path, media_type="text/markdown", filename="tailored_resume.md")


@app.get("/api/runs/{run_id}/selection_report.json")
def get_selection_report(run_id: str) -> FileResponse:
    path = OUTPUT_ROOT / run_id / "selection_report.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Selection report not found.")
    return FileResponse(path, media_type="application/json", filename="selection_report.json")


def _mount_frontend() -> None:
    """Serve a local Vite build when running the API from a source checkout."""
    here = Path(__file__).resolve()
    # backend/src/resume_updater/api.py -> repo root is parents[3]
    repo_root = here.parents[3] if len(here.parents) > 3 else None
    candidates = []
    if repo_root is not None:
        candidates.append(repo_root / "frontend" / "dist")
    for dist in candidates:
        if dist.is_dir() and (dist / "index.html").exists():
            app.mount("/", StaticFiles(directory=str(dist), html=True), name="frontend")
            return


_mount_frontend()
