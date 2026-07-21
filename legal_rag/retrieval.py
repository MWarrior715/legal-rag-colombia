"""retrieval.py — recuperación de chunks citados para una pregunta.

Embebe la pregunta y busca en el vector store los top-k chunks más similares.
Devuelve Hit[] que ya cargan el metadato de artículo para citación.
"""
from __future__ import annotations

from .providers import EmbeddingProvider
from .store import Hit, VectorStore


def retrieve(
    question: str,
    store: VectorStore,
    embedder: EmbeddingProvider,
    top_k: int,
) -> list[Hit]:
    q_vec = embedder.embed([question])
    if not q_vec:
        return []
    return store.query(q_vec[0], top_k=top_k)