# Roadmap

Estado de las capacidades del Legal RAG y lo que viene. Cada ítem responde a la pregunta del CTO que justifica el proyecto.

## ✅ v0.1 — RAG robusto y citado (actual)
- Ingestión de texto/PDF + chunking por artículo.
- Vector store local (ChromaDB) + embeddings enchufables.
- Recuperación top-k con metadatos de citación.
- Generación con prompt de citación obligatoria.
- CLI + API REST + UI Streamlit.
- Corpus Ley 675 de 2001 autocontenido.

## 🔜 v0.2 — Calidad de recuperación
- Reranking con cross-encoder (mayor precisión sobre el top-k).
- MMR para reducir redundancia entre chunks recuperados.
- Filtro por metadato (artículo / capítulo) en la recuperación.

## 🔜 v0.3 — Evaluación y multi-corpus
- Evaluación objetiva con RAGAS (faithfulness, relevance, citation accuracy).
- Incorporar reglamento interno modelo y jurisprudencia de propiedad horizontal.
- Comparación de modelos/motores enchufables con métricas.

## 🔜 v0.4 — Producción
- Deploy del Streamlit (Cloud Run / Fly.io).
- Observabilidad de la recuperación (logs de chunks citados, latencia).
- Cache de embeddings y de respuestas.