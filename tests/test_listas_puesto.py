"""N4.7: las listas anuales salen en el orden del medio cuando la fuente da el puesto; si no, alfabéticas y sin numerar."""
from scraper.web import listas_por_medio


def _e(a, t, **p):
    return {"artista": a, "titulo": t, "listas": list(p), "puestos": p}


def test_con_puesto_sale_en_su_orden_y_marcada():
    ent = {"1": _e("Zeta", "Z", L=2), "2": _e("Alfa", "A", L=1), "3": _e("Mu", "M", L=3)}
    r = listas_por_medio(ent)[0]
    assert r["o"] == 1 and [d[0] for d in r["d"]] == ["Alfa", "Zeta", "Mu"]


def test_sin_puesto_alfabetica_y_sin_marca():
    ent = {"1": {"artista": "Zeta", "titulo": "Z", "listas": ["L"]}, "2": {"artista": "Alfa", "titulo": "A", "listas": ["L"]}}
    r = listas_por_medio(ent)[0]
    assert "o" not in r and [d[0] for d in r["d"]] == ["Alfa", "Zeta"]


def test_puesto_incompleto_no_se_fia():
    ent = {"1": _e("Zeta", "Z", L=1), "2": {"artista": "Alfa", "titulo": "A", "listas": ["L"]}}
    assert "o" not in listas_por_medio(ent)[0]


def test_fuentes_numeradas_leen_el_numero_de_la_pagina():
    """N4.22: una fuente con `con_puesto: numerado` debe capturar el número (grupo «puesto») en alguno de sus patrones."""
    from scraper.config import cargar_config, cargar_fuentes
    fs = [f for f in cargar_fuentes(cargar_config()) if f.get("con_puesto") == "numerado"]
    assert len(fs) >= 8
    for f in fs:
        assert any("(?P<puesto>" in p for p in f.get("patrones") or []), f["id"]
