"""N9.103-5.11: popularidad de cada disco (ListenBrainz) con FECHA y con la diferencia entre «sin dato» y «no preguntado».

`data/popularidad.json` (lo que lee la web) no cambia: {mbid_del_disco: {oyentes, escuchas}} solo para discos con oyentes.
`data/popularidad_estado.json` guarda, por disco preguntado, {f: fecha, r: "dato" | "sin_dato"}:
- «no preguntado»: el disco no está en el estado (nunca se consultó, o falló el lote): se pide.
- «sin dato»: se preguntó y ListenBrainz no tiene oyentes: no se vuelve a pedir hasta `sin_dato_dias` (90).
- `c`: en la popularidad, las escuchas de cada canción del disco; en el estado, de qué día son.
- «dato»: se vuelve a pedir pasados `refrescar_dias` (30), con un reparto estable por disco para que no caduquen todos a la vez.
Segunda pasada el mismo día = 0 llamadas."""
from __future__ import annotations

import datetime as dt

SIN_DATO, DATO = "sin_dato", "dato"


def toca_preguntar(est: dict, mbid: str, hoy: dt.date, refrescar: int = 30, sin_dato: int = 90, reparto: int = 30) -> bool:
    """¿Hay que volver a preguntar por este disco? No preguntado → sí; con fecha → solo si caducó (sin dato, más tarde)."""
    from .artistas_ficha import caducado
    e = est.get(mbid)
    if not e:
        return True
    return caducado(e.get("f"), sin_dato if e.get("r") == SIN_DATO else refrescar, mbid, hoy, reparto)


def lotes_de_canciones(pop: dict, est: dict, mbids: list[str], grabaciones, maximo: int):
    """N9.672: qué canciones preguntar: las de los discos con oyentes cuya cuenta de canciones (`c` del estado) es más vieja que la del disco.
    `grabaciones(mbid)` da sus identificadores, en orden. Va dando {disco: identificadores} de hasta `maximo` canciones cada uno."""
    lote, n = {}, 0
    for m in dict.fromkeys(mbids):
        e = est.get(m) or {}
        if m not in pop or e.get("c", "") >= e.get("f", "") or not (ids := grabaciones(m)[:maximo]):
            continue
        if n + len(ids) > maximo:
            yield lote
            lote, n = {}, 0
        lote[m], n = ids, n + len(ids)
    if lote:
        yield lote


def registrar_canciones(pop: dict, est: dict, lote: dict[str, list], respuesta: list[dict]) -> int:
    """Las escuchas de cada canción, en el orden del disco, en `pop[disco]["c"]` (si alguna tiene). Devuelve de cuántos discos se saben."""
    escuchas = {x.get("recording_mbid"): x.get("total_listen_count") or 0 for x in respuesta or []}
    con = 0
    for m, ids in lote.items():
        pop[m].pop("c", None)
        if any(suyas := [escuchas.get(i, 0) for i in ids]):
            pop[m]["c"] = suyas
            con += 1
        est[m]["c"] = est[m]["f"]
    return con


def registrar_lote(pop: dict, est: dict, lote: list[str], respuesta: list[dict], hoy: dt.date) -> tuple[int, int]:
    """Anota el resultado de UN lote que sí respondió: los discos con oyentes (dato) y los demás del lote (sin dato).
    Devuelve (con dato, sin dato). Un lote sin respuesta no llama a esta función: sus discos siguen «no preguntados»."""
    f = hoy.isoformat()
    con = set()
    for x in respuesta or []:
        m = x.get("release_group_mbid")
        if m and x.get("total_user_count"):
            pop[m] = {**{k: v for k, v in (pop.get(m) or {}).items() if k == "c"}, "oyentes": x["total_user_count"], "escuchas": x.get("total_listen_count") or 0}
            est[m] = {**{k: v for k, v in (est.get(m) or {}).items() if k == "c"}, "f": f, "r": DATO}
            con.add(m)
    sin = 0
    for m in lote:
        if m not in con:
            pop.pop(m, None)
            est[m] = {"f": f, "r": SIN_DATO}
            sin += 1
    return len(con), sin
