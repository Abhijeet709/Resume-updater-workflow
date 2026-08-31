"""Resume schemas: canonical ground truth and tailored output."""

from pydantic import BaseModel, Field


class ExperienceBullet(BaseModel):
    id: str
    text: str


class ExperienceRole(BaseModel):
    id: str
    company: str = ""
    title: str = ""
    start: str = ""
    end: str = ""
    bullets: list[ExperienceBullet] = Field(default_factory=list)


class EducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    year: str = ""


class ContactInfo(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    links: list[str] = Field(default_factory=list)


class ResumeCanonical(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = ""
    experience: list[ExperienceRole] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    skill_aliases: dict[str, str] = Field(
        default_factory=dict,
        description="Alias or rephrase -> canonical skill from skills[]",
    )
    raw_text: str = ""


class TailoredResume(BaseModel):
    markdown: str
    skills_used: list[str] = Field(default_factory=list)
    evidence_map: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Tailored bullet or section key -> original evidence bullet ids",
    )
    summary: str = ""
