# Skills compartidas

Marketplace de plugins de Claude Code, que también instala GitHub Copilot CLI. Solo contiene skills útiles para varios proyectos. El uso y la
instalación están en `README.md`.

## Estructura

- `.claude-plugin/marketplace.json`: lista de plugins.
- `plugins/<plugin>/.claude-plugin/plugin.json`: nombre y descripción del plugin.
- `plugins/<plugin>/skills/<skill>/SKILL.md`: la skill. El detalle largo, en `references/`.
- `plugins/base/hooks/`: anonimización automática. Usa el detector de `skills/anonimizar-datos/scripts/`.
- `tests/`: tests de los scripts y los hooks, con `unittest`.
- `plugins/ia-local/`: lleva además un servidor MCP, hooks y `docker-compose.yml`.

## Decisiones

- **Un plugin por tema y no uno solo:** la descripción de cada skill ocupa contexto en todas las sesiones, así que cada persona instala solo lo suyo.
- **Sin `version` en `plugin.json`:** así cada commit en `main` cuenta como novedad. Con versión fija, los cambios no llegan hasta subirla. El aviso de `claude plugin validate` es esperado.
- **`ia-local` usa `LOCAL_AI_PYTHON`:** en Windows, `python` suele ser el acceso directo a la Microsoft Store.
- **Hooks de `ia-local`:** las herramientas de un plugin se llaman `mcp__plugin_ia-local_local-ai__*`, por eso el filtro es `mcp__.*local-ai__.*`.
- **`anonimizar-datos` lleva script propio:** si la IA leyera el fichero para limpiarlo, los datos ya habrían salido del equipo. Por eso nunca imprime un valor, ni en los errores, y solo usa la biblioteca estándar.
- **El hook es más estricto que el script:** nadie revisa cada cambio, así que exige la letra correcta del DNI, ignora dominios de ejemplo y solo trata nueve cifras seguidas como teléfono si hay contexto. Sin eso, cambiaba tamaños de fichero.
- **Si el hook falla al revisar, no se envía.** Sin Python sí deja pasar, con un aviso visible, para no bloquear a quien no lo tiene.
- **Los comandos fallidos no se pueden limpiar:** Claude Code ignora `updatedToolOutput` en `PostToolUseFailure` (comprobado en la 2.1.168). Solo se avisa.
- **Un solo hook para Claude Code y Copilot CLI:** Copilot lee el mismo `hooks/hooks.json`, con los nombres de herramienta de Claude, pero otros campos (`tool_result`, `path`, `modifiedResult`…). `guardia_datos.py` lo reconoce por `COPILOT_CLI=1` y traduce la entrada y la salida. Comprobado con Copilot CLI 1.0.85 y un modelo falso local.
- **En Copilot el mensaje se reescribe en vez de frenarse:** acepta `modifiedPrompt`. También deja limpiar la salida de los comandos fallidos, porque los trata como correctos.
- **El hook no toca los conectores MCP:** con marcas no se podría enviar un correo ni asignar una tarea.
- **Modelo local solo con `ANONIMIZAR_DATOS=no`:** una dirección `localhost` puede ser un proxy hacia la nube.

## Normas para las skills

- Sin datos personales, de cliente ni de un proyecto: nombres, direcciones, organizaciones, identificadores. Sin secretos.
- La `description` dice qué hace y cuándo usarla, con las palabras que escribiría quien la necesita. Es lo único que Claude ve antes de cargarla.
- Menos de 100 líneas por `SKILL.md`. Incluye lo que Claude no sabe por sí solo: normas propias, errores ya vividos y su porqué.
- Cada norma, en una sola skill. Las demás la citan por su nombre.
- Al añadir, renombrar o quitar una skill, actualiza las tablas de `README.md`.
- Antes del commit, `claude plugin validate .`
