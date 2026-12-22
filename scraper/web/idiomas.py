"""Textos de la taxonomía en varios idiomas y los idiomas de index.html."""
from __future__ import annotations

import os
import re
from ..ficheros import escribir
from ..util import normalizar



def _en_idiomas(d: dict, campo: str, idiomas: list[str]) -> dict:
    """{idioma: texto} de los idiomas distintos del principal (campo_en, campo_fr…, de la taxonomía)."""
    return {i: d.get(f"{campo}_{i}") for i in idiomas[1:]}


def _traducciones(idiomas: list[str], **campos: dict) -> dict:
    """{"i18n": {"en": {"nombre": …}}} con solo los textos que existen (si falta, la web usa el principal)."""
    t = {i: {k: v[i] for k, v in campos.items() if v.get(i)} for i in idiomas[1:]}
    t = {i: x for i, x in t.items() if x}
    return {"i18n": t} if t else {}


def _sub(sid: str, sd: dict, fk: str, idiomas: list[str]) -> dict:
    return {"id": sid, "nombre": sd.get("nombre", sid), "frontera": bool(sd.get("frontera")),
            "descripcion": sd.get("descripcion", ""), "familia": fk,
            "alias": sorted({normalizar(x) for x in (sd.get("alias") or [])} - {""}),      # N4.18: las etiquetas de la ficha que son de este subgénero filtran por él
            **_traducciones(idiomas, nombre=_en_idiomas(sd, "nombre", idiomas),
                            descripcion=_en_idiomas(sd, "descripcion", idiomas))}


def _idiomas_en_html(base: str, idiomas: list[str], defecto: str) -> None:
    """Pone en index.html los idiomas de la web (data/config.yaml → web.idiomas): la web los lee al empezar."""
    p = os.path.join(base, "index.html")
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        html = f.read()
    nuevo = re.sub(r"<html[^>]*>", f'<html lang="{idiomas[0]}" data-idiomas="{" ".join(idiomas)}" data-defecto="{defecto}">',
                   html, count=1)
    if nuevo != html:
        with escribir(p) as f:
            f.write(nuevo)
