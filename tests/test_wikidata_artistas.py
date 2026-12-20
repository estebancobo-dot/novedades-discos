"""N9.103-5.8: Wikidata como fuente de campos de artista. Sin red: entidades reales guardadas (recortadas) en tests/fixtures."""
import json
import os

from scraper import wikidata_artistas as W

ENT = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "wikidata_entidades.json"), encoding="utf-8"))
PAISES = {q: ENT[q] for q in ("Q30", "Q145", "Q183")}


def test_grupo_metallica():
    c = W.campos(ENT["Q15920"], PAISES)
    assert c["inicio"] == "1981" and c["pais"] == "US" and "fin" not in c
    assert c["imagen"].endswith(".jpg") and len(c["miembros"]) >= 4 and all(m["q"].startswith("Q") for m in c["miembros"])


def test_grupo_disuelto_nirvana():
    c = W.campos(ENT["Q11649"], PAISES)
    assert c["inicio"] and c["pais"] == "US"


def test_persona_usa_nacimiento_y_muerte():
    assert W.es_persona(ENT["Q42775"]) and not W.es_persona(ENT["Q15920"])
    c = W.campos(ENT["Q42775"], PAISES)
    assert c["inicio"] == "1932" and c["fin"] == "2003" and c["pais"] == "US"      # P27 (ciudadanía) al no haber P495/P17


def test_sin_entidad_de_pais_no_hay_pais():
    assert "pais" not in W.campos(ENT["Q15920"], {})
    assert W.pais_iso(ENT["Q145"]) == "GB" and W.pais_iso({}) is None


def test_fecha_solo_si_llega_al_anio():
    assert W._anio({"time": "+1981-00-00T00:00:00Z", "precision": 9}) == "1981"
    assert W._anio({"time": "+1980-00-00T00:00:00Z", "precision": 8}) is None      # una década no es un año
    assert W._anio({"time": "-0300-00-00T00:00:00Z", "precision": 9}) is None


def test_deprecated_se_ignora_y_preferred_gana():
    e = {"claims": {"P571": [
        {"rank": "deprecated", "mainsnak": {"snaktype": "value", "datavalue": {"value": {"time": "+1900-01-01T00:00:00Z", "precision": 11}}}},
        {"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {"value": {"time": "+1971-01-01T00:00:00Z", "precision": 11}}}},
        {"rank": "preferred", "mainsnak": {"snaktype": "value", "datavalue": {"value": {"time": "+1972-01-01T00:00:00Z", "precision": 11}}}}]}}
    assert W.campos(e)["inicio"] == "1972"


def test_fusionar_no_pisa_musicbrainz_y_rellena_huecos():
    wd = {"inicio": "1981", "fin": "2000", "pais": "US", "imagen": "x.jpg"}
    mb = {"inicio": "1982", "tipo": "Group"}
    o = W.fusionar(mb, wd)
    assert o["inicio"] == "1982" and o["pais"] == "US" and o["fin"] == "2000"
    assert o["fuente"] == {"fin": "wikidata", "pais": "wikidata", "imagen": "wikidata"}
    assert "fuente" not in W.fusionar({"inicio": "1982", "pais": "US", "fin": "2000", "imagen": "y"}, wd)
    assert mb == {"inicio": "1982", "tipo": "Group"}            # no modifica la entrada


def test_acuerdo():
    pares = [({"pais": "US", "inicio": "1981"}, {"pais": "US", "inicio": "1981"}),
             ({"pais": "GB"}, {"pais": "US"}),
             ({}, {"pais": "DE"}), ({}, {})]
    a = W.acuerdo(pares)
    assert a["pais"] == {"comparables": 2, "iguales": 1, "acuerdo": 50.0}
    assert a["inicio"]["acuerdo"] == 100.0 and a["fin"]["acuerdo"] is None
    assert a["pais_nuevo"] == 1 and a["sin_pais_mb"] == 2


class _Nav:
    def __init__(self):
        self.pedidas = []

    def get(self, url, **kw):
        self.pedidas.append(url)
        q = url.rsplit("/", 1)[-1][:-5]
        from scraper.http import Respuesta
        if q in ENT:
            return Respuesta(url, 200, json.dumps({"entities": {q: ENT[q]}}))
        return Respuesta(url, 404, "")


def test_campos_de_pide_el_pais_una_sola_vez():
    nav, paises = _Nav(), {}
    assert W.campos_de(nav, "Q15920", paises)["pais"] == "US"
    assert W.campos_de(nav, "Q11649", paises)["pais"] == "US"
    assert [u.rsplit("/", 1)[-1] for u in nav.pedidas].count("Q30.json") == 1
    assert W.campos_de(nav, "no-es-q", paises) == {} and W.campos_de(nav, "Q999999999", paises) == {}


def test_muestra_determinista_y_medir_con_nav_falso():
    cache = {f"m{i}": {"origen": {"wikidata": "Q15920" if i % 2 else "Q11649", **({"pais": "US", "inicio": "1981"} if i < 6 else {})}} for i in range(10)}
    m = W.muestra(cache, 3, 2)
    assert m == W.muestra(cache, 3, 2) and len(m) == 5 and sum(1 for _, o in m if o.get("pais")) == 3
    r = W.medir(_Nav(), cache, 3, 2)
    assert r["artistas"] == 5 and r["pais_nuevo"] == 2 and r["pais"]["comparables"] == 3 and "parada" not in r


def test_medir_para_si_bloquea():
    from scraper.http import Bloqueado

    class Bloquea:
        def get(self, *a, **k):
            raise Bloqueado("wikidata.org: HTTP 429")
    r = W.medir(Bloquea(), {"m": {"origen": {"wikidata": "Q1", "pais": "US"}}})
    assert r["artistas"] == 0 and "429" in r["parada"]
