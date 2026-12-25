"""Lectores de fuentes (RSS y páginas) con páginas de ejemplo, sin red."""
import datetime as dt

from scraper import lectores
from scraper.config import cargar_yaml
from scraper.lectores import _urls, leer_fuente

RSS = """<?xml version="1.0"?><rss><channel>
<item><title>Margo Price – Hard Headed Woman | Album Review</title><link>https://x.example/1</link>
 <pubDate>Fri, 20 Nov 2026 10:00:00 +0000</pubDate><category>Americana</category>
 <description>Rating: 8/10. Category: Country / Americana Label: Loma Vista Release Date: 2026-11-13</description></item>
<item><title>Some Band – Old Record (Reissue) | Album Review</title><link>https://x.example/2</link>
 <pubDate>Thu, 19 Nov 2026 10:00:00 +0000</pubDate></item>
<item><title>Interview with a producer</title><link>https://x.example/3</link>
 <pubDate>Wed, 18 Nov 2026 10:00:00 +0000</pubDate></item>
<item><title>Margo Price – Hard Headed Woman | Album Review</title><link>https://x.example/1</link>
 <pubDate>Fri, 20 Nov 2026 10:00:00 +0000</pubDate></item>
</channel></rss>"""

RSS_VIEJO = """<?xml version="1.0"?><rss><channel>
<item><title>Old Artist – Old Album | Album Review</title><link>https://x.example/9</link>
 <pubDate>Mon, 05 Jan 2026 10:00:00 +0000</pubDate></item></channel></rss>"""


def cfg_rss(**extra):
    c = {"id": "prueba", "nombre": "Prueba", "lector": "rss", "rol": "resena", "familia": "country",
         "urls": ["https://x.example/feed"],
         "patrones": [r"^(?P<artista>.+?)\s+[–-]\s+(?P<titulo>.+?)\s*\|\s*Album Review\s*$"]}
    c.update(extra)
    return c


def test_rss_nominal_campos_nota_y_duplicados(nav_falso, hoy):
    nav = nav_falso({"https://x.example/feed": RSS})
    cfg = cfg_rss(excluir=r"(?i)reissue", nota=r"(?P<nota>\d+/10)",
                  campos_contenido={"genero": r"Category:\s*(?P<genero>.+?)\s+Label:",
                                    "sello": r"Label:\s*(?P<sello>.+?)\s+Release Date:",
                                    "fecha": r"Release Date:\s*(?P<fecha>\d{4}-\d{2}-\d{2})"})
    res = leer_fuente(nav, cfg, hoy)
    assert res.estado == "ok"
    assert len(res.items) == 1                       # reedición excluida, entrevista sin patrón, duplicado una vez
    it = res.items[0]
    assert (it.artista, it.titulo) == ("Margo Price", "Hard Headed Woman")
    assert it.nota == "8/10"
    assert it.sello == "Loma Vista"
    assert it.genero == "Country / Americana"
    assert it.fecha == dt.date(2026, 11, 13) and it.fecha_tipo == "lanzamiento"   # fecha de salida, no de publicación
    assert it.fecha_publicacion == dt.date(2026, 11, 20)
    assert "Americana" in it.etiquetas


def test_rss_paginado_para_al_llegar_a_lo_antiguo(nav_falso, hoy):
    nav = nav_falso({"https://x.example/feed": RSS, "https://x.example/feed?p=2": RSS_VIEJO,
                     "https://x.example/feed?p=3": RSS})
    cfg = cfg_rss(paginacion={"plantilla": "https://x.example/feed?p={n}", "desde": 2, "hasta": 3})
    leer_fuente(nav, cfg, hoy, desde=dt.date(2026, 6, 1))
    assert "https://x.example/feed?p=3" not in nav.pedidas     # la página 2 ya era toda antigua


def test_rss_vacio_o_roto_queda_vacia(nav_falso, hoy):
    for contenido in ["<rss><channel></channel></rss>", "esto no es xml <<<", ""]:
        res = leer_fuente(nav_falso({"https://x.example/feed": contenido}), cfg_rss(), hoy)
        assert res.estado == "vacia" and res.items == []


def test_rss_404_queda_vacia(nav_falso, hoy):
    res = leer_fuente(nav_falso({}), cfg_rss(), hoy)
    assert res.estado == "vacia"


def test_errores_de_red_bloqueo_y_robots(nav_falso, hoy, excepciones):
    for clave_exc, estado in [("bloqueado", "bloqueada"), ("prohibido", "prohibida"), ("conexion", "error")]:
        nav = nav_falso({"https://x.example/feed": excepciones[clave_exc]})
        res = leer_fuente(nav, cfg_rss(), hoy)
        assert res.estado == estado, clave_exc
        assert res.items == []


