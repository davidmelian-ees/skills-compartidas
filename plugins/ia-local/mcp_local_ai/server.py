"""Servidor MCP que delega tareas sencillas a un modelo local (Ollama).

La idea clave para ahorrar tokens: este servidor lee y escribe los archivos
él mismo. Claude solo envía rutas + una instrucción corta y recibe un resumen
breve, así el contenido de los archivos nunca pasa por el contexto de Claude.
"""

from __future__ import annotations

import ast
import difflib
import os
import re
import subprocess
import time
from pathlib import Path

import httpx
from mcp.server.fastmcp import FastMCP

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
# Modelo por defecto: ligero (carga en ~30 s, ~5 GB de RAM)
MODEL = os.environ.get("LOCAL_AI_MODEL", "qwen2.5-coder:7b")
# Modelo potente para documentos grandes (potente=True): ~9 min de carga, ~21 GB
MODEL_BIG = os.environ.get("LOCAL_AI_MODEL_BIG", "qwen3-coder:30b")
NUM_CTX = int(os.environ.get("LOCAL_AI_NUM_CTX", "32768"))
TIMEOUT_S = float(os.environ.get("LOCAL_AI_TIMEOUT", "900"))
# ~3,5 caracteres por token; dejamos hueco para la respuesta.
MAX_INPUT_CHARS = int(os.environ.get("LOCAL_AI_MAX_INPUT_CHARS", "60000"))
# Para documentar, la salida es el archivo entero: entrada + salida deben caber.
MAX_DOC_FILE_CHARS = int(os.environ.get("LOCAL_AI_MAX_DOC_FILE_CHARS", "40000"))
# Lo que devolvemos a Claude se recorta para no gastar sus tokens.
MAX_RETURN_CHARS = int(os.environ.get("LOCAL_AI_MAX_RETURN_CHARS", "4000"))

mcp = FastMCP("local-ai")


# ---------------------------------------------------------------- utilidades

def _ollama_chat(system: str, user: str, temperature: float = 0.2,
                 potente: bool = False) -> tuple[str, dict]:
    model = MODEL_BIG if potente else MODEL
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "options": {"num_ctx": NUM_CTX, "temperature": temperature},
    }
    t0 = time.time()
    with httpx.Client(timeout=TIMEOUT_S) as client:
        r = client.post(f"{OLLAMA_URL}/api/chat", json=payload)
        r.raise_for_status()
        data = r.json()
    text = data.get("message", {}).get("content", "")
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    stats = {
        "modelo": model,
        "segundos": round(time.time() - t0, 1),
        "tokens_entrada": data.get("prompt_eval_count"),
        "tokens_salida": data.get("eval_count"),
    }
    return text, stats


def _strip_fences(text: str) -> str:
    """Quita un bloque ``` envolvente si el modelo lo añadió."""
    m = re.match(r"^\s*```[\w+\-.]*\s*\n(.*?)\n```\s*$", text, flags=re.DOTALL)
    return m.group(1) if m else text


def _resolve(path: str) -> Path:
    p = Path(path).expanduser()
    if not p.is_absolute():
        p = Path.cwd() / p
    return p.resolve()


def _read(path: str) -> tuple[Path, str]:
    p = _resolve(path)
    if not p.is_file():
        raise FileNotFoundError(f"No existe el archivo: {p}")
    return p, p.read_text(encoding="utf-8", errors="replace")


def _read_many(paths: list[str]) -> tuple[str, list[str]]:
    """Concatena archivos hasta MAX_INPUT_CHARS. Devuelve (texto, avisos)."""
    parts, warnings, total = [], [], 0
    for path in paths:
        p, content = _read(path)
        block = f"### Archivo: {p.name} ({p})\n```\n{content}\n```\n"
        if total + len(block) > MAX_INPUT_CHARS:
            warnings.append(f"omitido por tamaño: {p}")
            continue
        parts.append(block)
        total += len(block)
    return "\n".join(parts), warnings


