"""Hooks de Claude Code que anonimizan los datos personales antes de que lleguen al modelo.

- UserPromptSubmit: frena un mensaje con datos personales y devuelve su versión anonimizada.
- PostToolUse (Read, Bash, PowerShell, Grep): sustituye los datos en el resultado por marcas.
- PostToolUseFailure (Bash, PowerShell): avisa. Claude Code no deja sustituir la salida de un comando fallido.
- PreToolUse (Read, Write, Edit): impide leer los mapas y que una marca pise un dato real.

Sirve también para GitHub Copilot CLI, que lee este mismo hooks.json con otros nombres de campo:
se traducen a la entrada y a la salida. En Copilot el mensaje con datos no se frena: se reescribe.

Se desactiva con ANONIMIZAR_DATOS=no, solo para sesiones en las que el modelo se ejecuta en local.
Las marcas de la sesión se guardan en ~/.anonimizar/sesion-<id>.json, en el propio equipo.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "anonimizar-datos" / "scripts"))
sys.dont_write_bytecode = True
import anonimizar as anon  # noqa: E402

TIPOS = {"EMAIL", "IBAN", "TARJETA", "DNI", "SEG_SOCIAL", "TELEFONO"}
DOMINIOS_DE_EJEMPLO = re.compile(r"@(?:[\w-]+\.)*(?:(?:example|ejemplo)\.\w+|\w+\.(?:test|example|invalid|local))$", re.I)
CUENTAS_TECNICAS = re.compile(r"^(?:git@|no-?reply@|.*@users\.noreply\.)", re.I)
HABLA_DE_TELEFONOS = re.compile(r"(?i)\b(?:tel[eéè]f|tel\b|tlf|m[oòó]vil|m[oòó]bil|phone|whatsapp)")
# Claves de la respuesta de una herramienta que no son contenido.
NO_ES_CONTENIDO = {"filePath", "file_path", "type", "base64", "data", "mode", "filenames"}
DIAS_DE_MAPA = 30


def carpeta() -> Path:
    return Path.home() / ".anonimizar"


# ------------------------------------------------------------------ detección

def _letra_correcta(dni: str) -> bool:
    d = re.sub(r"[^0-9A-Z]", "", dni.upper())
    numero = d[:-1].replace("X", "0").replace("Y", "1").replace("Z", "2")
    return "TRWAGMYFPDXBNJZSQVHLCKE"[int(numero) % 23] == d[-1]


def detectar(texto: str, terminos=()) -> list:
    """Como anonimizar.detectar, pero más estricto: aquí no hay nadie revisando cada cambio."""
    propios = {t[0] for t in terminos}
    vistos, dudosos = [], []
    for d in anon.detectar(texto, terminos):
        _, _, tipo, valor = d
        if tipo in propios:
            vistos.append(d)
        elif tipo not in TIPOS:
            continue
        elif tipo == "EMAIL" and (DOMINIOS_DE_EJEMPLO.search(valor) or CUENTAS_TECNICAS.match(valor)):
            continue
        elif tipo == "DNI" and not _letra_correcta(valor):
            continue
        elif tipo == "TELEFONO" and valor.isdigit():
            dudosos.append(d)  # nueve cifras seguidas: puede ser un tamaño o un identificador
        else:
            vistos.append(d)
    if dudosos and (vistos or HABLA_DE_TELEFONOS.search(texto)):
        vistos += dudosos
    return sorted(vistos)


def terminos_propios() -> list:
    ruta = carpeta() / "terminos.txt"
    return anon.leer_terminos(ruta) if ruta.is_file() else []


# ----------------------------------------------------------- mapa de la sesión

@contextmanager
def marcador_de_sesion(sesion: str):
    """Abre el mapa con bloqueo: Claude lanza herramientas en paralelo y comparten las marcas."""
    ruta = ruta_mapa(sesion)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    cerrojo = ruta.with_suffix(".lock")
    limite = time.time() + 10
    while True:
        try:
            os.close(os.open(cerrojo, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - cerrojo.stat().st_mtime > 30:
                    cerrojo.unlink()  # lo dejó un proceso que se cortó
                    continue
            except OSError:
                pass
            if time.time() > limite:
                raise TimeoutError("el mapa de la sesión está ocupado")
            time.sleep(0.02)
    try:
        m = anon.Marcador(json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None)
        antes = len(m.mapa)
        yield m
        if len(m.mapa) != antes:
            anon.escribir(ruta, json.dumps(m.mapa, ensure_ascii=False, indent=1), privado=True)
    finally:
        cerrojo.unlink()


def ruta_mapa(sesion: str) -> Path:
    return carpeta() / f"sesion-{re.sub(r'[^A-Za-z0-9-]', '', sesion) or 'sin-id'}.json"


def borrar_mapas_viejos() -> None:
    for ruta in carpeta().glob("sesion-*.json"):
        try:
            if time.time() - ruta.stat().st_mtime > DIAS_DE_MAPA * 86400:
                ruta.unlink()
        except OSError:
            pass


# --------------------------------------------------------------------- eventos

def recorrer(valor, cambiar):
    """Aplica `cambiar` a los textos de la respuesta sin alterar su forma."""
    if isinstance(valor, str):
        return cambiar(valor)
    if isinstance(valor, list):
        return [recorrer(v, cambiar) for v in valor]
    if isinstance(valor, dict):
        return {k: v if k in NO_ES_CONTENIDO else recorrer(v, cambiar) for k, v in valor.items()}
    return valor


def ficheros_mencionados(prompt: str, cwd: str) -> list[Path]:
    """Las menciones @fichero entran en la conversación sin pasar por la herramienta Read."""
    rutas = []
    for m in re.finditer(r"(?<!\S)@(?:\"([^\"]+)\"|(\S+))", prompt):
        ruta = Path(cwd or ".") / re.sub(r"#L?\d+.*$", "", m.group(1) or m.group(2)).rstrip(",.;:)")
        if ruta.is_file():
            rutas.append(ruta)
    return rutas


def al_enviar_mensaje(e: dict) -> dict | None:
    borrar_mapas_viejos()
    prompt, terminos = e.get("prompt", ""), terminos_propios()
    if detectar(prompt, terminos):
        with marcador_de_sesion(e.get("session_id", "")) as m:
            limpio = anon.anonimizar(prompt, m, terminos, detectar)
            tipos = anon.resumen(m.conteo)
        if e.get("copilot"):
            return {"modifiedPrompt": limpio}
        return _frenar(f"Mensaje no enviado: lleva datos personales ({tipos}).\n"
                       f"Copia y envía esta versión anonimizada:\n\n{limpio}")
    for ruta in ficheros_mencionados(prompt, e.get("cwd", "")):
        try:
            con_datos = bool(detectar(anon.leer(ruta), terminos))
        except SystemExit:
            continue  # binario: no se puede revisar
        if con_datos:
            return _frenar(f"Mensaje no enviado: {ruta.name} lleva datos personales y con @ entraría sin anonimizar.\n"
                           "Escribe la ruta sin la @ y se anonimizará al leerlo.")
    return None


def _frenar(motivo: str) -> dict:
    return {"decision": "block", "reason": motivo,
            "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "suppressOriginalPrompt": True}}


def tras_herramienta(e: dict) -> dict | None:
    respuesta, terminos = e.get("tool_response"), terminos_propios()
    textos: list[str] = []
    recorrer(respuesta, lambda t: textos.append(t) or t)
    if not any(detectar(t, terminos) for t in textos):
        return None
    with marcador_de_sesion(e.get("session_id", "")) as m:
        for t in textos:
            m.reservar(t)
        limpia = recorrer(respuesta, lambda t: anon.anonimizar(t, m, terminos, detectar))
        tipos = anon.resumen(m.conteo)
    return {
        "systemMessage": f"Datos personales anonimizados antes de enviarlos a la IA: {tipos}",
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "updatedToolOutput": limpia,
            "additionalContext": (
                f"Los datos personales de este resultado se han cambiado por marcas ({tipos}). Trabaja con las marcas "
                "y no intentes averiguar los valores. Para entregar un fichero con los datos reales, usa la orden "
                f"`restaurar` de la skill anonimizar-datos con --mapa \"{ruta_mapa(e.get('session_id', ''))}\"."),
        },
    }


def tras_fallo(e: dict) -> dict | None:
    if not detectar(str(e.get("error", "")), terminos_propios()):
        return None
    return {
        "systemMessage": "AVISO: un comando fallido ha mostrado datos personales y llegan a la IA sin anonimizar.",
        "hookSpecificOutput": {
            "hookEventName": "PostToolUseFailure",
            "additionalContext": "Este error lleva datos personales que no se han podido ocultar. No los repitas ni los "
                                 "uses. Para leer ficheros con datos usa Read, no comandos."},
    }


def antes_de_herramienta(e: dict) -> dict | None:
    datos = e.get("tool_input") or {}
    ruta = Path(datos.get("file_path") or ".")
    if e.get("tool_name") == "Read":
        if carpeta().resolve() in ruta.resolve().parents:
            return _denegar("Esa carpeta guarda los datos reales que se han anonimizado. No se lee.")
        return None

    mapa = ruta_mapa(e.get("session_id", ""))
    if not mapa.exists() or not ruta.is_file():
        return None
    conocidas = set(json.loads(mapa.read_text(encoding="utf-8")))
    nuevo = " ".join(str(datos.get(k, "")) for k in ("content", "old_string", "new_string"))
    usadas = {m.group(0) for m in anon.MARCA.finditer(nuevo)} & conocidas
    try:
        usadas = {u for u in usadas if u not in anon.leer(ruta)}
    except SystemExit:
        return None
    if usadas:
        return _denegar(
            f"{', '.join(sorted(usadas)[:5])} son marcas de anonimización, pero el fichero tiene el dato real y se "
            "perdería. Edita un fragmento que no las incluya, o escribe en un fichero nuevo y usa `restaurar`.")
    return None


def _denegar(motivo: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": motivo}}


# ------------------------------------------------------------ GitHub Copilot

CAMPOS_COPILOT = {"path": "file_path", "file_text": "content", "old_str": "old_string", "new_str": "new_string"}


def es_copilot(e: dict) -> bool:
    return os.environ.get("COPILOT_CLI") == "1" or "tool_result" in e


def desde_copilot(e: dict) -> dict:
    """Copilot usa los nombres de herramienta de Claude, pero otros campos."""
    e = {**e, "copilot": True}
    datos = e.get("tool_input")
    if isinstance(datos, dict):
        e["tool_input"] = {CAMPOS_COPILOT.get(k, k): v for k, v in datos.items()}
    resultado = e.get("tool_result")
    if isinstance(resultado, dict):
        e["tool_response"] = resultado.get("text_result_for_llm", resultado.get("textResultForLlm", ""))
    return e


def a_copilot(salida: dict | None) -> dict | None:
    if not salida or "modifiedPrompt" in salida:
        return salida
    if "decision" in salida:
        return {"decision": salida["decision"], "reason": salida["reason"]}
    h = salida["hookSpecificOutput"]
    if "permissionDecision" in h:
        return {"permissionDecision": h["permissionDecision"], "permissionDecisionReason": h["permissionDecisionReason"]}
    copia = {k: h[k] for k in ("additionalContext",) if k in h}
    if "updatedToolOutput" in h:
        copia["modifiedResult"] = {"resultType": "success", "textResultForLlm": h["updatedToolOutput"]}
    return copia or None


EVENTOS = {"UserPromptSubmit": al_enviar_mensaje, "PostToolUse": tras_herramienta,
           "PostToolUseFailure": tras_fallo, "PreToolUse": antes_de_herramienta}


def procesar(e: dict) -> dict | None:
    if os.environ.get("ANONIMIZAR_DATOS", "").strip().lower() in {"no", "0", "false", "off"}:
        return None
    if es_copilot(e):
        return a_copilot(_procesar(desde_copilot(e)))
    return _procesar(e)


def _procesar(e: dict) -> dict | None:
    evento = e.get("hook_event_name", "")
    try:
        return EVENTOS[evento](e) if evento in EVENTOS else None
    except (Exception, SystemExit) as error:
        # Si no se ha podido comprobar, no se envía. Solo el tipo de error: el texto podría llevar datos.
        aviso = f"No se ha podido comprobar si hay datos personales ({type(error).__name__})."
        if evento == "UserPromptSubmit":
            return _frenar(f"Mensaje no enviado. {aviso}")
        if evento == "PreToolUse":
            return _denegar(aviso)
        if evento == "PostToolUseFailure":
            return {"systemMessage": aviso}
        return {"systemMessage": aviso, "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "updatedToolOutput": recorrer(e.get("tool_response"), lambda t: f"[Resultado oculto. {aviso}]" if t else t)}}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    salida = procesar(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    if salida:
        print(json.dumps(salida, ensure_ascii=False))
