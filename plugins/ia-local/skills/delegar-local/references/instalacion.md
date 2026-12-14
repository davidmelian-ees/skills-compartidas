# Instalar la IA local

Hace falta una vez por equipo. Requisitos: Docker, Python 3.10 o posterior, unos 8 GB de RAM libres y 5 GB
de disco. El modelo potente es opcional y pide unos 21 GB de RAM.

`<plugin>` es la carpeta de este plugin: la que contiene `docker-compose.yml`.

## 1. Modelo

```powershell
docker compose -f "<plugin>/docker-compose.yml" -p ia-local up -d
docker exec ollama ollama pull qwen2.5-coder:7b
```

Opcional: `docker exec ollama ollama pull qwen3-coder:30b`

Ollama escucha solo en `127.0.0.1`: nada sale del equipo. Si el puerto 11434 o el nombre `ollama` ya están
ocupados, es que ya hay un Ollama instalado; úsalo y salta el primer comando.

## 2. Python

Entorno propio fuera del plugin, porque la carpeta del plugin cambia con cada actualización.

Windows (PowerShell):

```powershell
py -3 -m venv "$HOME/.claude/ia-local-venv"
& "$HOME/.claude/ia-local-venv/Scripts/python.exe" -m pip install -r "<plugin>/requirements.txt"
[Environment]::SetEnvironmentVariable("LOCAL_AI_PYTHON", ("$HOME/.claude/ia-local-venv/Scripts/python.exe" -replace '\\','/'), "User")
```

macOS y Linux:

```bash
python3 -m venv ~/.claude/ia-local-venv
~/.claude/ia-local-venv/bin/pip install -r "<plugin>/requirements.txt"
echo 'export LOCAL_AI_PYTHON="$HOME/.claude/ia-local-venv/bin/python"' >> ~/.profile
```

Sin `LOCAL_AI_PYTHON` se usa `python`. En Windows ese nombre suele ser el acceso directo a la Microsoft
Store y no arranca nada.

## 3. Comprobar

Cierra Claude Code del todo, ábrelo y pide: "comprueba el estado de la IA local". Debe responder
`Ollama OK` y el modelo por defecto `disponible`.

| Síntoma | Causa |
|---|---|
| No aparecen las herramientas `local_*` | `LOCAL_AI_PYTHON` sin definir o dependencias sin instalar. Mira `/mcp` |
| `Ollama NO disponible` | Docker parado o contenedor sin arrancar |
| `NO descargado` | Falta el `ollama pull` |
| La primera respuesta tarda mucho | Está cargando el modelo en memoria; se queda cargado 2 horas |

## Ajustes

Variables de entorno opcionales: `OLLAMA_URL`, `LOCAL_AI_MODEL`, `LOCAL_AI_MODEL_BIG`, `LOCAL_AI_TIMEOUT`.

Cada uso queda en `~/.claude/local-ai-usage.csv`, en el propio equipo: fecha, herramienta, nombre del
archivo, tiempo, tokens y carpeta de trabajo.
