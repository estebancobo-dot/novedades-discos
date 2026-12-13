"""referencias: red caída y página vacía no tumban la fase ni salen «ok»."""
import requests

from scraper import referencias


class _Nav:
    def __init__(self, exc=None, texto=""):
        self.exc, self.texto = exc, texto

    def get(self, url):
        if self.exc:
            raise self.exc
        return type("R", (), {"estado": 200, "texto": self.texto})()


REF = {"url": "http://x/", "paginas": 1, "enlace": r"/m/(?P<titulo>[a-z]+)/(?P<artista>[a-z]+)/", "minimo_items": 2}


def test_red_caida():
    items, est = referencias.leer_referencia(_Nav(requests.ConnectionError()), REF)
    assert items == [] and "error de red" in est


def test_pagina_con_pocos_items():
    items, est = referencias.leer_referencia(_Nav(texto="/m/a/b/"), REF)
    assert est.startswith("aviso") and len(items) == 1


def test_ventana_de_anios():
    import datetime as dt
    ref = {"url": "http://x/{anio}/new/", "meses_anio_anterior": 6}
    assert referencias.urls_base(ref, dt.date(2027, 1, 3)) == ["http://x/2027/new/", "http://x/2026/new/"]
    assert referencias.urls_base(ref, dt.date(2026, 9, 1)) == ["http://x/2026/new/"]
    assert referencias.urls_base({"url": "http://x/current-year/"}, dt.date(2027, 1, 3)) == ["http://x/current-year/"]


def test_listenbrainz_como_segunda_referencia():
    import json
    cuerpo = json.dumps({"payload": {"releases": [
        {"release_group_primary_type": "Album", "artist_credit_name": "A", "release_name": "T", "release_tags": ["rock"]},
        {"release_group_primary_type": "Single", "artist_credit_name": "B", "release_name": "S", "release_tags": ["rock"]}]}})
    class N:
        def get(self, url, acepta=None): return type("R", (), {"estado": 200, "texto": cuerpo})()
    items, est = referencias.leer_referencia(N(), {"tipo": "listenbrainz", "minimo_items": 1})
    assert est == "ok" and [i["titulo"] for i in items] == ["T"]
    class Caida:
        def get(self, url, acepta=None): raise requests.ConnectionError()
    assert "error de red" in referencias.leer_referencia(Caida(), {"tipo": "listenbrainz"})[1]


def test_reglas_fijas_en_config():
    import re
    assert "super deluxe" not in open(referencias.__file__).read()          # la regla vive en data/config.yaml
    from scraper.config import cargar_config
    assert re.compile(cargar_config()["validacion"]["rx_extra"]).search("Super Deluxe")
