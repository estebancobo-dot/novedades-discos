"""N9.488: `data/genero/<clave>-<año>.json` (los discos de un género y un año, en el formato del índice) y el recuento de discos por género y año.

La clave es `s-<subgénero>` o `f-<familia>`; `data/genero/<clave>-reciente.json` lleva solo sus últimos meses. Con el recuento, la pantalla de géneros no baja ningún disco; con los ficheros, filtrar un género en todas las
fechas pide solo los suyos, de lo más reciente a lo más antiguo y según se avanza, en vez de los años enteros (1,5 MB)."""
from __future__ import annotations

import datetime as dt
import json
import os

from ..ficheros import escribir
from .comun import _carpeta_nueva
from .portadas import es_ligera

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


def recientes(ds: list[dict], hoy: str, discos: int = 90, margen_dias: int = 7, mejores: int = 0, meses: int = 5, ponderacion: dict | None = None) -> dict:
    """N9.633: lo primero de la lista de un género, para no esperar al año entero (104 KB en indie rock): sus últimos meses, enteros, hasta juntar `discos`. Con lo que
    sale en los próximos `margen_dias`, por si la web tarda en rehacerse. `desde`: a partir de qué día está todo («0000-00-00»: no hay nada más antiguo).
    Además, los `mejores` discos con nota de los últimos `meses` (con la nota ponderada de la web): la página del género empieza por ellos."""
    hasta = (dt.date.fromisoformat(hoy) + dt.timedelta(days=margen_dias)).isoformat()
    salidos = sorted((d["fecha"] for d in ds if d["fecha"] <= hoy), reverse=True)
    desde = f"{salidos[discos - 1][:7]}-01" if len(salidos) >= discos else ""
    if not any(f < desde for f in salidos):
        desde = "0000-00-00"
    p = ponderacion or {"media": 7, "peso": 2}
    limite = (dt.date.fromisoformat(hoy) - dt.timedelta(days=31 * meses)).isoformat()
    con_nota = [d for d in ds if limite <= d["fecha"] < desde and d.get("nota") is not None and d.get("portada")]
    con_nota.sort(key=lambda d: (-(d["nota"] * d["n_notas"] + p["media"] * p["peso"]) / (d["n_notas"] + p["peso"]), -d["n_notas"], d["id"]))
    return {"desde": desde, "meses": meses_antes(ds, desde), "discos": [d for d in ds if desde <= d["fecha"] <= hasta] + con_nota[:mejores]}


def _orden_mes(d: dict) -> tuple:
    """El orden de cada mes en la web (ordenFama, 04-vistas.js) con los campos del índice."""
    return (-(d.get("interes") or 0), not d.get("portada"), -(d.get("fama") or 0), not es_ligera(d.get("portada")), -(d.get("n_resenas") or 0), d["id"])


def meses_antes(ds: list[dict], desde: str) -> dict[str, list[int]]:
    """N9.706: {año: [discos de enero, …, de diciembre]} de lo anterior a `desde`: la lista mide desde el principio lo que va a ocupar. En negativo, los meses que empiezan por un
    disco en grande (porGrupos, 03-listado.js): esa fila es más alta."""
    por: dict[str, list[dict]] = {}
    for d in ds:
        if d["fecha"] < desde:
            por.setdefault(d["fecha"][:7], []).append(d)
    r: dict[str, list[int]] = {}
    for m, x in sorted(por.items()):
        p = min(x, key=_orden_mes)
        r.setdefault(m[:4], [0] * 12)[int(m[5:]) - 1] = -len(x) if (p.get("nota") or 0) >= 7 and p.get("portada") and len(x) > 2 else len(x)
    return r


def ficheros_genero(base: str, indice: list[dict], hoy: str, mejores: int = 0, **reglas) -> dict[str, dict[str, int]]:
    """Escribe los ficheros (cada año, y `<clave>-reciente.json`) y devuelve {clave: {año: nº de discos}}."""
    trozos: dict[str, dict[str, list[dict]]] = {}
    for d in indice:
        for c in claves(d):
            trozos.setdefault(c, {}).setdefault(d["fecha"][:4], []).append(d)
    carpeta = _carpeta_nueva(base, "data/genero")
    for c, anios in trozos.items():
        for a, x in [*anios.items(), ("reciente", recientes([d for ds in anios.values() for d in ds], hoy, mejores=mejores if c.startswith("s-") else 0, **reglas))]:
            with escribir(os.path.join(carpeta, f"{c}-{a}.json")) as f:
                f.write(json.dumps(x, ensure_ascii=False, separators=(",", ":")))
    return {c: {a: len(ds) for a, ds in sorted(anios.items())} for c, anios in sorted(trozos.items())}
