"""N9.103-5.11: popularidad de cada disco (ListenBrainz) con FECHA y con la diferencia entre «sin dato» y «no preguntado».

`data/popularidad.json` (lo que lee la web) no cambia: {mbid_del_disco: {oyentes, escuchas}} solo para discos con oyentes.
`data/popularidad_estado.json` guarda, por disco preguntado, {f: fecha, r: "dato" | "sin_dato"}:
- «no preguntado»: el disco no está en el estado (nunca se consultó, o falló el lote): se pide.
- «sin dato»: se preguntó y ListenBrainz no tiene oyentes: no se vuelve a pedir hasta `sin_dato_dias` (90).
- «dato»: se vuelve a pedir pasados `refrescar_dias` (30), con un reparto estable por disco para que no caduquen todos a la vez.
Segunda pasada el mismo día = 0 llamadas."""
from __future__ import annotations

import datetime as dt

NO_PREGUNTADO, SIN_DATO, DATO = "no_preguntado", "sin_dato", "dato"


def estado_de(est: dict, mbid: str) -> str:
    e = est.get(mbid)
    if not e:
        return NO_PREGUNTADO
    return SIN_DATO if e.get("r") == SIN_DATO else DATO


def toca_preguntar(est: dict, mbid: str, hoy: dt.date, refrescar: int = 30, sin_dato: int = 90, reparto: int = 30) -> bool:
    """¿Hay que volver a preguntar por este disco? No preguntado → sí; con fecha → solo si caducó (sin dato, más tarde)."""
    from .artistas import caducado
    e = est.get(mbid)
    if not e:
        return True
    return caducado(e.get("f"), sin_dato if e.get("r") == SIN_DATO else refrescar, mbid, hoy, reparto)


def registrar_lote(pop: dict, est: dict, lote: list[str], respuesta: list[dict], hoy: dt.date) -> tuple[int, int]:
    """Anota el resultado de UN lote que sí respondió: los discos con oyentes (dato) y los demás del lote (sin dato).
    Devuelve (con dato, sin dato). Un lote sin respuesta no llama a esta función: sus discos siguen «no preguntados»."""
    f = hoy.isoformat()
    con = set()
    for x in respuesta or []:
        m = x.get("release_group_mbid")
        if m and x.get("total_user_count"):
            pop[m] = {"oyentes": x["total_user_count"], "escuchas": x.get("total_listen_count") or 0}
            est[m] = {"f": f, "r": DATO}
            con.add(m)
    sin = 0
    for m in lote:
        if m not in con:
            pop.pop(m, None)
            est[m] = {"f": f, "r": SIN_DATO}
            sin += 1
    return len(con), sin
