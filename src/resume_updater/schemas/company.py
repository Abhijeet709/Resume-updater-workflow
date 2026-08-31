"""Company research schema."""

from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    url: str
    snippet: str = ""
    date: str | None = None


class CompanyIntel(BaseModel):
    company_summary: str = ""
    products: list[str] = Field(default_factory=list)
    culture_signals: list[str] = Field(default_factory=list)
    hiring_themes: list[str] = Field(default_factory=list)
    tech_stack_hints: list[str] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)
