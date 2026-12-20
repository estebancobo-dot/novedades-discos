"""N9.103-3.9: lectores de Pitchfork y Consequence, SIN red (fixtures en tests/fixtures/medios/; las *_SINTETICA no son páginas reales)."""
import os

from scraper.medios_lectores import (leer_ficha, leer_feed_pitchfork, parsear_feed_pitchfork, parsear_ficha_consequence,
                                     parsear_ficha_pitchfork, parsear_sitemap, url_permitida_medio)
from scraper.resenas import fusionar_resenas, nota_10

F = os.path.join(os.path.dirname(__file__), "fixtures", "medios")
leer = lambda n: open(os.path.join(F, n), encoding="utf-8").read()


class Nav:
    def __init__(self, texto, estado=200):
        self.texto, self.estado, self.pedidas = texto, estado, []

    def get(self, url):
        self.pedidas.append(url)
        return type("R", (), {"estado": self.estado, "texto": self.texto})()


def test_feed_pitchfork():
    l = parsear_feed_pitchfork(leer("pitchfork_feed.xml"))
    assert len(l) == 3 and l[0]["url"] == "https://pitchfork.com/reviews/albums/van-morrison-veedon-fleece/"
    assert l[1]["album"] == "Wildflower" and l[1]["autor"] == "Philip Sherburne" and "?" not in l[1]["url"]


def test_ficha_pitchfork_real():
    r = parsear_ficha_pitchfork(leer("pitchfork_ficha.html"), "https://pitchfork.com/reviews/albums/joanne-robertson-wildflower/")
    assert (r["artista"], r["album"], r["nota"], r["fecha"]) == ("Joanne Robertson", "Wildflower", "8/10", "2026-12-19")
    assert r["autor"] == "Philip Sherburne" and nota_10(r["nota"]) == 8.0 and r["medio"] == "Pitchfork"


def test_ficha_pitchfork_sin_nota_no_se_inventa():
    assert parsear_ficha_pitchfork(leer("pitchfork_ficha.html").replace('"score":8', '"score":null')) is None
    assert parsear_ficha_pitchfork("<html></html>") is None


def test_ficha_consequence_sintetica():
    r = parsear_ficha_consequence(leer("consequence_ficha_SINTETICA.html"), "https://consequence.net/2026/12/album-ejemplo-review/")
    assert (r["artista"], r["album"], r["nota"], r["autor"], r["fecha"]) == ("Artista Ejemplo", "Album Ejemplo", "B+", "Autor Ejemplo", "2026-12-01")
    assert nota_10(r["nota"]) == 8.5
    assert parsear_ficha_consequence(leer("consequence_ficha_SINTETICA.html").replace("B+", "Positive")) is None


def test_sitemap():
    assert parsear_sitemap(leer("consequence_sitemap_SINTETICO.xml"))[0].endswith("album-ejemplo-review/")


def test_urls_vetadas_no_se_piden():
    assert not url_permitida_medio("pitchfork", "https://pitchfork.com/search/?query=x")
    assert not url_permitida_medio("pitchfork", "https://pitchfork.com/reviews/albums/x/?utm=1")
    assert not url_permitida_medio("consequence", "https://consequence.net/feed/")
    assert url_permitida_medio("consequence", "https://consequence.net/2026/12/a-review/")
    nav = Nav(leer("pitchfork_ficha.html"))
    assert leer_ficha(nav, "pitchfork", "https://pitchfork.com/search/?query=x") is None and nav.pedidas == []


def test_solo_se_lee_lo_que_la_tabla_dice_leer():
    nav = Nav("<html/>")
    assert leer_ficha(nav, "clash", "https://www.clashmusic.com/reviews/x") is None      # descartado (403 Cloudflare)
    assert leer_ficha(nav, "allmusic", "https://www.allmusic.com/album/x") is None
    assert nav.pedidas == []


def test_leer_ficha_y_feed_con_navegador_falso_y_errores():
    r = leer_ficha(Nav(leer("pitchfork_ficha.html")), "pitchfork", "https://pitchfork.com/reviews/albums/joanne-robertson-wildflower/")
    assert r["nota"] == "8/10"
    assert leer_ficha(Nav("x", 403), "pitchfork", "https://pitchfork.com/reviews/albums/x/") is None
    assert len(leer_feed_pitchfork(Nav(leer("pitchfork_feed.xml")))) == 3 and leer_feed_pitchfork(Nav("", 404)) == []


def test_se_fusiona_con_lo_que_ya_habia():
    r = parsear_ficha_pitchfork(leer("pitchfork_ficha.html"), "https://pitchfork.com/reviews/albums/joanne-robertson-wildflower/")
    d = {"resenas": [{"nombre": "Pitchfork", "url": None, "nota": None}]}
    assert fusionar_resenas(d, [r], "pitchfork") == 0 and d["resenas"][0]["nota"] == "8/10"
