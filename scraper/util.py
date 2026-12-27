"""Utilidades genéricas: normalización de texto, fechas y similitud."""
from __future__ import annotations

import datetime as dt
import difflib
import functools
import hashlib
import html
import re
import unicodedata

from dateutil import parser as dparser

try:        # N9.81-E3: rapidfuzz (en requirements.txt) es ~36 veces más rápido; sin él se usa difflib (misma API)
    from rapidfuzz import fuzz as _fuzz
except ImportError:                                  # pragma: no cover
    _fuzz = None

def limpiar(valor: str | None) -> str | None:
    """Quita marcas internas, entidades y espacios sobrantes."""
    if valor is None:
        return None
    v = html.unescape(valor)
    v = re.sub(r"⟦[^⟧]*⟧|⟪[^⟫]*⟫", " ", v)
    v = v.replace("«", " ").replace("»", " ").replace("**", " ")
    v = v.replace("\xa0", " ").replace("​", "")
    v = re.sub(r"\s+", " ", v).strip()
    v = v.strip(" -–—|:,;\"'“”‘’")
    return v or None


def sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


CALIFICADORES = re.compile(
    r"\s*[\(\[][^\)\]]*(edition|version|deluxe|remaster|expanded|bonus|vinyl|cd|lp|digital|explicit|"
    r"signed|exclusive|pre-?order|colou?r)[^\)\]]*[\)\]]",
    re.I,
)


@functools.lru_cache(maxsize=1 << 18)          # montar la web la pide 1,1 millones de veces para unos pocos cientos de miles de nombres
def normalizar(s: str | None) -> str:
    """Clave de comparación: minúsculas, sin acentos, sin artículos ni signos."""
    if not s:
        return ""
    s = limpiar(s) or ""
    s = CALIFICADORES.sub("", s)
    s = sin_acentos(s).lower()
    s = s.replace("&", " and ").replace("+", " and ")
    s = re.sub(r"['’`]", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"^(the|a|an) ", "", s.strip())
    return re.sub(r"\s+", " ", s).strip()


def sin_la_edicion(titulo: str | None, otros) -> str | None:
    """El título normal del disco si alguna de sus lecturas lo da: el catálogo de Deezer trae la «(Deluxe)» que salió a la vez, su título tapaba al del disco y
    la regla de reediciones lo echaba (27-dic: «OCMS XMAS», «Perfect Strangers», «American Palm»)."""
    if not titulo or not CALIFICADORES.search(titulo):
        return titulo
    return next((t for t in otros if t and not CALIFICADORES.search(t) and normalizar(t) == normalizar(titulo)), titulo)


ABREVIATURAS = {"pt": "part", "pts": "parts", "vol": "volume", "vols": "volumes"}


def canon(t: str | None, equivalentes: dict | None = None) -> str:
    """Título normalizado y sin abreviaturas ("Pt. III" = "Part III", "Vol. 2" = "Volume 2").
    'equivalentes' (config) iguala grafías especiales: "ei8ht" = "eight". El número de una parte, volumen o acto, o el del final, en cifras:
    "Part I" = "Part 1", "Volume Two" = "Volume 2", "Month of May I" = "Month of May 1"."""
    p = [ABREVIATURAS.get(x, x) for x in normalizar(t).split()]
    p = [CIFRAS[x] if x in CIFRAS and i and (p[i - 1] in ("volume", "part", "chapter", "act", "book") or i == len(p) - 1) else x for i, x in enumerate(p)]
    n = " ".join(p)
    return (equivalentes or {}).get(n, n)


CIFRAS = {x: str(n) for v in ("i ii iii iv v vi vii viii ix x xi xii xiii xiv xv", "one two three four five six seven eight nine ten") for n, x in enumerate(v.split(), 1)}
ROMANOS = {k: v for k, v in CIFRAS.items() if len(k) > 1 and set(k) <= set("ivx")}


def mismos_numeros(a: str | None, b: str | None) -> bool:
    """¿Llevan los dos títulos los mismos números? «Volume II» y «Vol. 2», sí; «Volume I» y «Volume II», no, y por letras se parecen un 98 % (N9.672: el
    volumen equivocado de Deezer, Discogs, Bandcamp y MusicBrainz). Un año que solo pone uno de los dos («Live (2025)») no cuenta."""
    x, y = ({ROMANOS.get(p, p).lstrip("0") or "0" for p in canon(t).split() if ROMANOS.get(p, p).isdigit()} for t in (a, b))
    ax, ay = ({n for n in s if re.fullmatch(r"(19|20)\d\d", n)} for s in (x, y))
    return x == y if ax and ay else x - ax == y - ay


def dias_escalonados(base: int, dispersion: int, clave_: str) -> int:
    """Caducidad `base` + una dispersión FIJA por clave (0..`dispersion` días, hash estable: no cambia entre ejecuciones ni
    máquinas). Así lo que se guardó el mismo día no caduca todo a la vez (A10/R3/C1). Con dispersion 0 devuelve `base`."""
    if dispersion <= 0:
        return base
    h = int.from_bytes(hashlib.md5(clave_.encode("utf-8")).digest()[:4], "big")
    return base + h % (dispersion + 1)


