"""build_corpus.py — construye (o reconstruye) el vector store desde el corpus.

Uso:
    python scripts/build_corpus.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Permite ejecutar como script suelto: agrega la raíz del repo al sys.path.
REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from legal_rag.config import settings  # noqa: E402
from legal_rag.engine import LegalRAG  # noqa: E402


def main() -> int:
    if not settings.corpus_path.exists():
        print(f"[build] corpus no encontrado en {settings.corpus_path}", flush=True)
        print("[build] ejecuta primero: python scripts/fetch_corpus.py", flush=True)
        return 1

    rag = LegalRAG()
    print(f"[build] indexando {settings.corpus_path} ...", flush=True)
    n = rag.index()
    print(f"[build] indexados {n} chunks en {settings.chroma_dir}", flush=True)
    print(f"[build] colección '{settings.collection_name}': {rag.count()} vectores", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())