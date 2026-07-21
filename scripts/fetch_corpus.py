"""fetch_corpus.py — descarga y normaliza el texto de la Ley 675 de 2001.

Fuente: Gestor Normativo de la CRA (texto público de la ley).
Stdlib-only (sin dependencias). Convierte el HTML a texto plano limpio
conservando la estructura TITULO / CAPITULO / ARTÍCULO, que es la unidad
de citación que usa el RAG.

Uso:
    python scripts/fetch_corpus.py
"""
from __future__ import annotations

import html
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser

SOURCE_URL = "https://normas.cra.gov.co/Gestor/Docs/ley_0675_2001.htm"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
HTML_PATH = os.path.join(REPO, "data", "ley-675-2001.html")
TXT_PATH = os.path.join(REPO, "data", "ley-675-2001.txt")


class LawTextExtractor(HTMLParser):
    """Extrae solo el texto de los <p> del cuerpo del documento.

    Descarta ruido del gestor normativo: tablas de jurisprudencia/concordancias,
    botones 'ir arriba', cabeceras del sitio y scripts/estilos.
    """

    SKIP_TAGS = {"script", "style", "head", "table", "nav", "footer"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_p = 0
        self._current: list[str] = []
        self._paragraphs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        if tag == "p" and self._skip_depth == 0:
            self._in_p += 1
            if self._in_p == 1:
                self._current = []

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        if tag == "p" and self._in_p > 0:
            self._in_p -= 1
            if self._in_p == 0:
                text = "".join(self._current)
                self._paragraphs.append(text)
                self._current = []

    def handle_data(self, data):
        if self._in_p and self._skip_depth == 0:
            self._current.append(data)

    @property
    def paragraphs(self) -> list[str]:
        return self._paragraphs


def download(url: str, dest: str) -> None:
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (legal-rag corpus fetch)"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
    # La fuente declara ISO-8859-1.
    text = raw.decode("iso-8859-1", errors="replace")
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(text)


def normalize(paragraphs: list[str]) -> str:
    out: list[str] = []
    for p in paragraphs:
        t = html.unescape(p)
        t = t.replace("\xa0", " ")
        t = re.sub(r"\s+", " ", t).strip()
        if not t:
            continue
        # Limpieza de marcadores ordinales del gestor: "ARTÍCULO 1o." -> "ARTÍCULO 1."
        t = re.sub(r"(ART[IÍ]CULO\s+(\d+))o?\.", lambda m: f"ARTÍCULO {m.group(2)}.", t)
        # Normaliza cabeceras TITULO/CAPITULO (la fuente usa "TITULO I." sin tilde).
        t = re.sub(r"^TITULO\s+", "TÍTULO ", t)
        t = re.sub(r"^CAPITULO\s+", "CAPÍTULO ", t)
        out.append(t)
    return "\n\n".join(out)


def main() -> int:
    if not os.path.exists(HTML_PATH):
        print(f"[fetch] descargando {SOURCE_URL} ...", flush=True)
        download(SOURCE_URL, HTML_PATH)
    else:
        print(f"[fetch] HTML ya presente: {HTML_PATH}", flush=True)

    with open(HTML_PATH, encoding="utf-8") as fh:
        page = fh.read()

    parser = LawTextExtractor()
    parser.feed(page)

    text = normalize(parser.paragraphs)
    with open(TXT_PATH, "w", encoding="utf-8") as fh:
        fh.write(text)

    n_arts = len(re.findall(r"^ART[IÍ]CULO\s+\d+\.", text, flags=re.MULTILINE))
    print(f"[fetch] escrito {TXT_PATH}", flush=True)
    print(f"[fetch] artículos detectados: {n_arts}", flush=True)
    print(f"[fetch] tamaño: {len(text)} caracteres", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())