"""N9.321: reseñas por índice local de la revista (americanahighways: 954 reseñas conocidas con ≈30 peticiones), lista blanca de
`es_resena` y webs vetadas recordadas. Sin red: navegador falso."""
import datetime as dt
import json
from types import SimpleNamespace

from scraper.busqueda_inversa import actualizar_indice, casar_indice, es_resena, pedir_frases

HOY = dt.date(2026, 12, 21)
NO = [r"\binterview\b", r"\bnews\b"]
BLANCA = ["review"]


class WP:
    """Una revista WordPress falsa: N posts ordenados por fecha, `per_page`/`page`/`after` como la API real."""

    def __init__(self, n):
        base = dt.datetime(2025, 12, 1)
        self.posts = [{"link": f"https://rev/review/artista{i}-disco{i}/", "date": (base + dt.timedelta(minutes=30 * i)).isoformat(),
                       "title": {"rendered": f"Artista{i} &#8211; Disco{i} review"}} for i in range(n)]
        self.llamadas = 0

    def get(self, url):
        self.llamadas += 1
        q = dict(x.split("=") for x in url.split("?")[1].split("&"))
        despues = q["after"].replace("%3A", ":")
        lote = [p for p in self.posts if despues < p["date"] < q.get("before", "9999").replace("%3A", ":")]
        pp, pg = int(q["per_page"]), int(q["page"])
        if (pg - 1) * pp >= len(lote) and pg > 1:
            return SimpleNamespace(estado=400, texto="{}")
        return SimpleNamespace(estado=200, texto=json.dumps(lote[(pg - 1) * pp:pg * pp]))


def test_indice_recupera_954_reseñas_con_pocas_peticiones():
    wp = WP(954)
    indice = {}
    n = actualizar_indice(wp, "https://rev", indice, HOY, 400)
    assert len(indice["posts"]) == 954 and n == wp.llamadas <= 30
    discos = [{"id": str(i), "artista": f"Artista{i}", "titulo": f"Disco{i}", "fecha": wp.posts[i]["date"][:10]} for i in range(954)]
    assert len(casar_indice(indice["posts"], discos, NO, BLANCA, 3, 120)) == 954
    # segunda pasada: solo lo nuevo (1 petición, no 10)
    wp.llamadas = 0
    assert actualizar_indice(wp, "https://rev", indice, HOY, 400) == 1 and len(indice["posts"]) == 954


def test_indice_retomable_tras_el_tope_de_paginas():
    wp = WP(350)
    indice = {}
    actualizar_indice(wp, "https://rev", indice, HOY, 400, max_paginas=2)
    assert len(indice["posts"]) == 200
    actualizar_indice(wp, "https://rev", indice, HOY, 400)
    assert len(indice["posts"]) == 350


def test_si_se_piden_anios_anteriores_se_lee_el_hueco_y_solo_una_vez():
    """N9.658: con un índice ya hecho, un disco de 2024 no encontraba reseña: solo se leía hacia delante."""
    wp = WP(500)                                   # del 1 al 11 de diciembre de 2025
    indice = {"cursor": wp.posts[-1]["date"], "posts": [{"url": p["link"], "titular": "x", "fecha": p["date"][:10], "categorias": []} for p in wp.posts if p["date"] >= "2025-12-08"]}
    desde = dt.date(2025, 11, 1)
    actualizar_indice(wp, "https://rev", indice, HOY, 10, max_paginas=2, desde=desde)
    assert "atras" in indice and len({p["url"] for p in indice["posts"]}) < 500      # se corta en el tope…
    actualizar_indice(wp, "https://rev", indice, HOY, 10, desde=desde)
    assert "atras" not in indice and len(indice["posts"]) == len({p["url"] for p in indice["posts"]}) == 500      # …y sigue por donde iba
    wp.llamadas = 0
    assert actualizar_indice(wp, "https://rev", indice, HOY, 10, desde=desde) == wp.llamadas == 1


def test_lista_blanca_rechaza_noticias_que_nombran_artista_y_disco():
    noticia = {"url": "https://rev/2026/12/artista-anuncia-disco/", "titular": "Artista announces Disco", "fecha": "2026-12-01"}
    resena = {"url": "https://rev/review/artista-disco/", "titular": "Artista – Disco", "fecha": "2026-12-01"}
    d = [{"id": "1", "artista": "Artista", "titulo": "Disco", "fecha": "2026-12-01"}]
    assert not es_resena(noticia["titular"], noticia["url"], NO, BLANCA) and es_resena(resena["titular"], resena["url"], NO, BLANCA)
    assert casar_indice([noticia], d, NO, BLANCA, 3, 120) == {} and "1" in casar_indice([resena], d, NO, BLANCA, 3, 120)
    assert es_resena(noticia["titular"], noticia["url"], NO, [])          # sin lista blanca, todo lo que no es lista negra vale


