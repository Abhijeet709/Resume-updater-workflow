from __future__ import annotations

from functools import lru_cache
from typing import Callable, Protocol

from models.hits import SearchHit
from models.models import Settings

class Reranker(Protocol):
    def rerank(self, query: str, hits: list[SearchHit], kop_k: int = 5) -> list[SearchHit]: ...

Builder = Callable[[Settings], Reranker]
_REGISTRY: dict[str, Builder] = {}

def register(provider: str):
    def decorator(fn: Builder) -> Builder:
        _REGISTRY[provider] = fn
        return fn
    return decorator

@lru_cache
def get_settings() -> Settings:
    return Settings()

def resolve_reranker_provider(settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    provider = (settings.reranker_provider or "").strip().lower()
    if not provider:
        raise ValueError("Reranker provider is not set")
    return provider

class CrossEncoderReranker:
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(model_name)

    def rerank(self, query: str, hits: list[SearchHit], top_k: int = 5) -> list[SearchHit]:
        if not hits:
            return []
        pairs = [(query, h.text) for h in hits]
        scores = self.model.predict(pairs)
        ranked = []
        for hit, score in zip(hits, scores):
            ranked.append(
                SearchHit(
                    id=hit.id,
                    text=hit.text,
                    score=float(score),
                    source=hit.source,
                    metadata={**hit.metadata, "vector_score": hit.score},
                )
            )
        ranked.sort(key=lambda h: h.score, reverse=True)
        return ranked[:top_k]

class NoOpReranker:
    """Keeps vector order. Useful when you want retrieval only."""
    def rerank(self, query: str, hits: list[SearchHit], top_k: int = 5) -> list[SearchHit]:
        return hits[:top_k]

@register("cross_encoder")
def build_cross_encoder(settings: Settings) -> Reranker:
    return CrossEncoderReranker(settings.reranker_model)

@register("none")
def build_none(settings: Settings) -> Reranker:
    return NoOpReranker()

@lru_cache
def get_reranker() -> Reranker:
    settings = get_settings()
    provider = resolve_reranker_provider(settings)
    try:
        builder = _REGISTRY[provider]
    except KeyError as e:
        known = ", ".join(sorted(_REGISTRY))
        raise ValueError(f"Unsupported reranker {provider!r}. Known: {known}") from e
    return builder(settings)

def clear_reranker_cache() -> None:
    get_reranker.cache_clear()
    get_settings.cache_clear()