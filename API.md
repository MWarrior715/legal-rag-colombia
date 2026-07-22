# Legal RAG Colombia — API

Referencia de las interfaces del PoC Legal RAG sobre la Ley 675 de 2001 (Colombia). Cubre la CLI, la API REST (FastAPI) y el uso programático desde Python.

El pipeline opera sobre una sola fachada (`legal_rag.engine.LegalRAG`) compartida por las tres interfaces, por lo que el comportamiento de consulta, recuperación y citación es idéntico en todos los casos.

---

## CLI

Punto de entrada: `python -m legal_rag <subcomando> [argumentos]`.

Definida en `legal_rag/cli.py` (dispatcher en `legal_rag/__main__.py`).

### Subcomandos

| Subcomando | Descripción | Argumentos / Flags |
|---|---|---|
| `ask <pregunta>` | Responde una pregunta legal citando los artículos recuperados. | `-k, --top-k <int>` — chunks a recuperar (default: valor de `TOP_K` en `.env`). |
| `build` | Construye (o reconstruye) el índice desde el corpus configurado en `COLLECTION_NAME`/`corpus_path`. | Sin argumentos. |
| `count` | Devuelve el número de vectores indexados en la colección activa. | Sin argumentos. |

### Ejemplo de uso real

```bash
# 1. Construir el corpus desde data/ley-675-2001.txt
python scripts/build_corpus.py
#    [build] indexando data/ley-675-2001.txt ...
#    [build] indexados N chunks en chroma_db
#    [build] colección 'ley_675': N vectores

# 2. (Equivalente al script) Construir vía CLI del paquete
python -m legal_rag build
#    Indexados N chunks. Total en colección: N

# 3. Consultar citando artículos
python -m legal_rag ask "¿Quién es el administrador de la propiedad horizontal?"
python -m legal_rag ask "¿Cómo se conforma la asamblea general?" --top-k 3

# 4. Estado del índice
python -m legal_rag count
#    Colección 'ley_675': N vectores
```

Salida de `ask`:

```
======================================================================
PREGUNTA: ¿Quién es el administrador de la propiedad horizontal?
======================================================================

<respuesta generada con citación obligatoria>

----------------------------------------------------------------------
FUENTES CITADAS:
  Art. 23 — Ley 675 de 2001 (score: 0.nn)
  Art. 30 — Ley 675 de 2001 (score: 0.nn)
----------------------------------------------------------------------
```

Si el índice está vacío, `ask` imprime la instrucción para construirlo y termina con código de salida `1`.

### Script de construcción del corpus

`scripts/build_corpus.py` realiza la misma operación que `python -m legal_rag build`, pero verifica primero la existencia del archivo de corpus y muestra mensajes orientados al operador. Si el corpus no existe, sugiere ejecutar `python scripts/fetch_corpus.py`.

---

## REST (FastAPI)

Definida en `legal_rag/api.py`. La app expone una única instancia del motor en memoria, reutilizando el vector store entre requests.

### Levantar el servidor

```bash
uvicorn legal_rag.api:app --port 8000
```

Por defecto la API se sirve en `http://127.0.0.1:8000`. La documentación interactiva (OpenAPI/Swagger) queda disponible en `/docs` y `/redoc`.

### Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Verifica el estado del servicio y devuelve el tamaño actual del índice. |
| `POST` | `/ask` | Responde una pregunta legal recuperando `top_k` chunks y generando una respuesta citada. |

### `GET /health`

```bash
curl http://127.0.0.1:8000/health
```

Respuesta (`200 OK`):

```json
{
  "status": "ok",
  "index_size": 420
}
```

### `POST /ask`

Cuerpo de la petición (`AskRequest`):

| Campo | Tipo | Requerido | Descripción |
|---|---|---|---|
| `question` | `string` | sí | La pregunta legal a resolver. |
| `top_k` | `integer` (1–20) | no | Chunks a recuperar. Si se omite, se usa el default de configuración (`TOP_K`). |

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "¿Cómo se conforma la asamblea general?", "top_k": 5}'
```

Respuesta (`200 OK`, `AskResponse`):

```json
{
  "question": "¿Cómo se conforma la asamblea general?",
  "answer": "La asamblea general es el órgano máximo de la propiedad horizontal (Art. 23) y se conforma por los propietarios de los bienes privados...",
  "sources": [
    {
      "articulo": "Art. 23",
      "fuente": "Ley 675 de 2001",
      "citation": "Art. 23 — Ley 675 de 2001",
      "score": 0.8421
    },
    {
      "articulo": "Art. 24",
      "fuente": "Ley 675 de 2001",
      "citation": "Art. 24 — Ley 675 de 2001",
      "score": 0.7733
    }
  ],
  "index_size": 420
}
```

Si el índice está vacío, el endpoint responde `200 OK` con `answer` indicando que se debe construir el índice (`python -m legal_rag build`), `sources: []` y `index_size: 0`.

### Modelos (Pydantic)

- `AskRequest` — `{ question: str, top_k: int | null (1–20) }`
- `SourceOut` — `{ articulo: str, fuente: str, citation: str, score: float }`
- `AskResponse` — `{ question: str, answer: str, sources: list[SourceOut], index_size: int }`

---

## Uso programático

El paquete `legal_rag` es importable. La fachada `LegalRAG` orquesta proveedores, store, recuperación y generación, y expone tres métodos estables: `ask`, `index` y `count`.

```python
from legal_rag.engine import LegalRAG

rag = LegalRAG()

# Construir el índice desde el corpus configurado
n = rag.index()
print(f"indexados {n} chunks; total: {rag.count()}")

# Consultar
answer = rag.ask("¿Quién administra la propiedad horizontal?", top_k=5)
print(answer.text)
for hit in answer.sources:
    print(hit.citation(), f"score={hit.score:.3f}")
```

`LegalRAG.__init__` acepta opcionalmente `store`, `embedder` y `llm` para inyectar proveedores propios (todas las interfaces están definidas en `legal_rag/providers.py`). Por defecto se construyen a partir de la configuración de entorno, usando un Motor de IA Local/Cloud vía API OpenAI-compatible.

El objeto devuelto por `ask` es un `Answer` con los campos `question: str`, `text: str` y `sources: list[Hit]`; cada `Hit` expone `articulo`, `fuente`, `text`, `score` y el método `citation() -> str`.

---

## Configuración

Todas las rutas, modelos y parámetros de recuperación se controlan con variables de entorno (ver `.env.example`): `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `EMBED_MODEL`, `LLM_MODEL`, `CHROMA_DIR`, `COLLECTION_NAME`, `TOP_K`. El proveedor de IA es enchufable y se consume vía API OpenAI-compatible, apuntando a un motor local o cloud según la configuración.