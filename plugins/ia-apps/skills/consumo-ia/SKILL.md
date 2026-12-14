---
name: consumo-ia
description: Registrar el consumo de cada llamada a un modelo de IA (tokens, modelo, latencia, usuario, coste) para saber cuánto gasta una aplicación, poner límites y sacar cuadros de mando. Úsala al crear o tocar un chatbot, RAG, agente o proceso que llame a un LLM o a embeddings, y cuando se hable de costes, tokens, cuotas, uso o estadísticas de IA.
---

# Registro del consumo de IA

Se diseña desde el principio: lo que no se registra hoy no se puede reconstruir mañana.

## Qué se guarda

Una fila por llamada, también las fallidas y las auxiliares (títulos, resúmenes, reordenado,
embeddings). Las auxiliares se olvidan con facilidad y pueden ser una parte grande del gasto.

```sql
CREATE TABLE IF NOT EXISTS mi_app.ia_usage_log (
  id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  user_id           VARCHAR(100) NOT NULL,       -- 'sistema' en procesos automáticos
  request_type      VARCHAR(30)  NOT NULL,       -- chat, embedding, titulo, resumen…
  model             VARCHAR(100),
  deployment_id     VARCHAR(200),
  tokens_prompt     INTEGER NOT NULL DEFAULT 0,
  tokens_completion INTEGER NOT NULL DEFAULT 0,
  latency_ms        INTEGER,
  success           BOOLEAN NOT NULL DEFAULT TRUE,
  error_message     TEXT,
  trace_id          VARCHAR(64)                  -- une las llamadas de una misma petición
);
CREATE INDEX IF NOT EXISTS idx_ia_usage_log_created_at ON mi_app.ia_usage_log (created_at);
CREATE INDEX IF NOT EXISTS idx_ia_usage_log_user ON mi_app.ia_usage_log (user_id, created_at);
```

## Reglas

- **Solo se añaden filas.** No se borran al eliminar un chat o un documento, ni con la limpieza de datos caducados. Si hay clave foránea al chat, `ON DELETE SET NULL`.
- **Sin contenido.** Ni la pregunta ni la respuesta: bastan los números. `error_message` tampoco debe llevar texto del usuario ni secretos.
- **Los tokens son los que devuelve el proveedor** en `usage`, no una estimación. Si no vienen, avisa en el log.
- **Registrar nunca rompe la petición:** captura el error y escríbelo en el log.
- Se registra en el cliente de IA o justo a su alrededor, en un único sitio.

## Coste

Guarda los precios de entrada y de salida por millón de tokens en una tabla de modelos, con la fecha
desde la que se aplican, y calcula el coste al consultar. No escribas precios en el código. Una llamada
a un modelo local cuesta 0, pero también se registra.

## Límites

Si hay cuota diaria por usuario, compruébala antes de llamar. Define en qué zona horaria empieza el día:
el servidor suele ir en UTC, y sin convertirlo la cuota se reinicia a una hora rara.

## Cuadros de mando

- Da acceso a vistas agregadas con un usuario de solo lectura, no a las tablas.
- Lo mínimo útil: coste y llamadas por día, por modelo y por tipo; usuarios activos; latencia p95; porcentaje de errores.
- Separa lo medido de lo estimado. El ahorro de horas es una estimación y debe decirlo.

## Tests

Que se registre una llamada correcta, una fallida y una auxiliar, y que un fallo al guardar el registro no
afecte a la respuesta.
