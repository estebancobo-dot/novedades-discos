"""T-A11 (N9.81-C): `artistas.main()` con red simulada: caso normal, bloqueo, 429, corte a mitad y reanudación."""
import json
import time

import pytest
import requests

import scraper.artistas as A
from scraper import artistas_ficha
from scraper.config import cargar_config

MBID = "11111111-1111-1111-1111-111111111111"
FICHA = {"name": "Banda", "country": "US", "area": {"name": "US", "iso-3166-1-codes": ["US"]}, "begin-area": {"name": "Austin"},
         "life-span": {"begin": "1999"}, "type": "Group", "relations": []}
RGS = {"release-groups": [{"id": "rg1", "title": "Uno", "first-release-date": "2020-05-01", "primary-type": "Album"}]}


class R:
    def __init__(self, estado=200, cuerpo=None, cab=None):
        self.status_code, self.headers, self.url = estado, cab or {}, "https://x/"
        self.text = json.dumps(cuerpo) if cuerpo is not None else ""
        self.encoding = self.apparent_encoding = "utf-8"


class Red:
    """Sesión falsa: `rutas` = función (metodo, url, cuerpo) → R o excepción."""
    def __init__(self, f):
        self.f, self.llamadas = f, []

    def get(self, url, **kw):
        self.llamadas.append(("GET", url))
        return self._r(self.f("GET", url, None))

    def post(self, url, data=None, **kw):
        self.llamadas.append(("POST", url))
        return self._r(self.f("POST", url, None if "sparql" in url else json.loads(data)))

    @staticmethod
    def _r(x):
        if isinstance(x, Exception):
            raise x
        return x


def red_normal(metodo, url, cuerpo):
    if "robots.txt" in url:
        return R(404)
    if "sparql" in url:                                 # N9.568: Wikidata no conoce a nadie
        return R(200, {"results": {"bindings": []}})
    if "/artist/" in url:
        return R(200, FICHA)
    if "release-group?artist" in url:
        return R(200, RGS)
    if "popularity/release-group" in url:
        return R(200, [{"release_group_mbid": "rg1", "total_user_count": 7, "total_listen_count": 30}])
    if "popularity/artist" in url:
        return R(200, [{"artist_mbid": MBID, "total_user_count": 99}])
    return R(404)


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    cfg = cargar_config()
    d = tmp_path
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(d / "http"), discos=str(d / "discos.json"), artistas=str(d / "artistas.json"),
                        cache_artistas=str(d / "cache_artistas.json"), estado_artistas=str(d / "estado_artistas.json"), parecidos_artistas=str(d / "parecidos.json"), cache_bio_artistas=str(d / "bio.json"), popularidad=str(d / "pop.json"), popularidad_estado=str(d / "pop_estado.json"), cache_artistas_busqueda=str(d / "busq.json"), fama_artistas=str(d / "fama.json"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalo_por_defecto=0.0, intervalos={})
    cfg["artistas"] = dict(cfg["artistas"], max_consultas=100)
    (d / "discos.json").write_text(json.dumps([{"mbid": "rg1", "mbid_artistas": [MBID], "artista": "Banda"}]), encoding="utf-8")
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(A, "cargar_config", lambda: cfg)
    monkeypatch.setattr(A, "ruta", lambda r: r)
    monkeypatch.setattr(A, "RAIZ", str(d))
    sesiones = []
    original = A.Navegador

    def crear(config, raiz):
        n = original(config, raiz)
        n.sesion = Red(entorno.f)
        sesiones.append(n.sesion)
        return n
    monkeypatch.setattr(A, "Navegador", crear)
    entorno.f, entorno.sesiones, entorno.dir = red_normal, sesiones, d
    return entorno


def leer(entorno, nombre):
    return json.loads((entorno.dir / nombre).read_text(encoding="utf-8"))


def test_caso_normal_guarda_origen_discografia_popularidad_y_fama(entorno):
    assert A.main([]) == 0
    a = leer(entorno, "artistas.json")[MBID]
    assert a["origen"]["pais"] == "US" and a["origen"]["ciudad"] == "Austin" and a["discografia"][0]["t"] == "Uno"
    assert leer(entorno, "pop.json")["rg1"] == {"oyentes": 7, "escuchas": 30}
    assert leer(entorno, "fama.json")["lb"][MBID] == 99


def test_reanudacion_no_repite_lo_ya_pedido(entorno):
    A.main([])
    n1 = len(entorno.sesiones[0].llamadas)
    A.main([])                                  # misma carga: la ficha y la discografía vienen de la caché
    mb = [u for m, u in entorno.sesiones[1].llamadas if "musicbrainz.org/ws" in u]
    assert n1 > 0 and mb == []


