# Skills compartidas

Marketplace de plugins de Claude Code. Solo contiene skills útiles para varios proyectos. El uso y la
instalación están en `README.md`.

## Estructura

- `.claude-plugin/marketplace.json`: lista de plugins.
- `plugins/<plugin>/.claude-plugin/plugin.json`: nombre y descripción del plugin.
- `plugins/<plugin>/skills/<skill>/SKILL.md`: la skill. El detalle largo, en `references/`.
- `tests/`: tests de los scripts de las skills, con `unittest`.
- `plugins/ia-local/`: lleva además un servidor MCP, hooks y `docker-compose.yml`.

## Decisiones

- **Cuatro plugins y no uno:** la descripción de cada skill ocupa contexto en todas las sesiones, así que cada persona instala solo lo suyo.
- **Sin `version` en `plugin.json`:** así cada commit en `main` cuenta como novedad. Con versión fija, los cambios no llegan hasta subirla. El aviso de `claude plugin validate` es esperado.
- **`ia-local` usa `LOCAL_AI_PYTHON`:** en Windows, `python` suele ser el acceso directo a la Microsoft Store.
- **Hooks de `ia-local`:** las herramientas de un plugin se llaman `mcp__plugin_ia-local_local-ai__*`, por eso el filtro es `mcp__.*local-ai__.*`.
- **`anonimizar-datos` lleva script propio:** si la IA leyera el fichero para limpiarlo, los datos ya habrían salido del equipo. Por eso nunca imprime un valor, ni en los errores, y solo usa la biblioteca estándar.

## Normas para las skills

- Sin datos personales, de cliente ni de un proyecto: nombres, direcciones, organizaciones, identificadores. Sin secretos.
- La `description` dice qué hace y cuándo usarla, con las palabras que escribiría quien la necesita. Es lo único que Claude ve antes de cargarla.
- Menos de 100 líneas por `SKILL.md`. Incluye lo que Claude no sabe por sí solo: normas propias, errores ya vividos y su porqué.
- Cada norma, en una sola skill. Las demás la citan por su nombre.
- Al añadir, renombrar o quitar una skill, actualiza las tablas de `README.md`.
- Antes del commit, `claude plugin validate .`
