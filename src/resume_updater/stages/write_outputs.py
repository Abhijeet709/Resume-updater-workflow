"""Write final resume and human-readable selection report."""

from __future__ import annotations

from resume_updater.adapters.resume_io import write_docx, write_markdown
from resume_updater.pipeline import PipelineContext


def run(ctx: PipelineContext) -> None:
    if ctx.tailored is None or ctx.report is None:
        raise RuntimeError("tailored resume and report required before write_outputs")

    out = ctx.ensure_artifacts_dir()
    md_path = write_markdown(out / "tailored_resume.md", ctx.tailored.markdown)

    fmt = (ctx.output_format or "md").lower()
    if fmt == "docx":
        write_docx(out / "tailored_resume.docx", ctx.tailored.markdown)

    # Always write report JSON (also persisted by pipeline) and markdown summary
    ctx.write_json("selection_report.json", ctx.report)
    report_md = _render_report_md(ctx)
    write_markdown(out / "selection_report.md", report_md)

    # Persist tailored JSON for debugging
    ctx.write_json("tailored_resume.json", ctx.tailored)

    # Touch marker for CLI success message
    ctx.write_json(
        "run_meta.json",
        {
            "run_id": ctx.run_id,
            "job_id": ctx.job.id if ctx.job else None,
            "resume": str(ctx.resume_path),
            "tailored_resume_md": str(md_path),
            "confidence_pct": ctx.report.confidence_pct,
            "scorer_version": ctx.report.scorer_version,
        },
    )


def _render_report_md(ctx: PipelineContext) -> str:
    r = ctx.report
    assert r is not None
    lines = [
        "# Selection Report",
        "",
        f"**Confidence:** {r.confidence_pct}%  ",
        f"**Scorer:** {r.scorer_version}",
        "",
        r.summary,
        "",
        "## Factor breakdown",
        "",
    ]
    for f in r.factors:
        lines.append(
            f"- **{f.name}** (weight {f.weight:.0%}): raw={f.raw:.2f}, weighted={f.weighted:.3f} — {f.notes}"
        )
    lines.extend(["", "## Skill improvements (learn next — do not invent on resume)", ""])
    if not r.skill_improvements:
        lines.append("_None identified._")
    else:
        for s in r.skill_improvements:
            lines.append(f"- **{s.skill}** [{s.priority}]: {s.reason} ({s.impact_on_score})")
    lines.extend(["", "## Risk flags", ""])
    if not r.risk_flags:
        lines.append("_None._")
    else:
        for flag in r.risk_flags:
            lines.append(f"- {flag}")
    if ctx.company and ctx.company.sources:
        lines.extend(["", "## Research sources", ""])
        for src in ctx.company.sources[:10]:
            date = f" ({src.date})" if src.date else ""
            lines.append(f"- {src.url}{date}")
    lines.append("")
    return "\n".join(lines)
