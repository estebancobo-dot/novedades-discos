"""N9.81-B E2 (TheAudioDB solo si hace falta, fecha y caducidad) y E3 (Wikidata por lotes), con red simulada y recuento de llamadas."""
import datetime as dt
import json

from scraper.servicios import Extras


class Resp:
    def __init__(self, estado, texto=""):
        self.estado, self.texto, self.desde_cache = estado, texto, False


class Nav:
    def __init__(self, f):
        self.f, self.urls = f, []

    def get(self, url, acepta=None):
        self.urls.append(url)
        return self.f(url)


def wd(url):
    ids = url.split("ids=")[1].split("&")[0].split("|")
    if "props=claims" in url:
        return Resp(200, json.dumps({"entities": {q: {"claims": {"P136": [{"mainsnak": {"datavalue": {"value": {"id": g}}}} for g in ("G1", "G2")]}} for q in ids}}))
    return Resp(200, json.dumps({"entities": {q: {"labels": {"en": {"value": "género " + q}}} for q in ids}}))


def test_e3_wikidata_dos_llamadas_por_artista_en_vez_de_trece(tmp_path):
    ex = Extras(Nav(wd), {}, str(tmp_path / "c.json"))
    assert ex.wikidata("https://www.wikidata.org/wiki/Q5") == ["género G1", "género G2"]
    assert len(ex.nav.urls) == 2 and ex.wikidata("Q5") == ["género G1", "género G2"] and len(ex.nav.urls) == 2


def test_e3_precarga_en_lotes_de_50(tmp_path):
    ex = Extras(Nav(wd), {}, str(tmp_path / "c.json"))
    ex.precargar_wikidata([f"https://www.wikidata.org/wiki/Q{i}" for i in range(1, 121)])
    assert len(ex.nav.urls) == 3 + 1                         # 120 fichas = 3 lotes; los 2 géneros comunes = 1 lote de etiquetas
    antes = len(ex.nav.urls)
    assert ex.wikidata("Q77") == ["género G1", "género G2"] and len(ex.nav.urls) == antes     # ya en caché: 0 llamadas


def test_e3_lee_la_cache_antigua(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"wd:Q1": ["rock"], "wdl:G9": "viejo"}))
    ex = Extras(Nav(wd), {}, str(p))
    assert ex.wikidata("Q1") == ["rock"] and ex.nav.urls == []


def tadb(url):
    return Resp(200, json.dumps({"artists": [{"strArtist": "Banda X", "strGenre": "Rock", "strStyle": "Punk"}]}))


def test_e2_theaudiodb_guarda_fecha_y_caduca(tmp_path):
    ex = Extras(Nav(tadb), {"theaudiodb": {"refrescar_dias": 180, "url": "https://tadb.example/?s={artista}"}}, str(tmp_path / "c.json"))
    assert ex.tadb_fecha("Banda X") == ""
    assert ex.theaudiodb("Banda X") == ["Rock", "Punk"] and len(ex.nav.urls) == 1
    assert ex.tadb_fecha("Banda X") == dt.date.today().isoformat()
    ex.theaudiodb("Banda X")
    assert len(ex.nav.urls) == 1                              # vigente: no repite
    ex.cache["tadb:banda x"]["f"] = (dt.date.today() - dt.timedelta(days=181)).isoformat()
    ex.theaudiodb("Banda X")
    assert len(ex.nav.urls) == 2                              # caducada: vuelve a preguntar


def test_e2_entrada_antigua_en_lista_se_acepta_y_el_tope_no_la_pierde(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"tadb:banda x": ["Blues"]}))
    ex = Extras(Nav(tadb), {"theaudiodb": {"max_por_carga": 0, "url": "https://tadb.example/?s={artista}"}}, str(p))
    assert ex.theaudiodb("Banda X") == ["Blues"] and ex.nav.urls == [] and ex.tadb_fecha("Banda X") == "0"
    assert ex.theaudiodb("Otra") == [] and ex.nav.urls == []  # tope 0: no pregunta


def test_la_foto_de_una_resena_se_vuelve_a_mirar_cuando_cambia_la_regla():
    """27-dic: 99 discos se quedaron con el cartel del número de DPRP (varias portadas juntas): la foto se guarda con el disco y nadie la volvía a mirar."""
    from scraper.portada_buscada import revisar_la_de_resena
    og = '<meta property="og:image" content="https://r.example/{}.jpg"/><meta property="og:image:width" content="{}"/><meta property="og:image:height" content="{}"/>'
    pedidas, paginas = [], {"cartel": og.format("issue", 1200, 630) + og.format("issue", 600, 600), "buena": og.format("foto", 700, 700), "otra": og.format("nueva", 700, 700)}

    class Nav:
        def get(self, url):
            pedidas.append(url)
            if url.endswith("caida"):
                raise ConnectionError("no contesta")
            return Resp(200, paginas[url.rsplit("/", 1)[-1]])

    def mirar(pagina, foto="https://r.example/foto.jpg", veces=2, via="resena", **k):
        pedidas.clear()
        d, vistas = {"titulo": "Disco", "portada": foto, "imagenes": [{"u": foto, "via": via}], "resenas": [{"fuente": "r", "url": f"https://r.example/{pagina}"}], **k}, {}
        for _ in range(veces):
            revisar_la_de_resena(d, Nav(), {"r": "resena"}, vistas)
        return d["portada"], [x["u"][18:-4] for x in d["imagenes"] if x.get("no")], len(pedidas)
    assert mirar("cartel") == (None, ["foto"], 1)                                            # la página ya no la da por buena: fuera
    assert mirar("buena") == ("https://r.example/foto.jpg", [], 1)                   # sigue siendo la suya, y solo se mira una vez
    assert mirar("otra") == ("https://r.example/nueva.jpg", ["foto"], 1)
    assert mirar("caida") == ("https://r.example/foto.jpg", [], 2)                   # no contesta: se queda y se mira otra vez
    assert mirar("cartel", resenas=[]) == ("https://r.example/foto.jpg", [], 0)      # sin reseña a la que mirar no se quita nada
    assert mirar("cartel", via="fuente") == ("https://r.example/foto.jpg", [], 0)