PAGINA = """<html><body><h2>Friday, November 13</h2>
<p>Margo Price – <em>Hard Headed Woman</em> (Loma Vista)</p>
<p>Colter Wall – <em>Memories and Empties</em></p>
<h2>Friday, November 20</h2>
<p>Ian Noe – <em>Pieces</em></p></body></html>"""


def test_texto_con_cabeceras_de_fecha_y_macros(nav_falso, hoy):
    lectores.MACROS.update({"ART": r"(?P<artista>[^–«\n]+?)"})
    cfg = {"id": "listado", "nombre": "L", "lector": "texto", "rol": "listado", "familia": "country",
           "urls": ["https://x.example/lista"], "fecha_es": "lanzamiento",
           "texto": {"marcas": {"em": "«»"}},
           "cabecera_fecha": r"^##\s*(?P<fecha>\w+, \w+ \d+)$",
           "patrones": [r"^{{ART}}\s+–\s+«(?P<titulo>[^»]+)»(?:\s+\((?P<sello>[^)]+)\))?"]}
    cfg["texto"]["marcas"]["h2"] = ["## ", ""]
    res = leer_fuente(nav_falso({"https://x.example/lista": PAGINA}), cfg, hoy)
    por = {(i.artista, i.titulo): i for i in res.items}
    assert por[("Margo Price", "Hard Headed Woman")].fecha == dt.date(2026, 11, 13)
    assert por[("Margo Price", "Hard Headed Woman")].sello == "Loma Vista"
    assert por[("Ian Noe", "Pieces")].fecha == dt.date(2026, 11, 20)
    assert len(res.items) == 3


def test_urls_por_anios_hasta_actual_y_anterior(hoy):
    base = {"paginacion": {"anios": {"plantilla": "https://x.example/{anio}", "desde": 2024}}}
    assert _urls(base, hoy) == ["https://x.example/2024", "https://x.example/2025", "https://x.example/2026"]
    base["paginacion"]["anios"]["hasta"] = "anterior"        # solo años cerrados
    assert _urls(base, hoy) == ["https://x.example/2024", "https://x.example/2025"]
    base["paginacion"]["anios"].update({"hasta": 2024, "paginas": 2, "plantilla_pagina": "https://x.example/{anio}/p{n}"})
    assert _urls(base, hoy) == ["https://x.example/2024", "https://x.example/2024/p2"]


def test_numeros_de_revista_con_ceros_delante_paran_en_el_ultimo(nav_falso, hoy):
    """DPRP: /reviews/2026/001, /002…; cada número trae sus reseñas con la fecha escrita arriba, y tras el último (404) no se piden los demás."""
    f = next(f for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f["id"] == "dprp")
    pag = ('<p>Published Thursday 24 September 2026</p><p><a href="/reviews/2026/00N#king">King Buffalo – Doomsayer N</a></p><p><a href="/reviews/2026/00N#hats">Hats Off – Up – Duo Review</a></p>'
           '<p><a href="/reviews/2026/00N#libro">Nick Holmes – On Track... Porcupine Tree</a></p><h2>King Buffalo — Doomsayer N</h2><div>country:</div><div>USA</div>')
    nav = nav_falso({f"https://www.dprp.net/reviews/2026/{n:03d}": pag.replace("N<", f"{n}<").replace("00N", f"{n:03d}") for n in (1, 2)})
    res, dia = leer_fuente(nav, {**f, "_anio_ventana": 2026}, hoy), dt.date(2026, 9, 24)
    assert [(i.artista, i.titulo, i.fecha_publicacion, i.url[-8:]) for i in res.items] == [
        ("King Buffalo", "Doomsayer 1", dia, "001#king"), ("Hats Off", "Up", dia, "001#hats"), ("King Buffalo", "Doomsayer 2", dia, "002#king"), ("Hats Off", "Up", dia, "002#hats")]
    assert len(nav.pedidas) == 3


def test_texto_paginado_para_si_la_pagina_se_repite(nav_falso, hoy):
    """F1-01 (Louder): si la página 3 repite la 2, no se piden las 400."""
    lectores.MACROS.update({"ART": r"(?P<artista>[^–«\n]+?)"})
    cfg = {"id": "rep", "nombre": "R", "lector": "texto", "rol": "listado", "familia": "country",
           "urls": ["https://x.example/p1"], "fecha_es": "lanzamiento",
           "paginacion": {"plantilla": "https://x.example/p{n}", "desde": 2, "hasta": 50},
           "texto": {"marcas": {"em": "«»"}},
           "patrones": [r"^{{ART}}\s+–\s+«(?P<titulo>[^»]+)»"]}
    p1 = PAGINA.replace("Pieces", "Otro disco")
    nav = nav_falso({"https://x.example/p1": p1, **{f"https://x.example/p{n}": PAGINA for n in range(2, 51)}})
    res = leer_fuente(nav, cfg, hoy)
    assert {i.titulo for i in res.items} >= {"Pieces", "Otro disco"} and res.paginas == 3


