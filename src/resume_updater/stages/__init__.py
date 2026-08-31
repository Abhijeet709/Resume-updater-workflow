"""Pipeline stages."""

from resume_updater.stages import (
    analyze_gaps,
    normalize_job,
    parse_resume,
    research_company,
    rewrite_resume,
    score_fit,
    verify,
    write_outputs,
)

DEFAULT_STAGES = [
    ("normalize_job", normalize_job.run),
    ("research_company", research_company.run),
    ("parse_resume", parse_resume.run),
    ("analyze_gaps", analyze_gaps.run),
    ("rewrite_resume", rewrite_resume.run),
    ("verify", verify.run),
    ("score_fit", score_fit.run),
    ("write_outputs", write_outputs.run),
]

__all__ = ["DEFAULT_STAGES"]