def test_del_disco_solo_se_sabe_el_anio():
    """22-dic: 25 críticas ya conocidas de Americana Highways se perdían porque «1 de enero» quería decir «en 2025»."""
    p = {"url": "https://rev/review/a/", "titular": "Debbie Bond – Live at the Song Theater", "fecha": "2025-11-29"}
    d = {"id": "1", "artista": "Debbie Bond", "titulo": "Live At The Song Theater", "fecha": "2025-01-01"}
    assert casar_indice([p], [d], NO, BLANCA, 3, 200) == {} and "1" in casar_indice([p], [{**d, "fecha_exacta": False}], NO, BLANCA, 3, 200)


def test_una_pagina_de_verificacion_cuenta_como_bloqueo():
    """22-dic: Metal Planet, Spill y otras seis contestaban 200 con «One moment, please...» y lo dábamos por página buena."""
    from scraper.config import RAIZ, cargar_config
    from scraper.http import Navegador
    assert "one moment" in Navegador(cargar_config(), RAIZ).es_bloqueo(200, "<!DOCTYPE html><html><head><title>One moment, please...</title>", {})


def test_las_frases_se_piden_juntas_y_una_sola_vez():
    """N9.588: el resumen de las reseñas halladas, muchas por petición; sin códigos de maquetación ni el titular repetido, y sin volver a pedir las vacías."""
    pedidas = []

    class Web:
        def get(self, url):
            pedidas.append(url)
            nombres = url.split("slug=")[1].split("%2C")
            textos = {"uno": "<p>Artista Uno return with a shimmering collection of songs that balances sweetness and noise.</p>",
                      "dos": "[vc_row type=&#8221;in_container&#8221; column_margin=&#8221;default", "tres": "Artista Tres &#8211; Disco Tres: Album Review [&hellip;]"}
            return SimpleNamespace(estado=200, texto=json.dumps([{"link": f"https://rev/{n}/", "excerpt": {"rendered": textos[n]}} for n in nombres if n in textos]))

    posts = [{"url": f"https://rev/{n}/", "titular": f"Artista {n} – Disco {n}: Album Review"} for n in ("uno", "dos", "tres", "borrada")]
    assert pedir_frases(Web(), "https://rev", posts, 3, {"https://rev/uno/": {"artista": "Artista Uno", "titulo": "Otro"}}) == 2 == len(pedidas)
    assert posts[0]["frase"].startswith("Artista Uno return with") and [p["frase"] for p in posts[1:]] == ["", "", ""]
    assert pedir_frases(Web(), "https://rev", posts, 3) == 0


def test_la_nota_escrita_en_el_texto_viene_en_la_misma_lista():
    """N9.682: The Progressive Subway la pone al final; se pide el texto de 50 en 50 y no se repite aunque la frase ya estuviera."""
    pedidas = []

    class Web:
        def get(self, url):
            pedidas.append(url)
            return SimpleNamespace(estado=200, texto=json.dumps([{"link": "https://rev/uno/", "excerpt": {"rendered": ""}, "content": {"rendered": "<p>A 7/8 riff.</p><p>Final verdict: <b>6.5</b>/10</p>"}}]))

    posts = [{"url": "https://rev/uno/", "titular": "Uno", "frase": "Ya estaba."}, {"url": "https://rev/dos/", "titular": "Dos"}]
    assert pedir_frases(Web(), "https://rev", posts, nota=True) == 1 and "content" in pedidas[0]
    assert [(p["frase"], p["nota"]) for p in posts] == [("Ya estaba.", "6.5/10"), ("", "")] and pedir_frases(Web(), "https://rev", posts, nota=True) == 0


def test_poner_no_pisa_una_nota_que_ya_estaba():
    from scraper.busqueda_inversa import _poner
    f = {"id": "rev", "nombre": "Rev"}
    d = {"resenas": [{"fuente": "rev", "nombre": "Rev", "url": "https://rev/1", "nota": None}]}
    _poner(d, f, "https://rev/1", None, None, "8/10")
    _poner(d, f, "https://rev/1", None, None, "2/10")
    assert [r["nota"] for r in d["resenas"]] == ["8/10"]


def test_poner_anade_la_frase_a_una_reseña_que_ya_estaba():
    from scraper.busqueda_inversa import _poner
    d, f = {"resenas": [{"fuente": "x", "nombre": "Revista", "url": "https://rev/uno/"}]}, {"id": "x", "nombre": "Revista"}
    assert _poner(d, f, "https://rev/uno/", None, "Una frase.") == 0 and d["resenas"][0]["frase"] == "Una frase." and len(d["resenas"]) == 1
