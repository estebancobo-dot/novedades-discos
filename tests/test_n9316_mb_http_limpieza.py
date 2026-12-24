"""N9.316: un 503 enfría a todos los hilos; un volcado nuevo no invalida todos los «no encontrado» a la vez; robots por nombre de producto y 5xx."""
import datetime as dt
import time
from types import SimpleNamespace

import pytest

from scraper.http import Caida
from scraper.musicbrainz import MusicBrainz
from tests.red_falsa import Red, navegador


@pytest.fixture
def nav(tmp_path, monkeypatch):
    n = navegador(tmp_path, respetar_robots_txt=True, apis_documentadas=[], crawl_delay_conocido={})
    n.dormido = []
    monkeypatch.setattr(time, "sleep", lambda s: n.dormido.append(s))
    return n


def test_un_503_enfria_a_todos_los_hilos(nav):
    nav.robots = False
    Red(nav, lambda p: (503, "", {"Retry-After": "7"}))
    nav.get("https://musicbrainz.org/ws/2/x")
    nav.dormido.clear()
    nav._esperar("musicbrainz.org")                    # «otro hilo» que llega después
    assert nav.dormido and nav.dormido[0] > 1, nav.dormido


def test_retry_after_en_503(nav):
    nav.robots = False
    Red(nav, lambda p: (503, "", {"Retry-After": "7"}))
    nav.get("https://musicbrainz.org/ws/2/x")
    assert 7 in [round(x) for x in nav.dormido] or any(x >= 7 for x in nav.dormido)


def test_se_apunta_que_contesto_cada_intento(nav):
    """N9.316/N9.128: sin esto no se sabía por qué hacían falta dos peticiones por respuesta buena."""
    nav.robots = False
    Red(nav, [(503, "", {"X-RateLimit-Zone": "global"}), (503, "", {"X-RateLimit-Zone": "ws-ip"}), (502,), "{}"])
    assert nav.get("https://musicbrainz.org/ws/2/x").estado == 200
    c = nav.contadores["musicbrainz.org"]
    assert (c["red"], c["intentos_503_global"], c["intentos_503_ws-ip"], c["intentos_502"]) == (4, 1, 1, 1)


def test_volcado_nuevo_no_invalida_todo_a_la_vez(tmp_path):
    local = SimpleNamespace(version="v2", buscar=lambda *a, **k: None)
    m = MusicBrainz(SimpleNamespace(), str(tmp_path / "mb.json"), 0.86, 10, 10, factor_reintento_max=1, local=local)
    m.volcado_id = "v2"
    hoy = dt.date.today()
    n_vigentes = 0
    for i in range(200):
        k = f"rg:a{i}|t{i}"
        res = {"no_encontrado": (hoy - dt.timedelta(days=i % 5)).isoformat(), "intentos": 1, "volcado": "v1"}   # buscados con el volcado anterior
        n_vigentes += m._no_encontrado_vigente(res, k)
    assert n_vigentes > 150                          # antes: 0 (todos caducaban en cuanto cambiaba el volcado)
    m.escalonar_volcado = False
    assert not m._no_encontrado_vigente({"no_encontrado": hoy.isoformat(), "volcado": "v1"}, "rg:a|b")


def test_robots_grupo_por_nombre_de_producto_y_5xx(nav):
    robots = "User-agent: music-release-tracker-bot\nDisallow: /privado\nCrawl-delay: 5\n\nUser-agent: *\nDisallow:\n"
    Red(nav, lambda p: robots)
    assert nav._permitido("https://ejemplo.org/publico") is True
    assert nav._permitido("https://ejemplo.org/privado/x") is False       # antes: True (el parser veía «mozilla»)
    assert nav.crawl_delay["ejemplo.org"] == 5
    Red(nav, lambda p: (503,))
    with pytest.raises(Caida):                                            # no se lee, pero tampoco se dice que lo prohíba
        nav._permitido("https://caida.org/a")
