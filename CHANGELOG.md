# Changelog

Todos los cambios notables de este proyecto se documentan aquí.
El formato se basa en [Keep a Changelog](https://keepachangelog.com/) y el versionado en [SemVer](https://semver.org/lang/es/).

## [0.1.0] — 2026-07-21
### Added
- Pipeline RAG hecho a mano sobre la Ley 675 de 2001 (Colombia, régimen de propiedad horizontal).
- Capa de proveedores enchufable: `EmbeddingProvider` y `LLMProvider` con implementación OpenAI-compatible (Motor de IA Local/Cloud).
- Vector store local persistente con ChromaDB y metadatos de citación (artículo, fuente).
- Chunking recursivo que respeta límites de "Artículo N." con overlap.
- Interfaces: CLI (`python -m legal_rag ask`), API REST (FastAPI `/ask`) y UI (Streamlit).
- Respuestas con trazabilidad a la fuente legal exacta (artículo + texto citado).
- Corpus autocontenido en `data/ley-675-2001.txt` (ley pública, redistribuible).
- Suite de smoke tests.