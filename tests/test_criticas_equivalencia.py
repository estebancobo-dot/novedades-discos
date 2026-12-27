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


@pytest.fixture(autouse=True)
def _hoy():
    """El día de cada prueba, no el de cuando arrancó la tanda: el 25-dic cruzó la medianoche y seis salieron en rojo."""
    global HOY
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
        {"artista": "Cuatro", "titulo": "Delta", "fecha": "2026-05-04", "mbid": "mb-delta"}]}))   # sin artículo en la lista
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


def _ocupada(veces, pedidas):
    """Wikipedia contesta «ocupado» a los artículos las primeras `veces`; una respuesta guardada en caché seguiría diciendo lo mismo."""
    class Maxlag(Falso):
        def get(self, url, usar_cache=True):
            if "List_of_2026_albums" in url:
                return R(_api([("List of 2026 albums", LISTA)]))
            pedidas.append(usar_cache)
            return R(json.dumps({"error": {"code": "maxlag"}})) if len(pedidas) <= veces else Falso.get(self, url)
    return Maxlag


REINTENTOS = {"api": {"activo": True, "lote": 20, "url": "https://x/api.php?titles={titulos}", "reintentos_ocupado": 2, "espera_ocupado_seg": 7}}


def test_wikipedia_ocupada_espera_y_repite_el_lote(tmp_path, monkeypatch, capsys):
    pedidas, esperas = [], []
    monkeypatch.setattr(cw.time, "sleep", esperas.append)
    _ejecutar(tmp_path, monkeypatch, nav=_ocupada(1, pedidas), extra=REINTENTOS)
    assert pedidas == [True, False] and esperas == [7]                 # la segunda, sin la respuesta guardada
    assert set(json.loads((tmp_path / "cache.json").read_text())) == {"Alfa (album)", "Beta", "Gamma"}
    assert "sin leer" not in capsys.readouterr().out


def test_wikipedia_siempre_ocupada_avisa_y_conserva_la_cache(tmp_path, monkeypatch, capsys):
    pedidas = []
    monkeypatch.setattr(cw.time, "sleep", lambda s: None)
    _ejecutar(tmp_path, monkeypatch, nav=_ocupada(99, pedidas), extra=REINTENTOS)
    assert len(pedidas) == 3 and set(json.loads((tmp_path / "cache.json").read_text())) == {"Gamma"}
    assert "2 artículos sin leer (maxlag)" in capsys.readouterr().out


def test_un_articulo_que_no_existe_se_apunta_y_no_se_vuelve_a_pedir(tmp_path, monkeypatch):
    class SinBeta(Falso):
        def get(self, url):
            r = Falso.get(self, url)
            if "List_of" in url:
                return r
            d = json.loads(_api([("Alfa (album)", TABLA)]))
            d["query"]["pages"].append({"title": "Beta", "missing": True})
            return R(json.dumps(d))

    _ejecutar(tmp_path, monkeypatch, nav=SinBeta)
    cache = json.loads((tmp_path / "cache.json").read_text())
    assert cache["Beta"] == {"fecha": HOY.isoformat(), "criticas": [], "agregadas": {}, "v": cw.VERSION_LECTURA}
    otra = tmp_path / "otra"
    otra.mkdir()
    _ejecutar(otra, monkeypatch, nav=SinBeta, cache=cache)
    assert not [u for u in Falso.pedidas if "List_of" not in u]


# ---- N9.103-3.14: refrescar más allá de los 240 días, con tope y sin llamadas inútiles
HOY_ = dt.date(2026, 12, 20)


def _e(dias, criticas=True):
    return {"fecha": (HOY_ - dt.timedelta(days=dias)).isoformat(), "criticas": [{"medio": "X"}] if criticas else [], "agregadas": {}, "v": cw.VERSION_LECTURA}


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


def test_el_articulo_tambien_sale_del_identificador_del_disco(tmp_path, monkeypatch, capsys):
    """N9.106-A4: Delta no está en ninguna lista del año, pero Wikidata une su identificador a su artículo; si Wikidata falla, siguen las listas."""
    class ConWikidata(Falso):
        filas: list = [("mb-delta", "Beta"), ("mb-otro", "Cloud 9 (Megan Moroney song)")]
        titulos: list = [("Uno (album)", "The Uno", "Título"), ("Dos", "Dos", "Igual"), ("Dos (2026 album)", "Dos", "Igual"), ("Tres (song)", "Tres", "Tres")]

        def post_json(self, url, cuerpo, **k):
            assert "2026-01-01" in cuerpo.decode()
            if self.filas is None:
                raise ConnectionError("sin red")
            if "P436" not in cuerpo.decode():                 # la segunda consulta: por artista y título (N9.673)
                return R(json.dumps({"results": {"bindings": [{"t": {"value": t}, "al": {"value": a}, "ql": {"value": q}} for t, a, q in self.titulos]}}))
            return R(json.dumps({"results": {"bindings": [{"m": {"value": m}, "t": {"value": t}} for m, t in self.filas]}}))
    filas = _ejecutar(tmp_path, monkeypatch, nav=ConWikidata, extra={"por_identificador": True})
    assert next(d for d in filas if d["titulo"] == "Delta")["wikipedia"] == "Beta"
    from scraper.wikidata_artistas import articulos_por_mbid, articulos_por_titulo
    assert articulos_por_titulo(ConWikidata(), "2026-01-01", cw.clave_disco) == {cw.clave_disco("Uno", "Título"): "Uno (album)"}      # ni la canción ni el que vale para dos
    assert articulos_por_mbid(ConWikidata(), "2026-01-01") == {"mb-delta": "Beta"}                     # el enlace a la canción no vale


def test_lo_leido_sin_criticas_por_la_version_anterior_se_relee_una_vez():
    d = {"fecha": (HOY - dt.timedelta(days=300)).isoformat()}
    vieja = {"fecha": HOY.isoformat(), "criticas": []}
    assert cw.motivo_lectura(vieja, d, "X", HOY, 14, 0, 240, 120, 365) == "nuevo"
    assert cw.motivo_lectura({**vieja, "v": cw.VERSION_LECTURA}, d, "X", HOY, 14, 0, 240, 120, 365) is None
    pegadas = {**vieja, "criticas": [{"medio": "Pitchfork", "nota": "9.1/108.0/10"}]}              # dos notas leídas como una: se relee aunque el disco sea antiguo
    assert cw.motivo_lectura(pegadas, d, "X", HOY, 14, 0, 240, 120, 365) == "nuevo"
    assert cw.motivo_lectura({**pegadas, "criticas": [{"medio": "Pitchfork", "nota": "9.1/10"}]}, d, "X", HOY, 14, 0, 240, 120, 365) != "nuevo"
    assert cw.motivo_lectura({**vieja, "criticas": [{"medio": "'", "nota": "8/10"}]}, d, "X", HOY, 14, 0, 240, 120, 365) == "nuevo"
