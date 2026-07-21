"""app.py — UI Streamlit del Legal RAG.

    streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from legal_rag.engine import LegalRAG

st.set_page_config(
    page_title="Legal RAG — Ley 675 de 2001",
    page_icon="⚖️",
    layout="centered",
)

st.title("⚖️ Legal RAG — Propiedad Horizontal")
st.caption("Sistema RAG sobre la Ley 675 de 2001 (Colombia). Responde citando el artículo exacto.")

# Cache de la instancia del motor para no reconstruirla en cada rerun.
@st.cache_resource
def get_rag() -> LegalRAG:
    return LegalRAG()


rag = get_rag()
index_size = rag.count()

if index_size == 0:
    st.warning(
        "El índice está vacío. Constrúyelo primero desde una terminal:\n\n"
        "`python scripts/build_corpus.py`"
    )
    st.stop()

st.sidebar.markdown("### Estado")
st.sidebar.metric("Vectores indexados", index_size)
st.sidebar.markdown(
    "**Motor de IA:** Local/Cloud (OpenAI-compatible). Configurable vía `.env`."
)

question = st.text_input(
    "Tu consulta legal",
    placeholder="Ej: ¿Quién administra la propiedad horizontal?",
)

if st.button("Consultar", type="primary", disabled=not question):
    with st.spinner("Recuperando y generando respuesta citada…"):
        result = rag.ask(question)
    st.markdown("#### Respuesta")
    st.markdown(result.text)
    if result.sources:
        st.markdown("#### Fuentes citadas")
        for src in result.sources:
            st.markdown(f"- {src.citation()}  \n  _score: {src.score:.3f}_")
            with st.expander("Ver texto recuperado"):
                st.write(src.text)