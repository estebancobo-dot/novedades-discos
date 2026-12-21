"""N9.327: web.niveles recorta lo publicado de los discos antiguos y se puede proyectar el tamaño a 10 años (datos sintéticos, sin red)."""
import datetime as dt
import json
import os

from scraper import web
from scraper.web import niveles as N

HOY = dt.date(2026, 12, 21)


def _discos(n_por_anio=300):
    out = []
    for a in range(2017, 2027):
        for i in range(n_por_anio):
            out.append({"id": f"{a}-{i}", "artista": f"Art{a}{i}", "titulo": "T", "fecha": f"{a}-{1 + i % 12:02d}-10",
                        "subgeneros": ["folk"], "familias": ["rock"], "n_notas": 0})
    return out


def _escribir(base, discos, niv):
    ind = [dict(d) for d in discos]
    ids_f = N.ids_con(discos, HOY, niv, "ficha_json")
    web._fichas_por_disco(str(base), discos, ind, {}, solo_ids=ids_f)
    con_d = N.ids_con(discos, HOY, niv, "pagina_d")
    web._paginas_disco(str(base), [d for d in discos if d["id"] in con_d], "es")
    web._intercambiar_carpetas(str(base))


def test_por_defecto_publica_todo(tmp_path):
    discos = _discos(5)
    _escribir(tmp_path, discos, N.normalizar(None))
    assert len(os.listdir(tmp_path / "data/d")) == len(discos) == len(os.listdir(tmp_path / "d"))
    assert N.normalizar([{"hasta_meses": 6, "pagina_d": False}])[-1]["ficha_json"]          # lo no cubierto se publica entero


def test_recorte_deja_lo_antiguo_sin_ficha_ni_pagina(tmp_path):
    discos = _discos(5)
    niv = N.normalizar([{"hasta_meses": 6}, {"hasta_meses": 36, "portada_propia": False},
                        {"hasta_meses": None, "portada_propia": False, "pagina_d": False, "ficha_json": False}])
    _escribir(tmp_path, discos, niv)
    f, d = set(os.listdir(tmp_path / "data/d")), set(os.listdir(tmp_path / "d"))
    assert f == {f"{i}.json" for i in N.ids_con(discos, HOY, niv, "ficha_json")}
    assert len(f) < len(discos) and "2017-0.json" not in f and "2017-0.html" not in d
    assert any(x.startswith("2026-") for x in f)
    assert N.nivel_de("2026-11-01", HOY, niv)["portada_propia"] and not N.nivel_de("2020-01-01", HOY, niv)["portada_propia"]
    json.load(open(tmp_path / "data/d" / sorted(f)[0]))


def test_proyeccion_a_10_anios_bajo_1gb_con_recorte_y_no_sin_el():
    coste = {"base": 4000, "portada_propia": 16000, "pagina_d": 1500, "ficha_json": 3500}
    por_anio = {str(a): 9000 for a in range(2017, 2027)}                 # 90.000 discos
    sin = N.proyectar_tamano(por_anio, HOY, N.normalizar(None), coste)
    niv = N.normalizar([{"hasta_meses": 6}, {"hasta_meses": 36, "portada_propia": False},
                        {"hasta_meses": None, "portada_propia": False, "pagina_d": False, "ficha_json": False}])
    con = N.proyectar_tamano(por_anio, HOY, niv, coste)
    assert sin["bytes"] > 1 << 30 and con["bytes"] < 0.9 * (1 << 30)
    assert con["ficheros"] < sin["ficheros"] < 100000 * 4
    assert N.alarma_tamano(sin) and not N.alarma_tamano(con)
