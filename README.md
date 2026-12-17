# Skills compartidas

Skills de uso general para los equipos de desarrollo, que sirven igual en **Claude Code** y en **GitHub
Copilot CLI**. Una skill es un fichero con instrucciones que el asistente carga solo cuando la tarea lo pide:
cómo hacer un commit, cómo preparar una migración, cómo desplegar en BTP.

Aquí va lo que sirve a varios proyectos. Lo específico de uno se queda en ese proyecto.

## Qué hay

Las skills van agrupadas en plugins. Cada persona instala solo los que necesita.

- **`base`, para todos:** la forma común de trabajar. Git, tests, documentación, cambios de base de datos,
  secretos y anonimización de datos personales antes de usar la IA.
- **Específicos:** `analisis`, `sap-btp`, `ia-apps` e `ia-local`, para quien trabaje en esos temas.

| Plugin | Para quién | Skills |
|---|---|---|
| `base` | Todos los desarrolladores | `flujo-git`, `tests-unitarios`, `explicar-cambios`, `documentar-proyecto`, `cambios-bd`, `secretos`, `anonimizar-datos` |
| `analisis` | Quien prepare requisitos o planifique desarrollos | `requisitos-funcionales`, `plan-desarrollo` |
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
| `anonimizar-datos` | Oculta los datos personales antes de que lleguen a la IA, de forma automática y en tu equipo |
| `requisitos-funcionales` | Documento funcional a partir de la transcripción de una reunión, o haciéndote preguntas si no la tienes: alcance por fases, requisitos, decisiones pendientes y riesgos |
| `plan-desarrollo` | Plan de desarrollo paso a paso a partir de los requisitos: qué tocar, en qué orden y cómo comprobarlo |
| `btp-proyectos` | Persistencia, entornos y CI/CD en SAP BTP Cloud Foundry |
| `sap-ai-core` | Llamadas a modelos de SAP AI Core: token, parámetros, reintentos y streaming |
| `consumo-ia` | Registro de tokens, coste y latencia de cada llamada a una IA |
| `rag-pgvector` | Preguntas sobre documentos con PostgreSQL y pgvector |
| `delegar-local` | Delega la documentación en un modelo local con Ollama |

## Instalar

Hace falta acceso de lectura a este repositorio con tus credenciales de Git. Se ejecuta una vez, en una
terminal.

### Con Claude Code

```powershell
claude plugin marketplace add https://github.com/davidmelian-ees/skills-compartidas.git
```

```powershell
claude plugin install base@skills-compartidas
```

Repite el segundo comando con `analisis`, `sap-btp`, `ia-apps` o `ia-local` si los necesitas, y reinicia Claude Code.

`ia-local` necesita además Docker, Python y un modelo descargado. Sigue su
[guía de instalación](plugins/ia-local/skills/delegar-local/references/instalacion.md).

`base` necesita Python 3.8 o posterior para anonimizar, y Git Bash en Windows. Sin ellos verás un aviso de error
y los datos no se ocultarán.

### Con GitHub Copilot CLI

Copilot CLI lee este mismo catálogo: las skills y la anonimización funcionan igual.

```powershell
copilot plugin marketplace add davidmelian-ees/skills-compartidas
```

```powershell
copilot plugin install base@skills-compartidas
```

Repite el segundo comando con `analisis`, `sap-btp` o `ia-apps` si los necesitas. `ia-local` solo está probado en Claude Code.

Probado con Copilot CLI 1.0.85 en Windows. En la extensión de VS Code no está probado y, según su
documentación, los hooks de un plugin solo se ejecutan si un administrador lo permite. El agente de Copilot
en la nube no carga plugins.

## Protección de datos personales

Al instalar `base`, Claude Code o Copilot CLI cambian correos, DNI/NIE, IBAN, tarjetas, teléfonos y números de la Seguridad
Social por marcas como `[EMAIL_1]` antes de enviarlos a la IA.

- Si tu mensaje lleva datos, en Claude Code no se envía y te devuelve una versión limpia para copiar. En Copilot se envía ya anonimizado.
- **Nombres, direcciones y clientes no se detectan solos.** Apúntalos en `~/.anonimizar/terminos.txt`, uno por línea: `PERSONA: Nombre Apellido | Nombre`.
- **No cubre** los conectores (correo, Jira, bases de datos), las imágenes, los PDF ni los adjuntos.
- En Claude Code tampoco cubre los comandos que terminan con error. En Copilot sí.
- La equivalencia entre marcas y datos se guarda en `~/.anonimizar/`, solo en tu equipo, y se borra a los 30 días.
- **Con un modelo local no hace falta.** Define `ANONIMIZAR_DATOS=no` antes de abrir esa sesión, solo en esa terminal.

Reduce el riesgo, pero no garantiza que no se escape nada ni sustituye las normas de protección de datos.

## Usar

No hay que hacer nada: el asistente elige la skill según lo que le pidas. En Claude Code, para forzar una, escribe su
nombre con el del plugin delante, por ejemplo `/base:flujo-git`.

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

En Copilot CLI:

```powershell
copilot plugin marketplace update skills-compartidas
```

```powershell
copilot plugin update base@skills-compartidas
```

## Añadir o cambiar una skill

1. Comprueba que sirve a más de un proyecto y que no hay otra que ya lo cubra.
2. Crea una rama y la carpeta `plugins/<plugin>/skills/<nombre>/` con su `SKILL.md`.
3. Valida el paquete con `claude plugin validate .` Si tocas un script, o un hook, pasa los tests: `py -3 -m unittest discover -s tests` (`python3` en macOS y Linux).
4. Pruébala en una sesión con `claude --plugin-dir plugins/<plugin>`: pide una tarea sin nombrar la skill y mira si se activa.
5. Abre una Merge Request. Lo que se fusiona en `main` llega a todos.

Las normas de redacción están en [CLAUDE.md](CLAUDE.md).

## Skills propias

Cada persona puede tener las suyas en `~/.claude/skills/<nombre>/SKILL.md`, y cada proyecto, en
`.claude/skills/` de su repositorio. Si ya tenías una que ahora está en este paquete, borra la tuya para no
cargarla dos veces.
