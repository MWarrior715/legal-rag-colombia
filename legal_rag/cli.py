"""cli.py — interfaz de línea de comando del Legal RAG.

Subcomandos:
    python -m legal_rag ask  "<pregunta>"   # responde citando artículos
    python -m legal_rag build               # construye el índice
    python -m legal_rag count               # cuenta vectores indexados
"""
from __future__ import annotations

import argparse
import sys

from .config import settings
from .engine import LegalRAG


def cmd_ask(args: argparse.Namespace) -> int:
    rag = LegalRAG()
    if rag.count() == 0:
        print("El índice está vacío. Ejecuta primero: python -m legal_rag build")
        return 1
    answer = rag.ask(args.question, top_k=args.top_k)
    print("\n" + "=" * 70)
    print("PREGUNTA:", answer.question)
    print("=" * 70)
    print("\n" + answer.text)
    print("\n" + "-" * 70)
    print("FUENTES CITADAS:")
    for src in answer.formatted_sources():
        print(" ", src)
    print("-" * 70)
    return 0


def cmd_build(_: argparse.Namespace) -> int:
    rag = LegalRAG()
    n = rag.index()
    print(f"Indexados {n} chunks. Total en colección: {rag.count()}")
    return 0


def cmd_count(_: argparse.Namespace) -> int:
    rag = LegalRAG()
    print(f"Colección '{settings.collection_name}': {rag.count()} vectores")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="legal_rag", description="Legal RAG — Ley 675 de 2001")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ask = sub.add_parser("ask", help="Responde una pregunta citando artículos")
    p_ask.add_argument("question", help="La pregunta legal")
    p_ask.add_argument("-k", "--top-k", type=int, default=settings.top_k, help="Chunks a recuperar")
    p_ask.set_defaults(func=cmd_ask)

    p_build = sub.add_parser("build", help="Construye el índice desde el corpus")
    p_build.set_defaults(func=cmd_build)

    p_count = sub.add_parser("count", help="Cuenta vectores indexados")
    p_count.set_defaults(func=cmd_count)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())