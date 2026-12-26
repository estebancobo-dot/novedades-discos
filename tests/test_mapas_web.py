"""N9.661: las reseñas de una revista por su mapa web (scraper/mapas_web.py), sin tocar internet."""
import re

import pytest

from scraper import busqueda_inversa as B, mapas_web as M
from scraper.config import cargar_config
from scraper.http import Bloqueado

CFG = cargar_config()["busqueda_inversa"]
SOBRAN = set(CFG["palabras_de_resena"])
CAB = '<?xml version="1.0" encoding="UTF-8"?>\n'
NS = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'


def mapa(*paginas):
    return CAB + f"<urlset {NS}>" + "".join(f"<url><loc>{u}</loc>" + (f"<lastmod>{f}</lastmod>" if f else "") + "</url>" for u, f in paginas) + "</urlset>"


class Nav:
    def __init__(self, paginas):
        self.paginas, self.pedidas = paginas, []

    def get(self, url, **_):
        self.pedidas.append(url)
        r = self.paginas.get(url, (404, ""))
        if isinstance(r, Exception):
            raise r
        return type("R", (), {"estado": r[0], "texto": r[1], "url": url})()


def test_lee_solo_las_resenas_recientes_y_no_repite():
    nav = Nav({"https://r.example/m.xml": (200, mapa(("https://r.example/album/neon-macaw-letters-to-nora", "2026-05-02"), ("https://r.example/news/neon-macaw-tour", "2026-05-02"),
                                                     ("https://r.example/album/viejo-disco", "2019-01-01"), ("https://r.example/album/2026/05/03/sin_cambio/", None)))})
    f, ind = {"mapa": ["https://r.example/m.xml"], "resena": "/album/"}, {}
    for _ in (1, 2):
        assert M.actualizar(nav, f, ind, "2025-01-01") == 1
        assert [(p["titular"], p["fecha"], p["visto"]) for p in ind["posts"]] == [("neon macaw letters to nora", None, "2026-05-02"), ("sin cambio", "2026-05-03", None)]


def test_de_un_indice_abre_solo_los_mapas_pedidos():
    ind = CAB + f"<sitemapindex {NS}><sitemap><loc>https://r.example/review-1.xml</loc></sitemap><sitemap><loc>https://r.example/news-1.xml</loc></sitemap></sitemapindex>"
    nav, d = Nav({"https://r.example/i.xml": (200, ind), "https://r.example/review-1.xml": (200, mapa(("https://r.example/a/neon-macaw", "2026-05-02")))}), {}
    assert M.actualizar(nav, {"mapa": ["https://r.example/i.xml"], "resena": "/a/", "solo_mapas": "review"}, d, "2025-01-01") == 2 and len(d["posts"]) == 1
    assert "https://r.example/news-1.xml" not in nav.pedidas


@pytest.mark.parametrize("respuesta, error", [(Bloqueado("r.example: página de verificación"), Bloqueado), (ConnectionError("sin red"), ConnectionError), ((500, ""), ConnectionError)])
def test_si_no_se_puede_leer_se_dice_y_lo_que_habia_se_conserva(respuesta, error):
    """La librería calla los errores: un bloqueo tiene que llegar arriba para no volver a pedir, y no se sigue con el resto de mapas."""
    nav, ind = Nav({"https://r.example/1.xml": respuesta}), {"posts": [{"url": "https://r.example/a/x", "titular": "x", "fecha": None}]}
    with pytest.raises(error):
        M.actualizar(nav, {"mapa": ["https://r.example/1.xml", "https://r.example/2.xml"], "resena": "/a/"}, ind, "2025-01-01")
    assert len(ind["posts"]) == 1 and (len(nav.pedidas) == 1) == (error is Bloqueado)


def lista(*enlaces):
    return "<ul>" + "".join(f'<li><a href="{u}"></a><a href="{u}">{t}</a></li>' for u, t in enlaces) + '<li><a href="/reviews/browse/rock/">Rock</a></li></ul>'


def test_lista_de_resenas_por_paginas():
    """La primera vez se leen `paginas`; después se para en la primera sin nada nuevo. Un corte a medias no la da por entera."""
    f = {"lista": "https://r.example/reviews?page={pagina}", "paginas": 3, "resena": r"/reviews/(?!browse/)[^/]+/[^/]+/$", "trozos": 2}
    pags = {f["lista"].format(pagina=n): (200, lista((f"/reviews/neon-macaw/letters-{n}/", "Neon Macaw"))) for n in (1, 2, 3)}
    nav, ind = Nav({**pags, f["lista"].format(pagina=2): ConnectionError("corte")}), {}
    with pytest.raises(ConnectionError):
        M.leer_lista(nav, f, ind)
    assert [p["titular"] for p in ind["posts"]] == ["neon macaw letters 1"] and not ind.get("entera")
    del ind["posts"][0]
    assert M.leer_lista(Nav(pags), f, ind) == 3 and len(ind["posts"]) == 3 and M.leer_lista(Nav(pags), f, ind) == 1
    assert ind["posts"][0]["url"] == "https://r.example/reviews/neon-macaw/letters-1/"


