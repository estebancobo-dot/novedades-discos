"""Reseñas completas desde el agregador: se leen con los selectores de la configuración y se fusionan por medio."""
from scraper.config import cargar_config
from scraper.resenas import fusionar_resenas, leer_agregador

HTML = """<ol id="album_reviews_list"><li class="review_item"><span class="data_rating">9.0</span>
<h4> 9.0 | &nbsp; <span>Rolling Stone</span></h4><p> The rock legends return. <br/><a href='https://rs.example/u2'>Read Review</a></p></li>
<li class="review_item"><span class="data_rating">4.0</span><h4>4.0 | <span>The Arts Desk</span></h4><p>It's just humdrum
<a href='https://ad.example/u2'>Read Review</a></p></li>
<li class="review_item"><span class="data_rating">8.0</span><h4>8.0 | <span>Mojo</span></h4><p>Shiny and heartfelt <a href='https://mojo.example/u2'>Read Review</a></p></li></ol>"""


class Nav:
    def __init__(self, estado=200):
        self.estado = estado

    def get(self, url):
        return type("R", (), {"estado": self.estado, "texto": HTML})()


def test_lee_y_fusiona_sin_duplicar_medios():
    cfg = cargar_config()["enriquecimiento"]["resenas_agregadores"][0]
    lista = leer_agregador(Nav(), "http://www.anydecentmusic.com/review/1/x.aspx", cfg)
    assert [x["medio"] for x in lista] == ["Rolling Stone", "The Arts Desk", "Mojo"]
    assert lista[0] == {"medio": "Rolling Stone", "nota": "9/10", "frase": "The rock legends return.", "url": "https://rs.example/u2"}
    d = {"resenas": [{"nombre": "Rolling Stone (vía Any Decent Music)", "url": "http://www.anydecentmusic.com/review/1/x.aspx", "nota": "9/10"},
                     {"nombre": "Arts Desk (vía Any Decent Music)", "url": "http://www.anydecentmusic.com/review/1/x.aspx", "nota": "4/10"}]}
    assert fusionar_resenas(d, lista, "anydecentmusic") == 1                 # solo Mojo es nueva
    rs = d["resenas"][0]
    assert rs["nombre"] == "Rolling Stone" and rs["url"] == "https://rs.example/u2" and rs["frase"] == "The rock legends return."
    assert d["resenas"][1]["frase"].startswith("It's just humdrum") and len(d["resenas"]) == 3


def test_pagina_que_no_responde_no_rompe_nada():
    cfg = cargar_config()["enriquecimiento"]["resenas_agregadores"][0]
    assert leer_agregador(Nav(estado=404), "u", cfg) is None


def test_primera_frase_de_la_resena():
    from scraper.lectores import primera_frase
    # cola de WordPress fuera y extracto cortado por el medio → "…"
    assert primera_frase("Twenty-three years ago, ROSETTA congregated for the first time in a 1920s church "
                         "sanctuary on the outskirts of Philadelphia to The post ALBUM REVIEW: Temporal Lapse – Rosetta "
                         "appeared first on Distorted Sound Magazine .") == (
        "Twenty-three years ago, ROSETTA congregated for the first time in a 1920s church sanctuary on the "
        "outskirts of Philadelphia to…")
    # frases cortas: se juntan hasta tener una idea completa; datos de ficha fuera
    assert primera_frase("Label: Nuclear Blast. Randy Travis has a new album out. Well, sort of. It works.").startswith(
        "Randy Travis has a new album out. Well, sort of.")
    assert primera_frase("A modern folk classic recorded on the shores of the Huon River in Tasmania. Every year [...]") == \
        "A modern folk classic recorded on the shores of the Huon River in Tasmania."
    assert primera_frase("Short.") is None and primera_frase(None) is None
    largo = primera_frase("word " * 200)
    assert len(largo) <= 281 and largo.endswith("…")


