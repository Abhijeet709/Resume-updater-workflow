"""Schema package exports."""

from resume_updater.schemas.company import CompanyIntel, SourceRef
from resume_updater.schemas.gaps import GapReport, RewritePlan
from resume_updater.schemas.job import JobSpec
from resume_updater.schemas.report import SelectionReport
from resume_updater.schemas.resume import ResumeCanonical, TailoredResume

__all__ = [
    "CompanyIntel",
    "SourceRef",
    "GapReport",
    "RewritePlan",
    "JobSpec",
    "SelectionReport",
    "ResumeCanonical",
    "TailoredResume",
]
