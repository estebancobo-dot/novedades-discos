"""Reseñas completas desde el agregador: se leen con los selectores de la configuración y se fusionan por medio."""
import os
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


def test_la_imagen_de_la_resena_es_la_portada_si_la_pagina_lo_dice_o_es_cuadrada():
    """27-dic: Folking llama «Albion-2.jpg» a la portada, y su página dice en og:image:alt de qué disco es; en otras revistas basta con que sea cuadrada."""
    from scraper.lectores import portada_de_pagina
    pag = lambda url, alt, w, h: (f'<meta property="og:image" content="{url}"/><meta property="og:image:width" content="{w}"/><meta property="og:image:height" content="{h}"/>'
                                  f'<meta property="og:image:alt" content="{alt}"/>')
    assert portada_de_pagina(pag("https://f.com/Albion-2-300x300.jpg", "It Was In The Month Of May II", 300, 300), "It Was in the Month of May II") == "https://f.com/Albion-2.jpg"
    assert portada_de_pagina(pag("https://f.com/Rambow-300x248.jpg", "I&#039;m An Artist", 300, 248), "I'm an Artist") == "https://f.com/Rambow.jpg"
    assert portada_de_pagina(pag("https://f.com/phoenix.jpg", "", 1200, 1200), "The End of the World") == "https://f.com/phoenix.jpg"
    for url, alt, w, h in (("https://f.com/band.jpg", "Will Graefe", 1200, 633), ("https://f.com/site-logo.png", "", 512, 512), ("https://f.com/mini.jpg", "", 150, 150)):
        assert portada_de_pagina(pag(url, alt, w, h), "Otro Disco") is None
    assert portada_de_pagina(pag("https://f.com/x.jpg", "", "auto", "300px"), "Otro Disco") is None
    assert portada_de_pagina(pag("https://f.com/banda.jpg", "", 1200, 630) + pag("https://f.com/banda.jpg", "", 600, 600), "Otro Disco") is None      # la medida es la de la primera


def test_la_nota_que_trajo_el_agregador_se_corrige_y_la_de_la_revista_no():
    d = {"resenas": [{"fuente": "wikipedia:pitchfork", "nombre": "Pitchfork", "nota": "9.1/108.0/10"}, {"fuente": "tlobf", "nombre": "The Line of Best Fit", "nota": "8/10"},
                     {"fuente": "wikipedia:", "nombre": "'", "nota": "7+/10"}]}
    fusionar_resenas(d, [{"medio": "Pitchfork", "nota": "9.1/10 8.0/10"}, {"medio": "The Line of Best Fit", "nota": "3/10"}], "wikipedia")
    assert [r["nota"] for r in d["resenas"]] == ["9.1/10 8.0/10", "8/10"]                    # y el medio sin nombre se va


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


def test_la_frase_no_pierde_a_su_sujeto():
    """N9.588: 685 frases publicadas empezaban a medias («’s debut album arrives…») porque se quitaba el artista aunque fuera el sujeto."""
    from scraper.lectores import primera_frase as f
    assert f("Sam Grassie’s debut album arrives after years of adversity and one injury.", artista="Sam Grassie").startswith("Sam Grassie’s debut")
    assert f("Eliza Neals is busy these days, creating some wall-shaking thunder with her release.", artista="Eliza Neals").startswith("Eliza Neals is busy")
    assert f("Brinsley Schwarz, the band and the man, are one of the legendary names for us.", artista="Brinsley Schwarz").startswith("Brinsley Schwarz, the")
    assert f("Downstate by Prison In the ten years they’ve been making music, Prison have grown.", artista="Prison", titulo="Downstate").startswith("In the ten years")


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


def test_la_portada_de_blues_blast_se_reconoce_por_acabar_en_album():
    """N9.576: «imageofbluealbum.jpg» es la carátula de «It’s Wilde»; la foto del grupo no lo lleva en el nombre."""
    from scraper.lectores import portada_de_pagina
    base = "https://www.bluesblastmagazine.com/wp-content/uploads/2026/12/"
    og = '<meta property="og:image" content="%s" />'
    assert portada_de_pagina(og % (base + "imageofbluealbum.jpg"), "It’s Wilde") == base + "imageofbluealbum.jpg"
    assert portada_de_pagina(og % (base + "imageofblue-live.jpg"), "It’s Wilde") is None
    assert portada_de_pagina(og % (base + "album-release-party.jpg"), "It’s Wilde") is None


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


