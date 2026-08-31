"""Selection / fit report schema."""

from pydantic import BaseModel, Field


class FactorScore(BaseModel):
    name: str
    weight: float
    raw: float = Field(ge=0.0, le=1.0)
    weighted: float
    notes: str = ""


class SkillImprovement(BaseModel):
    skill: str
    priority: str = Field(default="medium", description="high | medium | low")
    reason: str = ""
    impact_on_score: str = ""


class SelectionReport(BaseModel):
    confidence_pct: float = Field(ge=0.0, le=100.0)
    scorer_version: str = "v1"
    factors: list[FactorScore] = Field(default_factory=list)
    skill_improvements: list[SkillImprovement] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    summary: str = ""
