"""config.py — carga de configuración por entorno.

Toda la configuración vive en variables de entorno (ver .env.example). Esto
mantiene el motor de IA enchufable: el mismo código corre local o en cloud.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Carga .env si existe (no falla si no está — las vars de entorno reales valen).
load_dotenv()

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
CORPUS_PATH = DATA_DIR / "ley-675-2001.txt"


def _env(key: str, default: str) -> str:
    return os.getenv(key, default)


@dataclass
class Settings:
    # Motor de IA (OpenAI-compatible, local o cloud).
    openai_base_url: str = field(default_factory=lambda: _env("OPENAI_BASE_URL", "http://localhost:11434/v1"))
    openai_api_key: str = field(default_factory=lambda: _env("OPENAI_API_KEY", "local-dev-key"))
    embed_model: str = field(default_factory=lambda: _env("EMBED_MODEL", "nomic-embed-text"))
    llm_model: str = field(default_factory=lambda: _env("LLM_MODEL", "qwen2.5:7b-instruct"))

    # Vector store.
    chroma_dir: Path = field(default_factory=lambda: Path(_env("CHROMA_DIR", "./chroma_db")))
    collection_name: str = field(default_factory=lambda: _env("COLLECTION_NAME", "ley_675"))

    # Recuperación.
    top_k: int = field(default_factory=lambda: int(_env("TOP_K", "5")))

    # Corpus.
    corpus_path: Path = field(default_factory=lambda: CORPUS_PATH)

    def __post_init__(self) -> None:
        # Resolver rutas relativas contra la raíz del repo.
        if not self.chroma_dir.is_absolute():
            self.chroma_dir = (REPO_ROOT / self.chroma_dir).resolve()
        if not self.corpus_path.is_absolute():
            self.corpus_path = (REPO_ROOT / self.corpus_path).resolve()


settings = Settings()