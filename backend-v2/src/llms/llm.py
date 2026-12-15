from __future__ import annotations

from functools import lru_cache
from typing import Callable, Protocol

from langchain_openai import ChatOpenAI

from models.models import Settings

class LLM(Protocol):

    def invoke(self, input, config=None, **kwargs) -> str: ...

Builder = Callable[[Settings], LLM]
_REGISTRY: dict[str, Builder] = {}

def register(provider: str):
    def decorator(fn: Builder) -> Builder:
        _REGISTRY[provider] = fn
        return fn
    return decorator

@lru_cache
def get_settings() -> Settings:
    return Settings()

def resolve_provider(settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    provider = (settings.llm_provider).strip().lower()
    if provider is None or provider == "":
        raise ValueError("LLM provider is not set")
    if provider not in _REGISTRY:
        raise ValueError(f"LLM provider {provider} is not supported")
    return provider

@register("openai")
def build_openai(settings: Settings) -> LLM:
    if not settings.llm_api_key.strip():
        raise ValueError("LLM API key is not set")
    kwargs = {
        "api_key": settings.llm_api_key,
        "model": settings.llm_model,
        "temperature": settings.llm_temperature,
    }
    if settings.llm_base_url.strip():
        kwargs["base_url"] = settings.llm_base_url
    return ChatOpenAI(**kwargs)