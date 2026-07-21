# Arquitectura — Legal RAG (Ley 675 de 2001)

Sistema RAG sobre legislación colombiana de propiedad horizontal. Diseñado para responder consultas legales **citando el artículo exacto** de la fuente, con trazabilidad verificable.

## Vista de componentes

```mermaid
flowchart LR
    subgraph Ingesta
        L[data/ley-675-2001.txt] --> ING[ingestion.py<br/>splitter por artículo]
        ING -->|chunks + metadata| EMB[EmbeddingProvider]
    end
    subgraph VectorStore
        EMB -->|vectores| CH[(ChromaDB<br/>persistente)]
    end
    subgraph Consulta
        Q[Pregunta] --> EMBQ[EmbeddingProvider]
        EMBQ -->|query vector| RET[retrieval.py<br/>top-k + metadatos]
        CH --> RET
        RET -->|contexto citado| GEN[generation.py<br/>prompt + LLMProvider]
        GEN -->|respuesta citada| OUT[CLI / FastAPI / Streamlit]
    end
```

## Capas

| Capa | Módulo | Responsabilidad |
|---|---|---|
| Proveedores de IA | `providers.py` | Interfaces `EmbeddingProvider` y `LLMProvider` + implementación OpenAI-compatible. Motor enchufable local o cloud. |
| Ingestión | `ingestion.py` | Lectura de txt/PDF + chunking recursivo por artículo con overlap. Metadatos: `articulo`, `fuente`. |
| Vector store | `store.py` | Wrapper de ChromaDB persistente. Indexación y búsqueda por similitud con filtros por metadato. |
| Recuperación | `retrieval.py` | Embedding de la query + top-k + armado del contexto citado. |
| Generación | `generation.py` | Prompt con contexto + instrucción de citación obligatoria. Llama al `LLMProvider`. |
| Orquestación | `engine.py` | Façade que une ingesta/recuperación/generación. API estable para CLI, REST y UI. |
| Interfaces | `cli.py`, `api.py`, `app.py` | CLI, FastAPI (`POST /ask`) y Streamlit. Todas consumen `engine.py`. |

## Por qué este diseño

- **Proveedores enchufables** (inversión de dependencias): el mismo código corre contra un Motor de IA Local/Cloud cambiando `OPENAI_BASE_URL`. Sin vendor lock-in.
- **Citación primero**: los metadatos de artículo viajan desde el chunk hasta la respuesta. La verificabilidad es el producto, no el LLM.
- **Reproducible**: el corpus vive en el repo y ChromaDB se regenera con un script. El CTO clona y corre.
- **Una fachada, tres interfaces**: `engine.py` concentra la lógica; CLI/REST/UI son capas finas. Demuestra separación de concerns.

## Flujo de datos en una consulta

1. `engine.ask(question)` → `retrieval.retrieve(question, top_k)`.
2. `retrieval` embebe la pregunta → busca en ChromaDB → devuelve `Document` con `metadata.articulo`.
3. `generation.build_prompt(question, docs)` arma el contexto con los artículos citados.
4. `LLMProvider.complete(prompt)` → respuesta en lenguaje natural con citas.
5. El resultado incluye `answer` + `sources` (lista de artículos citados con su texto).