# ---- críticas de Wikipedia (4-dic): la tabla «Album ratings» del artículo del disco
def _fixture(nombre):
    with open(os.path.join(os.path.dirname(__file__), "fixtures", nombre), encoding="utf-8") as f:
        return f.read()


def test_criticas_de_wikipedia_dandelion():
    """Ella Langley – Dandelion no tenía reseñas; su artículo trae 5 críticas y la nota de Metacritic. La de The
    Independent está como <ref name="Independent" /> (definida en otro párrafo): se resuelve por su nombre."""
    from scraper.criticas_wikipedia import criticas
    lista, agregadas = criticas(_fixture("wikipedia_dandelion.txt"), ["Album ratings", "Music ratings"])
    assert [c["medio"] for c in lista] == ["AllMusic", "Associated Press", "The Independent", "Rolling Stone", "NME"]
    assert [c["nota"] for c in lista] == ["4/5", "4/5", "5/5", "4/5", "4.5/5"]
    assert all(c["url"].startswith("https://") for c in lista)
    ind = lista[2]
    assert "independent.co.uk" in ind["url"] and ind["autor"] == "Helen Brown" and ind["fecha"] == "2026-04-10"
    assert agregadas == {"MC": "86/100"}


def test_articulos_de_la_lista_de_wikipedia():
    """Solo los discos con su título enlazado a un artículo; el título del artículo puede ser distinto del disco."""
    from scraper.criticas_wikipedia import articulos_de_lista, clave_disco
    m = articulos_de_lista(_fixture("wikipedia_lista.txt"))
    assert m[clave_disco("Ella Langley", "Dandelion")] == "Dandelion (album)"
    assert m[clave_disco("Bilmuri", "Kinda Hard")] == "Kinda Hard"
    assert m[clave_disco("Holly Humberstone", "Cruel World")] == "Cruel World (album)"
    assert clave_disco("Bodysnatcher", "Hell Is Here, Hell Is Home") not in m       # sin artículo: no se inventa


def test_criticas_de_wikipedia_se_fusionan_como_resenas():
    """Se añaden como reseñas (vía wikipedia) con nota, enlace, fecha y autor; la del mismo medio se completa."""
    from scraper.resenas import fusionar_resenas
    d = {"artista": "Ella Langley", "titulo": "Dandelion",
         "resenas": [{"fuente": "nme", "nombre": "NME", "url": "https://www.nme.com/x", "nota": None, "frase": None, "fecha": None}]}
    n = fusionar_resenas(d, [{"medio": "NME", "nota": "4.5/5", "url": "https://www.nme.com/x", "fecha": "2026-04-15"},
                             {"medio": "Rolling Stone", "nota": "4/5", "url": "https://rs/x", "fecha": "2026-04-09",
                              "autor": "Will Hermes"}], "wikipedia")
    assert n == 1 and len(d["resenas"]) == 2
    assert d["resenas"][0]["nota"] == "4.5/5" and d["resenas"][0]["fecha"] == "2026-04-15"
    rs = d["resenas"][1]
    assert rs["via"] == "wikipedia" and rs["autor"] == "Will Hermes" and rs["fecha"] == "2026-04-09"


def test_medio_id_une_alias_y_sufijos():
    """N9.103-3.3: «Saving Country Music – reseñas», «SCM», «The Guardian (vía Any Decent Music)» → un solo id por medio."""
    from scraper.resenas import medio_id
    assert medio_id("Saving Country Music – reseñas") == medio_id("SCM") == "saving-country-music"
    assert medio_id("The Guardian (vía Any Decent Music)") == medio_id("Guardian") == "the-guardian"
    assert medio_id("PopMatters – reseñas de discos") == "popmatters"
    assert medio_id("Una Revista Rara") == "una-revista-rara"          # sin alias: su nombre normalizado


def test_fusion_no_duplica_medio_entre_vias_y_pone_medio_id_y_nota_10():
    from scraper.resenas import fusionar_resenas
    d = {"resenas": [{"nombre": "Saving Country Music – reseñas", "nota": "7/10", "url": "https://scm.example/x"}]}
    n = fusionar_resenas(d, [{"medio": "Saving Country Music", "nota": None, "frase": "Bien.", "url": None},
                             {"medio": "Mojo", "nota": "4/5", "frase": "", "url": None}], "anydecentmusic")
    assert n == 1 and len(d["resenas"]) == 2
    assert d["resenas"][0]["frase"] == "Bien." and d["resenas"][0]["nota_10"] == 7.0
    assert [r["medio_id"] for r in d["resenas"]] == ["saving-country-music", "mojo"] and d["resenas"][1]["nota_10"] == 8.0


