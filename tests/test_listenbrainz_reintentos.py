"""11-dic: los lotes de ListenBrainz que se cortan se reintentan en vez de perderse.
N9.81-A8: ahora lo hace la capa común (`Navegador.post_json`), con las mismas esperas y sin saltarse bloqueos."""
import json
import time

import pytest
import requests

from scraper import artistas_ficha
from scraper.http import Bloqueado
from tests.red_falsa import Red, navegador


@pytest.fixture
def nav(tmp_path, monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)
    return navegador(tmp_path, respetar_robots_txt=True)


def test_reintenta_tras_un_corte(nav):
    ok = json.dumps([{"artist_mbid": "x", "total_user_count": 5}])
    red = Red(nav, [requests.ConnectionError("reset"), requests.ConnectionError("reset"), ok])
    assert artistas_ficha._json_lb(nav, "https://api.listenbrainz.org/1/popularity/artist", {"artist_mbids": ["x"]})[0]["total_user_count"] == 5
    assert red.llamadas == 3 and red.enviadas[0].method == "POST"


def test_si_siempre_falla_lanza_connectionerror(nav):
    Red(nav, [requests.ConnectionError("reset")] * 3)
    with pytest.raises(ConnectionError):
        artistas_ficha._json_lb(nav, "https://api.listenbrainz.org/1/popularity/artist", {"a": 1})


def test_429_persistente_de_listenbrainz_es_bloqueo(nav):
    red = Red(nav, [(429,)] * 3)
    with pytest.raises(Bloqueado):
        artistas_ficha._json_lb(nav, "https://api.listenbrainz.org/1/popularity/artist", {"a": 1})
    with pytest.raises(Bloqueado):          # la web queda marcada: ya no se pregunta más
        artistas_ficha._json_lb(nav, "https://api.listenbrainz.org/1/popularity/artist", {"a": 1})
    assert red.llamadas == 3