def _clip(text: str, limit: int = MAX_RETURN_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n…[recortado, {len(text) - limit} caracteres más]"


def _stats_line(stats: dict) -> str:
    return (f"[{stats['modelo']} · {stats['segundos']}s · "
            f"in {stats['tokens_entrada']} / out {stats['tokens_salida']} tokens locales]")


def _python_code_unchanged(before: str, after: str) -> tuple[bool, str]:
    """Comprueba que solo cambian docstrings/comentarios (compara el AST sin docstrings)."""
    def normalize(src: str) -> str:
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                body = node.body
                if body and isinstance(body[0], ast.Expr) and isinstance(
                        getattr(body[0], "value", None), ast.Constant) and isinstance(body[0].value.value, str):
                    node.body = body[1:] or [ast.Pass()]
        return ast.dump(tree, include_attributes=False)

    try:
        return normalize(before) == normalize(after), ""
    except SyntaxError as e:
        return False, f"el resultado no compila: {e}"


# ------------------------------------------------------------------- tools

@mcp.tool()
def local_estado() -> str:
    """Comprueba que Ollama responde y que el modelo local está descargado."""
    try:
        r = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=10)
        r.raise_for_status()
        names = [m["name"] for m in r.json().get("models", [])]
    except Exception as e:  # noqa: BLE001
        return f"Ollama NO disponible en {OLLAMA_URL}: {e}"
    def ok(m: str) -> str:
        return "disponible" if m in names else "NO descargado"
    return (f"Ollama OK. Por defecto '{MODEL}': {ok(MODEL)}. "
            f"Potente '{MODEL_BIG}': {ok(MODEL_BIG)}. Modelos: {names}")


@mcp.tool()
def local_documentar(ruta: str, idioma: str = "español", instrucciones: str = "", potente: bool = False) -> str:
    """Añade docstrings/comentarios a un archivo de código y lo SOBRESCRIBE en disco.

    No devuelve el contenido, solo un resumen y un aviso si cambió código.
    Úsalo en archivos versionados con git para poder revisar con `git diff`.
    """
    p, original = _read(ruta)
    if len(original) > MAX_DOC_FILE_CHARS:
        return (f"Archivo demasiado grande para el modelo local ({len(original)} caracteres, "
                f"máx {MAX_DOC_FILE_CHARS}). Divídelo o documenta otra parte.")
    system = (
        "Eres un asistente que documenta código. Devuelve el archivo COMPLETO con "
        "docstrings/comentarios de documentación añadidos o mejorados, siguiendo las "
        "convenciones del lenguaje (docstrings en Python, JSDoc en JS/TS, Javadoc, XML doc en C#, etc.). "
        "REGLAS: no cambies ni una línea de lógica, nombres, imports ni formato del código; "
        "no elimines comentarios existentes; no añadas explicaciones fuera del archivo; "
        "responde SOLO con el contenido del archivo, sin bloques ```."
    )
    user = (f"Idioma de la documentación: {idioma}.\n{instrucciones}\n\n"
            f"Archivo `{p.name}`:\n```\n{original}\n```")
    out, stats = _ollama_chat(system, user, potente=potente)
    out = _strip_fences(out)
    if not out.strip():
        return "El modelo local devolvió una respuesta vacía; no se modificó nada."
    if not out.endswith("\n") and original.endswith("\n"):
        out += "\n"

    warnings = []
    if p.suffix == ".py":
        same, err = _python_code_unchanged(original, out)
        if not same:
            return ("RECHAZADO: el modelo local alteró el código Python "
                    f"({err or 'el AST no coincide'}). No se modificó el archivo. {_stats_line(stats)}")

    orig_lines, new_lines = original.splitlines(), out.splitlines()
    removed = [line for line in difflib.ndiff(orig_lines, new_lines)
               if line.startswith("- ") and line[2:].strip()]
    added = sum(1 for line in difflib.ndiff(orig_lines, new_lines) if line.startswith("+ "))
    if p.suffix != ".py" and len(removed) > max(3, len(orig_lines) // 20):
        return (f"RECHAZADO: el modelo cambió/eliminó {len(removed)} líneas existentes, "
                f"sospechoso para una tarea de documentación. No se modificó el archivo. {_stats_line(stats)}")
    if removed:
        warnings.append(f"{len(removed)} línea(s) existentes modificadas; revisa con git diff")

    p.write_text(out, encoding="utf-8")
    msg = f"OK: {p} documentado (+{added} líneas)."
    if warnings:
        msg += " AVISO: " + "; ".join(warnings) + "."
    return f"{msg} {_stats_line(stats)}"


@mcp.tool()
def local_generar_doc(rutas: list[str], ruta_salida: str, tipo: str = "README",
                      instrucciones: str = "", idioma: str = "español", potente: bool = False) -> str:
    """Genera un documento Markdown (README, guía, API, CHANGELOG…) a partir de archivos
    fuente y lo ESCRIBE en `ruta_salida`. Devuelve solo un resumen (no el documento)."""
    corpus, warnings = _read_many(rutas)
    system = (f"Eres un redactor técnico. Escribe documentación de tipo {tipo} en Markdown, "
              f"en {idioma}, precisa y basada SOLO en el código proporcionado; no inventes "
              "funcionalidades. Responde únicamente con el documento.")
    user = f"{instrucciones}\n\nCódigo fuente:\n{corpus}"
    out, stats = _ollama_chat(system, user, temperature=0.3, potente=potente)
    out = _strip_fences(out)
    dest = _resolve(ruta_salida)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out.rstrip() + "\n", encoding="utf-8")
    headings = [line.strip() for line in out.splitlines() if line.startswith("#")][:12]
    msg = f"OK: escrito {dest} ({len(out.splitlines())} líneas). Secciones: {headings}"
    if warnings:
        msg += f" AVISOS: {warnings}"
    return f"{msg} {_stats_line(stats)}"