def test_frase_sin_cabecera_de_ficha():
    import yaml
    from scraper.lectores import primera_frase
    F = {f["id"]: f for f in yaml.safe_load(open("data/fuentes.yaml", encoding="utf-8"))["fuentes"]}
    assert primera_frase("PRIEST Album: Altered State Police Category: Synthpop Label: Blue Nine Records Release Date: "
                         "2026-10-23 Author: Karo Kratochwil (Karo) At this point, the masks can stay on for good, it seems.",
                         quitar=F["regen"]["frase_quitar"]).startswith("At this point, the masks")
    assert primera_frase("Cherry Red [Release date : 27.11.26] They coulda been contenders, they coulda been somebody.",
                         quitar=F["getreadytorock"]["frase_quitar"]).startswith("They coulda been contenders")
    # el artista y el título repetidos al principio del extracto
    assert primera_frase("Joe Rian & The A.M. Drinkers – Think Yer In Luv There are artists who still write fresh rock.",
                         artista="Joe Rian & The A.M. Drinkers", titulo="Think Yer In Luv").startswith("There are artists")


def test_cambiar_los_lectores_invalida_las_lecturas_guardadas(monkeypatch):
    import datetime as dt
    from scraper import lectores
    from scraper.recoger import _huella
    h1 = _huella({"id": "x"}, dt.date(2026, 1, 1))
    monkeypatch.setattr(lectores, "VERSION_LECTURA", lectores.VERSION_LECTURA + 1)
    assert _huella({"id": "x"}, dt.date(2026, 1, 1)) != h1


def test_portada_de_rss_solo_cuadrada():
    from scraper.lectores import portada_de_rss
    html = ('<p><img src="http://www.bluesblastmagazine.com/wp-content/uploads/2026/11/band-photo-640x427.jpg"></p>'
            '<img src="http://www.bluesblastmagazine.com/wp-content/uploads/2026/11/kingleoalbum-300x300.jpg">')
    assert portada_de_rss(html, "cuadrada") == "https://www.bluesblastmagazine.com/wp-content/uploads/2026/11/kingleoalbum-300x300.jpg"
    assert portada_de_rss('<img src="https://x.org/foto-640x427.jpg">', "cuadrada") is None
    assert portada_de_rss('<img src="https://x.org/a.jpg">', True) == "https://x.org/a.jpg"


def test_portada_de_rss_por_titulo():
    from scraper.lectores import portada_de_rss
    html = '<img src="https://americanahighways.org/wp-content/uploads/2026/11/Chris-Murphy-7-305x207.jpg?crop=1">'
    assert portada_de_rss(html, "titulo", "Songs From the Trees") is None              # foto del grupo
    html = '<img src="https://americanahighways.org/wp-content/uploads/2026/11/Delmark898_cover_400px-305x207.jpg?crop=1">'
    assert portada_de_rss(html, "titulo", "Chicago") == "https://americanahighways.org/wp-content/uploads/2026/11/Delmark898_cover_400px.jpg"
    html = '<img src="https://www.getreadytorock.me.uk/blog/wp-content/uploads/THE-ROLLING-STONES-Foreign-Tongues-Loose-Lips-150x150.jpg">'
    assert portada_de_rss(html, "titulo", "Foreign Tongues, Loose Lips").endswith("Foreign-Tongues-Loose-Lips.jpg")
    assert portada_de_rss('<img src="https://x/SAXON-150x150.jpg">', "titulo", "A’s & B’s 1979-1988") is None


def test_portada_de_la_pagina_de_la_resena_solo_si_es_la_caratula():
    from scraper.lectores import portada_de_pagina
    pag = '<html><head><meta property="og:image" content="https://x.com/wp-content/uploads/2026/10/Sun-Creek-cover-1024x1024.jpg"></head></html>'
    assert portada_de_pagina(pag, "Sun Creek") == "https://x.com/wp-content/uploads/2026/10/Sun-Creek-cover.jpg"
    foto = '<meta content="https://x.com/uploads/band-live-photo.jpg" property="og:image">'
    assert portada_de_pagina(foto, "Sun Creek") is None             # una foto del grupo no vale
