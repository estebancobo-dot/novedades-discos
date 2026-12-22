"""N9.100 (datos de artista): fin, género, miembros, colaboraciones, biografía por lotes, lb/bandcamp, nombres conciliados e índice.
Red simulada; también cuenta las llamadas (no deben crecer)."""
import json

import pytest

from scraper import artistas as A
from scraper import artistas_ficha, artistas_nombres, artistas_textos
from scraper.clasificar import Taxonomia
from scraper.config import cargar_yaml
from scraper.http import Bloqueado


@pytest.fixture(scope="module")
def tax():
    return Taxonomia(cargar_yaml("data/taxonomia.yaml"))


FICHA = {"name": "The Band", "type": "Group", "country": "US", "life-span": {"begin": "1990", "end": "2004", "ended": True},
         "genres": [{"name": "outlaw country", "count": 3}, {"name": "blues rock", "count": 9}, {"name": "zzz inventado", "count": 20}],
         "relations": [
             {"type": "member of band", "direction": "backward", "begin": "1990", "end": "1999", "artist": {"id": "m1", "name": "Ana"}},
             {"type": "member of band", "direction": "backward", "begin": "1995", "artist": {"id": "m2", "name": "Beto"}},
             {"type": "member of band", "direction": "backward", "begin": "1980", "end": "1985", "artist": {"id": "m1", "name": "Ana"}},   # repetido: gana el año más antiguo
             {"type": "member of band", "direction": "forward", "artist": {"id": "g1", "name": "Otra banda"}},
             {"type": "collaboration", "direction": "forward", "artist": {"id": "c1", "name": "Colega"}},
             {"type": "producer", "direction": "backward", "artist": {"id": "p1", "name": "Prod"}},                       # no es miembro ni colaboración
             {"type": "wikidata", "url": {"resource": "https://www.wikidata.org/wiki/Q42"}}]}


def test_origen_fin_genero_miembros_colaboraciones(tax):
    o = artistas_ficha.origen(FICHA, tax)
    assert o["fin"] == "2004" and o["inicio"] == "1990" and o["wikidata"] == "Q42"
    assert "blues-rock" in o["genero"] and all(g in tax.sub for g in o["genero"])      # taxonomía cerrada: lo que no encaja se descarta
    assert {m["m"]: m.get("h") for m in o["miembros"]} == {"m1": "1999", "m2": None}
    assert o["miembros"][0]["m"] == "m2"                        # los actuales (sin año de salida) primero
    assert next(m for m in o["miembros"] if m["m"] == "m1")["d"] == "1980"
    assert [x["m"] for x in o["miembro_de"]] == ["g1"] and [x["m"] for x in o["colaboraciones"]] == ["c1"]


def test_origen_antiguo_sigue_funcionando_sin_taxonomia():
    o = artistas_ficha.origen({"name": "X", "area": {"name": "Austin", "iso-3166-1-codes": ["US"]}, "life-span": {"begin": "1999", "ended": True}})
    assert o == {"pais": "US", "inicio": "1999", "disuelto": True}


class Pag:
    def __init__(self, cuerpo, estado=200):
        self.estado, self.texto = estado, json.dumps(cuerpo)


class NavWiki:
    def __init__(self, bloquear=False):
        self.urls, self.bloquear = [], bloquear

    def get(self, url, **k):
        self.urls.append(url)
        if self.bloquear:
            raise Bloqueado("429")
        if "wikidata" in url:
            ids = url.split("ids=")[1].split("&")[0].split("|")
            sit = {"Q1": "Deerhoof", "Q2": "Beto (band)", "Q3": None}
            return Pag({"entities": {q: {"sitelinks": ({"enwiki": {"title": sit[q]}} if sit[q] else {})} for q in ids}})
        return Pag({"query": {"normalized": [], "redirects": [{"from": "Beto (band)", "to": "Beto"}],
                              "pages": [{"title": "Deerhoof", "extract": "Deerhoof is a band. " + "Más texto. " * 80},
                                        {"title": "Beto", "missing": True}]}})


def _cfg(tmp_path):
    return {"rutas": {"cache_bio_artistas": str(tmp_path / "bio.json")}, "artistas": {"biografia": {"caracteres": 120}}}


def test_biografia_por_lotes_pocas_llamadas_y_sin_inventar(tmp_path, monkeypatch):
    monkeypatch.setattr(artistas_textos, "ruta", lambda r: r)
    cache = {m: {"origen": {"wikidata": q}} for m, q in (("a", "Q1"), ("b", "Q2"), ("c", "Q3"), ("d", "Q1"), ("e", "sin")) if q}
    nav = NavWiki()
    assert artistas_textos.biografias(_cfg(tmp_path), cache, nav) is None
    assert len(nav.urls) == 2                                           # 3 Q en un lote de Wikidata + 2 títulos en uno de Wikipedia
    bio = json.load(open(tmp_path / "bio.json"))
    assert bio["Q1"]["t"].startswith("Deerhoof is a band.") and len(bio["Q1"]["t"]) <= 121
    assert bio["Q1"]["u"] == "https://en.wikipedia.org/wiki/Deerhoof"
    assert "t" not in bio["Q2"] and "t" not in bio["Q3"] and bio["Q3"]["f"]      # sin artículo: sin texto y con fecha para no repetir
    nav2 = NavWiki()
    artistas_textos.biografias(_cfg(tmp_path), cache, nav2)
    assert nav2.urls == []                                              # reanudación: nada que repetir


