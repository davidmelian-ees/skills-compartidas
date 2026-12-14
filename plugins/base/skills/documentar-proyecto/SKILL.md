---
name: documentar-proyecto
description: Qué documentos debe tener cada proyecto (README, CLAUDE.md, UPDATES, SECURITY, DATABASE_STRUCTURE, ROADMAP), qué va en cada uno y cuándo se actualizan. Úsala al crear un proyecto, al terminar un cambio funcional, de arquitectura o de seguridad, y cuando se pida "documenta", "actualiza el README" o "prepara el traspaso".
---

# Documentación de un proyecto

La documentación se actualiza en el mismo commit que el cambio que la deja desfasada. Si no hay nada
que actualizar, no se toca.

## Qué documentos

| Fichero | Cuándo es obligatorio | Contenido |
|---|---|---|
| `README.md` | Siempre | Qué es, cómo se levanta en local, variables de entorno, cómo se prueba y cómo se despliega |
| `CLAUDE.md` | Siempre | Contexto para la IA: arquitectura, decisiones con su porqué, convenciones y datos del entorno sin secretos |
| `.env.example` | Si hay variables de entorno | Todas las variables, con valores de ejemplo |
| `UPDATES.md` | Si está en uso o en producción | Una entrada por cambio funcional |
| `DATABASE_STRUCTURE.md` | Si hay base de datos | Tablas, relaciones y quién escribe en cada una (skill `cambios-bd`) |
| `SECURITY.md` | Si hay login, roles o tokens | Flujo de autenticación, dónde están las credenciales, cómo se renuevan y qué endpoints protege |
| `ROADMAP.md` | Opcional | Versiones con estado: pendiente, en progreso, completado |

Antes de crear uno, mira si el proyecto ya tiene el equivalente con otro nombre, y úsalo.

## Qué se actualiza según el cambio

| Cambio | Documentos |
|---|---|
| Endpoint, variable o forma de arrancar | `README.md`, `.env.example` |
| Arquitectura, decisión técnica o convención | `CLAUDE.md` |
| Funcionalidad o corrección visible | `UPDATES.md` |
| Tabla, columna o permiso de escritura | `DATABASE_STRUCTURE.md` |
| Autenticación, roles o secretos | `SECURITY.md` |

## CLAUDE.md

Se carga entero en cada sesión, así que cada línea cuesta. Apunta a menos de 200 líneas.

- Incluye lo que no se deduce leyendo el código: por qué se eligió algo, qué se probó y no funcionó, qué no hay que tocar.
- Deja fuera el árbol completo de carpetas, la lista de todos los endpoints y el historial de versiones. Van en `README.md`, `docs/` o `UPDATES.md`, con un enlace.
- Una decisión sustituida se corrige, no se añade otra debajo que la contradiga.

## Entrada de UPDATES.md

```markdown
## [1.4.0] - 2026-03-12
**Objetivo:** qué problema resuelve.
- Cambio, con el fichero o módulo afectado.
**Base de datos / configuración:** migraciones y variables nuevas, o "sin cambios".
**Tests:** cuántos pasan y qué no se ha probado.
```

## Reglas

- Comprueba cada afirmación contra el código. No describas funciones previstas como si existieran.
- Ningún secreto, contraseña de ejemplo real ni dato personal (skill `secretos`).
- Los comandos se copian y funcionan: pruébalos o indica que no se han probado.
