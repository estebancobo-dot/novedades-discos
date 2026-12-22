"""N9.102-4.9: `data/buscar/<clave>.json`, el buscador sin bajar los años enteros (1,5 MB).

La clave de una palabra son sus primeras `letras` letras (o la palabra entera si es más corta); cada fichero lleva los discos, en el formato del índice, que
tienen una palabra así en el artista, el título o el sello. La web pide solo el de la palabra más larga de lo buscado. Las claves tan corrientes que su fichero
pesaría casi como los años («the», «records») no se escriben: van en `sin` y, si no hay otra palabra, la web baja los años como antes."""
from __future__ import annotations

import json
import os
import re
import unicodedata

from .comun import _carpeta_nueva

PALABRA = re.compile(r"[^\W_]+")


def norma(texto: str | None) -> str:
    """Igual que `norm` de site/js/01-base.js: sin tildes, en minúsculas y con los guiones y apóstrofos del teclado (N9.534)."""
    s = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", texto or ""))
    return re.sub("[\u2019`]", "'", re.sub("[\u2010-\u2015\u2212\ufe58\ufe63\uff0d]", "-", s)).lower()


def claves(disco: dict, letras: int) -> set[str]:
    texto = norma(f'{disco["artista"]} {disco["titulo"]} {disco.get("sello") or ""}')
    return {p[:letras] for p in PALABRA.findall(texto) if re.fullmatch("[a-z0-9]+", p[:letras])}


def ficheros_buscar(base: str, indice: list[dict], cfg: dict | None = None) -> dict:
    """Escribe los ficheros y devuelve lo que necesita la web: {"letras": n, "sin": [claves no escritas]}."""
    cfg = cfg or {}
    letras, maximo = int(cfg.get("letras", 3)), int(cfg.get("trozo_max", 1000))
    trozos: dict[str, list[dict]] = {}
    for d in indice:
        for c in claves(d, letras):
            trozos.setdefault(c, []).append(d)
    carpeta = _carpeta_nueva(base, "data/buscar")
    sin = sorted(c for c, ds in trozos.items() if len(ds) > maximo)
    for c, ds in trozos.items():
        if len(ds) <= maximo:
            with open(os.path.join(carpeta, f"{c}.json"), "w", encoding="utf-8") as f:
                json.dump(ds, f, ensure_ascii=False, separators=(",", ":"))
    return {"letras": letras, "sin": sin}
