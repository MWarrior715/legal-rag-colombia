"""test_engine.py — smoke test end-to-end con proveedores falsos.

No toca Ollama ni ningún motor cloud: usa un EmbeddingProvider y un
LLMProvider falsos y deterministas. Verifica el cableado del engine, la
recuperación y que la respuesta lleva citación trazable.

Requiere chromadb instalado (se corre tras `pip install -r requirements.txt`).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

# Stub mínimo de settings para usar un ChromaDB temporal y el corpus del repo.
from legal_rag import config
from legal_rag.engine import LegalRAG
from legal_rag.providers import EmbeddingProvider, LLMProvider
from legal_rag.store import ChromaStore

CORPUS = Path(__file__).resolve().parent.parent / "data" / "ley-675-2001.txt"


class FakeEmbedder(EmbeddingProvider):
    """Embeddings deterministas basados en hash — suficientes para cablear el flujo."""

    DIM = 64

    def embed(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for t in texts:
            h = hashlib.sha256(t.encode("utf-8")).digest()
            vec = [(b - 128) / 128.0 for b in h[: self.DIM]]
            out.append(vec)
        return out


class FakeLLM(LLMProvider):
    """LLM falso que cita los artículos presentes en el contexto."""

    def complete(self, prompt: str, *, system: str | None = None) -> str:  # noqa: ARG002
        arts = sorted({int(m.group(1)) for m in re.finditer(r"ARTÍCULO\s+(\d+)\.", prompt)})
        if not arts:
            return "El contexto no contiene la respuesta."
        cites = ", ".join(f"Artículo {a}" for a in arts[:3])
        return f"Respuesta basada en la Ley 675 de 2001, {cites}. (mock)"


@pytest.fixture()
def rag(tmp_path):
    config.settings.chroma_dir = tmp_path / "chroma_db"
    config.settings.collection_name = "test_ley_675"
    config.settings.top_k = 5
    store = ChromaStore(persist_dir=config.settings.chroma_dir, collection=config.settings.collection_name)
    return LegalRAG(store=store, embedder=FakeEmbedder(), llm=FakeLLM())


def test_index_and_ask(rag: LegalRAG):
    n = rag.index()
    assert n >= 87
    assert rag.count() == n

    answer = rag.ask("¿Quién administra la propiedad horizontal?")
    assert answer.sources, "no se recuperaron fuentes"
    # El mock cita al menos un artículo y el engine lo trae como fuente.
    assert "Artículo" in answer.text
    cited = [s.articulo for s in answer.sources if s.articulo.isdigit()]
    assert cited, f"fuentes sin artículo numérico: {answer.sources}"
    # Cada fuente cita la Ley 675 de 2001.
    for s in answer.sources:
        assert "Ley 675 de 2001" in s.citation()


def test_empty_question_handled(rag: LegalRAG):
    rag.index()
    answer = rag.ask("")
    assert answer is not None  # no crashea aunque la pregunta sea vacía