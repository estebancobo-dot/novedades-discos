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
