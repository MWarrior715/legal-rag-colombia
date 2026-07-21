"""engine.py — façade del Legal RAG.

Una sola API estable para CLI, REST y UI. Orquesta proveedores, store,
recuperación y generación. Devuelve la respuesta + las fuentes citadas.
"""
from __future__ import annotations

from dataclasses import dataclass

from .config import settings
from .generation import generate
from .ingestion import Chunk, load_text, split_text
from .providers import EmbeddingProvider, LLMProvider, default_embedder, default_llm
from .retrieval import retrieve
from .store import Hit, VectorStore, get_store


@dataclass
class Answer:
    question: str
    text: str
    sources: list[Hit]

    def formatted_sources(self) -> list[str]:
        return [h.citation() for h in self.sources]


class LegalRAG:
    def __init__(
        self,
        store: VectorStore | None = None,
        embedder: EmbeddingProvider | None = None,
        llm: LLMProvider | None = None,
    ) -> None:
        self.store = store or get_store()
        self.embedder = embedder or default_embedder()
        self.llm = llm or default_llm()

    # --- Consulta ---
    def ask(self, question: str, top_k: int | None = None) -> Answer:
        k = top_k if top_k is not None else settings.top_k
        hits = retrieve(question, self.store, self.embedder, top_k=k)
        text = generate(question, hits, self.llm)
        return Answer(question=question, text=text, sources=hits)

    # --- Ingesta / indexación ---
    def index(self, corpus_path=None) -> int:
        path = corpus_path or settings.corpus_path
        text = load_text(path)
        chunks = split_text(text)
        # Reconstruye la colección para evitar duplicados en reindexaciones.
        if hasattr(self.store, "reset"):
            self.store.reset()
        self.store.index(chunks, self.embedder)
        return len(chunks)

    def count(self) -> int:
        return self.store.count()