# Legal RAG — Propiedad Horizontal (Ley 675 de 2001)

> Sistema RAG sobre legislación colombiana real. Responde consultas de propiedad horizontal **citando el artículo exacto** de la Ley 675 de 2001, con trazabilidad verificable a la fuente.

Este proyecto demuestra la construcción de **sistemas RAG robustos de punta a punta**: ingesta de documentos, chunking con semántica legal, vectorización, recuperación con citación y generación con trazabilidad. No usa un framework de caja — el pipeline se implementa a mano para hacer visibles las decisiones de diseño.

## ¿Qué demuestra? (10 min con un CTO)

- Ingesta y chunking de documentos legales respetando la unidad de artículo.
- Vector store local persistente (ChromaDB) con metadatos de citación.
- Proveedores de IA **enchufables** (Motor de IA Local/Cloud, OpenAI-compatible): el mismo código corre local o en cloud cambiando variables de entorno.
- Recuperación top-k con citación obligatoria en la respuesta.
- Tres interfaces (CLI, REST, UI) sobre una sola fachada de motor.

## Stack

- **Lenguaje:** Python 3.11+
- **Vector store:** ChromaDB (local, persistente)
- **Embeddings:** función embebida de ChromaDB (MiniLM/ONNX, offline y determinista) por defecto. Alternativa OpenAI-compatible para embeddings en cloud.
- **LLM:** proveedor OpenAI-compatible enchufable, configurable a motor local o cloud.
- **Ingesta:** PyMuPDF / pypdf + lector de texto
- **Interfaces:** FastAPI, Streamlit, CLI

## Inicio rápido

```bash
git clone https://github.com/MWarrior715/legal-rag-colombia
cd legal-rag-colombia
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt

cp .env.example .env             # configura tu motor de IA (local o cloud)

python scripts/build_corpus.py  # construye el vector store desde data/ley-675-2001.txt
python -m legal_rag ask "¿Quién es el administrador de la propiedad horizontal?"
```

### Otras interfaces

```bash
# UI web
streamlit run app.py

# API REST
uvicorn legal_rag.api:app --port 8000
# POST /ask  {"question": "¿Cómo se conforma la asamblea general?"}
```

## Configuración

Todo se controla con variables de entorno (ver `.env.example`):

| Variable | Descripción | Default |
|---|---|---|
| `OPENAI_BASE_URL` | Endpoint OpenAI-compatible del motor de IA (local o cloud) | `http://localhost:11434/v1` |
| `OPENAI_API_KEY` | API key (placeholder en motor local) | `local-dev-key` |
| `EMBED_MODEL` | Modelo de embeddings (solo si se usa el embebidor OpenAI-compatible; el bundled no lo usa) | `nomic-embed-text` |
| `LLM_MODEL` | Modelo generativo | `qwen2.5:7b-instruct` |
| `CHROMA_DIR` | Directorio del vector store persistente | `./chroma_db` |
| `COLLECTION_NAME` | Colección de ChromaDB | `ley_675` |
| `TOP_K` | Chunks a recuperar | `5` |

> **Motor de IA Local/Cloud:** el proveedor usa la API OpenAI-compatible. Apunta `OPENAI_BASE_URL` a tu motor local o al proveedor cloud de tu elección. El repo no depende de un proveedor concreto.

## Estructura

```
legal-rag-colombia/
├── legal_rag/        # núcleo: proveedores, ingesta, store, recuperación, generación, engine
│   ├── providers.py  # interfaces enchufables (EmbeddingProvider / LLMProvider)
│   ├── ingestion.py  # lectura + chunking por artículo
│   ├── store.py      # wrapper ChromaDB
│   ├── retrieval.py  # query → top-k citado
│   ├── generation.py # prompt con citación obligatoria
│   ├── engine.py     # façade
│   ├── cli.py        # CLI
│   └── api.py        # FastAPI
├── scripts/build_corpus.py
├── app.py            # Streamlit UI
├── tests/            # smoke tests
├── data/ley-675-2001.txt   # corpus (ley pública, redistribuible)
└── ARCHITECTURE.md · DECISIONS.md · ROADMAP.md
```

## Corpus

La Ley 675 de 2001 (régimen de propiedad horizontal, Colombia) es una **ley pública**, de libre redistribución. Se incluye en `data/` para que el repo sea autocontenido y reproducible: el CTO clona, construye el índice y obtiene un RAG funcionando sin dependencias externas.

## Documentación

- [ARCHITECTURE.md](ARCHITECTURE.md) — diagrama y capas del sistema.
- [DECISIONS.md](DECISIONS.md) — por qué ChromaDB, por qué a mano, chunking y citación.
- [ROADMAP.md](ROADMAP.md) — reranking, multi-corpus, evaluación con RAGAS, deploy.
- [CHANGELOG.md](CHANGELOG.md)

## Licencia

[MIT](LICENSE). El corpus (Ley 675 de 2001) es ley pública colombiana.