# ---------------------------------------------------------------------------------------- wp_rest (F1-10 / F2-03)
import json as _json


def _post(i, titulo, fecha):
    return {"id": i, "date": f"{fecha}T10:00:00", "link": f"https://x.example/p{i}",
            "title": {"rendered": titulo.replace("&", "&amp;")}, "excerpt": {"rendered": "<p>Rating: 8/10.</p>"}, "categories": [3]}


def _cfg_rest(**w):
    c = cfg_rss(lector="wp_rest", urls=["https://x.example/wp-json/wp/v2/posts"])
    c["wp_rest"] = w
    return c


def test_wp_rest_da_los_mismos_titulos_que_el_rss(nav_falso, hoy):
    nav = nav_falso({"https://x.example/feed": RSS})
    por_rss = {(i.artista, i.titulo) for i in leer_fuente(nav, cfg_rss(), hoy).items}
    posts = [_post(1, "Margo Price – Hard Headed Woman | Album Review", "2026-11-20"),
             _post(2, "Some Band – Old Record (Reissue) | Album Review", "2026-11-19"),
             _post(3, "Interview with a producer", "2026-11-18"),
             _post(4, "Margo Price – Hard Headed Woman | Album Review", "2026-11-20")]
    posts[3]["link"] = posts[0]["link"]                                       # mismo enlace = duplicado
    url = "https://x.example/wp-json/wp/v2/posts?per_page=100&_fields=id,date,title,link,excerpt,categories,class_list&page=1"
    res = leer_fuente(nav_falso({url: _json.dumps(posts)}), _cfg_rest(), hoy)
    assert {(i.artista, i.titulo) for i in res.items} == por_rss and len(res.items) == 2
    assert res.items[0].fecha == dt.date(2026, 11, 20) and res.items[0].fecha_tipo == "publicacion"
    assert res.fin == "sin_entradas" and res.paginas == 1                       # menos de 100 = última página


def test_wp_rest_pagina_filtra_por_fecha_y_para_al_llegar_a_lo_antiguo(nav_falso, hoy):
    base = "https://x.example/wp-json/wp/v2/posts?per_page=2&_fields=id,date,title,link,excerpt,categories,class_list&categories=3,5&search=album&after=2026-06-01T00:00:00&page="
    p1 = [_post(1, "A – Uno | Album Review", "2026-11-20"), _post(2, "B – Dos | Album Review", "2026-11-19")]
    p2 = [_post(3, "C – Tres | Album Review", "2026-03-01"), _post(4, "D – Cuatro | Album Review", "2026-02-01")]
    nav = nav_falso({base + "1": _json.dumps(p1), base + "2": _json.dumps(p2), base + "3": _json.dumps(p1)})
    res = leer_fuente(nav, _cfg_rest(per_page=2, categorias=[3, 5], buscar="album"), hoy, desde=dt.date(2026, 6, 1))
    assert nav.pedidas == [base + "1", base + "2"]                              # la página 2 ya es toda anterior a la ventana
    assert res.fin == "fecha" and res.fecha_min == dt.date(2026, 2, 1)
    assert [i.artista for i in res.items] == ["A", "B", "C", "D"]


def test_wp_rest_pagina_pasada_la_ultima_o_error_no_rompe(nav_falso, hoy):
    base = "https://x.example/wp-json/wp/v2/posts?per_page=1&_fields=id,date,title,link,excerpt,categories,class_list&page="
    p1 = [_post(1, "A – Uno | Album Review", "2026-11-20")]
    res = leer_fuente(nav_falso({base + "1": _json.dumps(p1), base + "2": (400, "{}")}), _cfg_rest(per_page=1), hoy)
    assert res.fin == "sin_entradas" and len(res.items) == 1
    res = leer_fuente(nav_falso({base + "1": "<html>no json</html>"}), _cfg_rest(per_page=1), hoy)
    assert res.estado == "vacia" and res.fin == "error_http"


def test_wp_rest_portada_destacada_y_categoria_por_nombre(nav_falso, hoy):
    """N9.95: la categoría se busca por nombre y la imagen destacada sirve de carátula si el contenido no la trae."""
    cats = "https://x.example/wp-json/wp/v2/categories?per_page=100&search=Reviews&_fields=id,name"
    base = "https://x.example/wp-json/wp/v2/posts?per_page=100&_fields=id,date,title,link,excerpt,categories,class_list,content,jetpack_featured_media_url,_links,_embedded&categories=7&_embed=wp:featuredmedia&page=1"
    p = _post(1, "Margo Price – Hard Headed Woman | Album Review", "2026-11-20")
    p["content"] = {"rendered": "<p>sin imagen</p>"}
    p["_embedded"] = {"wp:featuredmedia": [{"source_url": "https://x.example/img/portada.jpg"}]}
    c = _cfg_rest(categorias_nombre=["Reviews"], imagen_destacada=True)
    c["portada_rss"] = "cuadrada"
    res = leer_fuente(nav_falso({cats: _json.dumps([{"id": 7, "name": "Reviews"}, {"id": 8, "name": "Other"}]), base: _json.dumps([p])}), c, hoy)
    assert len(res.items) == 1 and res.items[0].portada == "https://x.example/img/portada.jpg"
    res = leer_fuente(nav_falso({cats: _json.dumps([])}), c, hoy)
    assert res.items == [] and "categoría" in res.detalle


