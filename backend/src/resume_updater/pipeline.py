"""Pipeline context and ordered stage runner."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from rich.console import Console

from resume_updater.schemas.company import CompanyIntel
from resume_updater.schemas.gaps import GapReport, RewritePlan
from resume_updater.schemas.job import JobSpec
from resume_updater.schemas.report import SelectionReport
from resume_updater.schemas.resume import ResumeCanonical, TailoredResume

console = Console()


@dataclass
class PipelineContext:
    job_input: str
    resume_path: Path
    out_dir: Path
    run_id: str = field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])
    model: str | None = None
    skip_research: bool = False
    output_format: str = "md"

    resume_raw_text: str = ""
    job_raw_text: str = ""

    job: JobSpec | None = None
    company: CompanyIntel | None = None
    resume: ResumeCanonical | None = None
    gaps: GapReport | None = None
    rewrite_plan: RewritePlan | None = None
    tailored: TailoredResume | None = None
    report: SelectionReport | None = None

    artifacts_dir: Path | None = None

    def ensure_artifacts_dir(self) -> Path:
        if self.artifacts_dir is None:
            self.artifacts_dir = self.out_dir / self.run_id
            self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        return self.artifacts_dir

    def write_json(self, name: str, model: Any) -> Path:
        path = self.ensure_artifacts_dir() / name
        if hasattr(model, "model_dump"):
            data = model.model_dump(mode="json")
        else:
            data = model
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return path


StageFn = Callable[[PipelineContext], None]


def run_pipeline(ctx: PipelineContext, stages: list[tuple[str, StageFn]]) -> PipelineContext:
    """Run ordered stages; persist known artifacts after each relevant stage."""
    ctx.ensure_artifacts_dir()
    console.print(f"[bold]Run[/bold] {ctx.run_id}")
    console.print(f"Artifacts → {ctx.artifacts_dir}")

    for name, fn in stages:
        console.print(f"[cyan]→[/cyan] {name}")
        fn(ctx)
        _persist_after_stage(ctx, name)

    return ctx


def _persist_after_stage(ctx: PipelineContext, stage_name: str) -> None:
    mapping: dict[str, list[tuple[str, Any]]] = {
        "normalize_job": [("job.json", ctx.job)],
        "research_company": [("company.json", ctx.company)],
        "parse_resume": [("resume_canonical.json", ctx.resume)],
        "analyze_gaps": [("gaps.json", ctx.gaps), ("rewrite_plan.json", ctx.rewrite_plan)],
        "rewrite_resume": [],
        "verify": [],
        "score_fit": [("selection_report.json", ctx.report)],
        "write_outputs": [],
    }
    for filename, obj in mapping.get(stage_name, []):
        if obj is not None:
            ctx.write_json(filename, obj)
