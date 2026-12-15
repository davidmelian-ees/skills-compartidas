---
name: sap-ai-core
description: Cómo llamar a modelos de SAP AI Core (GPT, Gemini, embeddings) por REST desde Node o Python - token OAuth2, deployment IDs, parámetros de GPT-5, reintentos, timeouts y streaming. Úsala al crear o tocar código que llame a SAP AI Core, al cambiar de modelo, y ante errores 429, "no_capacity", parámetros rechazados o llamadas colgadas.
---

# Llamar a SAP AI Core

Antes de escribir un cliente nuevo, busca si el proyecto ya tiene uno (`aiCoreService`, `aiCoreClient`,
`sap_ai_*`) y amplíalo. Todas las llamadas pasan por ese único módulo: ahí viven token, reintentos y
registro de consumo.

## Credenciales

1. En Cloud Foundry, del servicio `aicore` de `VCAP_SERVICES`: `clientid`, `clientsecret`, `url` (o `serviceurls.AI_API_URL`) e `identityzone`.
2. En local, de variables de entorno.

Token por `client_credentials` con autenticación Basic. Guárdalo en memoria y renuévalo unos 5 minutos
antes de que caduque; no pidas uno por llamada.

## Llamadas

| Modelo | Ruta, tras `{api}/v2/inference/deployments/{deploymentId}` |
|---|---|
| GPT | `/chat/completions?api-version=2025-03-01-preview` |
| Embeddings | `/embeddings?api-version=2025-03-01-preview` |
| Gemini | `/models/{modelo}:generateContent` |

Cabeceras: `Authorization: Bearer …`, `Content-Type: application/json` y `AI-Resource-Group` (normalmente
`default`).

El **deployment ID** cambia entre DEV y PRO: va en configuración (variable por modelo o tabla de
modelos), nunca en el código. Un 404 suele ser un ID de otro entorno o resource group.

Gemini responde con otro formato: el texto está en `candidates` y el consumo en `usageMetadata`.
Conviértelo al formato común dentro del cliente.

## Parámetros según el modelo

| | GPT-4.x | GPT-5.x |
|---|---|---|
| Límite de salida | `max_tokens` | `max_completion_tokens`, 4096 como mínimo |
| `temperature`, `top_p` | Libres | Solo el valor por defecto: no los envíes |

En GPT-5 el límite de salida incluye el razonamiento interno. Con un límite bajo, la respuesta llega
vacía o cortada aunque la llamada dé 200: comprueba `finish_reason`.

Como no se puede bajar la temperatura, dos llamadas iguales pueden dar resultados distintos. Lo que deba
ser exacto (sumas, reglas, validaciones) se hace en código después, no en el prompt.

## Errores

- **Reintenta** 429, 500, 502, 503, 504 y cortes de conexión. Los demás 4xx no: van a fallar igual.
- **Espera** la cabecera `Retry-After` si viene. Si no, espera creciente. En procesos por lotes, 15, 30, 60 y 120 s: en horas punta falta capacidad y reintentar al cabo de un segundo no sirve. En un chat, pocos intentos y cortos, porque hay alguien esperando.
- **Agotados los reintentos**, devuelve el error y déjalo en el resultado. Tragárselo hace que falten datos sin que nadie lo sepa.

## Timeouts

Toda llamada lleva timeout: unos 30 s para el token, 60 s para embeddings y hasta 10 minutos para
respuestas largas. En streaming, el límite es de inactividad y se rearma con cada fragmento. Si el
usuario cierra la conexión, cancela la llamada.

## Streaming

Envía `stream: true` y `stream_options: { include_usage: true }`; sin lo segundo no llegan los tokens
consumidos. Los fragmentos se parten a mitad de línea: acumula en un buffer y procesa solo líneas completas.

## Además

- Anonimiza aquí lo que se envía, antes de la llamada (skill `anonimizar-datos`, plugin `base`).
- Registra tokens, modelo y latencia de cada llamada, también de las auxiliares (skill `consumo-ia`, plugin `ia-apps`).
- Tests sin red, con respuestas guardadas: caso normal, 429 y después bien, reintentos agotados y GPT-5 sin `temperature`.
