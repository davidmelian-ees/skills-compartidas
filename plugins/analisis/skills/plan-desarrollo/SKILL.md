---
name: plan-desarrollo
description: Convierte un documento de requisitos funcionales (RF-01, RF-02…) en un plan de desarrollo paso a paso - qué cambiar, en qué fichero, en qué orden, qué requisito cubre cada paso y cómo comprobarlo. Úsala cuando haya requisitos aprobados o un documento funcional y pidan "plan de desarrollo", "pasos para implementarlo", "qué hay que tocar", "desglosa el desarrollo" o "por dónde empiezo".
---

# Plan de desarrollo desde los requisitos

El plan dice qué hacer y en qué orden, para que cualquiera del equipo pueda seguirlo y revisarlo. No se
empieza a programar hasta que la persona lo aprueba.

## 1. Lee y comprueba los requisitos

1. Lee el documento entero: requisitos, alcance, decisiones pendientes, supuestos y riesgos.
2. Planifica solo la fase que se va a desarrollar (por defecto, la Fase 1). Lo de otras fases y lo de "fuera de alcance" no entra.
3. Anota lo que falta para programar: un requisito ambiguo, un caso sin definir (qué pasa si falla, si ya existe), una decisión del cliente aún abierta. **No lo decidas tú.** El paso afectado queda bloqueado, o se planifica con las dos opciones si son baratas.
4. Antes de escribir el plan, pregunta a la persona en una sola ronda, con opciones si puedes, solo lo que no esté en el documento ni en el código: qué fase se desarrolla, en qué repositorio y rama, restricciones técnicas (versión, librerías permitidas, ventanas de despliegue) y si hay que dejar fuera algo del documento. Lo que dependa del cliente no se le pregunta: queda bloqueado.

## 2. Mira el código antes de planificar

Si tienes el repositorio, localiza dónde va cada cambio: pantallas, servicios, tablas, migraciones, tests
existentes y cómo se despliega. Lee el `CLAUDE.md` y la documentación del proyecto. Un plan con rutas reales
vale más que uno genérico. Si no tienes el código, dilo y escribe los pasos por capas.

## 3. Ordena los pasos

Por dependencia, de abajo arriba:

1. Base de datos: migraciones, siguiendo la skill `cambios-bd`.
2. Acceso a datos y lógica.
3. Interfaz.
4. Integraciones con otros sistemas.
5. Documentación y despliegue: skills `documentar-proyecto` y `flujo-git`.

Los tests van en cada paso, no al final, según la skill `tests-unitarios`.

Cada paso, pequeño: se programa, se prueba y se revisa por separado, en uno o pocos commits.

## 4. Cada paso lleva

- **Qué:** el cambio, en una o dos frases.
- **Dónde:** ficheros, clases o tablas. Marca como "por confirmar" lo que supongas.
- **Cubre:** los `RF` que implementa y los riesgos (`R`) que mitiga.
- **Cómo se comprueba:** el test o la prueba manual que demuestra que está hecho.
- **Depende de:** los pasos previos o la decisión pendiente que lo bloquea.

No pongas horas salvo que las pidan. Si piden tamaño, usa S, M o L y explica qué lo hace grande.

## 5. Plantilla

```markdown
# Plan de desarrollo · <CÓDIGO>: <título>

Fase: 1 · Documento de requisitos: <versión o fecha>

## Antes de empezar
- Bloqueos: decisiones del cliente pendientes y a qué pasos afectan.
- Dudas para el equipo funcional.
- Rama: <nombre según flujo-git>.

## Pasos
### 1. <Título>
- Qué: ...
- Dónde: ...
- Cubre: RF-01
- Cómo se comprueba: ...
- Depende de: —

## Cobertura
| Requisito o riesgo | Pasos |
|---|---|
| RF-01 | 1, 3 |
| R2 | 4 (barra de progreso) |

## Pruebas finales
Recorrido del flujo previsto del documento funcional, de principio a fin, con datos de prueba.
```

## Antes de entregarlo

- [ ] Cada `RF` de la fase aparece en la tabla de cobertura, y ningún paso queda sin `RF` o riesgo que lo justifique.
- [ ] Los riesgos con tratamiento técnico (un índice, una barra de progreso, una validación) tienen su paso.
- [ ] Nada depende de una decisión pendiente sin estar marcado como bloqueado.
- [ ] Ningún paso añade algo fuera de alcance.

Guarda el plan donde diga el proyecto, o en `docs/plan-<código>.md`, y pide aprobación antes de programar.
