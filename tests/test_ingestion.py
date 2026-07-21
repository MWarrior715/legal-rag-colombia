"""test_ingestion.py — tests del chunking (sin dependencias externas).

Corre con python plano (no requiere chromadb/openai). Verifica que el
chunking respeta la estructura de artículo y que la citación es trazable.
"""
from __future__ import annotations

import re
from pathlib import Path

from legal_rag.ingestion import FUENTE, split_text

CORPUS = Path(__file__).resolve().parent.parent / "data" / "ley-675-2001.txt"


def _load() -> str:
    return CORPUS.read_text(encoding="utf-8")


def test_corpus_exists():
    assert CORPUS.exists(), f"falta el corpus: {CORPUS}"


def test_split_produces_article_chunks():
    chunks = split_text(_load())
    assert len(chunks) >= 87, f"se esperaban >=87 chunks, hay {len(chunks)}"
    article_chunks = [c for c in chunks if str(c.metadata.get("articulo")).isdigit()]
    assert len(article_chunks) >= 87


def test_chunks_carry_citation_metadata():
    chunks = split_text(_load())
    articulo1 = next(c for c in chunks if str(c.metadata.get("articulo")) == "1")
    assert articulo1.metadata["fuente"] == FUENTE
    assert "ARTÍCULO 1." in articulo1.text.upper() or "ARTÍCULO 1" in articulo1.text.upper()


def test_article_numbers_are_unique_and_contiguous():
    chunks = split_text(_load())
    nums = sorted({int(c.metadata["articulo"]) for c in chunks
                   if str(c.metadata.get("articulo")).isdigit()})
    assert nums == list(range(1, 88)), f"artículos ausentes o duplicados: {nums}"


def test_no_raw_html_noise_in_chunks():
    chunks = split_text(_load())
    for c in chunks:
        assert "<table" not in c.text.lower()
        assert "javascript:" not in c.text.lower()
        assert "ir-arriba" not in c.text.lower()