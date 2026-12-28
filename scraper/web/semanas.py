"""data/semanas/AAAA.json: de cada semana anterior de la portada, solo los discos que se ven y cuántos hay (N9.702).

La portada enseña 8-12 discos por semana y para eso bajaba el mes entero (unos 250 discos por semana): al bajar deprisa o ir al final no daba tiempo. Un año son unos 45 KB por la red."""
from __future__ import annotations

import datetime as dt
import json
import os
from ..ficheros import escribir
from .comun import _carpeta_nueva, lunes
from .manifiesto import con_esquema
from .previa import _a_la_vista, _orden_semana

MIN_VISIBLES, MAX_CARRIL = 8, 12        # deben coincidir con los de site/js/04-vistas.js; lo compara tests/e2e/pantallas/listados.spec.cjs disco a disco


def anio_de(semana: str) -> str:
    """El del domingo: la semana del 30-dic-2024 lleva los discos del 1 de enero de 2025."""
    return (dt.date.fromisoformat(semana) + dt.timedelta(days=6)).isoformat()[:4]


def ficheros_semanas(base: str, salida: list[dict], filas: dict[str, dict], hasta: str) -> dict[str, int]:
    """`salida`: los discos con sus puntos; `filas`: {id: su fila del índice}; `hasta`: las semanas que empiezan ese día o después ya van enteras en inicio.json. {año: semanas}."""
    de: dict[str, list[dict]] = {}
    for d in salida:
        k = lunes(d["fecha"])
        if k < hasta:
            de.setdefault(k, []).append(d)
    carpeta, por_anio = _carpeta_nueva(base, "data/semanas"), {}
    for k in sorted(de, reverse=True):
        vis = _a_la_vista(sorted(de[k], key=_orden_semana), MIN_VISIBLES)[:MAX_CARRIL]
        por_anio.setdefault(anio_de(k), []).append({"k": k, "n": len(de[k]), "d": [filas[d["id"]] for d in vis]})
    for anio, semanas in por_anio.items():
        with escribir(os.path.join(carpeta, f"{anio}.json")) as f:
            f.write(json.dumps(con_esquema({"semanas": semanas}), ensure_ascii=False, separators=(",", ":")))
    return {a: len(s) for a, s in sorted(por_anio.items())}
