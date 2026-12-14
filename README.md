# Skills compartidas

Skills de Claude Code de uso general para los equipos de desarrollo. Una skill es un fichero con
instrucciones que Claude carga solo cuando la tarea lo pide: cómo hacer un commit, cómo preparar una
migración, cómo desplegar en BTP.

Aquí va lo que sirve a varios proyectos. Lo específico de uno se queda en ese proyecto.

## Qué hay

| Plugin | Para quién | Skills |
|---|---|---|
| `base` | Todos los desarrolladores | `flujo-git`, `tests-unitarios`, `explicar-cambios`, `documentar-proyecto`, `cambios-bd`, `secretos`, `anonimizar-datos` |
| `sap-btp` | Quien trabaje en SAP BTP | `btp-proyectos`, `sap-ai-core` |
| `ia-apps` | Quien haga aplicaciones con IA | `consumo-ia`, `rag-pgvector` |
| `ia-local` | Quien quiera ahorrar tokens con un modelo en su equipo | `delegar-local` |

| Skill | Qué hace |
|---|---|
| `flujo-git` | Ramas, commits y Merge Requests: rama propia, luego `develop` y luego `main` |
| `tests-unitarios` | Tests con cada cambio de código, aislados y listos para el CI/CD |
| `explicar-cambios` | Explica un cambio por fases: qué, por qué, dónde y cómo verificarlo |
| `documentar-proyecto` | Qué documentos lleva un proyecto y cuándo se actualiza cada uno |
| `cambios-bd` | Migraciones de PostgreSQL seguras y documentadas |
| `secretos` | Evita que las credenciales acaben en Git o en los logs, y qué hacer si ya están |
| `anonimizar-datos` | Oculta la información sensible antes de que llegue a una IA, con un script que se ejecuta en tu equipo |
| `btp-proyectos` | Persistencia, entornos y CI/CD en SAP BTP Cloud Foundry |
| `sap-ai-core` | Llamadas a modelos de SAP AI Core: token, parámetros, reintentos y streaming |
| `consumo-ia` | Registro de tokens, coste y latencia de cada llamada a una IA |
| `rag-pgvector` | Preguntas sobre documentos con PostgreSQL y pgvector |
| `delegar-local` | Delega la documentación en un modelo local con Ollama |

## Instalar

Hace falta Claude Code y acceso de lectura a este repositorio con tus credenciales de Git. Se ejecuta una
vez, en una terminal:

```powershell
claude plugin marketplace add https://github.com/davidmelian-ees/skills-compartidas.git
```

```powershell
claude plugin install base@skills-compartidas
```

Repite el segundo comando con `sap-btp`, `ia-apps` o `ia-local` si los necesitas, y reinicia Claude Code.

`ia-local` necesita además Docker, Python y un modelo descargado. Sigue su
[guía de instalación](plugins/ia-local/skills/delegar-local/references/instalacion.md).

`anonimizar-datos` necesita Python 3.8 o posterior, sin instalar nada más.

## Usar

No hay que hacer nada: Claude elige la skill según lo que le pidas. Para forzar una, escribe su nombre con
el del plugin delante, por ejemplo `/base:flujo-git`.

Las normas de un proyecto, en su `CLAUDE.md`, concretan lo que aquí es general: nombres de rama,
organización de Cloud Foundry, esquema de base de datos.

## Actualizar

```powershell
claude plugin marketplace update skills-compartidas
```

```powershell
claude plugin update base@skills-compartidas
```

Para que se haga solo, activa la actualización automática en `/plugin`, pestaña Marketplaces.

## Añadir o cambiar una skill

1. Comprueba que sirve a más de un proyecto y que no hay otra que ya lo cubra.
2. Crea una rama y la carpeta `plugins/<plugin>/skills/<nombre>/` con su `SKILL.md`.
3. Valida el paquete con `claude plugin validate .` Si tocas un script, pasa los tests: `py -3 -m unittest discover -s tests` (`python3` en macOS y Linux).
4. Pruébala en una sesión con `claude --plugin-dir plugins/<plugin>`: pide una tarea sin nombrar la skill y mira si se activa.
5. Abre una Merge Request. Lo que se fusiona en `main` llega a todos.

Las normas de redacción están en [CLAUDE.md](CLAUDE.md).

## Skills propias

Cada persona puede tener las suyas en `~/.claude/skills/<nombre>/SKILL.md`, y cada proyecto, en
`.claude/skills/` de su repositorio. Si ya tenías una que ahora está en este paquete, borra la tuya para no
cargarla dos veces.
