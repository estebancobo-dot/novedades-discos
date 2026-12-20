"""N9.103-3.6: la referencia de Wikipedia (data/referencia_wikipedia.json, comprobación famosos_presentes R43) vive aparte de la
fase «criticas». Sale de las listas «List of AAAA albums» (clave del disco → artículo) y de lo que ya leyó la fuente «wikipedia»."""
from __future__ import annotations

import datetime as dt
import json
import os
import re

from .config import ruta
from .http import guardar_json
from .util import clave_nombre, normalizar


def clave_disco(artista: str, titulo: str) -> str:
    return f"{clave_nombre(artista)}|{clave_nombre(titulo)}"


def es_de_nuestras_familias(genero: str | None, tax, ambiguos=()) -> bool:
    """¿El género que pone Wikipedia es de alguna de nuestras familias? (alias y palabras de la taxonomía)."""
    # solo el nombre entero de un género («Alternative rock», «Metalcore», «Rock»), no palabras sueltas: con
    # palabras sueltas «Experimental hip-hop» o «Experimental pop» parecían nuestros
    for t in re.split(r"[,/;]| and ", genero or ""):
        n = normalizar(t)
        if n in ambiguos:                  # «R&B» solo no es nuestro (reglas.alias_ambiguos)
            continue
        if n and (n in tax.alias or n in tax.genericas):
            return True
    return False


def guardar_referencia(config: dict, articulos: dict[str, str]) -> None:
    """data/referencia_wikipedia.json: los discos de las listas de Wikipedia que tienen artículo propio (los
    conocidos), con su género y fecha (de lo que ya leyó la fuente «wikipedia»). Es la referencia de la
    comprobación famosos_presentes (R43): ningún disco conocido de nuestros géneros se debe perder."""
    from .clasificar import Taxonomia
    from .config import cargar_yaml
    R = config["rutas"]
    p_lect = os.path.join(ruta(R.get("cache_lecturas", "data/cache/lecturas")), "wikipedia.json")
    if not os.path.exists(p_lect):
        return
    tax = Taxonomia(cargar_yaml(R["taxonomia"]))
    rx_ep = re.compile(config["reglas"].get("ep") or r"\bEP\b")
    ambiguos = {normalizar(a) for a in config["reglas"].get("alias_ambiguos") or []}
    items = json.load(open(p_lect, encoding="utf-8")).get("items", [])
    discos, vistos = [], set()
    for it in items:
        k = clave_disco(it.get("artista", ""), it.get("titulo", ""))
        if k not in articulos or k in vistos:
            continue
        vistos.add(k)
        discos.append({"artista": it["artista"], "titulo": it["titulo"], "articulo": articulos[k], "fecha": it.get("fecha"),
                       "genero": it.get("genero"), "nuestro": es_de_nuestras_familias(it.get("genero"), tax, ambiguos),
                       "ep": bool(rx_ep.search(it.get("titulo") or ""))})
    guardar_json(ruta(R.get("referencia_wikipedia", "data/referencia_wikipedia.json")),
                 {"fecha": dt.date.today().isoformat(), "discos": discos}, ensure_ascii=False, indent=0)