def test_rss_anota_como_termino_la_lectura(nav_falso, hoy):
    """F2-02: `fin` y `fecha_min` dicen si la paginación llegó a lo anterior a la ventana (lo comprueba `validar`)."""
    nav = nav_falso({"https://x.example/feed": RSS, "https://x.example/feed?p=2": RSS_VIEJO})
    cfg = cfg_rss(paginacion={"plantilla": "https://x.example/feed?p={n}", "desde": 2, "hasta": 3})
    res = leer_fuente(nav, cfg, hoy, desde=dt.date(2026, 6, 1))
    assert res.fin == "fecha" and res.fecha_min == dt.date(2026, 1, 5)
    res = leer_fuente(nav_falso({"https://x.example/feed": RSS}), cfg_rss(), hoy)
    assert res.fin == "tope"                                                   # se acabaron las páginas configuradas sin llegar a la fecha


def test_texto_fecha_de_publicacion_junto_a_cada_enlace(nav_falso, hoy):
    """F1-02 (Louder): la fecha sale del <time datetime> de la tarjeta de cada reseña."""
    from scraper.lectores import Item, _fechas_por_enlace
    html_ = ('<div><article><time datetime="2026-09-02T08:00:00Z">2 Sep</time><a href="/uno">Uno</a></article>'
             '<article><a href="/dos">Dos</a><span><time datetime="2026-08-01">1 Aug</time></span></article></div>')
    its = [Item("l", "A", "Uno", url="https://x.example/uno"), Item("l", "B", "Dos", url="/dos"), Item("l", "C", "Tres", url="https://x.example/tres")]
    _fechas_por_enlace(html_, "https://x.example/lista", its)
    assert its[0].fecha == dt.date(2026, 9, 2) and its[1].fecha == dt.date(2026, 8, 1) and its[2].fecha is None


def test_un_feed_que_repite_la_misma_pagina_se_deja_de_pedir(nav_falso, hoy):
    """N9.81-F1-01: Louder contestaba la misma página a cualquier número; se pedían 400."""
    u = "https://web.example/feed/?paged={}"
    nav = nav_falso({u.format(n): RSS for n in range(1, 6)})
    res = leer_fuente(nav, cfg_rss(urls=[u.format(1)], paginacion={"plantilla": u.replace("{}", "{n}"), "desde": 2, "hasta": 5}), hoy)
    assert res.fin == "repetida" and res.paginas == 2 and len(res.items) == len(leer_fuente(nav, cfg_rss(urls=[u.format(1)]), hoy).items)


def test_pause_and_play_pide_cada_mes_con_su_nombre_y_avisa_si_una_semana_no_da_discos():
    """N9.582: la web escribe «march», «april», «june», «july» y «sept» (así salen en su propio menú); con «mar», «apr»… daba 404 cinco meses de cada año."""
    import datetime as dt
    from scraper.config import cargar_yaml
    from scraper.http import Respuesta
    from scraper.lectores import _urls, leer_fuente
    cfg = next(f for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f["id"] == "pauseandplay")
    hoy = dt.date(2026, 12, 22)
    urls = " ".join(_urls(cfg, hoy, dt.date(2025, 1, 1)))
    for m in ("dec-18-2026", "march-6-2026", "april-3-2026", "june-5-2026", "july-3-2026", "sept-4-2026", "jan-3-2025"):
        assert f"new-releases-{m}/" in urls
    assert "{mes}" not in urls and "-mar-" not in urls

    class Nav:
        def get(self, url, **_):
            return Respuesta(url, 200, "<p>New Releases (CDs + Vinyl)</p><p>Artista - Título - Sello</p><p>Reissues (CDs + Vinyl)</p>")
    r = leer_fuente(Nav(), cfg, hoy, dt.date(2026, 12, 1))
    assert r.estado == "sin_novedades" and "no dan ningún disco" in r.aviso and "Artista - Título - Sello" in r.aviso


