"""store.py — vector store local persistente (ChromaDB).

Abstracción sobre ChromaDB. Indexa chunks con sus embeddings y metadatos
de citación (artículo, fuente). La recuperación devuelve los chunks similares
junto a sus metadatos, que el generador convierte en citas verificables.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import chromadb

from .config import settings
from .ingestion import Chunk
from .providers import EmbeddingProvider, default_embedder


@dataclass
class Hit:
    """Un resultado recuperado, listo para citar."""

    text: str
    articulo: str
    fuente: str
    score: float

    def citation(self) -> str:
        return f"[Artículo {self.articulo} — {self.fuente}]"


class VectorStore(Protocol):
    def index(self, chunks: list[Chunk], embedder: EmbeddingProvider) -> None: ...
    def query(self, embedding: list[float], top_k: int) -> list[Hit]: ...
    def count(self) -> int: ...
    def reset(self) -> None: ...


class ChromaStore:
    """Implementación persistente sobre ChromaDB."""

    def __init__(self, persist_dir: Path | None = None, collection: str | None = None) -> None:
        self._dir = persist_dir or settings.chroma_dir
        self._name = collection or settings.collection_name
        self._client = chromadb.PersistentClient(path=str(self._dir))
        self._collection = self._client.get_or_create_collection(
            name=self._name, metadata={"hnsw:space": "cosine"}
        )

    def index(self, chunks: list[Chunk], embedder: EmbeddingProvider) -> None:
        if not chunks:
            return
        texts = [c.text for c in chunks]
        vectors = embedder.embed(texts)
        if len(vectors) != len(chunks):
            raise RuntimeError(
                f"embeddings desbalanceados: {len(vectors)} vs {len(chunks)} chunks"
            )
        ids = [f"art-{c.metadata.get('articulo', 'x')}-{i}" for i, c in enumerate(chunks)]
        metadatas = [c.metadata for c in chunks]
        # ChromaDB no acepta tipos no primitivos en metadata; normaliza a str.
        metadatas = [{k: str(v) for k, v in m.items()} for m in metadatas]
        self._collection.add(ids=ids, embeddings=vectors, documents=texts, metadatas=metadatas)

    def query(self, embedding: list[float], top_k: int) -> list[Hit]:
        if self._collection.count() == 0:
            return []
        res = self._collection.query(
            query_embeddings=[embedding], n_results=min(top_k, self._collection.count())
        )
        hits: list[Hit] = []
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        for doc, meta, dist in zip(docs, metas, dists):
            score = 1.0 - float(dist)  # distancia coseno → similitud
            hits.append(
                Hit(
                    text=doc,
                    articulo=str(meta.get("articulo", "?")),
                    fuente=str(meta.get("fuente", "")),
                    score=score,
                )
            )
        return hits

    def count(self) -> int:
        return self._collection.count()

    def reset(self) -> None:
        self._client.delete_collection(self._name)
        self._collection = self._client.get_or_create_collection(
            name=self._name, metadata={"hnsw:space": "cosine"}
        )


def get_store() -> VectorStore:
    return ChromaStore()