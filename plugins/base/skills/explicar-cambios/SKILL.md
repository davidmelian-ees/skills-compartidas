---
name: explicar-cambios
description: Explica cada modificación fase por fase, para que quien la revisa la entienda sin leer todo el código (qué, por qué, dónde, cómo fluye y cómo verificarlo). Úsala al terminar un cambio de código, configuración, BD o despliegue, y cuando se pida "detalle", "qué has hecho" o "explícame el proceso".
---

# Explicar los cambios fase por fase

Quien revisa quiere entender cada modificación y cada proceso, no solo saber que funciona.
Al terminar cada tarea (o cada fase de una tarea larga), entrega este informe en el idioma de la
conversación. Si el cambio es de una línea, basta con una frase.

## Formato

Para cada fase, en orden de ejecución:

### Fase N — <nombre corto>
- **Qué**: el cambio concreto, en una o dos frases.
- **Por qué**: el problema que resuelve y la alternativa descartada, si la hubo.
- **Dónde**: archivos y funciones como enlaces `[archivo.py:línea](archivo.py:línea)`.
- **Cómo funciona**: el flujo de datos o de llamadas (quién llama a quién, qué entra y qué sale, en qué tablas o ficheros escribe). Si el flujo tiene más de 3 pasos, usa un diagrama ASCII corto.
- **Impacto**: qué cambia para el usuario final, el servidor, la BD o el correo; compatibilidad hacia atrás; riesgos.

Al final:
- **Cómo verificarlo**: comandos exactos (bloques `bash`) y qué resultado esperar.
- **Qué queda pendiente o sin verificar**: dilo claramente, sin adornar.

## Reglas

- Explica las decisiones de diseño, no repitas el código entero: como mucho, fragmentos de pocas líneas cuando aclaren algo.
- Usa el mismo vocabulario que el código (nombres de funciones, tablas, columnas).
- Si una fase toca la BD, indica qué BD y si escribe o solo lee.
- Si no hiciste algo que se esperaba (tests, push, migración), dilo.