def test_la_nota_de_una_pagina_de_resena():
    """N9.682, formas reales del 26-dic: la ficha para buscadores (Punknews, con una coma de menos; Scene Point Blank, en %) y la del texto."""
    from scraper.resenas import nota_de_pagina, nota_del_texto
    ficha = lambda n, texto="": '<script type="application/ld+json">{"a": "b" "reviewRating": {"ratingValue": %s}, }</script><p>%s</p>' % (n, texto)
    assert nota_de_pagina(ficha('"9", "bestRating": "10"')) == "9/10" and nota_de_pagina(ficha('83, "bestRating": 100')) == "83/100" and nota_de_pagina(ficha('"90%"')) == "90%"
    assert nota_de_pagina(ficha('"8", "bestRating": "8"', "going next. 8/10 Muscadine")) == "8/10" and nota_de_pagina(ficha('"5", "bestRating": "5"', "No more. 5/10")) == "5/10"
    assert nota_de_pagina(ficha('"5", "bestRating": "5"')) == "5/5" and nota_de_pagina("<p>nada</p>") is None
    assert nota_del_texto("a 10/10 single. Verdict: 4/5 For fans of") == "4/5" and nota_del_texto("9 /10 Jun 14. Rating: 9/10 out") == "9/10" and nota_del_texto("Rating : 2.5/5.0 DR") == "2.5/5"
    for sin in ("8/10 first, 6/10 second", "Verdict: 4/5 and Verdict: 3/5", "on 24/10/2026", "11/10 would listen", "Rating: Very Good!", ""):
        assert nota_del_texto(sin) is None, sin


def test_nota_10_tabla_de_casos():
    """N9.103-3.2: escalas, porcentaje, letras, dobles; lo no convertible es None."""
    from scraper.resenas import nota_10
    casos = {"7.5/10": 7.5, "4/5": 8.0, "3,5/5": 7.0, "85%": 8.5, "85 %": 8.5, "B+": 8.5, "A–": 9.0, "a": 9.5,
             "1.5/5 4.0/5": 5.5, "3/4": 7.5, "70/100": 7.0, "4 out of 5": 8.0,
             "9": None, "Positive": None, "": None, None: None, "7/8": None, "B+ ()": 8.5, "5/6": 8.3, "11/10": None, "150%": None}
    for texto, esperado in casos.items():
        assert nota_10(texto) == esperado, texto


def test_nota_10_dobles_segun_config():
    from scraper.resenas import cargar_medios, nota_10
    base = cargar_medios()
    for modo, esperado in (("primera", 3.0), ("ninguna", None), ("media", 5.5)):
        m = {**base, "notas": {**base["notas"], "dobles": modo}}
        assert nota_10("1.5/5 4.0/5", m) == esperado


def test_cobertura_de_resenas_una_sola_cifra_con_desglose():
    """N9.103-3.11: % sobre publicados (no sobre los «con fuente editorial»), con desglose por familia."""
    from scraper.resenas import cobertura_resenas
    pub = [{"familias": ["blues"], "resenas": [1, 2, 3]}, {"familias": ["blues", "country"], "resenas": [1]},
           {"familias": ["country"], "resenas": []}, {"familias": ["country"]}]
    m = cobertura_resenas(pub)
    assert (m["total"], m["con_resena"], m["con_resena_pct"], m["con_3_o_mas"]) == (4, 2, 50.0, 1)
    assert m["por_familia"]["blues"] == {"discos": 2, "con_resena": 2, "pct": 100.0}
    assert m["por_familia"]["country"]["pct"] == 33.3
    assert cobertura_resenas([])["con_resena_pct"] == 0.0


def test_validar_resenas_cobertura_da_un_numero(monkeypatch):
    from scraper import validar
    class C:
        umb = {"resenas_min_pct": 50, "solo_radar_max_pct": 100}
        hoy = __import__("datetime").date(2026, 12, 13)
        discos = [{"id": "a", "fecha": "2026-01-01", "familias": ["blues"], "resenas": [1], "fuentes": [{"id": "radar_deezer"}]},
                  {"id": "b", "fecha": "2026-01-01", "familias": ["blues"], "resenas": [], "fuentes": [{"id": "x"}]},
                  {"id": "c", "fecha": "2027-01-01", "familias": ["blues"], "resenas": [], "fuentes": [{"id": "x"}]}]
    r = validar.COMPROBACIONES["resenas_cobertura"](C)
    assert r["valor"] == 50.0 and r["estado"] == "ok" and "1 de 2" in r["detalle"]
    C.umb = {"resenas_min_pct": 60, "solo_radar_max_pct": 100}
    assert validar.COMPROBACIONES["resenas_cobertura"](C)["estado"] == "fallo"


