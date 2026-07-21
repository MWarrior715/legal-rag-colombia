"""ingestion.py — lectura de documentos y chunking consciente de la estructura legal.

El chunking respeta la unidad de artículo (la unidad mínima de citación útil):
primero separa por "ARTÍCULO N." y, si un artículo excede el tamaño objetivo,
lo subdivide en ventanas con overlap conservando el metadato de artículo.

Metadata por chunk: {"articulo": int|str, "fuente": "Ley 675 de 2001"}.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

FUENTE = "Ley 675 de 2001"

_ARTICLE_RE = re.compile(r"^ART[IÍ]CULO\s+(\d+)\.", re.MULTILINE)
_ARTICLE_SPLIT_RE = re.compile(r"(?=^ART[IÍ]CULO\s+\d+\.)", re.MULTILINE)

# Tamaños objetivo (en caracteres). La ley es texto plano en español.
TARGET_CHARS = 900
MAX_CHARS = 1400
OVERLAP_CHARS = 180


@dataclass
class Chunk:
    text: str
    metadata: dict = field(default_factory=dict)

    @property
    def articulo(self) -> str:
        return str(self.metadata.get("articulo", "?"))


def load_text(path: Path) -> str:
    """Lee un documento a texto plano. Soporta .txt y .pdf (PyMuPDF)."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        try:
            import fitz  # PyMuPDF
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "PyMuPDF (fitz) no está instalado. Ejecuta: pip install PyMuPDF"
            ) from exc
        doc = fitz.open(path)
        parts = [page.get_text() for page in doc]
        doc.close()
        return "\n\n".join(parts)
    # Texto plano por defecto.
    return path.read_text(encoding="utf-8")


def _split_article_block(header_match: re.Match, body: str) -> list[Chunk]:
    """Genera chunks para un bloque de artículo, subdividiendo si es largo."""
    articulo = int(header_match.group(1))
    full = (header_match.group(0) + " " + body).strip()
    metadata = {"articulo": articulo, "fuente": FUENTE}

    if len(full) <= MAX_CHARS:
        return [Chunk(text=full, metadata=dict(metadata))]

    # Subdividir el cuerpo largo en ventanas con overlap, sin cortar el header.
    chunks: list[Chunk] = []
    header = header_match.group(0)
    base_body = body.strip()
    start = 0
    idx = 0
    while start < len(base_body):
        end = min(start + TARGET_CHARS, len(base_body))
        window = base_body[start:end]
        # Prefija el header solo en el primer sub-chunk para no inflar la cita.
        text = f"{header} {window}" if idx == 0 else window
        meta = dict(metadata)
        meta["sub"] = idx
        chunks.append(Chunk(text=text.strip(), metadata=meta))
        if end >= len(base_body):
            break
        start = end - OVERLAP_CHARS
        idx += 1
    return chunks


def split_text(text: str) -> list[Chunk]:
    """Chunking principal: separa por artículo y subdivide los largos."""
    if not text.strip():
        return []

    # Cabecera previa al Art. 1 (título de la ley, sumario) → un chunk de contexto.
    first_match = _ARTICLE_RE.search(text)
    chunks: list[Chunk] = []
    if first_match and first_match.start() > 0:
        preface = text[: first_match.start()].strip()
        if preface:
            chunks.append(
                Chunk(
                    text=preface,
                    metadata={"articulo": "preámbulo", "fuente": FUENTE},
                )
            )

    body = text[first_match.start() :] if first_match else text
    # Separar en bloques que empiezan con "ARTÍCULO N."
    blocks = _ARTICLE_SPLIT_RE.split(body)
    # split con grupo lookahead sin captura puede dejar huecos vacíos al inicio.
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        m = _ARTICLE_RE.match(block)
        if not m:
            # Bloque huérfano (sin header de artículo) → contexto general.
            chunks.append(
                Chunk(text=block, metadata={"articulo": "general", "fuente": FUENTE})
            )
            continue
        header = m.group(0)
        rest = block[m.end():].strip()
        chunks.extend(_split_article_block(m, rest))
    return chunks


def iter_chunks(path: Path) -> Iterator[Chunk]:
    yield from split_text(load_text(path))