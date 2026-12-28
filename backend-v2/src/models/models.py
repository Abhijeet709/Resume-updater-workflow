from pydantic_settings import BaseSettings, SettingsConfigDict
from dataclasses import _DefaultFactory, dataclass, field
from pydantic import BaseModel, Field, Literal


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_temperature: float = 0.2
    embedding_provider: str = "openai"
    embedding_model: str = "nomic-embed-text"
    embedding_api_key: str = ""
    embedding_base_url: str = ""
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "domain_knowledge"
    vector_provider: str = "qdrant"          
    vector_url: str = "http://localhost:6333"
    vector_collection: str = "domain_knowledge"
    reranker_provider: str = "cross_encoder" 
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

@dataclass
class SearchHit:
    id: str
    text: str
    score: float
    source: str = ""
    metadata: dict = field(default_factory=dict)

@dataclass
class VectorPoint:
    id: str
    vector: list[float]
    text: str
    source: str = ""
    metadata: dict = field(default_factory=dict)

class ResumeProfile(BaseModel):
    raw_text: str
    skills: list[str] = Fiield(defaulut_factory=list)
    experience_summary: str = ""

class JobProfile(BaseModel):
    raw_text: str
    title: str = ""
    must_haves: list[str] = Field(dfault_factory=list)
    nice_to_haves: list[str] = Field(dfault_factory=list)
    responsibilities: list[str] = Field(dfault_factory=list)

class DomainContext(BaseModel):
    industry: str = ""
    role: str = ""
    seniority: str = ""
    chunkd: list[str] = Field(default_factory=list)

class Recommendation(BaseModel):
    id: str
    problem: str
    suggestion: str
    reason: str
    evidence_resume: str = ""
    evidence_job: str = ""
    priority: Literal["high", "medium", "low"] = "medium"

class Assessment(BaseModel):
    score: float = Field(ge=0, le=100)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    summary: str = ""
    