"""Typer CLI for resume-updater."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from resume_updater import __version__
from resume_updater.pipeline import PipelineContext, run_pipeline
from resume_updater.stages import DEFAULT_STAGES

app = typer.Typer(add_completion=False, no_args_is_help=True, help="Honest resume tailoring pipeline")
console = Console()


@app.callback()
def main() -> None:
    """Resume Updater CLI."""


@app.command("version")
def version_cmd() -> None:
    """Print package version."""
    console.print(__version__)


@app.command("run")
def run_cmd(
    job: str = typer.Option(..., "--job", help="Path to JD file, job URL, or pasted path"),
    resume: Path = typer.Option(..., "--resume", exists=True, dir_okay=False, readable=True),
    out: Path = typer.Option(Path("output"), "--out", help="Output directory"),
    model: Optional[str] = typer.Option(None, "--model", help="Override model (OpenAI or Ollama)"),
    skip_research: bool = typer.Option(False, "--skip-research", help="Skip web research"),
    format: str = typer.Option("md", "--format", help="Output format: md or docx"),
) -> None:
    """Run the full tailor + score pipeline."""
    fmt = format.lower().strip()
    if fmt not in {"md", "docx"}:
        raise typer.BadParameter("format must be 'md' or 'docx'")

    ctx = PipelineContext(
        job_input=job,
        resume_path=resume,
        out_dir=out,
        model=model,
        skip_research=skip_research,
        output_format=fmt,
    )

    try:
        run_pipeline(ctx, DEFAULT_STAGES)
    except Exception as exc:
        console.print(f"[red]Pipeline failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    conf = ctx.report.confidence_pct if ctx.report else "?"
    console.print(f"[green]Done.[/green] Confidence {conf}% → {ctx.artifacts_dir}")


if __name__ == "__main__":
    app()