def test_biografia_bloqueo_para_y_avisa(tmp_path, monkeypatch):
    monkeypatch.setattr(artistas_textos, "ruta", lambda r: r)
    nav = NavWiki(bloquear=True)
    assert artistas_textos.biografias(_cfg(tmp_path), {"a": {"origen": {"wikidata": "Q1"}}}, nav) == "429"
    assert len(nav.urls) == 1


def test_nombres_conciliados_con_y_sin_the_acentos_y_y():
    discos = [{"artista": "The Pretenders", "mbid_artistas": ["P"]}, {"artista": "Pretenders"},
              {"artista": "Sigur Rós", "mbid_artistas": ["S"]}, {"artista": "Sigur Ros"},
              {"artista": "Simon & Garfunkel", "mbid_artistas": ["SG"]}, {"artista": "Simon and Garfunkel"},
              {"artista": "Dos", "mbid_artistas": ["D1"]}, {"artista": "Dos", "mbid_artistas": ["D2"]}, {"artista": "Dos"}]
    al = artistas_nombres.conciliar_nombres(discos, {})
    assert al == {"P": ["Pretenders"], "S": ["Sigur Ros"], "SG": ["Simon and Garfunkel"]}      # con dos candidatos no se adivina


def test_salida_con_lb_bandcamp_bio_alias_e_indice(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "ruta", lambda r: r)
    R = {k: str(tmp_path / f) for k, f in (("cache_artistas", "ca.json"), ("fama_artistas", "f.json"), ("cache_bio_artistas", "b.json"),
                                          ("artistas", "a.json"), ("indice_artistas", "i.json"))}
    (tmp_path / "ca.json").write_text(json.dumps({"P": {"nombre": "The Pretenders", "origen": {"pais": "GB", "wikidata": "Q9"}, "discografia": []}}))
    (tmp_path / "b.json").write_text(json.dumps({"Q9": {"t": "Texto.", "u": "https://en.wikipedia.org/wiki/The_Pretenders", "f": "2026-12-01"}}))
    discos = [{"artista": "The Pretenders", "mbid_artistas": ["P"], "enlace_artista_bandcamp": "https://p.bandcamp.com"},
              {"artista": "Pretenders"}, {"artista": "Álamo"}]
    s = A.componer_salida({"rutas": R}, discos, {"lb": {"P": 77}})
    o = s["P"]["origen"]
    assert (o["lb"], o["bandcamp"], o["alias"], o["bio"], o["bio_url"]) == (77, "https://p.bandcamp.com", ["Pretenders"], "Texto.", "https://en.wikipedia.org/wiki/The_Pretenders")
    assert json.load(open(tmp_path / "a.json"))["P"]["origen"]["pais"] == "GB"
    ind = json.load(open(tmp_path / "i.json"))
    assert ind["v"] == 1 and [n for n, c in ind["a"]] == ["Álamo", "Pretenders", "The Pretenders"]


def test_creditos_del_disco_roles_conocidos_sin_duplicados():
    from scraper.musicbrainz import creditos_de
    rels = [{"type": "producer", "artist": {"id": "p", "name": "Prod"}},
            {"type": "producer", "artist": {"id": "p", "name": "Prod"}},
            {"type": "instrument", "attributes": ["guitar"], "artist": {"id": "g", "name": "Gui"}},
            {"type": "tribute", "artist": {"id": "x", "name": "No"}},
            {"type": "free streaming", "url": {"resource": "https://x"}}]
    assert creditos_de(rels) == [{"r": "producer", "n": "Prod", "m": "p"}, {"r": "instrument", "n": "Gui", "m": "g", "a": ["guitar"]}]


def test_releases_pide_creditos_en_la_misma_llamada_y_los_antiguos_con_tope(tmp_path):
    from scraper.musicbrainz import MusicBrainz
    llamadas = []

    class Nav:
        def get(self, url, **k):
            llamadas.append(url)
            return type("P", (), {"estado": 200, "desde_cache": False, "texto": json.dumps({"releases": [
                {"id": "r1", "date": "2020", "status": "Official", "relations": [{"type": "mix", "artist": {"id": "e", "name": "Eng"}}]}]})})()
    mb = MusicBrainz(Nav(), str(tmp_path / "c.json"))
    nuevo = mb.completar({"rg": "g1"})
    assert len(llamadas) == 1 and "artist-rels" in llamadas[0] and nuevo["creditos"][0]["r"] == "mix"
    viejo = {"rg": "g2", "release": "r0"}
    mb.completar(viejo)
    assert len(llamadas) == 1 and "creditos" not in viejo              # tope 0 por defecto: no hay llamadas extra
    mb.creditos_pendientes = 1
    mb.completar(viejo), mb.completar({"rg": "g3", "release": "r"})
    assert len(llamadas) == 2 and viejo["creditos"][0]["n"] == "Eng"   # una sola, la del tope


def test_un_disco_sin_respuesta_no_gasta_el_tope_en_cada_carga(tmp_path):
    """N9.405: el que falla espera `dias_reintento` y luego se vuelve a pedir."""
    from scraper.musicbrainz import MusicBrainz
    llamadas = []

    class Nav:
        def get(self, url, **k):
            llamadas.append(url)
            return type("P", (), {"estado": 404, "desde_cache": False, "texto": ""})()
    mb = MusicBrainz(Nav(), str(tmp_path / "c.json"), dias_reintento=10)
    mb.creditos_pendientes, d = 5, {"rg": "g1", "release": "r1"}
    mb.completar(d), mb.completar(d)
    assert len(llamadas) == 1 and mb.creditos_pendientes == 4 and "creditos" not in d
    d["creditos_fallo"] = "2020-01-01"
    mb.completar(d)
    assert len(llamadas) == 2
