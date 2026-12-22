"""Revistas cuya nota, fecha o título están dentro de la página de cada reseña: se leen con la configuración real de data/fuentes.yaml
sobre trozos de sus páginas de verdad (22-dic-2026)."""
import datetime as dt

import pytest

from scraper.config import cargar_config, cargar_fuentes
from scraper.lectores import leer_fuente, nota_de_estrellas

FUENTES = {f["id"]: f for f in cargar_fuentes(cargar_config())}


def leer(nav_falso, fuente, paginas):
    nav = nav_falso(paginas)
    return leer_fuente(nav, FUENTES[fuente], dt.date(2026, 12, 22), dt.date(2024, 12, 18)), nav


def _louder(url, titular, fecha):
    return f'''<div class="listingResult"><a class="article-link" href="{url}"><article><div class="content"><header>
    <div class="article-name">{titular}</div><p class="byline">By <span>Classic Rock</span> Published
    <time datetime="{fecha}T09:09:10Z">14 December 26</time></p></header></div></article></a></div>'''


def test_louder_fecha_ficha_y_solo_discos(nav_falso):
    disco, tocadiscos = "https://www.loudersound.com/music/albums/king-crimson-islands", "https://www.loudersound.com/tech/tocadiscos-review"
    ficha = '''<script type="application/ld+json">{"@type": "Product", "name": "King Crimson: Islands", "review": {"@type": "Review",
    "reviewRating": {"@type": "Rating", "ratingValue": "3.1", "bestRating": "5"}}}</script><p>x</p>'''
    r, _ = leer(nav_falso, "louder", {FUENTES["louder"]["urls"][0]: _louder(disco, "King Crimson ramp up the skronk on Islands", "2026-12-14")
                                      + _louder(tocadiscos, "Quite possibly the quietest record player", "2026-12-18"), disco: ficha})
    (it,) = r.items
    assert (it.url, it.mencion, it.nota, it.fecha_publicacion) == (disco, "King Crimson: Islands", "3.1/5", dt.date(2026, 12, 14))


def test_louder_sin_ficha_conserva_el_titular(nav_falso):
    disco = "https://www.loudersound.com/music/albums/x"
    r, _ = leer(nav_falso, "louder", {FUENTES["louder"]["urls"][0]: _louder(disco, "Un titular cualquiera", "2026-12-14"),
                                      disco: '<script type="application/ld+json">{roto</script><p>x</p>'})
    assert [(i.mencion, i.nota) for i in r.items] == [("Un titular cualquiera", None)]


def test_the_line_of_best_fit_artista_titulo_fecha_y_nota(nav_falso):
    u = "https://www.thelineofbestfit.com/albums/father-hell-turns-searching-into-liberation"
    pagina = '''<script type="application/ld+json">{"datePublished": "2026-12-17T12:00:00+00:00"}</script>
    <h1>Father Hell turns searching into scrappy liberation</h1><h2>Father Hell</h2><h3>"Trust Some Machines"</h3>
    <p>Release date: 04 December 2026</p><div>7/10</div><p>17 December 2026, 12:00</p>'''
    r, _ = leer(nav_falso, "tlobf", {FUENTES["tlobf"]["urls"][0]: f'<a href="{u}"><h2>Father Hell turns searching into scrappy liberation</h2></a>', u: pagina})
    (it,) = r.items
    assert (it.artista, it.titulo, it.mencion, it.nota) == ("Father Hell", "Trust Some Machines", None, "7/10")
    assert (it.fecha, it.fecha_tipo, it.fecha_publicacion) == (dt.date(2026, 12, 4), "lanzamiento", dt.date(2026, 12, 17))
    assert r.fecha_min == dt.date(2026, 12, 17)      # la lista no trae fechas: la más antigua sale de dentro


def test_get_ready_to_rock_nota_en_asteriscos(nav_falso):
    u = "https://getreadytorock.me.uk/blog/2026/12/album-review-jan-akkerman-candles-rouge/"
    rss = f'''<rss><channel><item><title>Album review: JAN AKKERMAN &#8211; Candles Rouge</title><link>{u}</link>
    <pubDate>Mon, 14 Dec 2026 10:00:00 +0000</pubDate><description>Texto</description></item></channel></rss>'''
    pagina = "<p>At 80 that’s all you can ask for really.</p><p>***1/2</p><p>Review by David Randall</p><p>***** Out of this world</p>"
    r, _ = leer(nav_falso, "getreadytorock", {FUENTES["getreadytorock"]["urls"][0]: rss, u: pagina})
    assert [(i.artista, i.titulo, i.nota) for i in r.items] == [("JAN AKKERMAN", "Candles Rouge", "3.5/5")]


def test_wordpress_trae_los_nombres_de_las_etiquetas(nav_falso):
    import json

    from scraper.lectores import leer_wp_rest
    post = {"id": 1, "date": "2026-05-19T10:00:00", "title": {"rendered": "REVIEW: Drayton Farley Leans Into the Ache on “A Heavy Duty Heart”"},
            "link": "https://x/1", "excerpt": {"rendered": "Texto"}, "class_list": ["post-1", "category-reviews", "tag-drayton-farley"]}

    class Nav:
        def get(self, url, **k):
            assert "class_list" in url
            return type("R", (), {"estado": 200, "texto": json.dumps([post]), "url": url})()

    f = {**FUENTES["americanahighways"], "wp_rest": {"per_page": 100, "max_paginas": 1}}
    (it,) = leer_wp_rest(Nav(), f, dt.date(2026, 12, 22), dt.date(2024, 12, 18)).items
    assert it.nombres == ["drayton farley"] and it.titulo == "A Heavy Duty Heart"


@pytest.mark.parametrize("v,n", [("****", "4/5"), ("***1/2", "3.5/5"), ("*** 1/2", "3.5/5"), ("7/10", "7/10"), ("******", "******")])
def test_nota_de_estrellas(v, n):
    assert nota_de_estrellas(v) == n


def test_bandcamp_daily_sigue_paginas_hasta_la_ventana_y_no_abre_lo_anterior(nav_falso):
    base = FUENTES["bandcampdaily"]["urls"][0]

    def lista(*dias):
        return "".join(f'<a href="{base}/essential-releases-{d}">Essential Releases</a>' for d in dias)
    disco = '<p>Robert Deeble</p><a href="https://robertdeeble.bandcamp.com/album/the-space-between-us">The Space Between Us</a>'
    r, nav = leer(nav_falso, "bandcampdaily", {base: lista("april-10-2026"), base + "?page=2": lista("august-1-2025", "may-3-2024"),
                                               base + "?page=3": lista("april-5-2024"), base + "/essential-releases-august-1-2025": disco,
                                               base + "/essential-releases-april-10-2026": "<p>nada</p>"})
    assert [(i.artista, i.titulo, i.fecha_publicacion) for i in r.items] == [("Robert Deeble", "The Space Between Us", dt.date(2025, 8, 1))]
    assert r.fin == "fecha" and not [u for u in nav.pedidas if u.endswith("2024") or u.endswith("page=4")]
