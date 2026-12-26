"""N9.626: Discogs, Tidal y la base común de los servicios, sin red: qué preguntan, qué recuerdan y cuándo se callan."""
import datetime as dt
import json
from types import SimpleNamespace

import pytest

from scraper.http import Bloqueado, Prohibido, Respuesta
from scraper.servicios.comun import Servicio
from scraper.servicios.discogs import Discogs, aplicar_intervalo_con_clave
from scraper.servicios.tidal import Tidal

HOY = dt.date.today()
DIAS = lambda n: (HOY + dt.timedelta(days=n)).isoformat()


@pytest.fixture(autouse=True)
def _hoy():
    """El día de cada prueba, no el de cuando arrancó la tanda: el 25-dic cruzó la medianoche y seis salieron en rojo."""
    global HOY
    HOY = dt.date.today()
API = "https://api.discogs.com/"


class Nav:
    def __init__(self, paginas):
        self.paginas, self.pedidas = paginas, []

    def get(self, url, acepta=None):
        self.pedidas.append(url)
        v = self.paginas.get(url, 404) if isinstance(self.paginas, dict) else self.paginas
        if isinstance(v, Exception):
            raise v
        return Respuesta(url, v, "") if isinstance(v, int) else Respuesta(url, 200, v if isinstance(v, str) else json.dumps(v))


def crear(clase, tmp_path, paginas, **cfg):
    return clase(Nav(paginas), cfg, str(tmp_path / "c.json"))


# ------------------------------------------------------------------------------------------------------ Discogs
def test_la_clave_de_discogs_va_en_la_cabecera_y_nunca_en_la_direccion(monkeypatch, tmp_path):
    """22-dic: iba en la dirección, la dirección se guardaba con la página y la clave acabó en el historial público."""
    monkeypatch.setenv("DISCOGS_TOKEN", "SECRETA")
    nav = SimpleNamespace(cabeceras_host={}, intervalos={})
    assert aplicar_intervalo_con_clave(nav, {"discogs": {"intervalo_con_token": 1.1}}) == 1.1
    assert nav.cabeceras_host == {"api.discogs.com": {"Authorization": "Discogs token=SECRETA"}} and nav.intervalos == {"api.discogs.com": 1.1}
    d = crear(Discogs, tmp_path, {API + "releases/5": {"styles": ["Country Rock"]}})
    d.discogs("https://www.discogs.com/release/5-x", None, "T")
    d.guardar()
    assert not any("SECRETA" in u or "token" in u for u in d.nav.pedidas) and "SECRETA" not in (tmp_path / "c.json").read_text()


def test_sin_clave_o_sin_ajuste_el_ritmo_de_discogs_no_cambia(monkeypatch):
    nav = SimpleNamespace(cabeceras_host={}, intervalos={})
    monkeypatch.delenv("DISCOGS_TOKEN", raising=False)
    assert aplicar_intervalo_con_clave(nav, {"discogs": {"intervalo_con_token": 1.1}}) is None and nav.cabeceras_host == nav.intervalos == {}
    monkeypatch.setenv("OTRA", "x")
    assert aplicar_intervalo_con_clave(nav, {"discogs": {"variable_token": "OTRA"}}) is None and nav.intervalos == {} and "api.discogs.com" in nav.cabeceras_host


def test_generos_por_el_enlace_del_disco(tmp_path):
    d = crear(Discogs, tmp_path, {API + "masters/12": {"styles": ["Honky Tonk", "Rock"], "genres": ["Rock"]}, API + "releases/7": {}})
    for _ in range(2):                                                          # la segunda sale de la caché
        assert d.discogs("https://www.discogs.com/es/master/12-Algo", "https://www.discogs.com/artist/9", "T") == ["Honky Tonk", "Rock"]
    assert d.discogs("https://www.discogs.com/release/7", None, "T") == [] and d.nav.pedidas == [API + "masters/12", API + "releases/7"]


def test_generos_buscando_el_disco_entre_los_del_artista(tmp_path):
    lista = API + "artists/9/releases?sort=year&sort_order=desc&per_page=40"
    paginas = {lista: {"releases": [{"id": 1, "title": "Otra cosa"}, {"id": 2, "title": "Dandelion", "type": "master"}, {"id": 3, "title": "Midnight", "type": "release"}]},
               API + "masters/2": {"genres": ["Country"]}, API + "releases/3": {"genres": ["Blues"]}}
    d = crear(Discogs, tmp_path, paginas)
    artista = "https://www.discogs.com/artist/9-Ella"
    assert d.discogs(None, artista, "Dandelion") == ["Country"] and d.discogs(None, artista, "Midnight") == ["Blues"]
    assert d.discogs(None, artista, "No esta en la lista") == []                # el que más se parece no se parece bastante
    n = len(d.nav.pedidas)
    assert d.discogs(None, artista, "DANDELION") == ["Country"] and d.discogs(None, artista, "No esta en la lista") == [] and len(d.nav.pedidas) == n
    assert d.discogs(None, None, "T") == [] and d.discogs("https://otra.com/release/1", "https://otra.com/artist/x", "T") == [] and len(d.nav.pedidas) == n