def test_las_ultimas_semanas_mudas_avisan_y_el_registro_dice_lo_mas_nuevo():
    """N9.582/N9.608: Pause & Play llevaba 6 semanas muda de 101 (menos del 25 %) y salía «ok · 2991 items»."""
    import datetime as dt
    from scraper.config import cargar_yaml
    from scraper.http import Respuesta
    from scraper.lectores import leer_fuente, muestra_de
    from scraper.recoger import lo_mas_nuevo
    cfg = next(f for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f["id"] == "pauseandplay")

    class Nav:
        def get(self, url, **_):
            muda = "nov-13" in url or "nov-2" in url or "dec-" in url and "2026" in url
            cuerpo = "Otra cosa" if muda else "Artista | “Título de %s” | Sello" % url[-15:-1]
            return Respuesta(url, 200, f"<p>New Releases: November 6, 2026</p><p>New Releases (CDs + Vinyl)</p><p>{cuerpo}</p><p>Reissues (CDs + Vinyl)</p>")
    hoy = dt.date(2026, 12, 22)
    r = leer_fuente(Nav(), cfg, hoy, dt.date(2025, 1, 1))
    assert r.items and r.aviso.startswith("las 6 semanas más recientes") and r.estado == "aviso"
    dice = lo_mas_nuevo(cfg, r, hoy)
    assert dice.startswith("lo más nuevo: 2026-11-06") and "¿ha cambiado?" in dice
    assert lo_mas_nuevo(cfg, r, dt.date(2026, 11, 10)) == "lo más nuevo: 2026-11-06"
    assert muestra_de("⟦https://a.com/menu⟧Menú\n⟦https://a.com/s/1⟧Uno ⟦https://a.com/s/1⟧Uno ⟦https://a.com/s/2⟧Dos", "https://a.com/s?page=2") == "https://a.com/s/1 https://a.com/s/2"
    assert muestra_de("Uno\n\nDos") == "Uno ⏎ Dos"


def test_pause_and_play_con_su_pagina_nueva():
    """N9.582: desde el 13-nov-2026 lleva «Buy nowDiscography» detrás de cada disco, y la semana en curso va en casillas (texto real de las cargas 51330568714 y 51333819471)."""
    import datetime as dt
    from scraper.config import cargar_yaml
    from scraper.http import Respuesta
    from scraper.lectores import leer_fuente
    cfg = next(f for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f["id"] == "pauseandplay")
    filas = [("Artist", "Title and release details", "Label"),
             ("Björk", "“Björk Orkestral with the Hamrahlíð Choir” (recorded at Reykjavík’s Harpa Concert Hall on Oct. 24, 2021; Vinyl; Apple Music) Buy nowDiscography", "One Little Independent"),
             ("Dario Marianelli", "“Wildwood: Original Motion Picture Soundtrack (Deluxe Edition)” (with two extra tracks; Apple Music) Buy nowDiscography", "Domino"),
             ("Otro Grupo", "“Sin paréntesis”", "Sub Pop")]
    tabla = "<table>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in f) + "</tr>" for f in filas) + "</table>"
    for html in (tabla, "".join(f"<div>{x}</div>" for f in filas for x in f)):
        class Nav:
            def get(self, url, **_):
                return Respuesta(url, 200, f"<p>New Releases: December 18, 2026</p><p>New Releases (CDs + Vinyl)</p>{html}<p>Reissues (CDs + Vinyl)</p>")
        r = leer_fuente(Nav(), cfg, dt.date(2026, 12, 22), dt.date(2026, 12, 1))
        assert {(i.artista, i.titulo, i.sello) for i in r.items} == {(a, x.split("”")[0][1:], s) for a, x, s in filas[1:]}, html[:40]
        assert {i.fecha for i in r.items} == {dt.date(2026, 12, 18)}


def test_saving_country_music_lee_los_calendarios_de_todos_los_anios_de_la_ventana():
    """N9.583: los tres de 2025 no estaban (462 discos). La página del año entero pone el suyo aunque el mes caiga lejos de su publicación."""
    import datetime as dt
    from scraper.config import cargar_config, cargar_yaml
    from scraper.http import Respuesta
    from scraper.lectores import MACROS, leer_fuente
    datos = cargar_yaml("data/fuentes.yaml"); MACROS.update(datos.get("macros") or {})
    cfg = next(f for f in datos["fuentes"] if f["id"] == "scm_radar")
    for a in cargar_config()["ventana"]["anios_completos"]:
        assert any(str(a) in u for u in cfg["urls"]), a

    class Nav:
        def get(self, url, **_):
            return Respuesta(url, 200, '<meta property="article:published_time" content="2025-01-01T10:00:00"><article><p><b>ANTICIPATED/CONFIRMED RELEASES</b></p>'
                                       '<p><b>July 11th</b></p><p>Tami Neilson – <em>Neon Cowgirl</em></p><p>THE RUMOR MILL</p></article>')
    r = leer_fuente(Nav(), {**cfg, "urls": [u for u in cfg["urls"] if "albums-for-2025" in u]}, dt.date(2026, 12, 23), dt.date(2025, 1, 1))
    assert [(i.artista, i.titulo, str(i.fecha)) for i in r.items] == [("Tami Neilson", "Neon Cowgirl", "2025-07-11")]