@mcp.tool()
def local_resumir(rutas: list[str], pregunta: str = "", max_palabras: int = 150, potente: bool = False) -> str:
    """Resume uno o varios archivos (código, logs, docs) o responde una pregunta sobre
    ellos, sin que Claude tenga que leerlos. Devuelve un texto breve."""
    corpus, warnings = _read_many(rutas)
    system = (f"Responde de forma concisa (máximo {max_palabras} palabras), en español, "
              "basándote solo en el contenido dado. Si algo no está en el contenido, dilo.")
    task = pregunta or "Resume qué contiene y qué hace, con los puntos más importantes."
    out, stats = _ollama_chat(system, f"{task}\n\n{corpus}", potente=potente)
    extra = f"\nAVISOS: {warnings}" if warnings else ""
    return f"{_clip(out)}{extra}\n{_stats_line(stats)}"


@mcp.tool()
def local_commit_msg(repo: str = ".", idioma: str = "español", potente: bool = False) -> str:
    """Propone un mensaje de commit (Conventional Commits) a partir de `git diff --staged`.
    Claude no necesita leer el diff."""
    cwd = _resolve(repo)
    diff = subprocess.run(["git", "diff", "--staged"], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stdout
    if not diff.strip():
        return "No hay cambios en staging (git add primero)."
    diff = diff[:MAX_INPUT_CHARS]
    system = (f"Escribe un mensaje de commit en {idioma} siguiendo Conventional Commits: "
              "una línea de título (máx 72 caracteres), línea en blanco y, si aporta, "
              "3-6 viñetas breves. Responde solo con el mensaje.")
    out, stats = _ollama_chat(system, diff, potente=potente)
    return f"{_strip_fences(out)}\n{_stats_line(stats)}"


@mcp.tool()
def local_tarea(instruccion: str, rutas_entrada: list[str] | None = None,
                ruta_salida: str = "", potente: bool = False) -> str:
    """Tarea genérica sencilla para el modelo local (traducir, reformatear, generar
    boilerplate, tests triviales, datos de ejemplo…). Si se da `ruta_salida` escribe el
    resultado ahí y devuelve solo un resumen; si no, devuelve el texto (recortado)."""
    corpus, warnings = _read_many(rutas_entrada or [])
    system = ("Eres un asistente de programación preciso. Cumple la instrucción exactamente. "
              "Si se pide un archivo, responde solo con su contenido, sin bloques ``` ni explicaciones.")
    user = instruccion + (f"\n\nEntrada:\n{corpus}" if corpus else "")
    out, stats = _ollama_chat(system, user, potente=potente)
    extra = f" AVISOS: {warnings}" if warnings else ""
    if ruta_salida:
        dest = _resolve(ruta_salida)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(_strip_fences(out).rstrip() + "\n", encoding="utf-8")
        return f"OK: escrito {dest} ({len(out.splitlines())} líneas).{extra} {_stats_line(stats)}"
    return f"{_clip(out)}{extra}\n{_stats_line(stats)}"


if __name__ == "__main__":
    mcp.run()