def clave(artista: str | None, titulo: str | None) -> str:
    return f"{normalizar(artista)}|{normalizar(titulo)}"


LETRAS = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe", "ł": "l", "Ł": "L", "ß": "ss", "ð": "d", "Ð": "D", "đ": "d", "Đ": "D", "þ": "th", "Þ": "Th", "ı": "i"})


def similitud(a: str | None, b: str | None) -> float:
    # estas letras no se separan en letra y acento: «MØL» quedaba en «m l» y no se parecía a «MOL». Solo al comparar: en `normalizar` cambiarían los identificadores
    na, nb = (normalizar(t if not t or t.isascii() else t.translate(LETRAS)) for t in (a, b))
    if not na and not nb and a and b:            # los dos sin letras latinas («新しい日々»): se comparan tal cual
        na, nb = a.casefold().strip(), b.casefold().strip()
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    return _ratio(na, nb)


def _ratio(na: str, nb: str) -> float:
    """Parecido 0..1 entre dos textos ya normalizados. Medido el 14-dic sobre 27.268 pares reales (títulos y artistas
    de candidatos.json, mismo primer término): rapidfuzz 0,015 s frente a difflib 0,54 s; mismas decisiones con umbral
    0,85/0,86/0,90 (0 cambios) y 15 cambios (0,06 %) con 0,75."""
    if _fuzz is not None:
        return _fuzz.ratio(na, nb) / 100.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


MESES = "january|february|march|april|may|june|july|august|september|october|november|december"


def parse_fecha(texto: str | None, hoy: dt.date, dia_primero: bool = False) -> dt.date | None:
    """Convierte textos como 'November 13, 2026', 'September 11th', '07/24/2026',
    '9-14' o fechas RSS en una fecha. Si falta el año, se elige el más cercano a hoy."""
    if not texto:
        return None
    t = limpiar(texto) or ""
    t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", t, flags=re.I)
    t = re.sub(r"\bSept\b", "Sep", t, flags=re.I)
    t = re.sub(r"\(.*?\)", "", t).strip()
    if not t:
        return None
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})", t)
    if m:  # mes-día sin año
        a, b = int(m.group(1)), int(m.group(2))
        mes, dia = (b, a) if dia_primero else (a, b)
        return _anio_cercano(mes, dia, hoy)
    tiene_anio = bool(re.search(r"\b(19|20)\d{2}\b", t))
    try:
        base = dt.datetime(hoy.year, 1, 1)
        d = dparser.parse(t, default=base, dayfirst=dia_primero, fuzzy=True).date()
    except (ValueError, OverflowError):
        return None
    if not tiene_anio:
        return _anio_cercano(d.month, d.day, hoy)
    return d


def _anio_cercano(mes: int, dia: int, hoy: dt.date) -> dt.date | None:
    opciones = []
    for y in (hoy.year - 1, hoy.year, hoy.year + 1):
        try:
            opciones.append(dt.date(y, mes, dia))
        except ValueError:
            pass
    if not opciones:
        return None
    return min(opciones, key=lambda d: abs((d - hoy).days))


def restar_meses(d: dt.date, meses: int) -> dt.date:
    y, m = d.year, d.month - meses
    while m <= 0:
        m += 12
        y -= 1
    while m > 12:
        m -= 12
        y += 1
    dia = min(d.day, [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1])
    return dt.date(y, m, dia)


def clave_nombre(texto: str | None) -> str:
    """Clave para comparar nombres escritos de formas distintas: sin acentos, signos, "&", "and" ni "the".
    "Neil Young & The Chrome Hearts" = "Neil Young and Chrome Hearts" = "neil-young-and-the-chrome-hearts";
    "Echo & the Bunnymen" = "Echo and the Bunnymen" = "echo-the-bunnymen"."""
    n = normalizar((texto or "").replace("&", " ").replace("-", " "))
    sin = re.sub(r"[^a-z0-9]", "", re.sub(r"\b(and|the)\b", " ", n))
    return sin or re.sub(r"[^a-z0-9]", "", n)          # "The The" no se queda vacío


def de_una_lista(d: dict) -> bool:
    """¿Sale el disco en una lista de lo mejor del año? A esos no se les pide que sean de nuestros géneros ni en inglés (N9.665, mensajes 597 y 631)."""
    return bool(d.get("listas_anuales")) or any(isinstance(x, dict) and x.get("rol") == "lista_anual" for x in d.get("fuentes") or [])


def fraccion_no_latina(texto: str) -> float:
    """Parte de las letras del texto que no son latinas (japonés, cirílico, griego, coreano, árabe…)."""
    letras = [c for c in unicodedata.normalize("NFKC", texto) if c.isalpha()]        # NFKC: las letras de adorno (𝒞𝑅𝒯, Ａ) son latinas
    if not letras:
        return 0.0
    return sum(1 for c in letras if not unicodedata.name(c, "LATIN").startswith(("LATIN", "FULLWIDTH LATIN"))) / len(letras)