def test_una_pagina_de_resena_sin_portada_no_se_vuelve_a_pedir():
    """N9.551: cada carga bajaba unas 350 páginas de reseñas buscando una portada que no estaba."""
    from scraper.portada_buscada import portada_de_resena
    pedidas = []

    class Nav:
        def get(self, url):
            pedidas.append(url)
            return Resp(200, "<html><body>sin imagen</body></html>")

    d = {"titulo": "Disco", "resenas": [{"fuente": "r", "url": "https://r.example/1"}]}
    vistas = {}
    for _ in range(2):
        assert portada_de_resena(d, Nav(), {"r": "resena"}, vistas, 180) is None
    assert len(pedidas) == 1
    vistas = {k: "2020-01-01" for k in vistas}
    portada_de_resena(d, Nav(), {"r": "resena"}, vistas, 180)
    assert len(pedidas) == 2
    # N9.576: con una regla mejor para reconocer la portada, lo recordado con la anterior no cuenta
    portada_de_resena(d, Nav(), {"r": "resena"}, {"sinp:" + k.split(":", 1)[1]: v.replace("2020", "2099") for k, v in vistas.items()}, 180)
    assert len(pedidas) == 3


def test_mismo_titulo_escrito_de_otra_forma():
    """N9.596: 5 de 36 discos sin portada estaban en Deezer con el título escrito distinto. Lo que cambia palabras es otro disco."""
    from scraper.servicios import mismo_titulo_escrito as m
    assert m("ATMOSPHERICS", "A T M O S P H E R I C S", "Hands Like Houses")
    assert m("Statesboro Revue", "The Statesboro Revue", "The Statesboro Revue")
    assert m("Sammy Hagar & The Best Of All Worlds Band - The Residency", "The Best of All Worlds Band : The Residency", "Sammy Hagar")
    assert m("Matt White's Dolly", "Dolly", "Matt White")
    assert not m("Dead Blues Volume 1", "Dead Blues Volume 2", "Luther Dickinson")
    assert not m("Paul Wyld", "Paul Wyld II", "Paul Wyld") and not m("IV", "IV", "X")


def test_la_portada_sale_de_su_pagina_de_bandcamp():
    import threading
    from scraper.portada_buscada import portada_de_bandcamp

    class Bc:
        pedidas = []

        def disco(self, titulo, url, artista):
            self.pedidas.append(url)
            return {"portada": "https://f4.bcbits.com/img/a1_10.jpg"}
    bc, candado = Bc(), threading.Lock()
    assert portada_de_bandcamp({"titulo": "PSX Terror", "enlaces": {"bandcamp": "https://graymads.bandcamp.com/album/psx-terror"}}, bc, candado) == "https://f4.bcbits.com/img/a1_10.jpg"
    assert portada_de_bandcamp({"titulo": "X", "enlaces": {"bandcamp": "https://graymads.bandcamp.com"}}, bc, candado) is None and len(bc.pedidas) == 1


def test_un_disco_sin_portada_se_busca_otra_vez_en_deezer_con_la_comparacion_nueva(tmp_path):
    from scraper.servicios import VERSION_BUSCAR_DEEZER, Extras
    from scraper.util import normalizar
    ex = Extras(None, {"deezer": {"reintentar_dias": 7, "ventana_reintento": {"antes_dias": 7, "despues_dias": 14}}}, str(tmp_path / "e.json"))
    pedidas = []
    ex._json = lambda s, u: pedidas.append(u) or {"data": [{"id": 7, "title": "ATMOSPHERICS", "artist": {"name": "Hands Like Houses"}, "record_type": "album", "cover_medium": "u"}]}
    k = f"dz:{normalizar('Hands Like Houses')}|{normalizar('A T M O S P H E R I C S')}"
    ex.cache[k] = {"_no": "2025-03-20"}
    assert ex.deezer("Hands Like Houses", "A T M O S P H E R I C S", "2025-02-17") == {} and not pedidas          # con foto: como antes
    assert ex.deezer("Hands Like Houses", "A T M O S P H E R I C S", "2025-02-17", True)["id"] == 7
    ex.cache[k], ex._json = {"_no": "2025-03-20", "v": VERSION_BUSCAR_DEEZER}, lambda s, u: pedidas.append(u)
    n = len(pedidas)
    assert ex.deezer("Hands Like Houses", "A T M O S P H E R I C S", "2025-02-17", True) == {} and len(pedidas) == n      # ya se buscó con esta versión