def test_lista_con_el_titular_en_el_enlace_y_pagina_que_cambia():
    f = {"lista": "https://r.example/reviews", "resena": "/recordings/", "texto": r"^(.+?)(?: \([^()]*\))?$"}
    ind = {}
    assert M.leer_lista(Nav({f["lista"]: (200, lista(("/recordings/1", "Neon Macaw – Letters (Skep Wax)")))}), f, ind) == 1 and ind["posts"][0]["titular"] == "Neon Macaw – Letters"
    with pytest.raises(ConnectionError, match="ninguna reseña"):
        M.leer_lista(Nav({f["lista"]: (200, lista())}), f, {})
    with pytest.raises(ConnectionError, match="http 404"):
        M.leer_lista(Nav({}), f, ind)
    assert len(ind["posts"]) == 1


@pytest.mark.parametrize("titular, artista, titulo, vale", [      # casos reales del 24-dic-2026
    ("review pig pen mental madness", "Pig Pen", "Mental Madness", True), ("into oblivion by lamb of god album review", "Lamb of God", "Into Oblivion", True),
    ("behemoth the shit ov god", "Behemoth", "The Shit ov God", True), ("megadeth megadeth album review", "Megadeth", "Megadeth", True),
    ("run the jewels run the jewels 3", "Rún", "Rún", False), ("album review weezer van weezer", "Weezer", "Weezer", False),
    ("queen adam lambert gig review photo gallery", "Adam Lambert", "Adam", False), ("transmissions from europe a telepathy tour diary", "Telepathy", "Transmissions", False),
    ("review yungblud idols ii", "Yungblud", "Idols", False)])
def test_el_titular_solo_puede_llevar_el_artista_y_el_disco(titular, artista, titulo, vale):
    posts = [{"url": "https://r.example/a/" + titular.replace(" ", "-"), "titular": titular, "fecha": None, "visto": "2026-05-02"}]
    d = [{"id": "d", "artista": artista, "titulo": titulo, "fecha": "2026-05-01"}]
    assert bool(B.casar_indice(posts, d, CFG["no_es_resena"], [], 3, 200, {}, SOBRAN)) is vale


def test_la_pagina_que_no_cambia_desde_hace_anos_no_es_de_un_disco_nuevo():
    d = [{"id": "d", "artista": "American Football", "titulo": "American Football", "fecha": "2026-05-01"}]
    x = {"url": "https://r.example/a/1", "titular": "american football american football", "fecha": None}
    casan = lambda visto: bool(B.casar_indice([{**x, "visto": visto}], d, None, [], 3, 200, {}, SOBRAN))
    assert not casan("2022-04-17") and casan("2026-04-28") and casan("2026-12-20") and casan(None)


def test_la_frase_sale_del_resumen_de_la_pagina_y_no_se_vuelve_a_pedir():
    og = '<html><head><meta property="og:description" content="%s"></head></html>'
    posts = [{"url": f"https://r.example/{n}", "titular": "neon macaw letters to nora"} for n in "abc"]
    nav = Nav({"https://r.example/a": (200, og % "An instinct-led, pleasingly unpolished record that rewards patience."), "https://r.example/b": (200, "<html></html>")})
    assert M.pedir_paginas(nav, posts, 2, {}) == 2 and M.pedir_paginas(nav, posts, 0, {}) == 0 and M.pedir_paginas(nav, posts, 9, {}) == 1
    assert [p["frase"] for p in posts] == ["An instinct-led, pleasingly unpolished record that rewards patience.", "", ""] and M.pedir_paginas(nav, posts, 9, {}) == 0


def test_la_nota_sale_de_la_misma_pagina_y_primero_la_de_los_discos_nuevos():
    """N9.682: la revista que ya tenía la frase vuelve a abrirse una sola vez, solo por la nota; una página que falla no se repite."""
    posts = [{"url": f"https://r.example/{n}", "titular": "x", "frase": "Ya estaba."} for n in "abc"]
    nav = Nav({"https://r.example/a": (200, "<p>Score:8/10</p>"), "https://r.example/b": (200, "<p>Sin nota</p>")})
    discos = {"https://r.example/a": {"fecha": "2025-01-01"}, "https://r.example/b": {"fecha": "2026-05-01"}, "https://r.example/c": {"fecha": "2024-01-01"}}
    assert M.pedir_paginas(nav, posts, 1, discos, nota=True) == 1 and posts[1]["nota"] == "" and "nota" not in posts[0]
    assert M.pedir_paginas(nav, posts, 9, discos, frase=False, nota=True) == 2 and [p["nota"] for p in posts] == ["8/10", "", ""]
    assert M.pedir_paginas(nav, posts, 9, discos, nota=True) == 0 and {p["frase"] for p in posts} == {"Ya estaba."}


def test_la_configuracion_de_cada_revista_esta_completa():
    fuentes = {f["id"]: f for f in B.revistas(CFG) if f.get("mapa") or f.get("lista")}
    assert len(fuentes) == len(CFG["por_mapa"]) and len({f["id"] for f in B.revistas(CFG)}) == len(B.revistas(CFG))
    for f in fuentes.values():
        assert f["nombre"] and all(u.startswith("https://") for u in f.get("mapa") or [f["lista"]]) and re.compile(f["resena"])
        assert int(f.get("paginas", 1)) == 1 or "{pagina}" in f["lista"]
