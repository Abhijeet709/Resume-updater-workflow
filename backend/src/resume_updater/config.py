"""Environment-backed configuration."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

LlmProvider = Literal["openai", "ollama"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    tavily_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_temperature: float = 0.2

    # Local Ollama fallback (OpenAI-compatible API)
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2"
    ollama_api_key: str = "ollama"


@lru_cache
def get_settings() -> Settings:
    return Settings()


def clear_settings_cache() -> None:
    get_settings.cache_clear()


def has_openai_key(settings: Settings | None = None) -> bool:
    s = settings or get_settings()
    return bool(s.openai_api_key.strip())


def has_tavily_key(settings: Settings | None = None) -> bool:
    s = settings or get_settings()
    return bool(s.tavily_api_key.strip())


def resolve_llm_provider(settings: Settings | None = None) -> LlmProvider:
    """Prefer OpenAI when a key is set; otherwise use local Ollama."""
    if has_openai_key(settings):
        return "openai"
    return "ollama"


def default_model_for_provider(provider: LlmProvider, settings: Settings | None = None) -> str:
    s = settings or get_settings()
    if provider == "openai":
        return s.openai_model
    return s.ollama_model
