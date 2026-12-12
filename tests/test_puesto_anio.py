"""N9.80: el «n.º X de AAAA» va en el detalle del disco (así la ficha no baja el año entero). Mismo criterio que puestoAnio() de site/app.js."""
from scraper.web import puestos_del_anio


def _d(i, f, p):
    return {"id": i, "fecha": f, "puntos": p}


def test_puesto_por_puntos_y_a_igualdad_el_mas_reciente():
    ds = [_d("a", "2026-01-10", 5), _d("b", "2026-03-01", 5), _d("c", "2026-02-01", 9), _d("d", "2025-06-01", 7)]
    puestos_del_anio(ds, 100)
    assert {d["id"]: d.get("puesto_anio") for d in ds} == {"c": 1, "b": 2, "a": 3, "d": 1}      # cada año aparte; b antes que a por ser más reciente


def test_solo_los_primeros_del_anio_y_nunca_con_cero_puntos():
    ds = [_d(str(i), f"2026-01-{i + 1:02d}", 10 - i) for i in range(5)] + [_d("cero", "2026-02-01", 0)]
    puestos_del_anio(ds, 3)
    assert [d.get("puesto_anio") for d in ds] == [1, 2, 3, None, None, None]
