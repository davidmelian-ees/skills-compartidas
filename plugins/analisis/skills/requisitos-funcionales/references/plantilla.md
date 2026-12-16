# Plantilla del documento funcional

Los ejemplos son inventados: un portal de facturas que añade la descarga en PDF. Sustitúyelos por los de la
petición y redacta en el idioma del documento.

```markdown
# <CÓDIGO> · <Sistema> - <Sistema>: <qué se pide, en pocas palabras>

Este documento recoge el alcance funcional, las dependencias y los riesgos de la <CÓDIGO> para que el
cliente los valide. Incorpora sus respuestas a las dudas planteadas. La estimación se hará una vez
aprobado y solo incluirá la Fase 1. La Fase 2 queda a decisión del cliente y, si se aborda, se estimará
aparte.

## 1. Objetivo y contexto

<Qué se quiere conseguir y por qué, en dos o tres frases.>

| Sistema | Papel en la solución |
|---|---|
| Portal de facturas | Muestra el listado. Generará el PDF de cada factura. |
| Base de datos del portal | Tendrá un campo nuevo con la fecha de la última descarga. |

**Usuarios**

| Tipo de usuario | Puede descargar | Puede regenerar el PDF |
|---|---|---|
| Administrador | Sí | Sí |
| Consulta | Sí | No |

**Flujo previsto**

1. El usuario selecciona una factura en el listado.
2. Pulsa «PDF». Si el PDF ya existe, se descarga; si no, se genera y se descarga.
3. ...

## 2. Alcance

| Fase | Contenido | Estado |
|---|---|---|
| Fase 1 | Botón «PDF» en el listado, generación bajo demanda, ... | Dentro de alcance |
| Fase 2 (opcional, no incluida en la estimación) | Envío del PDF por correo, ... | A decisión del cliente |

**Fuera de alcance**

- Generación masiva de los PDF de facturas antiguas: se generan cuando alguien los pide.
- ...

Cualquier cambio sobre este alcance se estimará aparte.

## 3. Requisitos funcionales

| ID | Requisito | Fase |
|---|---|---|
| RF-01 | Añadir un botón «PDF» en el listado de facturas, disponible para todos los usuarios. | 1 |
| RF-02 | Al pulsarlo, si la factura ya tiene PDF, se descarga sin regenerarlo; si no, se genera, se guarda y se descarga. | 1 |
| RF-03 | Mientras se genera, una barra indica el progreso. | 1 |
| RF-04 | Formato del PDF según la decisión del apartado 4. | 1 |
| RF-05 | Enviar el PDF por correo al cliente final. | 2 |

**Nota sobre RF-04.** <Detalle que impone el cliente, o lo pendiente de validar.>

## 4. Decisiones pendientes del cliente

**<Decisión>.** Hay dos opciones. Recomendamos <opción> y pedimos al cliente que la valore:

| Criterio | Opción A | Opción B |
|---|---|---|
| Sencillez | ... | ... |
| Coste | ... | ... |

La decisión afecta a RF-04 y a R3.

## 5. Supuestos

- Una sola pantalla y un campo nuevo en una tabla.
- Solo se tratan las facturas emitidas desde el portal.

## 6. Dependencias y riesgos

| Dependencia | Fase | Qué hace falta |
|---|---|---|
| Plantilla corporativa del PDF | Fase 1 | Que el cliente la entregue antes del desarrollo (RF-04). |

| ID | Riesgo | Impacto | Tratamiento |
|---|---|---|---|
| R1 | Facturas modificadas después de generar el PDF. | El PDF descargado no coincide con la factura. | Regenerar al modificar (pendiente de decisión). |
| R2 | Tiempo de generación en facturas largas. | El usuario espera al pulsar el botón. | Barra de progreso (RF-03). |
```

## Notas del análisis (aparte, solo para el equipo)

```markdown
## Trazabilidad

| ID | De dónde sale |
|---|---|
| RF-02 | Min. 12: el cliente pide que no se regenere si ya existe. |

## Preguntas para el cliente

1. ¿Se regenera el PDF si la factura cambia después? (afecta a R1)

## Interpretaciones por confirmar

- Se ha entendido que el usuario de consulta también descarga, aunque solo se dijo "todos pueden verlo".
```
