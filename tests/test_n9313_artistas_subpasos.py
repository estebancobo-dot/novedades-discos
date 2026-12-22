"""N9.313 y N9.314: la fase artistas por subpasos (estado, presupuesto de minutos, corte y reanudación) y Wikidata por SPARQL en lotes.
Todo con red simulada y en carpetas temporales: sin internet y sin tocar data/."""
import json
import re
import types
import urllib.parse

import pytest

import scraper.artistas as A
import scraper.wikidata_artistas as W
from scraper import punto_control
from scraper.artistas_estado import Estado, Plazo, huella
from test_artistas import FICHA, RGS, R, entorno, leer      # noqa: F401  (la red falsa y el entorno de la fase)


class Muerte(BaseException):
    """El proceso muere a mitad (como un SIGTERM con os._exit): no la atrapa ningún `except Exception`."""


def _dibujar(entorno, n=100, maximo=1000):
    cfg = A.cargar_config()
    cfg["artistas"] = dict(cfg["artistas"], max_consultas=maximo)
    discos = [{"mbid": f"rg{i:03d}", "mbid_artistas": [f"{i:08d}-0000-0000-0000-000000000000"], "artista": f"Banda {i}"} for i in range(n)]
    (entorno.dir / "discos.json").write_text(json.dumps(discos), encoding="utf-8")
    return cfg


def _red(urls, morir_en=None):
    """Red falsa de 100 artistas: ficha y release-group por MBID; cuenta cada URL de MusicBrainz que contesta."""
    def f(metodo, url, cuerpo):
        if "robots.txt" in url:
            return R(404)
        if "sparql" in url:
            return R(200, {"results": {"bindings": []}})
        if "musicbrainz.org/ws" in url:
            if morir_en and len(urls) + 1 >= morir_en:
                raise Muerte(url)
            urls.append(url)
            return R(200, FICHA if "/artist/" in url else RGS)
        if "popularity/release-group" in url:
            return R(200, [{"release_group_mbid": m, "total_user_count": 7, "total_listen_count": 30} for m in cuerpo["release_group_mbids"]])
        if "popularity/artist" in url:
            return R(200, [{"artist_mbid": m, "total_user_count": 9} for m in cuerpo["artist_mbids"]])
        if "similar-artists" in url:
            return R(200, [])
        return R(404)
    return f


def test_corte_en_la_peticion_60_y_reanudar_con_otra_cache_http_no_repite_ninguna_url(entorno, monkeypatch, tmp_path):
    cfg = _dibujar(entorno)
    monkeypatch.setattr(punto_control, "_guardados", {})
    monkeypatch.setattr(punto_control, "_vaciadores", [])
    hechas1, hechas2 = [], []
    entorno.f = _red(hechas1, morir_en=60)
    with pytest.raises(Muerte):
        A.main([])
    punto_control.vaciar_todo(10)                      # lo que haría el manejador de SIGTERM antes de salir
    assert len(hechas1) == 59
    est1 = json.loads((entorno.dir / "estado_artistas.json").read_text()) if (entorno.dir / "estado_artistas.json").exists() else {}
    assert "fichas_y_discografias" not in est1         # el subpaso no terminó: no consta como hecho

    cfg["rutas"]["cache_http"] = str(tmp_path / "otra_cache_http")     # otra caché HTTP: no puede esconder repeticiones
    entorno.f = _red(hechas2)
    assert A.main([]) == 0
    assert not set(hechas1) & set(hechas2), "se pidió dos veces la misma URL de MusicBrainz"
    assert len(set(hechas1) | set(hechas2)) == 200      # 100 fichas + 100 discografías, ni una más
    assert len(leer(entorno, "cache_artistas.json")) == 100 and len(leer(entorno, "artistas.json")) == 100
    est = leer(entorno, "estado_artistas.json")
    assert est["fichas_y_discografias"]["pendientes"] == 0 and est["fichas_y_discografias"]["hecho"]


