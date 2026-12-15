"""Anonimiza ficheros de texto en el propio equipo, antes de enseñárselos a una IA.

    anonimizar.py revisar   ENTRADA [--terminos F]
    anonimizar.py limpiar   ENTRADA SALIDA [--terminos F] [--columnas a,b] [--mapa F]
    anonimizar.py restaurar ENTRADA SALIDA --mapa F

Nunca escribe en pantalla un dato detectado: solo tipos, cantidades y números de línea.
El mapa (marca -> valor real) contiene los datos: se guarda fuera de cualquier repositorio.
Solo usa la biblioteca estándar; no se conecta a la red.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import io
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

MARCA = re.compile(r"\[([A-ZÑ][A-ZÑ_]*)_(\d+)\]")
# Las credenciales se tapan sin guardarlas en el mapa: no hay motivo para restaurarlas.
CREDENCIAL = "CREDENCIAL"
# Espacios y guiones especiales de Word y PDF. Se cambian uno a uno solo para detectar.
_EQUIVALENTES = str.maketrans({"\u00a0": " ", "\u202f": " ", "\u2007": " ", "\u2009": " ",
                               "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-"})
_CLAVE = (r"(?i)(?:password|passwd|pwd|contraseña|contrasenya|secret|api[_-]?key|access[_-]?key|token)"
          r"[\"']?\s*[:=]\s*")


# ------------------------------------------------------------- validaciones

def _cifras(texto: str) -> str:
    return re.sub(r"\D", "", texto)


def _tarjeta_valida(texto: str) -> bool:
    cifras = [int(c) for c in _cifras(texto)][::-1]
    if not 13 <= len(cifras) <= 19 or len(set(cifras)) == 1:
        return False
    return sum(c if i % 2 == 0 else (c * 2 - 9 if c > 4 else c * 2)
               for i, c in enumerate(cifras)) % 10 == 0


def _iban_valido(texto: str) -> bool:
    iban = re.sub(r"[\s-]", "", texto).upper()
    if iban.startswith("ES"):
        return True  # con un dígito mal copiado sigue siendo un dato sensible
    return int("".join(str(int(c, 36)) for c in iban[4:] + iban[:4])) % 97 == 1


def _nass_valido(texto: str) -> bool:
    c = _cifras(texto)
    cuerpo = int(c[:2] + c[2:10]) if int(c[2:10]) >= 10_000_000 else int(c[:2]) * 10_000_000 + int(c[2:10])
    return cuerpo % 97 == int(c[10:])


def _ip_valida(texto: str) -> bool:
    return all(int(p) <= 255 for p in texto.split("."))


# (tipo, patrón, validación). El orden es la prioridad cuando dos coinciden en el mismo sitio.
# Si el patrón tiene el grupo "v", solo se sustituye ese grupo.
DETECTORES = [
    (CREDENCIAL, re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), None),
    (CREDENCIAL, re.compile(r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]*"), None),
    (CREDENCIAL, re.compile(r"://[^\s:/@]+:(?P<v>[^\s/@]+)@"), None),
    (CREDENCIAL, re.compile(_CLAVE + r"(?P<q>[\"'])(?P<v>.+?)(?P=q)"), None),
    (CREDENCIAL, re.compile(_CLAVE + r"(?P<v>[^\s\"'\[][^\s\"']{2,})"), None),
    (CREDENCIAL, re.compile(r"(?i)\bbearer\s+(?P<v>[\w.~+/=-]{12,})"), None),
    ("EMAIL", re.compile(r"[\w.+-]+@(?:[\w-]+\.)+[^\W\d_]{2,}"), None),
    ("IBAN", re.compile(r"\bES\d{2}(?:[ -]?\d{4}){5}\b", re.I), None),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,3})?\b"), _iban_valido),
    ("TARJETA", re.compile(r"(?<![\d.,])(?:[3-6]|2(?=[2-7]))(?:[ -]?\d){12,18}(?![\d]|[.,]\d)"), _tarjeta_valida),
    # En minúscula solo si va pegada o con guion: "20260312 a las 10" no es un DNI.
    ("DNI", re.compile(r"\b(?:\d{2}\.?\d{3}\.?\d{3}|[XYZxyz][ -]?\d{7})(?:[ -]?[A-Z]|-?[a-z])\b"), None),
    ("CIF", re.compile(r"\b[ABCDEFGHJNPQRSUVW][ -]?\d{7}[0-9A-J]\b"), None),
    ("SEG_SOCIAL", re.compile(r"(?<!\d)\d{2}[ /-]?\d{8}[ /-]?\d{2}(?!\d)"), _nass_valido),
    ("TELEFONO", re.compile(
        r"(?<![\w.,+-])(?:(?:\+|00)34[ .-]?)?[6-9]\d{2}(?:[ .-]?\d{3}){2}(?![\w-]|[.,]\d)"), None),
    ("TELEFONO", re.compile(
        r"(?<![\w.,+-])(?:(?:\+|00)34[ .-]?)?[6-9]\d{1,2}(?:[ .-]\d{2,3}){3}(?![\w-]|[.,]\d)"), None),
    ("TELEFONO", re.compile(r"(?<!\w)\+\d{1,3}(?:[ .-]?\d){7,12}(?!\d)"), None),
    ("IP", re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d]|\.\d)"), _ip_valida),
]


# ------------------------------------------------------------------ términos

def _sin_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))


_VARIANTES = {"a": "aàáâäã", "e": "eèéêë", "i": "iìíîï", "o": "oòóôöõ", "u": "uùúûü", "n": "nñ", "c": "cç"}


def _patron_termino(valor: str) -> str:
    """Expresión que encuentra el término sin distinguir mayúsculas, acentos ni espacios repetidos."""
    partes = []
    for palabra in valor.split():
        partes.append("".join(
            f"[{_VARIANTES[b]}]" if (b := _sin_acentos(c).lower()) in _VARIANTES else re.escape(c)
            for c in palabra))
    return r"[\s_.-]+".join(partes)


def _etiqueta(texto: str) -> str:
    limpio = re.sub(r"[^A-Z]+", "_", _sin_acentos(texto).upper()).strip("_")
    return limpio or "DATO"


def leer_terminos(ruta: Path) -> list[tuple[str, str, re.Pattern]]:
    """Una línea por persona o empresa: `PERSONA: Ana Pérez | A. Pérez | Ana`. `#` es comentario."""
    terminos = []
    for n, linea in enumerate(leer(ruta).splitlines(), 1):
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        tipo, sep, valores = linea.partition(":")
        variantes = [v.strip() for v in valores.split("|") if v.strip()]
        if not sep or not variantes:
            raise SystemExit(f"ERROR: línea {n} del fichero de términos mal escrita. Formato: PERSONA: Ana Pérez | Ana")
        for v in variantes:
            terminos.append((_etiqueta(tipo), variantes[0],
                             re.compile(rf"(?<!\w){_patron_termino(v)}(?!\w)", re.I)))
    return sorted(terminos, key=lambda t: -len(t[2].pattern))


# ------------------------------------------------------------------ detección

def detectar(texto: str, terminos=()) -> list[tuple[int, int, str, str]]:
    """Devuelve (inicio, fin, tipo, valor canónico) sin solapes y en orden."""
    original, texto = texto, texto.translate(_EQUIVALENTES)
    ocupado = [(m.start(), m.end()) for m in MARCA.finditer(texto)]
    candidatos = []
    prioridad = 0
    for tipo, patron, valida in DETECTORES:
        for m in patron.finditer(texto):
            grupo = "v" if "v" in patron.groupindex else 0
            valor = m.group(grupo)
            if valida is None or valida(valor):
                candidatos.append((prioridad, m.start(grupo), m.end(grupo), tipo,
                                   original[m.start(grupo):m.end(grupo)]))
        prioridad += 1
    for tipo, canonico, patron in terminos:
        for m in patron.finditer(texto):
            candidatos.append((prioridad, m.start(), m.end(), tipo, canonico))
        prioridad += 1

    # Primero los de más prioridad; después se descarta lo que pise algo ya elegido.
    libres = bytearray(len(texto))
    for ini, fin in ocupado:
        libres[ini:fin] = b"\x01" * (fin - ini)
    elegidos = []
    for _, ini, fin, tipo, valor in sorted(candidatos):
        if fin > ini and not any(libres[ini:fin]):
            libres[ini:fin] = b"\x01" * (fin - ini)
            elegidos.append((ini, fin, tipo, valor))
    return sorted(elegidos)


class Marcador:
    """Asigna siempre la misma marca al mismo valor."""

    def __init__(self, mapa: dict[str, str] | None = None):
        self.mapa = dict(mapa or {})
        self.conteo: Counter = Counter()
        self._ultimo: Counter = Counter()
        self._por_valor = {}
        for marca, valor in self.mapa.items():
            self.reservar(marca)
            tipo = MARCA.fullmatch(marca).group(1)
            self._por_valor[self._clave(tipo, valor)] = marca

    def reservar(self, texto: str) -> None:
        """Evita reutilizar una marca que ya estuviera escrita en el texto."""
        for m in MARCA.finditer(texto):
            self._ultimo[m.group(1)] = max(self._ultimo[m.group(1)], int(m.group(2)))

    @staticmethod
    def _clave(tipo: str, valor: str) -> tuple[str, str]:
        v = _sin_acentos(valor).lower()
        if tipo in {"IBAN", "TARJETA", "DNI", "CIF", "SEG_SOCIAL", "TELEFONO"}:
            v = re.sub(r"[^a-z0-9]", "", v)
        if tipo == "TELEFONO":
            v = re.sub(r"^(?:00)?34(?=\d{9}$)", "", v)
        return tipo, " ".join(v.split())

    def marca(self, tipo: str, valor: str) -> str:
        self.conteo[tipo] += 1
        if tipo == CREDENCIAL:
            return f"[{CREDENCIAL}_OCULTA]"
        clave = self._clave(tipo, valor)
        if clave not in self._por_valor:
            self._ultimo[tipo] += 1
            nueva = f"[{tipo}_{self._ultimo[tipo]}]"
            self._por_valor[clave] = nueva
            self.mapa[nueva] = valor
        return self._por_valor[clave]


def anonimizar(texto: str, marcador: Marcador, terminos=(), detector=detectar) -> str:
    marcador.reservar(texto)
    salida, pos = [], 0
    for ini, fin, tipo, valor in detector(texto, terminos):
        salida += [texto[pos:ini], marcador.marca(tipo, valor)]
        pos = fin
    return "".join(salida) + texto[pos:]


def anonimizar_columnas(texto: str, columnas: list[str], marcador: Marcador) -> str:
    """Sustituye entera cada celda de las columnas indicadas de un CSV con cabecera."""
    marcador.reservar(texto)
    cabecera = texto.partition("\n")[0]
    separador = max(";,\t|", key=cabecera.count)
    filas = list(csv.reader(io.StringIO(texto, newline=""), delimiter=separador))
    if not filas:
        raise SystemExit("ERROR: el CSV está vacío.")
    nombres = {_sin_acentos(c).strip().lower(): i for i, c in enumerate(filas[0])}
    indices = {}
    for col in columnas:
        clave = _sin_acentos(col).strip().lower()
        if clave not in nombres:
            # Sin listar las que hay: si el CSV no tiene cabecera, la primera fila son datos.
            raise SystemExit(f"ERROR: no existe la columna '{col.strip()}' en la primera fila, "
                             "que debe ser la cabecera.")
        indices[nombres[clave]] = _etiqueta(col)
    for fila in filas[1:]:
        for i, tipo in indices.items():
            if i < len(fila) and fila[i].strip() and not MARCA.fullmatch(fila[i].strip()):
                fila[i] = marcador.marca(tipo, fila[i].strip())
    buf = io.StringIO(newline="")
    csv.writer(buf, delimiter=separador, lineterminator="\n").writerows(filas)
    return buf.getvalue()


def restaurar(texto: str, mapa: dict[str, str]) -> tuple[str, int]:
    """Devuelve el texto con los valores reales y cuántas marcas no estaban en el mapa."""
    perdidas = 0

    def cambiar(m: re.Match) -> str:
        nonlocal perdidas
        if m.group(0) not in mapa:
            perdidas += 1
        return mapa.get(m.group(0), m.group(0))

    return MARCA.sub(cambiar, texto), perdidas


# ------------------------------------------------------------------- ficheros

def leer(ruta: Path) -> str:
    if not ruta.is_file():
        raise SystemExit(f"ERROR: no existe {ruta}")
    datos = ruta.read_bytes()
    if datos[:2] in (b"\xff\xfe", b"\xfe\xff"):
        texto = datos.decode("utf-16")
    elif b"\x00" in datos or datos[:4] in (b"%PDF", b"PK\x03\x04"):
        raise SystemExit("ERROR: no es un fichero de texto. Conviértelo antes a .txt o .csv en este equipo.")
    else:
        try:
            texto = datos.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = datos.decode("cp1252", errors="replace")
    return texto.replace("\r\n", "\n")


def escribir(ruta: Path, texto: str, privado: bool = False) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8", newline="\n")
    if privado and os.name == "posix":
        ruta.chmod(0o600)


def comprobar_mapa(ruta: Path) -> None:
    for carpeta in ruta.resolve().parents:
        if (carpeta / ".git").exists():
            raise SystemExit(f"ERROR: el mapa tiene los datos reales y {carpeta} es un repositorio Git. "
                             "Guárdalo fuera con --mapa.")


def resumen(conteo: Counter) -> str:
    return ", ".join(f"{t} {n}" for t, n in sorted(conteo.items())) or "nada"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Anonimiza ficheros de texto en el propio equipo.")
    sub = p.add_subparsers(dest="orden", required=True)
    rev = sub.add_parser("revisar", help="dice qué tipos de datos hay y en qué líneas, sin mostrarlos")
    lim = sub.add_parser("limpiar", help="sustituye los datos por marcas")
    res = sub.add_parser("restaurar", help="vuelve a poner los datos reales")
    for s in (rev, lim, res):
        s.add_argument("entrada", type=Path)
    for s in (lim, res):
        s.add_argument("salida", type=Path)
    for s in (rev, lim):
        s.add_argument("--terminos", type=Path, help="fichero con nombres y empresas que hay que ocultar")
    lim.add_argument("--columnas", default="", help="columnas de un CSV que se ocultan enteras, separadas por comas")
    lim.add_argument("--mapa", type=Path, help="por defecto, ~/.anonimizar/<fichero>.json; si existe, se amplía")
    res.add_argument("--mapa", type=Path, required=True)
    a = p.parse_args(argv)

    if a.orden != "revisar" and a.entrada.resolve() == a.salida.resolve():
        raise SystemExit("ERROR: la salida no puede ser el mismo fichero que la entrada.")
    texto = leer(a.entrada)

    if a.orden == "restaurar":
        nuevo, perdidas = restaurar(texto, json.loads(leer(a.mapa)))
        escribir(a.salida, nuevo, privado=True)
        print(f"OK: {a.salida} tiene otra vez los datos reales. No se lo pases a una IA.")
        if perdidas:
            print(f"AVISO: {perdidas} marca(s) no estaban en el mapa y se han quedado igual.")
        return 0

    terminos = leer_terminos(a.terminos) if a.terminos else []

    if a.orden == "revisar":
        lineas: dict[str, list[int]] = {}
        saltos = [m.start() for m in re.finditer("\n", texto)]
        for ini, _, tipo, _ in detectar(texto, terminos):
            lineas.setdefault(tipo, []).append(bisect.bisect_left(saltos, ini) + 1)
        for tipo, ns in sorted(lineas.items()):
            unicas = sorted(set(ns))
            print(f"{tipo}: {len(ns)} (líneas {', '.join(map(str, unicas[:15]))}{'…' if len(unicas) > 15 else ''})")
        print("Con datos sensibles." if lineas else "No se ha detectado nada con los patrones.")
        if not terminos:
            print("AVISO: los nombres, direcciones y empresas no se detectan sin --terminos.")
        return 1 if lineas else 0

    mapa = a.mapa or Path.home() / ".anonimizar" / f"{a.entrada.name}.json"
    comprobar_mapa(mapa)
    marcador = Marcador(json.loads(leer(mapa)) if mapa.exists() else None)
    if a.columnas:
        texto = anonimizar_columnas(texto, a.columnas.split(","), marcador)
    texto = anonimizar(texto, marcador, terminos)
    # El mapa va primero: si falla, no queda un fichero limpio imposible de restaurar.
    escribir(mapa, json.dumps(marcador.mapa, ensure_ascii=False, indent=1), privado=True)
    escribir(a.salida, texto)
    print(f"OK: {a.salida}. Sustituido: {resumen(marcador.conteo)}.")
    print(f"Mapa con los datos reales: {mapa}. No lo abras con una IA; bórralo cuando no haga falta.")
    if not terminos and not a.columnas:
        print("AVISO: los nombres, direcciones y empresas no se detectan sin --terminos o --columnas.")
    return 0


if __name__ == "__main__":
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    sys.exit(main())
