---
name: requisitos-funcionales
description: Redacta el documento funcional de una petición a partir de la transcripción o las notas de una reunión con el cliente, o entrevistando a la persona con preguntas si no las tiene - objetivo, alcance por fases, requisitos RF numerados, decisiones pendientes, supuestos, dependencias y riesgos. Úsala cuando pasen una transcripción (Teams, Meet, .vtt, .docx, .txt) o un acta, o pidan ayuda para "redactar los requisitos", "requisitos funcionales", "documento funcional", "análisis funcional", "qué ha pedido el cliente" o "sácame el alcance".
---

# Requisitos funcionales desde una reunión

El documento sirve para que el cliente valide el alcance antes de estimar. Cada línea tiene que poder
defenderse con lo que se dijo en la reunión o con lo que ha respondido la persona.

## Tres formas de empezar

- **Con transcripción o acta:** extrae primero. Después pregunta solo lo que falte.
- **Con notas sueltas:** igual, pero espera más huecos.
- **Sin nada:** entrevista a la persona con [references/preguntas.md](references/preguntas.md) y redacta con sus respuestas.

## Cómo preguntar

- En rondas de tres a cinco preguntas, en el orden del documento: primero qué y para quién, luego cómo funciona, los límites y lo que puede salir mal.
- Si tienes una herramienta para preguntar con opciones, úsala; si no, numera las preguntas en el mensaje.
- Propón respuestas probables sacadas del contexto, y deja siempre la salida "no lo sé, lo pregunto al cliente": el punto pasa a decisión pendiente.
- Separa lo que sabe la persona de lo que solo puede decidir el cliente. Lo segundo no se lo preguntes a ella: va a las preguntas para el cliente.
- Para cuando tengas lo necesario para el borrador. Enséñalo y pregunta por lo que más dudas generó, en lugar de alargar la entrevista.

## Antes de leer una transcripción

1. **Anonimiza.** Las transcripciones llevan el nombre de cada participante y, a menudo, teléfonos o correos. Sigue la skill `anonimizar-datos`: los nombres solo se ocultan si están en la lista de términos.
2. Si viene en `.docx`, `.vtt` o `.pdf`, conviértela a texto en el equipo antes de anonimizarla.
3. Pregunta, si no se sabe: código o nombre de la petición, sistemas implicados, idioma del documento (por defecto, el de la reunión) y si hay una versión anterior del documento.

## Cómo extraer

Lee la transcripción entera antes de escribir y clasifica cada intervención:

- **Acordado:** alguien lo propone y nadie lo discute, o el cliente lo confirma. Va a requisitos o a alcance.
- **Descartado:** va a "Fuera de alcance", con el motivo si se dijo.
- **Para más adelante u opcional:** va a la Fase 2, "a decisión del cliente".
- **Sin cerrar:** dudas, "lo miramos", "ya os diremos". Va a decisiones pendientes o a preguntas para el cliente. Nunca lo resuelvas tú.
- **Si se contradicen:** vale lo último acordado. Si no queda claro, es una pregunta para el cliente.

No inventes requisitos, cifras, algoritmos ni plazos que no salieron. Lo que tú recomiendes va marcado como
recomendación, con sus opciones, como en la sección de decisiones pendientes de la plantilla.

## Cómo redactar cada requisito

- Uno por comportamiento comprobable: quién hace qué y qué pasa. Si lleva "y además", probablemente son dos.
- Numerados `RF-01`, `RF-02`… con su fase. Una vez entregados, los números no se reutilizan ni se reordenan.
- Sin diseño técnico salvo que el cliente lo imponga (una librería, una tabla concreta).
- Incluye los casos que se comentaron: qué pasa si ya existe, si falla, si tarda, quién no puede hacerlo.
- Habla de roles (cliente, usuario administrador, equipo de integración), nunca de personas con nombre.
- Cita entre requisitos, riesgos y decisiones por su código: "ver RF-04", "(R2)".

## Estructura

Sigue [references/plantilla.md](references/plantilla.md):

1. Objetivo y contexto: sistemas y su papel, tipos de usuario, flujo previsto paso a paso.
2. Alcance por fases, con lo que queda fuera de alcance.
3. Requisitos funcionales.
4. Decisiones pendientes del cliente, con opciones y recomendación.
5. Supuestos.
6. Dependencias y riesgos (`R1`, `R2`…), cada riesgo con impacto y tratamiento.

Omite una sección solo si de verdad no aplica, y dilo en una línea.

## Qué entregas

- **El documento**, en Markdown. Si lo piden en Word o PDF, conviértelo después.
- **Notas del análisis**, aparte y solo para el equipo:
  - **Trazabilidad:** cada `RF` con el momento de la reunión del que sale, por minuto o por la frase resumida.
  - **Preguntas para el cliente**, numeradas, para la siguiente reunión.
  - **Lo que has interpretado**, para que alguien que estuvo en la reunión lo confirme.

## Antes de dar por terminado

- [ ] Todo lo acordado está en un `RF` o en el alcance, y cada `RF` está en la trazabilidad.
- [ ] Nada sin cerrar aparece como decidido.
- [ ] Cada riesgo tiene tratamiento, y cada decisión pendiente dice a qué `RF` afecta.
- [ ] Ningún nombre de persona, correo ni teléfono.
- [ ] El documento dice que la estimación se hará cuando se apruebe, y de qué fase.

Para pasar de los requisitos al desarrollo, usa la skill `plan-desarrollo`.
