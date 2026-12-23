"""N9.81-B E2 (TheAudioDB solo si hace falta, fecha y caducidad) y E3 (Wikidata por lotes), con red simulada y recuento de llamadas."""
import datetime as dt
import json

from scraper.enriquecer import Extras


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


def test_una_pagina_de_resena_sin_portada_no_se_vuelve_a_pedir():
    """N9.551: cada carga bajaba unas 350 páginas de reseñas buscando una portada que no estaba."""
    from scraper.enriquecer import portada_de_resena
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
    portada_de_resena(d, Nav(), {"r": "resena"}, {k.replace("sinp2", "sinp"): v.replace("2020", "2099") for k, v in vistas.items()}, 180)
    assert len(pedidas) == 3