def _leer_con(id_, html, fecha_hoy):
    import datetime as dt
    from scraper.config import cargar_yaml
    from scraper.http import Respuesta
    from scraper.lectores import MACROS, leer_fuente
    datos = cargar_yaml("data/fuentes.yaml"); MACROS.update(datos.get("macros") or {})
    cfg = next(f for f in datos["fuentes"] if f["id"] == id_)
    if id_ == "scm_radar":
        cfg = {**cfg, "urls": cfg["urls"][2:3]}

    class Nav:
        def get(self, url, **_):
            return Respuesta(url, 200, html)
    return {f"{i.artista} – {i.titulo}": str(i.fecha) for i in leer_fuente(Nav(), cfg, dt.date.fromisoformat(fecha_hoy), dt.date(2025, 1, 1)).items}


def test_los_discos_del_anio_que_viene_llevan_su_fecha_y_no_la_del_ultimo_dia():
    """N9.589: Saving Country Music pone los de 2027 en una lista seguida con la fecha al final, y salían todos el 25 de diciembre de 2026.
    Una línea sin género entre paréntesis se comía la siguiente («Buck N Stuff»): se leían 1.279 discos de 1.795."""
    r = _leer_con("scm_radar", '<meta property="article:published_time" content="2026-10-12T10:00:00"><article><p><b>ANTICIPATED/CONFIRMED RELEASES</b></p>'
                  '<p><b>December 25th</b></p><p>(12/25) – Nick Gusman – <em>Plenty of Room</em><br>Buck N Stuff – <em>Buckle Up</em><br>Willie Nelson – <em>Country Music</em> (vinyl reissue)</p><p>2027:</p>'
                  '<p>Hayes Carll – <em>Live From The Old Quarter</em> – 1/15/27<br>The Wood Brothers – <em>Rollin’ On</em> (Live album, Americana) – 1/29/27<br>'
                  'Danny Malone – <em>Flowers Pt.1</em> (folk) – 2/19/26<br>Tyler Nance – <em>State I’m In</em> – 2/19</p><p>THE RUMOR MILL</p></article>', "2026-12-23")
    assert r == {"Nick Gusman – Plenty of Room": "2026-12-25", "Buck N Stuff – Buckle Up": "2026-12-25", "Hayes Carll – Live From The Old Quarter": "2027-01-15",
                 "The Wood Brothers – Rollin’ On": "2027-01-29", "Danny Malone – Flowers Pt.1": "2027-02-19", "Tyler Nance – State I’m In": "2027-02-19"}


def test_los_rumores_sin_fecha_no_entran():
    """N9.589: la lista «TBA / RUMORED» de Ultimate Classic Rock entraba con la fecha del último día («Bob Dylan – untitled», 28-may-2027)."""
    r = _leer_con("ucr_lanzamientos", "<div><p>Who's Releasing New Rock Records</p><p>May 28</p><p>Cutting Crew, The Final Say?</p><p>TBA / RUMORED</p>"
                  "<p>Bob Dylan, untitled (TBA)</p><p>Frankie Valli, Legendary Four Seasons Singer, Dead at 92</p></div>", "2026-12-23")
    assert set(r) == {"Cutting Crew – The Final Say?"}


def _titulares(id_, titulares):
    """Lo que saca una fuente WordPress de esos titulares, y su aviso si lo hay."""
    import datetime as dt
    import json as js
    from scraper.config import cargar_yaml
    from scraper.http import Respuesta
    from scraper.lectores import MACROS, leer_fuente
    datos = cargar_yaml("data/fuentes.yaml"); MACROS.update(datos.get("macros") or {})
    cfg = {k: v for k, v in next(f for f in datos["fuentes"] if f["id"] == id_).items() if k != "detalle"}
    cfg["wp_rest"] = {"per_page": 100}
    posts = [{"id": n, "date": "2026-12-01T10:00:00", "title": {"rendered": x}, "link": f"https://x.example/{n}", "excerpt": {"rendered": ""}} for n, x in enumerate(titulares)]

    class Nav:
        def get(self, url, **_):
            return Respuesta(url, 200, js.dumps(posts))
    r = leer_fuente(Nav(), cfg, dt.date(2026, 12, 23), dt.date(2025, 1, 1))
    return [(i.artista, i.titulo) for i in r.items], r.aviso


