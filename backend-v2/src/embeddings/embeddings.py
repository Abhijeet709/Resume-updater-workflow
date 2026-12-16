from __future__ import annotations

from functools import lru_cache
from typing import Protocol, Callable

from langchain_openai import OpenAIEmbeddings

from models.models import Settings

class Embeddings(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...

Builder = Callable[[Settings], Embeddings]

_REGISTRY: dict[str, Builder] = {}

def register(provider: str):
    def decorator(fn: Builder) -> Builder:
        _REGISTRY[provider] = fn
        return fn
    return decorator

@lru_cache
def get_settings() -> Settings:
    return Settings()

def resolve_embedding_provider(settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    provider = (settings.embedding_provider or "auto").strip().lower()
    if not provider:
        raise ValueError("Embedding provider is not set")
    return provider

@register("openai")
def build_openai_embeddings(settings: Settings) -> Embeddings:
    api_key = settings.embedding_api_key.strip()
    if not api_key:
        raise ValueError("Embedding API key is not set")
    kwargs = {
        "api_key": api_key,
        "model": settings.embedding_model,
    }
    if settings.embedding_base_url.strip():
        kwargs["base_url"] = settings.embedding_base_url
    return OpenAIEmbeddings(**kwargs)

@lru_cache
def get_embeddings() -> Embeddings:
    settings = get_settings()
    provider = resolve_embedding_provider(settings)
    try:
        builder = _REGISTRY[provider]
    except KeyError as e:
        known = ", ".join(sorted(_REGISTRY))
        raise ValueError(
            f"Unsupported embedding provider {provider!r}. Known: {known}"
        ) from e
    return builder(settings)

def clear_embeddings_cache() -> None:
    get_embeddings.cache_clear()
    get_settings.cache_clear()