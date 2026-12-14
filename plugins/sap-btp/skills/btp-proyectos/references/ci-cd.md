# SAP CI/CD con tests antes de publicar

Contenido: formato del fichero · dos jobs · plantilla MTA · plantilla npm · plantilla Python ·
alta en el servicio · comprobar la barrera · errores conocidos.

Formato contrastado con SAP Help el 2026-12-14
([job en el repositorio](https://help.sap.com/docs/continuous-integration-and-delivery/sap-continuous-integration-and-delivery/configure-sap-cloud-application-programming-model-job-in-your-repository),
[comandos adicionales](https://help.sap.com/docs/continuous-integration-and-delivery/sap-continuous-integration-and-delivery/additional-commands),
[herramientas](https://help.sap.com/docs/continuous-integration-and-delivery/sap-continuous-integration-and-delivery/supported-tools)).

## Qué fichero usa cada versión

| Pipeline del job | Fichero | Claves de los tests |
|---|---|---|
| Cloud Foundry Environment **3.0** (usar esta) | `.sap_cid/config.yaml` | `stages.additionalTests.npmTests.npmScript` |
| Cloud Foundry Environment 2.0 (antigua) | `.pipeline/config.yml` | `stages.'Additional Unit Tests'.npmExecuteScripts` + `steps.npmExecuteScripts.runScripts` |

No mezcles formatos. Las etapas se ejecutan en orden: `build` → `additionalTests` → … → `release`.

## Dos jobs por repositorio

| | Job DEV | Job PRO |
|---|---|---|
| Nombre | `<app>-develop` | `<app>-main` |
| Rama | `develop` | `main` |
| Modo de configuración | Job Editor | Source Repository (`.sap_cid/config.yaml`) |
| Org / espacio | los de DEV | los de PRO |
| Tests antes de `release` | Sí | Sí |

El fichero del repositorio es el mismo en las dos ramas, así que solo puede describir un destino: PRO.
DEV se configura en el editor del job con las mismas etapas de tests y su propio destino. Así no hay
que mantener un `config.yaml` distinto por rama, que acabaría llegando a `main` en un merge y
desplegando PRO con la configuración de DEV.

## Plantilla MTA (Node, CAP)

```yaml
# .sap_cid/config.yaml — PRO
---
stages:
  build:
    buildTool: "mta"
    buildToolVersion: "MBTJ21N22"      # Java 21 + Node 22
    buildDescriptor: "mta.yaml"
  additionalTests:
    npmTests:
      buildDescriptor: "package.json"
      npmScript: "test:ci"
  release:
    cfDeploy:
      strategy: "default"
      apiEndpoint: "<endpoint de la API de Cloud Foundry>"
      org: "<org de PRO>"
      space: "<espacio de PRO>"
      credential: "<credencial del servicio CI/CD>"
```

## Plantilla npm (Node con manifest.yml)

Igual, cambiando `build` y con el nombre de la app en `release.cfDeploy.appName` si el manifest no lo
trae:

```yaml
  build:
    buildTool: "npm"
    buildToolVersion: "N22"
    buildDescriptor: "package.json"
```

Script de tests en `package.json`, solo unitarios y sin modo interactivo:

```json
"test:ci": "vitest run"
```

Con Jest: `"test:ci": "jest --runInBand --testPathIgnorePatterns=node_modules --testPathIgnorePatterns=integration"`.

## Plantilla Python (FastAPI)

El servicio no tiene herramienta de build para Python (solo mta, npm y maven), y `additionalTests`
solo ejecuta scripts npm. Los tests se lanzan con `runFirst`, que corre en una imagen de Node 22: hay
que traer Python. El build es `npm` con un `package.json` mínimo en la raíz (script `build` que no hace
nada).

```yaml
# .sap_cid/config.yaml — PRO
---
stages:
  build:
    buildTool: "npm"
    buildToolVersion: "N22"
    runFirst:
      command: "bash scripts/ci-tests.sh"
  release:
    cfDeploy:
      strategy: "default"
      apiEndpoint: "<endpoint de la API de Cloud Foundry>"
      org: "<org de PRO>"
      space: "<espacio de PRO>"
      credential: "<credencial del servicio CI/CD>"
```

```bash
#!/usr/bin/env bash
# Tests unitarios en SAP CI/CD (.sap_cid/config.yaml, etapa build). Si falla, sale con un codigo
# distinto de 0 y la app no se publica.
# El servicio ejecuta los comandos en una imagen de Node, sin Python: uv instala la version necesaria.
set -euo pipefail
cd "$(dirname "$0")/.."

UV_VERSION="0.13.15"
PYTHON_VERSION="3.10"   # la misma que instala el buildpack de Cloud Foundry

export UV_INSTALL_DIR="${TMPDIR:-/tmp}/uv-ci"
curl -LsSf "https://astral.sh/uv/${UV_VERSION}/install.sh" | env UV_NO_MODIFY_PATH=1 sh
export PATH="${UV_INSTALL_DIR}:${PATH}"

# Entorno fuera del proyecto, para que no se suba con el despliegue
VENV="${TMPDIR:-/tmp}/venv-ci"
uv venv --clear --python "${PYTHON_VERSION}" "${VENV}"
uv pip install --python "${VENV}" -r requirements.txt "pytest>=8"

"${VENV}/bin/python" -m pytest -q -m "not integration"
```

- `PYTHON_VERSION` debe ser la del buildpack: búscala en el log del despliegue (`Installing python`) o en `runtime.txt`.
- Excluye en `pytest.ini` los `test_*.py` que sean scripts contra servicios reales; alguno puede escribir en PostgreSQL.
- Guarda el script con finales de línea LF (`.gitattributes`: `*.sh text eol=lf`); con CRLF falla en Linux.
- Esta variante **no está probada en el servicio**: la documentación no cubre Python. Antes de contar con
  ella, ejecútala y haz la comprobación de abajo.
- `cfDeploy` usa `manifest.yml`. Comprueba que ese fichero es el de PRO antes de activar el job.

## Alta en el servicio (la hace una persona en la consola)

1. **Credentials:** Git, webhook y una Basic Authentication de un usuario técnico con rol Space Developer en el espacio de destino. El nombre debe coincidir con `credential`.
2. **Repositories:** añadir el repositorio con su credencial y la del webhook; crear el webhook en GitLab o GitHub.
3. **Jobs:** crear los dos de la tabla, con pipeline *Cloud Foundry Environment*.

## Comprobar que la barrera funciona

Hazlo siempre con un pipeline nuevo o cambiado, y con el job de **DEV**:

1. Sube a `develop` un test que falle a propósito (con permiso de quien lleva el proyecto, que es quien hace el push).
2. El build debe salir en rojo en la etapa de tests y la app no debe cambiar: `cf8 app <app>` conserva la fecha de `last uploaded`.
3. Abre el log y confirma que aparece el número de tests ejecutados. Si no aparece, la etapa se está ignorando.
4. Quita el test roto y confirma que ahora sí despliega.

## Errores conocidos

| Síntoma | Causa |
|---|---|
| Despliega y en el log no hay tests | Claves de otro formato (`before_all`, `additionalUnitTests`, `runScripts` en un job 3.0) o fichero en la ruta de la otra versión |
| La etapa de tests sale en verde sin probar nada | El script es un relleno, como `"test": "echo 'No tests configured'"` |
| `credential cannot be resolved` | La credencial no existe en esa instancia del servicio o no está asignada al repositorio |
| Los tests pasan en local y fallan en CI | Dependen de `.env`, de la red o de PostgreSQL: no son unitarios |
| PRO apunta a servicios de DEV | Descriptor equivocado: revisa nombre de app, servicios y URLs |