def test_las_resenas_en_posesivo_de_saving_country_music_se_leen():
    """N9.591: «Album Review – Ashley Monroe’s “Dear Nashville”» es su titular habitual y el patrón pedía un guion: se perdían 176 de 221 reseñas."""
    leidas, aviso = _titulares("scm_resenas", [
        "Album Review – Waylon Jennings – “Diamonds”", "Album Review – Ashley Monroe’s “Dear Nashville”", "Album Review- Jason Eady’s “Tulsa Turnaround”",
        "Album Review – Charley Crockett’s Surprise Album “Clovis”", "Album Review – Turnpike Troubadours’ “The Price”", "Album Review – Don Williams “Epilogue: The Cellar Tapes”",
        "Album Review – Megan Moroney’s “Cloud 9” (+ Song Reviews)", "Album Review – Parker McCollum (Self-Titled)", "Review – Johnny Blue Skies (Sturgill Simpson) “Mutiny After Midnight”",
        "Song Review – Kenny Whitmire’s “I Gave Her The Moon”", "The Best New Country Songs of 2026 So Far"])
    assert leidas == [("Waylon Jennings", "Diamonds"), ("Ashley Monroe", "Dear Nashville"), ("Jason Eady", "Tulsa Turnaround"), ("Charley Crockett", "Clovis"),
                      ("Turnpike Troubadours", "The Price"), ("Don Williams", "Epilogue: The Cellar Tapes"), ("Megan Moroney", "Cloud 9"),
                      ("Parker McCollum", "Self-Titled"), ("Johnny Blue Skies (Sturgill Simpson)", "Mutiny After Midnight")] and not aviso


def test_una_revista_cuyas_resenas_no_se_entienden_avisa():
    """N9.591: la fuente traía «algo» y nadie decía que perdía cuatro de cada cinco."""
    raros = [f"Album Review of the record number {n}" for n in range(3)] + [f"REVIEW: {n}" for n in range(6)]
    _, aviso = _titulares("americanahighways", raros + ["REVIEW: Hammaville – self-titled"])
    assert aviso.startswith("6 de 7 reseñas") and "REVIEW: 0" in aviso
    assert not _titulares("americanahighways", ["REVIEW: Hammaville – self-titled"] * 3 + ["REVIEW: raro"])[1]


def test_wikipedia_lee_las_filas_sin_genero_ni_sello():
    """N9.592: se perdían 400 de 2.400 filas («Kula Shaker | «Wormslayer»»), con discos que no daba ninguna otra fuente."""
    fila = lambda *c: "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"
    r = _leer_con("wikipedia", "<div class='mw-parser-output'><table>" + fila("January<br>30", "Kula Shaker", "<i>Wormslayer</i>") + fila("Joseph", "<i>Closer to Happy</i>", "Folk pop")
                  + fila("Alter Bridge", "<i>Alter Bridge</i>", "", "Napalm") + "</table></div>", "2026-12-23")
    assert list(r) == ["Kula Shaker – Wormslayer", "Joseph – Closer to Happy", "Alter Bridge – Alter Bridge"] and {f[5:] for f in r.values()} == {"01-30"}


def test_los_calendarios_leen_tambien_guion_corto_y_titulos_sin_cursiva():
    """N9.592: The Line of Best Fit perdía 64 de 144 y Loudwire los que no llevan cursiva."""
    r = _leer_con("lineofbestfit", "<h3>16 January 2026</h3><p>Lambrini Girls – <em>No Refunds</em></p><p>Flower Face - <em>Kill the Muse</em></p>"
                  "<p>Film Noir -<em> La Fugue</em></p><p>Asobi Seksu – <em>Citrus</em> [20th anniversary reissue]</p>", "2026-12-23")
    assert list(r) == ["Lambrini Girls – No Refunds", "Flower Face – Kill the Muse", "Film Noir – La Fugue"]
    r = _leer_con("loudwire", "<p><strong>February 13, 2026</strong></p><p>Kreator - <em>Krushers of the World</em> (Nuclear Blast)</p><p>New Found Glory - Listen Up! (Pure Noise)</p>"
                  "<p>Six Feet Under - Unburied Re-Release (Brutal Planet)</p>", "2026-12-23")
    assert r == {"Kreator – Krushers of the World": "2026-02-13", "New Found Glory – Listen Up!": "2026-02-13"}


def test_la_lista_de_esenciales_lee_tambien_los_que_llevan_su_resena_detras():
    """N9.592: de 2025 se leían 20 de 102; la segunda mitad de la lista lleva «(review)» detrás."""
    r = _leer_con("scm_esenciales", "<article><p><strong>MOST ESSENTIAL –</strong> <strong>Jake Worthington – <em>When I Write The Song</em></strong></p>"
                  "<p><strong>Sister Sadie – <em>All Will Be Well</em></strong> (review)</p><p>• <strong>Conrad Fisher</strong> – <em>Homemade</em> – (read review)</p>"
                  "<p>With <em>Dollar A Day</em>, the promises are fulfilled.</p></article>", "2026-12-23")
    assert list(r) == ["Jake Worthington – When I Write The Song", "Sister Sadie – All Will Be Well", "Conrad Fisher – Homemade"]


