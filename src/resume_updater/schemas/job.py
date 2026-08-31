"""Job specification schema."""

from pydantic import BaseModel, Field


class JobSpec(BaseModel):
    id: str = Field(description="URL or hash of JD text")
    title: str = ""
    company: str = ""
    location: str = ""
    seniority: str = ""
    must_haves: list[str] = Field(default_factory=list)
    nice_to_haves: list[str] = Field(default_factory=list)
    domain_keywords: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    raw_text: str = ""
    source: str = Field(default="pasted", description="url | file | pasted")