def test_bloqueo_de_musicbrainz_para_ese_servidor_pero_no_los_demas(entorno, capsys):
    entorno.f = lambda m, u, c: R(403, {"x": 1}) if "musicbrainz.org/ws" in u else red_normal(m, u, c)
    assert A.main([]) == 1                      # T-A7: un bloqueo deja la fase con aviso
    assert "por bloqueo (T-A7) en MusicBrainz" in capsys.readouterr().out
    assert [u for m, u in entorno.sesiones[0].llamadas if "musicbrainz.org/ws" in u] == [next(u for m, u in entorno.sesiones[0].llamadas if "musicbrainz.org/ws" in u)]   # una sola, no insiste
    assert leer(entorno, "pop.json")["rg1"]["oyentes"] == 7


def test_429_persistente_de_listenbrainz_se_avisa_y_no_se_insiste(entorno, capsys):
    entorno.f = lambda m, u, c: R(429) if "listenbrainz.org" in u else red_normal(m, u, c)
    assert A.main([]) == 1
    assert "en ListenBrainz" in capsys.readouterr().out
    ll = entorno.sesiones[0].llamadas
    assert len([1 for m, u in ll if "//api.listenbrainz.org" in u]) == 3       # 1 + 2 reintentos, y para
    assert len([1 for m, u in ll if "//labs.api.listenbrainz.org" in u]) <= 3   # N9.314: parecidos va en su carril; su web también para sola
    assert MBID in leer(entorno, "artistas.json")                                                  # lo de MusicBrainz sí se guardó


def test_corte_de_red_a_mitad_guarda_lo_hecho_y_la_siguiente_sigue(entorno):
    cortar = {"si": True}

    def f(m, u, c):
        if "release-group?artist" in u and cortar["si"]:
            return requests.ConnectionError("corte")
        return red_normal(m, u, c)
    entorno.f = f
    A.main([])
    a = leer(entorno, "artistas.json")[MBID]
    assert a["origen"]["pais"] == "US" and "discografia" not in a            # la ficha se guardó; la discografía queda pendiente
    cortar["si"] = False
    A.main([])
    assert leer(entorno, "artistas.json")[MBID]["discografia"][0]["t"] == "Uno"


def test_n9100_llamadas_por_artista_no_crecen_y_la_ficha_vieja_se_recarga(entorno):
    """Una ficha (con relaciones: miembros/colaboraciones) + una página de discografía por artista, como antes; la salida
    lleva lb y la fecha de la ficha nueva; una ficha guardada con wd_visto=True (formato viejo) se vuelve a pedir una vez."""
    entorno.dir.joinpath("cache_artistas.json").write_text(json.dumps({MBID: {"origen": {"pais": "US"}, "wd_visto": True, "fecha_discografia": time.strftime("%Y-%m-%d")}}))
    A.main([])
    mb = [u for m, u in entorno.sesiones[0].llamadas if "musicbrainz.org/ws" in u]
    assert len(mb) == 1 and "artist-rels" in mb[0]                      # la ficha vieja se recargó; la discografía no caducó
    e = leer(entorno, "artistas.json")[MBID]
    assert e["wd_visto"] == artistas_ficha.VERSION_FICHA and e["origen"]["lb"] == 99 and e["origen"]["inicio"] == "1999"
    A.main([])
    assert len([1 for m, u in entorno.sesiones[1].llamadas if "musicbrainz.org/ws" in u]) == 0


def test_n9103_salidas_fechas_y_segunda_pasada_sin_peticiones(entorno):
    """5.2 (parecidos, índice y biografías existen tras la carga), 5.5 (fechas por campo), 5.6 (discos por artista), 5.11 (estado de popularidad)."""
    cfg = A.cargar_config()
    cfg["rutas"].update(parecidos_artistas=str(entorno.dir / "par.json"), indice_artistas=str(entorno.dir / "idx.json"),
                        cache_bio_artistas=str(entorno.dir / "bio.json"), artistas_discos=str(entorno.dir / "ad.json"))
    cfg["artistas"]["parecidos"] = dict(cfg["artistas"]["parecidos"], activo=True)
    base = entorno.f
    entorno.f = lambda m, u, c: R(200, []) if "similar-artists" in u else base(m, u, c)
    assert A.main([]) == 0
    for n in ("par.json", "idx.json", "bio.json", "ad.json", "pop_estado.json"):
        assert (entorno.dir / n).exists(), n
    e = leer(entorno, "cache_artistas.json")[MBID]
    assert e["fecha_ficha"] and e["fecha_discografia"] and e["rg_total"] >= 1 and "truncada" not in e
    assert leer(entorno, "pop_estado.json")["rg1"]["r"] == "dato"
    assert leer(entorno, "ad.json")[MBID][0]["metodo"] == "disco_mb"
    A.main([])
    seg = [u for m, u in entorno.sesiones[1].llamadas if "robots" not in u]
    assert [u for u in seg if "musicbrainz.org/ws" in u] == [] and not [u for u in seg if "popularity/release-group" in u]
