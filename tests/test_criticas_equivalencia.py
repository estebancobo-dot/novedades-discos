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


def _ejecutar(tmp_path, monkeypatch, api=True, nav=None, extra=None, fecha_disco=None, cache=None):
    Falso.pedidas = []
    monkeypatch.setattr(cw, "Navegador", nav or Falso)
    cand = tmp_path / "c.json"
    cand.write_text(json.dumps({"discos": [
        {"artista": "Uno", "titulo": "Alfa", "fecha": fecha_disco or "2026-05-01"},
        {"artista": "Dos", "titulo": "Beta", "fecha": fecha_disco or "2026-05-02"},
        {"artista": "Tres", "titulo": "Gamma", "fecha": "2026-05-03"},     # artículo fresco en caché: no se vuelve a leer
        {"artista": "Cuatro", "titulo": "Delta", "fecha": "2026-05-04"}]}))   # sin artículo en la lista
    lec = tmp_path / "lec"
    lec.mkdir()
    (lec / "wikipedia.json").write_text(json.dumps({"items": [
        {"artista": "Uno", "titulo": "Alfa", "fecha": "2026-05-01", "genero": "Country"},
        {"artista": "Dos", "titulo": "Beta", "fecha": "2026-05-02", "genero": "Experimental pop"},
        {"artista": "Tres", "titulo": "Gamma", "fecha": "2026-05-03", "genero": "Indie rock"},
        {"artista": "Cuatro", "titulo": "Delta EP", "fecha": "2026-05-04", "genero": "Rock"}]}))
    (tmp_path / "cache.json").write_text(json.dumps(cache or {"Gamma": {"fecha": HOY.isoformat(), "agregadas": {},
                                                                 "criticas": [{"medio": "Pitchfork", "nota": "7.0/10", "url": None}]}}))
    cfg = cargar_config()
    cfg["criticas_wikipedia"] = {"activo": True, "listas": ["List_of_{anio}_albums"], "dispersion_dias": 0,
                                 "api": {"activo": api, "lote": 20, "url": "https://x/api.php?titles={titulos}"}, **(extra or {})}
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


# ---- N9.103-3.14: refrescar más allá de los 240 días, con tope y sin llamadas inútiles
HOY_ = dt.date(2026, 12, 20)


def _e(dias, criticas=True):
    return {"fecha": (HOY_ - dt.timedelta(days=dias)).isoformat(), "criticas": [{"medio": "X"}] if criticas else [], "agregadas": {}}


def _m(e, disco_dias, **k):
    d = {"fecha": (HOY_ - dt.timedelta(days=disco_dias)).isoformat()}
    return cw.motivo_lectura(e, d, "Art", HOY_, k.pop("refrescar", 14), 0, 240, **k)


def test_motivo_nuevo_caducado_y_vigente():
    assert _m(None, 500) == "nuevo"
    assert _m(_e(20), 30) == "caducado" and _m(_e(5), 30) is None


def test_antiguos_como_antes_si_no_se_configura():
    assert _m(_e(900), 500) is None                                  # 0 = nunca (comportamiento anterior)


def test_antiguos_se_refrescan_cada_n_dias_y_sin_tabla_mas_espaciado():
    assert _m(_e(130), 500, antiguos=120) == "antiguo" and _m(_e(100), 500, antiguos=120) is None
    assert _m(_e(200, criticas=False), 500, antiguos=120, antiguos_sin_tabla=365) is None     # sin tabla: no se pregunta de nuevo
    assert _m(_e(400, criticas=False), 500, antiguos=120, antiguos_sin_tabla=365) == "antiguo"


def test_segunda_pasada_no_hace_llamadas_inutiles(tmp_path, monkeypatch):
    cfg_extra = {"max_antiguos": 1}
    # 3 discos antiguos con caché vieja, tope 1 por ejecución: primera pasada pide 1, la segunda otro, la tercera otro, la cuarta ninguno
    viejos = {t: _e(300) for t in ("Alfa (album)", "Beta", "Gamma")}
    pedidos = []
    for _ in range(4):
        pedir = [a for a, e in sorted(viejos.items(), key=lambda kv: kv[1]["fecha"])
                 if cw.motivo_lectura(e, {"fecha": "2024-01-01"}, a, HOY_, 14, 0, 240, 120, 365) == "antiguo"][:cfg_extra["max_antiguos"]]
        pedidos.append(pedir)
        for a in pedir:
            viejos[a] = _e(0)                                        # tras leerlo queda al día
    assert [len(p) for p in pedidos] == [1, 1, 1, 0]


def test_main_refresca_antiguos_con_su_tope(tmp_path, monkeypatch):
    vieja = {"fecha": (HOY - dt.timedelta(days=300)).isoformat(), "criticas": [{"medio": "X"}], "agregadas": {}}
    _ejecutar(tmp_path, monkeypatch, fecha_disco="2024-01-01", cache={"Alfa (album)": vieja, "Beta": dict(vieja)},
              extra={"refrescar_antiguos_dias": 120, "max_antiguos": 1})
    pedido = [u for u in Falso.pedidas if "api.php" in u and "List_of" not in u]
    assert len(pedido) == 1 and ("Alfa_(album)" in pedido[0]) != ("Beta" in pedido[0])          # solo uno de los dos (tope 1); Gamma es nuevo


def test_main_sin_antiguos_configurados_no_los_lee(tmp_path, monkeypatch):
    vieja = {"fecha": (HOY - dt.timedelta(days=300)).isoformat(), "criticas": [{"medio": "X"}], "agregadas": {}}
    _ejecutar(tmp_path, monkeypatch, fecha_disco="2024-01-01", cache={"Alfa (album)": vieja, "Beta": dict(vieja)})
    pedido = "".join(u for u in Falso.pedidas if "api.php" in u and "List_of" not in u)
    assert "Alfa" not in pedido and "Beta" not in pedido                  # solo el artículo nuevo (Gamma)
