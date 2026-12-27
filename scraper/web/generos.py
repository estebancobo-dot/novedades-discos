"""N9.488: `data/genero/<clave>-<año>.json` (los discos de un género y un año, en el formato del índice) y el recuento de discos por género y año.

La clave es `s-<subgénero>` o `f-<familia>`. Con el recuento, la pantalla de géneros no baja ningún disco; con los ficheros, filtrar un género en todas las
fechas pide solo los suyos, de lo más reciente a lo más antiguo y según se avanza, en vez de los años enteros (1,5 MB)."""
from __future__ import annotations

import json
import os

from ..ficheros import escribir
from .comun import _carpeta_nueva

SIN_SUB = "_sin"          # discos sin subgénero: igual que en site/js/01-base.js


def claves(disco: dict) -> set[str]:
    return {f"s-{s}" for s in disco.get("subgeneros") or [SIN_SUB]} | {f"f-{f}" for f in disco.get("familias") or []}


def futuros(indice: list[dict], hoy: str) -> dict[str, dict[str, int]]:
    """{fecha: {clave de género, o "" = todos: cuántos}} de lo anunciado (mensaje 694): la web lo resta de los recuentos hasta el día en que sale."""
    por: dict[str, dict[str, int]] = {}
    for d in indice:
        if d["fecha"] > hoy:
            for c in ("", *sorted(claves(d))):
                n = por.setdefault(d["fecha"], {})
                n[c] = n.get(c, 0) + 1
    return dict(sorted(por.items()))


def ficheros_genero(base: str, indice: list[dict]) -> dict[str, dict[str, int]]:
    """Escribe los ficheros y devuelve {clave: {año: nº de discos}}."""
    trozos: dict[str, dict[str, list[dict]]] = {}
    for d in indice:
        for c in claves(d):
            trozos.setdefault(c, {}).setdefault(d["fecha"][:4], []).append(d)
    carpeta = _carpeta_nueva(base, "data/genero")
    for c, anios in trozos.items():
        for a, ds in anios.items():
            with escribir(os.path.join(carpeta, f"{c}-{a}.json")) as f:
                f.write(json.dumps(ds, ensure_ascii=False, separators=(",", ":")))
    return {c: {a: len(ds) for a, ds in sorted(anios.items())} for c, anios in sorted(trozos.items())}
