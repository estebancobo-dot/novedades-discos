"""11-dic: los lotes de ListenBrainz que se cortan se reintentan en vez de perderse.
N9.81-A8: ahora lo hace la capa común (`Navegador.post_json`), con las mismas esperas y sin saltarse bloqueos."""
import json
import time

import pytest
import requests

from scraper import artistas_ficha
from scraper.config import cargar_config
from scraper.http import Bloqueado, Navegador


class Resp:
    def __init__(self, estado=200, texto="", cab=None, url="https://api.listenbrainz.org/1/popularity/artist"):
        self.status_code, self.text, self.headers, self.url = estado, texto, cab or {}, url
        self.encoding, self.apparent_encoding = "utf-8", "utf-8"


class Sesion:
    """Red simulada: `guion` es una lista de respuestas o excepciones, en orden, para get y post."""
    def __init__(self, guion):
        self.guion, self.llamadas = list(guion), []

    def _sig(self, metodo, url, kw):
        self.llamadas.append((metodo, url, kw))
        x = self.guion.pop(0)
        if isinstance(x, Exception):
            raise x
        return x

    def get(self, url, **kw):
        return self._sig("GET", url, kw)

    def post(self, url, **kw):
        return self._sig("POST", url, kw)


@pytest.fixture
def nav(tmp_path, monkeypatch):
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalo_por_defecto=0.0, intervalos={})
    monkeypatch.setattr(time, "sleep", lambda s: None)
    return Navegador(cfg, str(tmp_path))


def test_reintenta_tras_un_corte(nav):
    ok = Resp(200, json.dumps([{"artist_mbid": "x", "total_user_count": 5}]))
    nav.sesion = Sesion([requests.ConnectionError("reset"), requests.ConnectionError("reset"), ok])
    assert artistas_ficha._json_lb(nav, "https://api.listenbrainz.org/1/popularity/artist", {"artist_mbids": ["x"]})[0]["total_user_count"] == 5
    assert len(nav.sesion.llamadas) == 3 and nav.sesion.llamadas[0][0] == "POST"


def test_si_siempre_falla_lanza_connectionerror(nav):
    nav.sesion = Sesion([requests.ConnectionError("reset")] * 3)
    with pytest.raises(ConnectionError):
        artistas_ficha._json_lb(nav, "https://api.listenbrainz.org/1/popularity/artist", {"a": 1})


def test_429_persistente_de_listenbrainz_es_bloqueo(nav):
    nav.sesion = Sesion([Resp(429)] * 3)
    with pytest.raises(Bloqueado):
        artistas_ficha._json_lb(nav, "https://api.listenbrainz.org/1/popularity/artist", {"a": 1})
    with pytest.raises(Bloqueado):          # la web queda marcada: ya no se pregunta más
        artistas_ficha._json_lb(nav, "https://api.listenbrainz.org/1/popularity/artist", {"a": 1})
    assert len(nav.sesion.llamadas) == 3