def test_fusion_por_disco_y_medio_deja_una_reseña_la_mas_completa():
    """N9.103-3.4: repetidas del mismo medio (alias, sufijo «vía») se unen; manda la más completa y se rellenan los huecos."""
    from scraper.resenas import normalizar_resenas
    d = {"resenas": [
        {"nombre": "The Guardian (vía AnyDecentMusic)", "url": "https://adm/x", "via": "anydecentmusic", "nota": None, "frase": "Fina."},
        {"nombre": "Mojo", "url": "https://mojo/x", "nota": "4/5"},
        {"nombre": "Guardian", "url": "https://guardian.com/x", "nota": "4/5", "frase": None, "fecha": "2026-03-01"}]}
    normalizar_resenas(d)
    assert [r["medio_id"] for r in d["resenas"]] == ["the-guardian", "mojo"]
    g = d["resenas"][0]
    assert g["url"] == "https://guardian.com/x" and g["frase"] == "Fina." and g["nota_10"] == 8.0
    normalizar_resenas(d)                                       # idempotente
    assert len(d["resenas"]) == 2


def test_nota_agregada_solo_con_tres_medios_distintos():
    """N9.103-3.13: con menos de 3 medios con nota no hay nota agregada; un medio repetido cuenta una vez; el peso pondera."""
    from scraper.resenas import cargar_medios, nota_agregada
    r = lambda n, nota: {"nombre": n, "nota": nota}
    assert nota_agregada([r("Mojo", "4/5"), r("Uncut", "8/10")]) is None
    assert nota_agregada([r("Mojo", "4/5"), r("Mojo", "2/5"), r("Uncut", "8/10")]) is None       # dos medios, no tres
    assert nota_agregada([r("Mojo", "4/5"), r("Uncut", "6/10"), r("NME", "4/5"), r("Q", None)]) == 7.3
    base = cargar_medios()
    m = {**base, "medios": {**base["medios"], "mojo": {**base["medios"]["mojo"], "peso": 2.0}}}
    assert nota_agregada([r("Mojo", "10/10"), r("Uncut", "6/10"), r("NME", "6/10")], m) == 8.0
    m3 = {**base, "notas": {**base["notas"], "minimo_medios": 2}}
    assert nota_agregada([r("Mojo", "4/5"), r("Uncut", "8/10")], m3) == 8.0


