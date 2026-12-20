"""N9.103-3.6: la fase «criticas» sigue dando lo mismo (candidatos, caché y referencia) al sacar de ella la referencia de
Wikipedia y la lectura «uno a uno». Prueba de caracterización: se escribió ANTES de refactorizar y debe seguir verde."""
import datetime as dt
import json

import pytest

from scraper import criticas_wikipedia as cw
from scraper.config import cargar_config

LISTA = ("{| class=wikitable\n|-\n| [[Uno]]\n| ''[[Alfa (album)|Alfa]]''\n|-\n| [[Dos]]\n| ''[[Beta]]''\n"
         "|-\n| [[Tres]]\n| ''[[Gamma]]''\n|}")
TABLA = "{{Album ratings\n|rev1 = [[AllMusic]]\n|rev1score = {{Rating|4|5}}\n|MC = 80/100\n}}\n"
HOY = dt.date.today()


class R:
    def __init__(self, texto, estado=200):
        self.texto, self.estado = texto, estado


def _api(paginas):
    return json.dumps({"query": {"pages": [{"title": t, "revisions": [{"slots": {"main": {"content": c}}}]} for t, c in paginas]}})


class Falso:
    pedidas: list = []

    def __init__(self, *a, **k): pass

    def get(self, url):
        Falso.pedidas.append(url)
        if "api.php" in url:
            if "List_of_2026_albums" in url:      # N9.103-3.6: las listas del año también llegan por la API
                return R(_api([("List of 2026 albums", LISTA)]))
            return R(_api([("Alfa (album)", TABLA), ("Beta", TABLA)]))
        return R("", 404)


def _ejecutar(tmp_path, monkeypatch, api=True, nav=None):
    Falso.pedidas = []
    monkeypatch.setattr(cw, "Navegador", nav or Falso)
    cand = tmp_path / "c.json"
    cand.write_text(json.dumps({"discos": [
        {"artista": "Uno", "titulo": "Alfa", "fecha": "2026-05-01"},
        {"artista": "Dos", "titulo": "Beta", "fecha": "2026-05-02"},
        {"artista": "Tres", "titulo": "Gamma", "fecha": "2026-05-03"},     # artículo fresco en caché: no se vuelve a leer
        {"artista": "Cuatro", "titulo": "Delta", "fecha": "2026-05-04"}]}))   # sin artículo en la lista
    lec = tmp_path / "lec"
    lec.mkdir()
    (lec / "wikipedia.json").write_text(json.dumps({"items": [
        {"artista": "Uno", "titulo": "Alfa", "fecha": "2026-05-01", "genero": "Country"},
        {"artista": "Dos", "titulo": "Beta", "fecha": "2026-05-02", "genero": "Experimental pop"},
        {"artista": "Tres", "titulo": "Gamma", "fecha": "2026-05-03", "genero": "Indie rock"},
        {"artista": "Cuatro", "titulo": "Delta EP", "fecha": "2026-05-04", "genero": "Rock"}]}))
    (tmp_path / "cache.json").write_text(json.dumps({"Gamma": {"fecha": HOY.isoformat(), "agregadas": {},
                                                                 "criticas": [{"medio": "Pitchfork", "nota": "7.0/10", "url": None}]}}))
    cfg = cargar_config()
    cfg["criticas_wikipedia"] = {"activo": True, "listas": ["List_of_{anio}_albums"], "dispersion_dias": 0,
                                 "api": {"activo": api, "lote": 20, "url": "https://x/api.php?titles={titulos}"}}
    cfg["rutas"] = {**cfg["rutas"], "candidatos": str(cand), "referencia_wikipedia": str(tmp_path / "ref.json"),
                    "cache_criticas_wikipedia": str(tmp_path / "cache.json"), "cache_lecturas": str(lec)}
    monkeypatch.setattr(cw, "cargar_config", lambda: cfg)
    escrito = {}
    monkeypatch.setattr(cw.datos_io, "preparar", lambda *a: None)
    monkeypatch.setattr(cw.datos_io, "terminar", lambda *a: None)
    monkeypatch.setattr(cw.datos_io, "leer", lambda c, t, *a: json.loads(cand.read_text())["discos"])
    monkeypatch.setattr(cw.datos_io, "escribir", lambda c, t, filas, *a: escrito.update(filas=filas))
    assert cw.main([]) == 0
    return escrito["filas"]


def test_resultado_de_la_fase_con_api(tmp_path, monkeypatch):
    filas = _ejecutar(tmp_path, monkeypatch)
    discos = {d["titulo"]: d for d in filas}
    assert discos["Alfa"]["wikipedia"] == "Alfa (album)" and discos["Alfa"]["notas_agregadas"] == {"MC": "80/100"}
    assert [r["nombre"] for r in discos["Alfa"]["resenas"]] == ["AllMusic"]
    assert [r["nombre"] for r in discos["Gamma"]["resenas"]] == ["Pitchfork"]
    assert "wikipedia" not in discos["Delta"]
    cache = json.loads((tmp_path / "cache.json").read_text())
    assert set(cache) == {"Alfa (album)", "Beta", "Gamma"} and cache["Gamma"]["criticas"][0]["medio"] == "Pitchfork"
    ref = json.loads((tmp_path / "ref.json").read_text())
    assert ref["fecha"] == HOY.isoformat()
    por = {d["titulo"]: d for d in ref["discos"]}
    assert set(por) == {"Alfa", "Beta", "Gamma"}                      # Delta no tiene artículo en la lista
    assert por["Alfa"]["articulo"] == "Alfa (album)" and por["Alfa"]["nuestro"] is True
    assert por["Beta"]["nuestro"] is False and por["Alfa"]["ep"] is False
    api = [u for u in Falso.pedidas if "api.php" in u and "List_of" not in u]
    assert len(api) == 1 and "Alfa_(album)%7CBeta" in api[0]          # Gamma está fresco: no se pide
    assert not [u for u in Falso.pedidas if "api.php" not in u], "nada se lee de uno en uno (action=raw)"


def test_sin_api_no_se_lee_nada_y_se_usa_la_cache(tmp_path, monkeypatch, capsys):
    filas = _ejecutar(tmp_path, monkeypatch, api=False)
    assert Falso.pedidas == []
    assert [d["titulo"] for d in filas if d.get("resenas")] == []        # sin listas no hay artículo conocido: nada que fusionar
    assert "desactivada" in capsys.readouterr().out


def test_lote_con_error_deja_la_cache_y_no_cae_a_uno_a_uno(tmp_path, monkeypatch):
    pedidas = []

    class Maxlag(Falso):
        def get(self, url):
            pedidas.append(url)
            if "List_of_2026_albums" in url:
                return R(_api([("List of 2026 albums", LISTA)]))
            return R(json.dumps({"error": {"code": "maxlag"}}))

    _ejecutar(tmp_path, monkeypatch, nav=Maxlag)
    cache = json.loads((tmp_path / "cache.json").read_text())
    assert set(cache) == {"Gamma"}
    assert not [u for u in pedidas if "action=raw" in u]
