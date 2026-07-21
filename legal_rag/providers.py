"""providers.py — capa de proveedores de IA enchufables.

Dos interfaces (inversión de dependencias): EmbeddingProvider y LLMProvider.

- Embeddings: por defecto la función embebida de ChromaDB (MiniLM/ONNX), offline,
  sin API y determinista. Es la opción robusta cuando el LLM va por cloud pero
  no se quiere depender de un endpoint de embeddings. Hay una alternativa
  OpenAI-compatible para quien prefiera embeddings en cloud.
- LLM: OpenAI-compatible, habla con cualquier endpoint `/v1` (motor local o
  cloud). El repo NO depende de un proveedor concreto — basta apuntar
  OPENAI_BASE_URL al motor que se use en runtime. Ese motor no se nombra en el
  código; la configuración vive en .env (ver .env.example).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from openai import OpenAI

from .config import settings


@runtime_checkable
class EmbeddingProvider(Protocol):
    """Convierte texto en vectores densos."""

    def embed(self, texts: list[str]) -> list[list[float]]: ...


@runtime_checkable
class LLMProvider(Protocol):
    """Genera texto a partir de un prompt."""

    def complete(self, prompt: str, *, system: str | None = None) -> str: ...


@dataclass
class OpenAICompatibleEmbedder:
    """Embeddings vía API OpenAI-compatible (alternativa en cloud)."""

    model: str = settings.embed_model
    client: OpenAI = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.client is None:
            self.client = OpenAI(
                base_url=settings.openai_base_url,
                api_key=settings.openai_api_key,
            )

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        # Lote único; el corpus es chico. Para corpora grandes, partir por lotes.
        resp = self.client.embeddings.create(model=self.model, input=texts)
        return [d.embedding for d in resp.data]


class ChromaBundledEmbedder:
    """Embeddings offline con la función embebida de ChromaDB (MiniLM/ONNX).

    Sin API, sin costo por token y determinista. Es el embebidor por defecto:
    el LLM puede ir por cloud sin depender de un endpoint de embeddings.
    El modelo MiniLM se descarga automáticamente la primera vez (~90 MB) y
    luego corre offline. Misma función para indexar y para consultar →
    consistencia garantizada.
    """

    def __init__(self) -> None:
        # Import diferido: no obliga a quien use solo el LLM a cargar la dep.
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        self._ef = DefaultEmbeddingFunction()

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._ef(texts)
        return [[float(x) for x in v] for v in vectors]


@dataclass
class OpenAICompatibleLLM:
    """LLM vía API OpenAI-compatible."""

    model: str = settings.llm_model
    client: OpenAI = None  # type: ignore[assignment]
    temperature: float = 0.2

    def __post_init__(self) -> None:
        if self.client is None:
            self.client = OpenAI(
                base_url=settings.openai_base_url,
                api_key=settings.openai_api_key,
            )

    def complete(self, prompt: str, *, system: str | None = None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
        )
        return resp.choices[0].message.content.strip()


def default_embedder() -> EmbeddingProvider:
    """Embebidor por defecto: offline (ChromaDB bundled). Sin dependencia de API."""
    return ChromaBundledEmbedder()


def cloud_embedder() -> EmbeddingProvider:
    """Alternativa: embeddings vía motor OpenAI-compatible (cloud)."""
    return OpenAICompatibleEmbedder()


def default_llm() -> LLMProvider:
    return OpenAICompatibleLLM()