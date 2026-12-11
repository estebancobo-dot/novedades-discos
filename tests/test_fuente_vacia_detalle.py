"""11-dic: una fuente RSS que sale vacía dice por qué (HTTP, bytes, entradas, entradas sin patrón)."""
import datetime as dt

from scraper import lectores


class _R:
    def __init__(self, estado, texto):
        self.estado, self.texto = estado, texto


class _Nav:
    def __init__(self, r): self.r = r
    def get(self, url, **kw): return self.r


RSS = "<rss><channel><item><title>Noticia sin patrón</title><link>http://x/1</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"


def test_detalle_de_fuente_vacia():
    cfg = {"id": "t", "lector": "rss", "urls": ["http://x/feed"], "patrones": [r"^(?P<artista>[^–]+) – (?P<titulo>.+)$"]}
    res = lectores.leer_rss(_Nav(_R(200, RSS)), cfg, dt.date(2026, 12, 8))
    assert not res.items and "HTTP 200" in res.detalle and "1 entradas" in res.detalle and "1 sin patrón" in res.detalle


def test_detalle_con_http_no_200():
    cfg = {"id": "t", "lector": "rss", "urls": ["http://x/feed"], "patrones": [r"^(?P<artista>[^–]+) – (?P<titulo>.+)$"]}
    res = lectores.leer_rss(_Nav(_R(403, "")), cfg, dt.date(2026, 12, 8))
    assert "HTTP 403" in res.detalle