def test_un_disco_que_se_llama_como_su_grupo_no_guarda_resenas_de_otro():
    """N9.675: 13 reseñas guardadas de antes de que la regla de los homónimos existiera; las 477 buenas se quedan."""
    from scraper.resenas import completar_resenas, habla_de_otro
    D = lambda a, f, t=None: {"artista": a, "titulo": t or a, "fecha": f}
    N, G = "https://nodepression.org/", "https://glidemagazine.com/1/"
    fuera = [(D("The Rose", "2026-08-30"), N + "album-review-with-piano-and-voice-rose-cousins-makes-a-daring-exploration/", "2025-03-13"),
             (D("TEN", "2026-08-26"), G + "improvisatory-collective-bright-dog-red-celebrates-ten-years-with-poetic-album-review/", None),
             (D("Megadeth", "2026-01-23"), "https://louder.com/symphony-x-the-divine-wings-of-tragedy", "2026-11-23"),
             (D("Heartbreak City", "2025-11-28"), G + "blues-veteran-larry-mccray-mixes-contemporary-on-unyielding-heartbreak-city-album-review", "2025-06-11"),
             (D("Cactus Lee", "2025-03-28"), N + "album-review-cactus-lee-delivers-unexpectedly-moving-songs-on-lees-dream", "2026-12-17"),
             (D("Rún", "2025-08-22"), "https://www.makingascene.org/tomoko-omura-run-run-run/", "2025-11-01")]
    dentro = [(D("Shakespeare’s Bones", "2026-11-06"), N + "album-review-lacy-green-and-adam-wrights-shakespeares-bones-demonstrates-the-power", "2026-11-06"),
              (D("Brennan Wedl", "2026-08-21"), N + "album-review-brennan-wedl-makes-room-for-the-mess", "2026-08-19"),
              (D("Joe Troop & The Truth Machine", "2026-03-28"), "https://t.com/joe-troop-the-truth-machine-joe-troop-the-truth-machine", "2026-03-28"),
              (D("Rún", "2025-08-22"), "https://thequietus.com/quietus-reviews/run-run-review/", "2025-08-28"), (D("Steak", "2026-10-08"), "https://t.com/steak-st", None),
              (D("OSMIUM", "2025-06-20"), "https://thequietus.com/1234/", None), (D("Rose", "2026-08-30", "Otro"), N + "algo-que-no-nombra-ni-al-grupo-ni-al-disco", None), (D("X", "2026-01-01"), None, None)]
    assert [habla_de_otro(*x) for x in fuera + dentro] == [True] * 6 + [False] * 8
    d, url, _ = fuera[0]
    d.update(resenas=[{"fuente": "nodepression", "nombre": "N", "url": url}, {"fuente": "clash", "nombre": "C", "url": "https://c.com/the-rose-rose", "frase": "A &ndash; B"}],
             fuentes=[{"id": "nodepression", "nombre": "N", "rol": "resena", "url": url}, {"id": "radar", "nombre": "R", "rol": "listado", "url": "https://m.org/1"}])
    completar_resenas(d, {})
    assert [(r["fuente"], r.get("frase")) for r in d["resenas"]] == [("clash", "A – B")] and [f["id"] for f in d["fuentes"]] == ["radar"]


def test_url_limpia_con_los_casos_reales_del_22_dic():
    from scraper.resenas import normalizar_resenas, url_limpia
    casos = {"https://blabbermouth.net/reviews/not-your-kingdom/=24 July 2026": "https://blabbermouth.net/reviews/not-your-kingdom/",
             "https://www.ox-fanzine.de/review/nowhere-bound-136308=13 August 2026": "https://www.ox-fanzine.de/review/nowhere-bound-136308",
             "{{AllMusic|class=album|id=mw0004766688|pure_url=yes}}": "https://www.allmusic.com/album/mw0004766688",
             "<!-- add Pitchfork review URL -->": None, None: None, "https://a.example/ver?id=13": "https://a.example/ver?id=13"}
    assert {u: url_limpia(u) for u in casos} == casos
    d = {"resenas": [{"fuente": "x", "nombre": "Pitchfork", "url": "<!-- add Pitchfork review URL -->"}]}
    normalizar_resenas(d)
    assert d["resenas"][0]["url"] is None


def test_la_validacion_ve_las_resenas_de_otro_disco(tmp_path, monkeypatch):
    from scraper import validar
    rs = lambda u: [{"url": u}]
    discos = [{"artista": f"Grupo{n}", "titulo": f"Disco{n}", "resenas": rs(f"https://www.revista.example/album/review/grupo{n}-disco{n}-review")} for n in range(9)]
    discos += [{"artista": "Kings of Leon", "titulo": "O My Beloved", "resenas": rs("https://revista.example/album/review/u2-carnaval-de-luz-review")},
               {"artista": "Lista A", "titulo": "Uno", "resenas": rs("https://revista.example/album/review/best-new-albums")},
               {"artista": "Lista B", "titulo": "Dos", "resenas": rs("https://revista.example/album/review/best-new-albums")}]
    c = type("C", (), {"discos": discos, "umb": {}})()
    r = validar.resenas_enlazan_a_su_disco(c)
    assert r["estado"] == "fallo" and r["valor"] == 90.0 and len(r["ejemplos"]) == 1 and "Kings of Leon" in r["ejemplos"][0]
    c.discos = discos[:9]
    assert validar.resenas_enlazan_a_su_disco(c)["estado"] == "ok"


def test_los_medios_se_recuerdan_por_carpeta(tmp_path, monkeypatch):
    """Una carpeta de trabajo sin data/medios.yaml dejaba a todo lo que venía después sin escalas de notas ni alias."""
    from scraper import resenas
    from scraper.resenas import cargar_medios, nota_10
    monkeypatch.setattr(resenas, "ruta", lambda p: str(tmp_path / p))
    assert cargar_medios()["_indice"] == {}
    monkeypatch.undo()
    assert cargar_medios()["_indice"] and nota_10("B+") is not None