def test_segunda_pasada_salta_los_subpasos_hechos_hoy(entorno):
    _dibujar(entorno, n=10)
    urls = []
    entorno.f = _red(urls)
    A.main([])
    assert len(urls) == 20
    n_lb = len([1 for m, u in entorno.sesiones[0].llamadas if "listenbrainz.org" in u])
    assert n_lb > 0
    assert A.main([]) == 0                              # misma carga: ningún subpaso vuelve a empezar
    s2 = entorno.sesiones[1].llamadas
    assert not [1 for m, u in s2 if "listenbrainz.org" in u or "musicbrainz.org/ws" in u]
    est = leer(entorno, "estado_artistas.json")
    assert set(est) >= {"popularidad", "fama_listenbrainz", "parecidos", "fichas_y_discografias"}
    assert all(v["pendientes"] == 0 for v in est.values())


def test_el_presupuesto_de_minutos_corta_guarda_pendientes_y_no_bloquea(entorno, monkeypatch):
    _dibujar(entorno, n=50)

    class PlazoCorto(Plazo):
        def agotado(self):
            self.n = getattr(self, "n", 0) + 1
            self.cortado = self.cortado or self.n > 20            # «se acaban los minutos» en la comprobación 21
            return self.cortado
    monkeypatch.setattr(A, "Plazo", PlazoCorto)
    urls = []
    entorno.f = _red(urls)
    assert A.main([]) == 0                                       # la fase termina bien aunque queden pendientes
    est = leer(entorno, "estado_artistas.json")["fichas_y_discografias"]
    assert est["cortado_por_plazo"] and est["pendientes"] == 30
    hechos = len(leer(entorno, "cache_artistas.json"))
    assert 0 < hechos < 50


def test_un_503_de_la_ficha_no_apunta_fallo_pero_un_404_si(entorno):
    for estado, espera in ((503, False), (404, True)):
        (entorno.dir / "cache_artistas.json").unlink(missing_ok=True)
        entorno.f = lambda m, u, c, e=estado: (R(e) if "/artist/" in u else R(200, RGS) if "release-group?artist" in u else
                                               R(404) if "robots" in u else R(200, []))
        A.main([])
        ficha = leer(entorno, "cache_artistas.json").get("11111111-1111-1111-1111-111111111111", {})
        assert bool(ficha.get("fallo")) is espera, f"HTTP {estado}"


def test_el_orden_es_determinista_con_discos_empatados(entorno, monkeypatch):
    cfg = _dibujar(entorno, n=30)
    (entorno.dir / "discos.json").write_text(json.dumps(list(reversed(json.loads((entorno.dir / "discos.json").read_text())))), encoding="utf-8")
    urls = []
    entorno.f = _red(urls)
    A.main([])
    fichas = [u.split("/artist/")[1].split("?")[0] for u in urls if "/artist/" in u]
    assert fichas == sorted(fichas)


def test_huella_cambia_con_los_datos_y_con_la_configuracion():
    assert huella(["a", "b"], {"x": 1}) == huella(["a", "b"], {"x": 1})
    assert huella(["a", "b"], {"x": 1}) != huella(["a", "c"], {"x": 1})
    assert huella(["a"], {"x": 1}) != huella(["a"], {"x": 2})


def test_estado_solo_salta_si_es_de_hoy_misma_huella_y_sin_pendientes(tmp_path):
    e = Estado(str(tmp_path / "e.json"))
    pl = Plazo(None)
    pl.pendientes = 3
    e.anotar("x", "h", pl, 5)
    assert not e.hecho_hoy("x", "h") and e.pendientes() == {"x": 3}
    pl.pendientes = 0
    e.anotar("x", "h", pl, 5)
    assert e.hecho_hoy("x", "h") and not e.hecho_hoy("x", "otra")
    assert Estado(str(tmp_path / "e.json")).hecho_hoy("x", "h")          # sobrevive al reinicio (está en disco)


# ----------------------------------------------------------------------------------------------- N9.314: parecidos en carril propio
class NavLB:
    def __init__(self):
        self.urls = []

    def get(self, url, usar_cache=False, acepta=None):
        self.urls.append(url)
        return types.SimpleNamespace(estado=200, texto="[]")


def _cfg_parecidos(tmp_path):
    return {"artistas": {"parecidos": {"algoritmo": "a", "maximo": 9000, "guardar_cada": 10}},
            "rutas": {"parecidos_artistas": str(tmp_path / "par.json"), "cache_artistas": str(tmp_path / "c.json")}}