def test_un_calendario_que_pierde_renglones_avisa():
    """N9.592: la fuente traía «algo» y nadie decía que le faltaba uno de cada seis."""
    from scraper.lectores import renglones_perdidos
    cfg = {"patrones": [r"^(?P<artista>[^–«\n]+?) – «(?P<titulo>[^»]+)»$"]}
    p, n = renglones_perdidos("A – «Uno»\nB - «Dos»\nC | «Tres»\nTexto con «algo» suelto\n↑ Nota - «Revista»\n", cfg)
    assert p == ["B - «Dos»", "C | «Tres»"] and n == 3


# ---- una fuente que sale vacía dice por qué (HTTP, bytes, entradas, entradas sin patrón)
class _RespVacia:
    def __init__(self, estado, texto):
        self.estado, self.texto = estado, texto


class _NavVacio:
    def __init__(self, r): self.r = r
    def get(self, url, **kw): return self.r


RSS_SIN_PATRON = "<rss><channel><item><title>Noticia sin patrón</title><link>http://x/1</link><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"


def test_detalle_de_fuente_vacia():
    cfg = {"id": "t", "lector": "rss", "urls": ["http://x/feed"], "patrones": [r"^(?P<artista>[^–]+) – (?P<titulo>.+)$"]}
    res = lectores.leer_rss(_NavVacio(_RespVacia(200, RSS_SIN_PATRON)), cfg, dt.date(2026, 12, 8))
    assert not res.items and "HTTP 200" in res.detalle and "1 entradas" in res.detalle and "1 sin patrón" in res.detalle


def test_detalle_con_http_no_200():
    cfg = {"id": "t", "lector": "rss", "urls": ["http://x/feed"], "patrones": [r"^(?P<artista>[^–]+) – (?P<titulo>.+)$"]}
    res = lectores.leer_rss(_NavVacio(_RespVacia(403, "")), cfg, dt.date(2026, 12, 8))
    assert "HTTP 403" in res.detalle


def test_categorias_requeridas_filtra_las_secciones():
    rss = ("<rss><channel>"
           "<item><title>Keo Reimagine Alt Rock</title><link>http://x/1</link><category>Music Reviews</category><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item>"
           "<item><title>Dune Part Three</title><link>http://x/2</link><category>Film Review</category><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item>"
           "</channel></rss>")
    cfg = {"id": "t", "lector": "rss", "urls": ["http://x/feed"], "patrones": [r"^(?P<mencion>.+)$"],
           "categorias_requeridas": ["music reviews"]}
    res = lectores.leer_rss(_NavVacio(_RespVacia(200, rss)), cfg, dt.date(2026, 12, 8))
    assert [i.mencion for i in res.items] == ["Keo Reimagine Alt Rock"]


def test_toda_fuente_wp_rest_lleva_direccion_de_la_api_y_tope_de_paginas():
    from scraper.config import cargar_yaml
    fs = [f for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f.get("lector") == "wp_rest"]
    malas = [f["id"] for f in fs if "/wp-json/wp/v2/" not in f["urls"][0] or "paginacion" in f or not 1 <= f["wp_rest"].get("per_page", 100) <= 100 or not f["wp_rest"].get("max_paginas")]
    assert len(fs) >= 9 and not malas, malas


def test_las_listas_de_fin_de_anio_se_leen_con_su_pagina_nueva_y_con_la_vieja():
    """N9.667: el 24-dic-2026 yearendlists.com quitó el enlace del artista y la carga leyó 0 discos de 14.679."""
    from scraper.lectores import _items_de_texto, html_a_texto
    f = next(x for x in cargar_yaml("data/fuentes.yaml")["fuentes"] if x["id"] == "yearendlists")
    cabecera = '<a href="/albums/the-mountain-1"><img alt="The Mountain - Gorillaz"/></a><p><a href="/list_publishers/u-1"><em>Under the Radar</em></a></p>'
    nueva = "".join(f'<li value="{n}"><a class="entry-work" href="/albums/x-{n}">\n<div class="album-artist">{a}</div>\n<div class="album-title">{t}</div>\n</a>\n</li>'
                    for n, (a, t) in enumerate([("Gorillaz", "The Mountain"), ("Ratboys", "Singin' to an Empty Chair")], 1))
    vieja = '<p><a href="/artists/gorillaz-1">Gorillaz</a></p><p><a href="/albums/the-mountain-1">The Mountain</a></p>'
    for pagina, esperado in ((nueva, [("Gorillaz", "The Mountain"), ("Ratboys", "Singin' to an Empty Chair")]), (vieja, [("Gorillaz", "The Mountain")])):
        t = html_a_texto(f"<html><body>{cabecera}<ol>{pagina}</ol></body></html>", "https://www.yearendlists.com/2026/x", **f["detalle"]["texto"])
        leidos = _items_de_texto(t, f["detalle"], f["id"], dt.date(2026, 12, 25))
        assert [(i.artista, i.titulo) for i in leidos] == esperado
