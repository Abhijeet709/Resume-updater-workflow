from pydantic_settings import BaseSettings, SettingsConfigDict
from dataclasses import dataclass, field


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