def test_parecidos_corte_en_el_artista_60_de_100_y_la_siguiente_pide_solo_40(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "ruta", lambda r: r)
    monkeypatch.setattr(punto_control, "_guardados", {})
    cfg = _cfg_parecidos(tmp_path)
    discos = [{"mbid_artistas": [f"{i:08d}-0000-0000-0000-000000000000"]} for i in range(100)]

    class Corta(Plazo):
        def agotado(self):
            self.n = getattr(self, "n", 0) + 1
            self.cortado = self.n > 60
            return self.cortado
    nav1, pl1 = NavLB(), Corta(None)
    A.parecidos_artistas(cfg, discos, nav1, pl1)
    assert len(nav1.urls) == 60 and pl1.pendientes == 40
    assert len(json.load(open(tmp_path / "par.json"))) == 60            # guardado a disco
    nav2, pl2 = NavLB(), Plazo(None)
    A.parecidos_artistas(cfg, discos, nav2, pl2)
    assert len(nav2.urls) == 40 and pl2.pendientes == 0
    assert not set(nav1.urls) & set(nav2.urls)


def test_parecidos_plan_b_local_por_generos_y_miembros():
    cache = {"a": {"nombre": "A", "origen": {"genero": ["rock"], "miembro_de": [{"m": "g1"}]}},
             "b": {"nombre": "B", "origen": {"genero": ["rock", "pop"]}},
             "c": {"nombre": "C", "origen": {"genero": ["jazz"], "miembro_de": [{"m": "g1"}]}},
             "d": {"nombre": "D", "origen": {"genero": ["jazz"]}}}
    datos = {"a": {"f": "2026-12-01", "p": []}, "b": {"f": "2026-12-01", "p": [{"m": "x", "n": "X"}]}, "d": {"f": "2026-12-01", "p": []}}
    assert A.parecidos_locales(cache, ["a", "b", "c", "d"], datos) == 2
    assert [x["m"] for x in datos["a"]["p"]] == ["c", "b"]           # c comparte grupo (10), b comparte género (1)
    assert datos["a"]["o"] == "local" and [x["m"] for x in datos["d"]["p"]] == ["c"]
    assert datos["b"]["p"] == [{"m": "x", "n": "X"}] and "o" not in datos["b"]      # lo de ListenBrainz no se toca


