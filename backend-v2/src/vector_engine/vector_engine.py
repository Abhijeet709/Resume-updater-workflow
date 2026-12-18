from __future__ import annotations

from functools import lru_cache
from typing import Callable, Protocol

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams

from models.hits import SearchHit, VectorPoint
from models.models import Settings

class VectorStore(Protocol):
    def ensure_collection(self, vector_size: int) -> None: ...
    def upsert(self, points: list[VectorPoint]) -> None: ...
    def search(self, vector: list[float], limit: int = 20) -> list[SearchHit]: ...

Builder = Callable[[Settings], VectorStore]
_REGISTRY: dict[str, Builder] = {}

def register(provider: str):
    def decorator(fn: Builder) -> Builder:
        _REGISTRY[provider] = fn
        return fn
    return decorator

@lru_cache
def get_settings() -> Settings:
    return Settings()

def resolve_vector_provider(settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    provider = (settings.vector_provider or "").strip().lower()
    if not provider:
        raise ValueError("Vector provider is not set")
    return provider

class QdrantStore:

    def __init__(self, url: str, collection: str) -> None:
        self.client = QdrantClient(url=url)
        self.collection = collection

    def ensure_collection(self, vector_size: int) -> None:
        names = {c.name for c in self.client.get_collections().collections}
        if self.collection in names:
            return
        self.client.create_collection(
            collection_name=self.collection,
            vectors_config=VectorParams(sixe=vector_size, distance=Distance.COSINE),
        )

    def upsert(self, points: list[VectorPoint]) -> None:
        payload = [
            pointStruct(
                id=p.id,
                vector=p.vector,
                payload={"text": p.text, "source": p.source, **p.metadata}
            )
            for p in points
        ]
        self.client.upsert(collection_name=self.collection, points=payload)

    def search(self, vector: list[float], limit: int = 20) -> list[SearchHit]:
        hits = self.client.search(
            collection_name=self.collection,
            query_vector=vector,
            limit=limit,
            with_payload=True,
        )
        return [
            SearchHit(
                id=str(h.id),
                text=h.payload.get("text", ""),
                score=float(h.score),
                source=h.payload.get("source", ""),
                metadata=dict(h.payload),
            )
            for h in hits
        ]

@register("qdrant")
def build_qdrant(settings: Settings) -> VectorStore:
    url = settings.vector_url.strip() or settings.qdrant_url
    collection = settings.vector_collection.strip() or settings.qdrant_collection 
    return QdrantStore(url=url, collection=collection)

@lru_cache
def get_vector_store() -> VectorStore:
    settings = get_settings()
    provider = resolve_vector_provider(settings)
    try:
        builder = _REGISTRY[provider]
    except KeyError as e:
        known = ", ".join(sorted(_REGISTRY))
        raise ValueError(f"Unsupported vector provider {provider!r}.Known: {known}") from e
    return builder(settings)

def clear_vector_cache() -> None:
    get_vector_store.cache_clear()
    get_settings.cache_clear()