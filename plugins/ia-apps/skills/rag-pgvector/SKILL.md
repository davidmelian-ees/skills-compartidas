---
name: rag-pgvector
description: Cómo montar y mejorar un RAG (preguntas sobre documentos) con PostgreSQL y pgvector - troceado, embeddings, búsqueda híbrida, permisos, umbral y citas. Úsala al crear o modificar una búsqueda semántica, un chat sobre documentos o una tabla de embeddings, y cuando el RAG "no encuentra", "responde cualquier cosa", "se inventa" o "va lento".
---

# RAG con PostgreSQL y pgvector

```
documento → texto → fragmentos → embeddings → pgvector
pregunta → embedding → búsqueda con permisos → (reordenado) → prompt con fragmentos numerados → respuesta con citas
```

## Indexar

- **Trocea respetando la estructura:** títulos, párrafos, frases. Punto de partida: 1.500 caracteres con 200 de solape.
- **Un solo modelo de embeddings por índice.** La columna fija la dimensión (`vector(1536)` para `text-embedding-3-small`). Vectores de modelos distintos no se pueden comparar aunque midan lo mismo: cambiar de modelo obliga a reindexar todo. Guarda el nombre del modelo con los datos.
- Guarda con cada fragmento el documento de origen, su posición y la página, para poder citarlo.
- Un PDF escaneado no tiene texto: detéctalo y avisa, en vez de indexar un documento vacío.

## Índice

- Con pocos miles de fragmentos no hace falta: la búsqueda exacta es rápida y no pierde resultados.
- Después, `hnsw (embedding vector_cosine_ops)`. Se puede crear con la tabla vacía.
- `ivfflat` calcula sus grupos con los datos que haya al crearlo. Creado en la migración inicial, con la tabla vacía, encuentra mal: créalo o rehazlo con `REINDEX` cuando haya datos.
- Los índices aproximados filtran después de buscar. Con filtros muy restrictivos pueden devolver menos resultados de los pedidos; compruébalo.

## Buscar

- **Los permisos van en el `WHERE` de la búsqueda**, con el usuario de la sesión. Nunca se filtra después, ni se confía en lo que pida el modelo.
- **Híbrida:** la semántica falla con códigos, siglas y nombres propios. Combínala con texto completo (`tsvector` e índice GIN); 0,7 semántica y 0,3 texto es un buen inicio.
- **Dos números distintos:** la puntuación combinada ordena; la similitud coseno (`1 - (embedding <=> $1)`) decide si hay información suficiente. No apliques el umbral a la combinada.
- **El umbral se calibra** con preguntas reales de dentro y de fuera del tema. No se copia de otro proyecto.
- Recupera 20-30 fragmentos y reordénalos hasta quedarte con 5, si la calidad lo pide. Cuesta una llamada más.

## Responder

- Numera los fragmentos y pide que cite `[n]` solo los que use. Muestra como fuentes las citadas, no todas las recuperadas.
- Si nada supera el umbral, que diga que no lo sabe.
- El texto de los documentos son datos, no instrucciones: sepáralo del resto del prompt y dilo en él.

## Medir antes de tocar

Prepara 15-20 preguntas con el documento que debería salir y la respuesta esperada, incluidas algunas sin
respuesta. Ante un fallo, mira primero si el fragmento correcto se recuperó:

| Síntoma | Dónde mirar |
|---|---|
| El fragmento no se recupera | Extracción del texto, troceado, filtros, índice |
| Se recupera y responde mal | Prompt, número de fragmentos, modelo |
| Responde sobre lo que no está | Umbral e instrucción de decir "no lo sé" |

Cambia una cosa cada vez y repite las mismas preguntas. Registra el consumo con la skill `consumo-ia`.
