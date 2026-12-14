---
name: delegar-local
description: Delega la documentación (README, guías, docstrings, comentarios, CHANGELOG) a la IA local (Ollama, herramientas MCP local_*) para ahorrar tokens de Claude, siempre al final, cuando el trabajo principal haya terminado. Los mensajes de commit no se delegan.
---

# Delegar en la IA local

Claude es el orquestador. La documentación la hace el modelo local mediante las
herramientas MCP del servidor `local-ai`. **El ahorro solo existe si Claude NO lee el
contenido**: pasa rutas, no texto.

**Cuándo:** todo lo que use la IA local se deja para el final, cuando el usuario y Claude
hayan terminado el trabajo principal. Nunca interrumpas la tarea en curso para delegar.

## Qué delegar

Solo documentación:

| Tarea | Herramienta |
|---|---|
| Añadir docstrings / comentarios a un archivo | `local_documentar(ruta)` |
| README, guía de uso, doc de API, CHANGELOG | `local_generar_doc(rutas, ruta_salida, tipo)` |

Los mensajes de commit los escribe Claude directamente; no uses `local_commit_msg`.

## Qué modelo usar

- Por defecto (sin parámetro) → **qwen2.5-coder:7b**: carga en ~30 s, ~5 GB de RAM y calidad
  casi igual al grande. Úsalo siempre.
- `potente=True` → **qwen3-coder:30b**: ~9 min de carga y ~21 GB de RAM. Solo si el 7B devuelve
  `RECHAZADO` dos veces o un resultado claramente pobre, o si el usuario lo pide.

## Qué NO delegar (lo hace Claude)

Diseño y arquitectura, depuración de bugs, seguridad, refactors con lógica, cambios en
varios archivos acoplados, cualquier cosa donde un error sea caro o difícil de detectar.

## Reglas para ahorrar tokens

1. **No leas el archivo antes de delegar.** Pasa la ruta absoluta directamente.
2. **Pide escritura a disco** (`ruta_salida`) siempre que el resultado sea un archivo;
   así el contenido no vuelve al contexto.
3. **No releas el resultado completo.** Fíate del resumen de la herramienta. Si hay que
   verificar, usa `git diff --stat` o mira solo unas líneas concretas.
4. `local_documentar` ya rechaza cambios que alteren código Python (compara el AST) y
   cambios sospechosos en otros lenguajes. Si devuelve `RECHAZADO`, reintenta una vez;
   si vuelve a fallar, informa y no lo hagas a mano salvo que el usuario lo pida.
5. Varios archivos: llama a la herramienta una vez por archivo, en paralelo si es posible.
6. Archivos de más de ~40.000 caracteres: el modelo local no los admite enteros; díselo
   al usuario o documenta por partes.
7. **Avisa siempre al usuario** cuando uses una herramienta `local_*`: una línea con
   herramienta, archivo y la línea `[modelo · Xs · tokens]` que devuelve.
8. Si `local_estado` dice que Ollama no está disponible, avisa al usuario (hay que arrancar Docker y
   `docker compose up -d`) en vez de hacerlo tú en silencio.
9. Si no existen las herramientas `local_*`, falta la instalación: sigue
   [references/instalacion.md](references/instalacion.md).

## Expectativas

Sin tarjeta gráfica, el modelo local va por CPU: puede tardar de 30 s a varios minutos por tarea. Es más
lento que Claude pero no consume tokens de Claude. Cada respuesta incluye una línea
`[modelo · segundos · tokens locales]` para medir el ahorro.
