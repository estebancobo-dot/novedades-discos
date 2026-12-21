"""N9.325: páginas de las entidades declaradas en data/entidades.yaml (p. ej. sellos): índice, ficha de cada una, datos y sitemap.
Genérico: no sabe nada de «sellos»; una entidad nueva solo necesita su bloque en el YAML y registros en la tabla `entidad` del almacén.
Sin registros no escribe nada (ni carpeta ni sitemap): la web no cambia hasta que haya datos reales."""
from __future__ import annotations

import json
import os
import re
from xml.sax.saxutils import escape

from .. import almacen
from . import comun
from .comun import _carpeta_nueva, clave_archivo

_PAGINA = ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           '<title>{titulo}</title>{canonica}</head><body><main><h1>{titulo}</h1>{cuerpo}</main></body></html>\n')


def _canonica(ruta_rel: str) -> str:
    return f'<link rel="canonical" href="{escape(comun.URL_WEB + ruta_rel)}">' if comun.URL_WEB else ""


def _clave_pagina(valor) -> str:
    return clave_archivo(str(valor)) or re.sub(r"[^a-z0-9]+", "-", str(valor).lower()).strip("-") or "sin-clave"


def _ficha(e: dict, r: dict, clave: str) -> str:
    campos = "".join(f"<dt>{escape(str(c))}</dt><dd>{escape(str(r[c]))}</dd>" for c in e.get("campos_ficha") or [] if r.get(c) not in (None, "", [], {}))
    cuerpo = f'<p><a href="./">{escape(e.get("nombre", ""))}</a></p><dl>{campos}</dl>'
    return _PAGINA.format(titulo=escape(str(r.get(e.get("titulo") or e["clave"]) or clave)), canonica=_canonica(f"{e['carpeta']}/{clave}.html"), cuerpo=cuerpo)


def _indice(e: dict, filas: list[tuple[str, dict]]) -> str:
    li = "".join(f'<li><a href="{escape(k)}.html">{escape(str(r.get(e.get("titulo") or e["clave"]) or k))}</a></li>' for k, r in filas)
    return _PAGINA.format(titulo=escape(e.get("nombre", e["carpeta"])), canonica=_canonica(f"{e['carpeta']}/"), cuerpo=f"<ul>{li}</ul>")


def _anadir_al_sitemap(base: str, rutas: list[str]) -> None:
    """Añade las direcciones antes de cerrar `sitemap.xml` (si existe; ya lo escribió el paso de discos). Es idempotente."""
    p = os.path.join(base, "sitemap.xml")
    if not rutas or not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        xml = f.read()
    nuevas = "".join(f"<url><loc>{escape((comun.URL_WEB or '') + r)}</loc></url>\n" for r in rutas if f"<loc>{escape((comun.URL_WEB or '') + r)}</loc>" not in xml)
    with open(p, "w", encoding="utf-8") as f:
        f.write(xml.replace("</urlset>", nuevas + "</urlset>"))


def escribir_entidades(base: str, almacen_ruta: str | None = None, declaradas: dict | None = None) -> dict:
    """Escribe `site/<carpeta>/index.html`, `site/<carpeta>/<clave>.html` y `site/data/entidades/<tipo>.json` de cada entidad con registros.
    Devuelve {tipo: {"paginas": n, "excedidas": [páginas que pasan de su presupuesto en KB]}}. El presupuesto no corta la escritura: se avisa y lo cuenta la validación."""
    declaradas = almacen.entidades_declaradas() if declaradas is None else declaradas
    if not declaradas:
        return {}
    ruta_db = almacen_ruta or almacen.ruta_por_defecto()
    try:
        a = almacen.Almacen(ruta_db, crear=False)
    except FileNotFoundError:
        return {}
    try:
        datos = {t: a.leer_entidad(t, declaradas) for t in declaradas}
    finally:
        a.cerrar()
    salida, rutas = {}, []
    for tipo, filas in datos.items():
        if not filas:
            continue
        e = declaradas[tipo]
        carpeta = _carpeta_nueva(base, e["carpeta"])
        claves = {}
        for r in filas:
            k = _clave_pagina(r[e["clave"]])
            claves.setdefault(k, r)
        pares = sorted(claves.items())
        excedidas, tope_p, tope_i = [], int(e.get("max_kb_pagina") or 0) * 1024, int(e.get("max_kb_indice") or 0) * 1024
        for nombre, html, tope in [("index", _indice(e, pares), tope_i)] + [(k, _ficha(e, r, k), tope_p) for k, r in pares]:
            with open(os.path.join(carpeta, f"{nombre}.html"), "w", encoding="utf-8") as f:
                f.write(html)
            if tope and len(html.encode("utf-8")) > tope:
                excedidas.append(f"{e['carpeta']}/{nombre}.html")
        os.makedirs(os.path.join(base, "data", "entidades"), exist_ok=True)
        with open(os.path.join(base, "data", "entidades", f"{tipo}.json"), "w", encoding="utf-8") as f:
            json.dump({"tipo": tipo, "n": len(pares), "registros": [r for _, r in pares]}, f, ensure_ascii=False, separators=(",", ":"))
        rutas += [f"{e['carpeta']}/"] + [f"{e['carpeta']}/{k}.html" for k, _ in pares]
        salida[tipo] = {"paginas": len(pares) + 1, "excedidas": excedidas}
    _anadir_al_sitemap(base, rutas)
    return salida
