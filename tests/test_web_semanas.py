"""N9.702: la portada baja, de cada semana, solo los discos que enseña."""
import json

from scraper.web.semanas import MAX_CARRIL, MIN_VISIBLES, anio_de, ficheros_semanas


def _disco(i, fecha, interes=1, fama=0, artista=None):
    return {"id": i, "fecha": fecha, "interes": interes, "fama": fama, "artista": artista or i, "portada": "x", "resenas": []}


def _leer(tmp_path, anio):
    return {s["k"]: (s["n"], [x["id"] for x in s["d"]]) for s in json.loads(next(tmp_path.rglob(f"semanas*/{anio}.json")).read_text(encoding="utf-8"))["semanas"]}


def test_de_cada_semana_los_que_se_ven_y_cuantos_hay(tmp_path):
    conocidos = [_disco(f"c{n:02}", "2026-03-06", 4, 100 - n) for n in range(15)]
    pocos = [_disco(f"p{n}", "2026-03-12", 1, 50 - n, "el mismo" if n < 4 else None) for n in range(12)]
    ds = [*pocos, *conocidos, _disco("ya", "2026-04-01")]
    assert ficheros_semanas(str(tmp_path), ds, {d["id"]: {"id": d["id"]} for d in ds}, "2026-03-30") == {"2026": 2}      # la del 30 va entera en inicio.json
    s = _leer(tmp_path, "2026")
    assert s["2026-03-02"] == (15, [f"c{n:02}" for n in range(MAX_CARRIL)])                                             # los más conocidos, hasta el tope de la fila
    assert s["2026-03-09"] == (12, ["p0", "p1", *[f"p{n}" for n in range(4, 4 + MIN_VISIBLES - 2)]])                     # de un artista poco conocido, dos como mucho


def test_la_semana_de_ano_nuevo_va_con_el_ano_que_empieza():
    assert anio_de("2024-12-30") == "2025" and anio_de("2025-12-22") == "2025"
