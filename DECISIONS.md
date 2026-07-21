# Decisiones de diseño (ADR-style)

Registro de las decisiones técnicas clave y su justificación, en términos de la pregunta del CTO: *¿qué habilidad demuestra esto en 10 minutos?*

## D1 — RAG hecho a mano, no un framework de caja
**Decisión:** implementar el pipeline (chunking → embeddings → recuperación → citación) directamente, sin LlamaIndex/LangChain como orquestador principal.
**Por qué:** un CTO que pregunta "¿construye sistemas RAG robustos?" quiere ver que se entienden las entrañas — estrategia de chunking, manejo de metadatos, prompt de citación, controles de recuperación. Un `VectorStoreIndex.from_documents()` de caja no demuestra eso. El código a mano sí.
**Trade-off:** más código que mantener, menos "baterías incluidas". Aceptable para un PoC de demostración.

## D2 — ChromaDB local, no Pinecone
**Decisión:** vector store local persistente con ChromaDB.
**Por qué:** $0, sin cuenta, sin dependencia de red, corre offline en una workstation. Demuestra que se puede desplegar un RAG sin vendor lock-in cloud. La abstracción `VectorStore` deja la puerta abierta a Pinecone/Qdrant/Weaviate cambiando un adaptador.
**Trade-off:** ChromaDB no escala a millones de vectores como Pinecone. Aceptable: el corpus legal es chico (~200 artículos).

## D3 — Proveedores enchufables vía API OpenAI-compatible
**Decisión:** dos interfaces (`EmbeddingProvider` y `LLMProvider`) con implementaciones intercambiables. El LLM va por API OpenAI-compatible, configurable por `OPENAI_BASE_URL`. El repo no nombra ni importa el motor concreto que se usa en runtime.
**Por qué:** el mismo código corre contra un motor local (cero costo por token) o contra un proveedor cloud cambiando dos variables de entorno. Demuestra arquitectura limpia (inversión de dependencias) y portabilidad de proveedor.
**Trade-off:** se limita al subconjunto OpenAI-compatible (function calling avanzado podría requerir backends específicos). No aplica a este PoC.

## D3b — Embeddings offline (bundled ChromaDB) por defecto
**Decisión:** el embebidor por defecto es la función integrada de ChromaDB (MiniLM/ONNX), sin API. Hay una alternativa OpenAI-compatible (`OpenAICompatibleEmbedder`) para quien quiera embeddings en cloud.
**Por qué:** desacopla embeddings de LLM. El LLM puede ir por cloud (modelos grandes) sin obligar a un endpoint de embeddings de pago. Embeddings offline son deterministas, $0, y para un corpus chico la calidad de MiniLM basta. Mismo embebidor para indexar y consultar → consistencia garantizada.
**Trade-off:** la primera indexación descarga MiniLM (~90 MB) una vez. Despreciable. Si la calidad de recuperación fuera insuficiente para un corpus mayor, se cambia a `OpenAICompatibleEmbedder` tocando una línea en `engine.py`.

## D4 — Corpus Ley 675 dentro del repo
**Decisión:** incluir el texto de la Ley 675 de 2001 en `data/` (ley pública colombiana, redistribuible).
**Por qué:** repo autocontenido — el CTO clona, corre `build_corpus.py` y tiene un RAG funcionando. Sin ese paso, la demostración depende de una descarga externa que puede fallar. Demuestra reproducibilidad.
**Trade-off:** el repo pesa un poco más. Despreciable para una ley.

## D5 — Chunking por artículo con overlap
**Decisión:** splitter recursivo que respeta el límite "Artículo N." antes de caer al split por tamaño, con overlap entre chunks.
**Por qué:** un artículo legal es la unidad mínima de citación útil. Si un chunk corta a mitad de artículo, la citación pierde sentido. El overlap evita perder contexto en los bordes.
**Trade-off:** chunks de tamaño variable. Se mitiga con un tamaño objetivo y un máximo.

## D6 — Citación obligatoria en el prompt
**Decisión:** el prompt de generación instruye al modelo a citar `[Artículo X — Ley 675 de 2001]` y a no inventar si el contexto no basta.
**Por qué:** en legal tech, una respuesta sin trazabilidad es peor que no responder. La citación forzada demuestra que se entiende el dominio: el valor no es el LLM, es la verificabilidad.
**Trade-off:** el modelo puede negarse a responder cuando el contexto es insuficiente. Es el comportamiento deseado.