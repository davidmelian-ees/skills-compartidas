---
name: btp-proyectos
description: Cómo se montan las aplicaciones en SAP BTP Cloud Foundry - persistencia siempre en PostgreSQL, PRO desplegado por SAP CI/CD desde main y DEV desde develop, y los tests unitarios como barrera antes de publicar. Úsala SIEMPRE que se cree, modifique, configure o despliegue una app en BTP, y cuando aparezcan manifest.yml, mta.yaml, .sap_cid/config.yaml, .pipeline/config.yml, cf push, XSUAA, SAP AI Core, CAP o "persistir/guardar datos", aunque no se nombre BTP.
---

# Proyectos en SAP BTP

Org, espacio, endpoint de la API, nombre de la app y credencial del CI/CD cambian en cada proyecto:
búscalos en su `CLAUDE.md` o `README.md`. Si no están, pregúntalos y apúntalos allí; nunca reutilices
los de otro proyecto.

## Persistencia: siempre PostgreSQL

Todo dato que deba sobrevivir a un reinicio va a PostgreSQL. El disco de Cloud Foundry se borra en
cada despliegue o reinicio, así que nada de SQLite, JSON/CSV en disco ni estado en memoria como
almacén. Los ficheros temporales de trabajo sí pueden ir a disco.

| Entorno | Servicio | Dónde se vincula |
|---|---|---|
| DEV | `postgresql-dev` | `services:` de `manifest.yml` / `manifest-dev.yml` |
| PRO | `postgresql-pro` | `requires:` de `mta.yaml` o `services:` del manifest de PRO |

- Credenciales desde `VCAP_SERVICES` (binding del servicio). Nunca escritas en el código ni en el repositorio.
- El nombre del servicio se pasa por variable (`POSTGRES_SERVICE_NAME`), para que el mismo código valga en DEV y PRO.
- La instancia se comparte entre aplicaciones: usa un **esquema propio** por aplicación y no toques los de otras.
- Cambios de estructura en `db/migrations/NNN_descripcion.sql`, numerados e idempotentes (`IF NOT EXISTS`).
  Primero en DEV. En PRO se aplican a mano antes de desplegar el código que los necesita: avisa de ello.
- Consultas siempre parametrizadas; pool de conexiones, no una conexión por petición.
- Embeddings: `pgvector` en el mismo PostgreSQL.
- Si los datos ya los gestiona una app CAP, se escribe a través de su API, no
  directamente en sus tablas. CAP persiste en PostgreSQL con `@cap-js/postgres`.

## Entornos y ramas

| Entorno | Rama | Despliegue |
|---|---|---|
| DEV | `develop` | Job de SAP CI/CD sobre `develop`. Para pruebas rápidas, `cf8 push -f manifest-dev.yml` |
| PRO | `main` | Solo por el job de SAP CI/CD sobre `main`. Nunca `cf push` a mano |

- Algún repositorio antiguo usa `master` en vez de `main`. Respeta el nombre que tenga; en los nuevos, `main` y `develop`.
- `cf8` es la CLI de Cloud Foundry v8. Comprueba org y espacio con `cf8 target` antes de desplegar.
- El paso entre ramas lo cubre la skill `flujo-git`.

Antes de desplegar en DEV:
1. Los tests pasan en local (skill `tests-unitarios`).
2. No hay procesos en curso: el despliegue reinicia la app y los corta.
3. Después, comprueba `/health` y que la versión desplegada es la esperada.

Desplegar en PRO, crear servicios, credenciales o webhooks, y aplicar migraciones en PRO lo hace o
lo autoriza una persona cada vez.

## Configuración de la app

- Un descriptor por entorno: nombre de app, servicios, URLs y deployment IDs cambian entre DEV y PRO.
- Secretos en servicios (`xsuaa`, user-provided), no en `env:` del manifest ni en el repositorio (skill `secretos`).
- Autenticación con XSUAA y endpoint `/health` sin autenticación para el health check.
- Escucha en `$PORT`. `.cfignore` con `.env`, `node_modules`, `.venv`, `tests`, `.git`.
- Funciones nuevas con riesgo, detrás de una variable `*_ENABLED`, para poder apagarlas sin desplegar código.

## CI/CD: sin tests en verde no se publica

Toda app con job de CI/CD ejecuta sus tests unitarios antes de la etapa `release`, tanto en DEV como
en PRO. Lee [references/ci-cd.md](references/ci-cd.md) antes de crear o tocar un pipeline: tiene las
plantillas para Node/MTA, npm y Python, la configuración de los dos jobs y cómo comprobar que la
barrera funciona.

Lo que más falla: el servicio ignora las claves que no conoce. Un YAML con formato equivocado puede
**desplegar sin pasar los tests** y sin avisar. Por eso un pipeline no se da por bueno hasta haber
visto cómo un test roto impide el despliegue.
