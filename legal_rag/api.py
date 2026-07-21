"""api.py — capa REST delgada sobre el engine (FastAPI).

    uvicorn legal_rag.api:app --port 8000
    POST /ask  {"question": "...", "top_k": 5}
"""
from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from .engine import LegalRAG

app = FastAPI(title="Legal RAG — Ley 675 de 2001", version="0.1.0")

# Una sola instancia del motor para reutilizar el store en memoria.
_rag = LegalRAG()


class AskRequest(BaseModel):
    question: str
    top_k: int | None = Field(default=None, ge=1, le=20)


class SourceOut(BaseModel):
    articulo: str
    fuente: str
    citation: str
    score: float


class AskResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceOut]
    index_size: int


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "index_size": _rag.count()}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    if _rag.count() == 0:
        return AskResponse(
            question=req.question,
            answer="El índice está vacío. Ejecuta: python -m legal_rag build",
            sources=[],
            index_size=0,
        )
    result = _rag.ask(req.question, top_k=req.top_k)
    return AskResponse(
        question=result.question,
        answer=result.text,
        sources=[
            SourceOut(articulo=h.articulo, fuente=h.fuente, citation=h.citation(), score=h.score)
            for h in result.sources
        ],
        index_size=_rag.count(),
    )