# ----------------------------------------------------------------------------------------------- N9.314: Wikidata por SPARQL
def _entidad(i):
    persona = i % 2 == 0
    pais = f"Q{9000 + i % 3}"
    d = lambda p, a, prec=9: {p: [{"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {"value": {"time": f"+{a}-01-01T00:00:00Z", "precision": prec}}}}]}
    claims = {"P31": [{"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {"value": {"id": "Q5" if persona else "Q215380"}}}}],
              "P495": [{"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {"value": {"id": pais}}}}],
              "P18": [{"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {"value": f"Foto {i}.jpg"}}}]}
    claims.update(d("P569", 1950 + i % 40) if persona else d("P571", 1960 + i % 40))
    return {"claims": claims}


PAISES = {f"Q{9000 + k}": {"claims": {"P297": [{"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {"value": iso}}}]}}
          for k, iso in enumerate(("US", "GB", "CA"))}


class NavSparql:
    """Un Wikidata de juguete: contesta la consulta SPARQL con los mismos datos que la API por entidad."""
    def __init__(self, entidades):
        self.entidades, self.posts, self.gets = entidades, [], []

    def post_json(self, url, cuerpo, acepta=None, tipo=None):
        self.posts.append((url, tipo))
        consulta = urllib.parse.parse_qs(cuerpo.decode())["query"][0]
        filas = []
        for q in re.findall(r"wd:(Q\d+)", consulta):
            e = self.entidades[q]
            c = e["claims"]
            val = lambda p: c[p][0]["mainsnak"]["datavalue"]["value"] if p in c else None
            fila = {"q": {"value": "http://www.wikidata.org/entity/" + q}}
            if val("P31")["id"] == "Q5":
                fila["persona"] = {"value": "1"}
            for p, k in (("P569", "p569"), ("P571", "p571")):
                if val(p):
                    fila[k] = {"value": val(p)["time"][1:5]}
            iso = W.pais_iso(PAISES[val("P495")["id"]])
            fila["pais495"] = {"value": iso}
            fila["imagen"] = {"value": "http://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(val("P18"))}
            fila["enwiki"] = {"value": f"Titulo {q}"}
            filas.append(fila)
        return types.SimpleNamespace(estado=200, texto=json.dumps({"results": {"bindings": filas}}))


def test_una_consulta_sparql_de_300_qids_da_lo_mismo_que_la_api_por_artista():
    ents = {f"Q{i}": _entidad(i) for i in range(1, 301)}
    nav = NavSparql(ents)
    filas = W.traer_lote(nav, list(ents))
    assert len(nav.posts) == 1 and nav.posts[0][1] == "application/x-www-form-urlencoded"        # 1 petición en vez de 300
    assert len(filas) == 300
    for q, ent in ents.items():
        api = {k: v for k, v in W.campos(ent, PAISES).items() if k != "miembros"}
        sp = {k: v for k, v in W.campos_sparql(filas[q]).items() if k != "enwiki"}
        assert sp == api, q
        assert W.campos_sparql(filas[q])["enwiki"] == f"Titulo {q}"


def test_biografias_pide_los_titulos_por_sparql_en_lotes_configurables(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "ruta", lambda r: r)
    monkeypatch.setattr(punto_control, "_guardados", {})
    ents = {f"Q{i}": _entidad(i) for i in range(1, 121)}

    class Nav(NavSparql):
        def get(self, url, usar_cache=True, acepta=None):
            self.gets.append(url)
            assert "wbgetentities" not in url                      # con SPARQL no hace falta la API por lotes de 50
            titulos = [urllib.parse.unquote(t) for t in re.search(r"titles=([^&]+)", url).group(1).split("|")]
            return types.SimpleNamespace(estado=200, texto=json.dumps({"query": {"pages": [{"title": t, "extract": f"Bio de {t}."} for t in titulos]}}))
    nav = Nav(ents)
    cfg = {"artistas": {"biografia": {"maximo": 1000, "sparql": {"activo": True, "lote": 50}}}, "rutas": {"cache_bio_artistas": str(tmp_path / "bio.json")}}
    cache = {f"m{i}": {"origen": {"wikidata": f"Q{i}"}} for i in range(1, 121)}
    pl = Plazo(None)
    assert A.biografias(cfg, cache, nav, pl) is None
    assert len(nav.posts) == 3                                      # 120 Q en lotes de 50 → 3 consultas (la API pedía 3 de 50 igualmente, sin país ni fechas)
    bios = json.load(open(tmp_path / "bio.json"))
    assert len(bios) == 120 and bios["Q7"]["t"] == "Bio de Titulo Q7." and pl.pendientes == 0


def test_biografias_si_la_consulta_sparql_falla_usa_la_api_por_entidad(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "ruta", lambda r: r)
    monkeypatch.setattr(punto_control, "_guardados", {})

    class Nav:
        def post_json(self, *a, **k):
            return types.SimpleNamespace(estado=504, texto="")

        def get(self, url, usar_cache=True, acepta=None):
            if "wbgetentities" in url:
                return types.SimpleNamespace(estado=200, texto=json.dumps({"entities": {"Q1": {"sitelinks": {"enwiki": {"title": "Uno"}}}}}))
            return types.SimpleNamespace(estado=200, texto=json.dumps({"query": {"pages": [{"title": "Uno", "extract": "Texto."}]}}))
    cfg = {"artistas": {"biografia": {"sparql": {"activo": True, "lote": 300}}}, "rutas": {"cache_bio_artistas": str(tmp_path / "bio.json")}}
    A.biografias(cfg, {"m": {"origen": {"wikidata": "Q1"}}}, Nav())
    assert json.load(open(tmp_path / "bio.json"))["Q1"]["t"] == "Texto."


def test_el_tamano_de_lote_sparql_esta_en_la_configuracion():
    from scraper.config import cargar_config
    sp = cargar_config()["artistas"]["biografia"]["sparql"]
    assert sp["activo"] and int(sp["lote"]) >= 1
    assert cargar_config()["peticiones"]["intervalos"]["query.wikidata.org"] >= 1