def test_lo_que_no_existe_se_recuerda_sesenta_dias_y_un_fallo_no(tmp_path):
    d = crear(Discogs, tmp_path, {API + "releases/6": 500})
    disco, artista = "https://www.discogs.com/release/5", "https://www.discogs.com/artist/9"
    for _ in range(2):
        assert d.discogs(disco, None, "T") == d.discogs(None, artista, "T") == d.discogs("https://www.discogs.com/release/6", None, "T") == []
    assert len(d.nav.pedidas) == 4 and d.nav.pedidas.count(API + "releases/6") == 2      # el 500 se vuelve a intentar; los 404, no
    assert d.cache == {"no404:dg:release:5": HOY.isoformat(), "no404:dga:9|t": HOY.isoformat()}
    d.cache["no404:dg:release:5"] = DIAS(-59)
    d.discogs(disco, None, "T")
    assert len(d.nav.pedidas) == 4
    d.cache["no404:dg:release:5"] = DIAS(-60)
    d.discogs(disco, None, "T")
    assert len(d.nav.pedidas) == 5


# -------------------------------------------------------------------------------------------------------- Tidal
@pytest.mark.parametrize("estado,vivo,dias", [(200, True, 60), (404, False, 14)])
def test_enlace_de_tidal_vivo_o_muerto_se_recuerda(tmp_path, estado, vivo, dias):
    t = crear(Tidal, tmp_path, "pagina" if estado == 200 else 404)
    assert t.tidal_vivo("u") is vivo and t.tidal_vivo("u") is vivo and t.nav.pedidas == ["u"]
    assert t.cache["tidal:u"] == {"vivo": vivo, "hasta": DIAS(dias)}
    t.cache["tidal:u"]["hasta"] = DIAS(-1)
    t.tidal_vivo("u")
    assert t.nav.pedidas == ["u", "u"]


def test_si_tidal_no_contesta_se_deja_el_enlace_y_si_bloquea_no_se_insiste(tmp_path):
    for x in (500, ConnectionError("x"), Prohibido("robots")):
        t = crear(Tidal, tmp_path, x)
        assert t.tidal_vivo("u") is True and t.cache == {} and t.bloqueos == {}
    t = crear(Tidal, tmp_path, Bloqueado("captcha"))
    assert t.tidal_vivo("u") and t.tidal_vivo("v") and t.nav.pedidas == ["u"] and t.bloqueos == {"tidal": "captcha"}
    t = crear(Tidal, tmp_path, 404, tidal={"max_por_carga": 1, "dias_muerto": 3})
    assert t.tidal_vivo("u") is False and t.tidal_vivo("v") is True and t.nav.pedidas == ["u"] and t.cache["tidal:u"]["hasta"] == DIAS(3)


# ------------------------------------------------------------------------------------------------------- comun
def test_cada_peticion_se_cuenta_y_un_bloqueo_para_ese_servicio(tmp_path):
    s = crear(Servicio, tmp_path, {"ok": {"a": 1}, "vacia": {}, "rota": "<html>", "mal": 503, "corte": ConnectionError("x"), "robots": Prohibido("x"), "alto": Bloqueado("captcha")})
    assert [s._json("x", u) for u in ("ok", "vacia", "rota", "mal", "corte", "robots")] == [{"a": 1}, {}, None, None, None, None]
    assert (s.consultas["x"], s.reales["x"], s.de_cache["x"], s.fallos["x"], s.vacias["x"]) == (4, 4, 0, 4, 1)
    assert s._json("x", "alto") is None and s._json("x", "ok") is None and s.nav.pedidas[-1] == "alto" and s.bloqueos == {"x": "captcha"}
    assert s._json("y", "ok") == {"a": 1}                                       # los demás servicios siguen


def test_aviso_de_servicio_que_contesta_sin_datos(tmp_path):
    s = crear(Servicio, tmp_path, {})
    s.consultas.update({"malo": 30, "justo": 30, "pocas": 29}), s.fallos.update({"malo": 20, "justo": 24, "pocas": 29}), s.vacias.update({"malo": 5})
    assert s.avisos() == ["malo: 25 de 30 respuestas sin datos (83 %)"]


def test_la_cache_se_guarda_a_ratos_y_se_vuelve_a_leer(tmp_path):
    s = crear(Servicio, tmp_path, {}, guardar_cada_seg=1000)
    s.cache["ñ"] = 1
    assert s.guardar_a_ratos() is False and not (tmp_path / "c.json").exists()
    s.cfg["guardar_cada_seg"] = 0
    assert s.guardar_a_ratos() is True and crear(Servicio, tmp_path, {}).cache == {"ñ": 1}
    assert crear(Servicio, tmp_path, {})._no_existe("x") is False
