"""Gap analysis and rewrite plan schemas."""

from pydantic import BaseModel, Field


class MatchItem(BaseModel):
    requirement: str
    evidence_ids: list[str] = Field(default_factory=list)
    notes: str = ""
    strength: str = Field(default="medium", description="strong | soft | thin")


class GapReport(BaseModel):
    strong_matches: list[MatchItem] = Field(default_factory=list)
    soft_matches: list[MatchItem] = Field(default_factory=list)
    missing_critical: list[str] = Field(default_factory=list)
    missing_nice: list[str] = Field(default_factory=list)
    evidence_map: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Job requirement -> resume bullet ids",
    )
    seniority_fit: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="0-1 estimated seniority alignment",
    )
    domain_alignment: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="0-1 domain/company theme alignment",
    )
    keyword_overlap: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="0-1 keyword overlap after honest matching",
    )


class AllowedChange(BaseModel):
    description: str
    evidence_ids: list[str] = Field(default_factory=list)
    target_section: str = "experience"


class RewritePlan(BaseModel):
    allowed_changes: list[AllowedChange] = Field(default_factory=list)
    forbidden: list[str] = Field(
        default_factory=list,
        description="Skills/claims that must not appear",
    )
    tone_notes: str = ""
    emphasis_keywords: list[str] = Field(default_factory=list)
