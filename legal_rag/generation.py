"""generation.py — armado del prompt y generación con citación obligatoria.

El prompt fuerza a citar el artículo exacto y a no inventar si el contexto no
alcanza. En legal tech, la trazabilidad es el producto: una respuesta sin
fuente verificable es peor que no responder.
"""
from __future__ import annotations

from textwrap import dedent

from .providers import LLMProvider
from .store import Hit

SYSTEM_PROMPT = dedent(
    """\
    Eres un asistente legal experto en el régimen de propiedad horizontal
    colombiano (Ley 675 de 2001). Respondes en español, de forma clara y
    precisa. Respondes ÚNICAMENTE con base en el contexto legal provisto.

    Reglas estrictas:
    - Cita siempre el artículo exacto con el formato [Artículo N — Ley 675 de 2001].
    - Si el contexto provisto no basta para responder, dilo explícitamente y
      no inventes. Es preferible "el contexto no contiene la respuesta" a una
      afirmación sin fuente.
    - No uses conocimiento externo a la Ley 675 de 2001.
    """
).strip()


def build_context(hits: list[Hit]) -> str:
    blocks: list[str] = []
    for h in hits:
        blocks.append(f"{h.citation()}\n{h.text}")
    return "\n\n---\n\n".join(blocks)


def build_prompt(question: str, hits: list[Hit]) -> str:
    context = build_context(hits)
    return dedent(
        f"""\
        Pregunta: {question}

        Contexto legal recuperado (Ley 675 de 2001):
        {context}

        Responde la pregunta usando SÓLO el contexto anterior. Cita el artículo
        exacto. Si el contexto no basta, dilo.
        """
    ).strip()


def generate(question: str, hits: list[Hit], llm: LLMProvider) -> str:
    if not hits:
        return (
            "No se recuperó contexto legal para esta pregunta. "
            "Asegúrate de haber construido el índice (python scripts/build_corpus.py)."
        )
    prompt = build_prompt(question, hits)
    return llm.complete(prompt, system=SYSTEM_PROMPT)