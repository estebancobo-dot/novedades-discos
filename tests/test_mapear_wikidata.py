"""Mapeo de géneros con Wikidata (sin red)."""
import json
import os
from scraper.clasificar import Taxonomia
from scraper.mapear import resolver


class WikidataFalso:
    def __init__(self, busquedas, entidades, falla=False):
        self.b, self.entidades_all, self.falla = busquedas, entidades, falla
        self.entidades = {}

    def buscar(self, t):
        return None if self.falla else self.b.get(t, [])

    def entidades_de(self, ids):
        for i in ids:
            if i in self.entidades_all:
                self.entidades[i] = self.entidades_all[i]
        return True


def _ent(qid, label, p31=(), p279=(), desc=""):
    claims = {"P31": [{"mainsnak": {"datavalue": {"value": {"id": x}}}} for x in p31],
              "P279": [{"mainsnak": {"datavalue": {"value": {"id": x}}}} for x in p279]}
    return {"id": qid, "labels": {"en": {"value": label}}, "aliases": {}, "claims": claims,
            "descriptions": {"en": {"value": desc}}}


TAXW = {"familias": {"country": {"grupos": {"g": {"americana": {"alias": ["americana"]}}}}}}


def test_mapear_sube_por_la_jerarquia():
    wd = WikidataFalso({"nordicana": [{"id": "Q1", "label": "Nordicana"}]},
                       {"Q1": _ent("Q1", "Nordicana", p31=["Q188451"], p279=["Q2"]),
                        "Q2": _ent("Q2", "Americana", p31=["Q188451"])})
    sub, nota = resolver("nordicana", wd, Taxonomia(TAXW))
    assert sub == "americana" and "Q1" in nota


def test_mapear_no_genero_homonimo_y_sin_respuesta():
    tax = Taxonomia(TAXW)
    wd = WikidataFalso({"London": [{"id": "Q84", "label": "London"}]}, {"Q84": _ent("Q84", "London", p31=["Q515"])})
    assert resolver("London", wd, tax)[0] == "ninguno"
    wd = WikidataFalso({"Heart": [{"id": "Q9", "label": "Heartbeat"}]}, {})
    assert resolver("Heart", wd, tax)[0] == "ninguno"                    # ningún elemento con ese nombre exacto
    assert resolver("x", WikidataFalso({}, {}, falla=True), tax) is None  # Wikidata no responde: sigue pendiente


def test_mapear_genero_fuera_de_taxonomia_deja_la_cadena():
    wd = WikidataFalso({"trip hop": [{"id": "Q3", "label": "trip hop"}]},
                       {"Q3": _ent("Q3", "trip hop", p31=["Q188451"], p279=["Q4"]),
                        "Q4": _ent("Q4", "electronic music", p31=["Q188451"])})
    sub, nota = resolver("trip hop", wd, Taxonomia(TAXW))
    assert sub == "ninguno" and "electronic music" in nota


def test_mapear_lo_que_se_llama_metal_no_acaba_en_punk():
    """N9.422: las 185 etiquetas que resolvió Wikidata, repasadas una a una el 22-dic (tests/datos/etiquetas_wikidata.json), siguen valiendo con la regla nueva."""
    from scraper.config import cargar_yaml
    from scraper.mapear import de_su_familia
    tax = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
    wd = WikidataFalso({"horror metal": [{"id": "Q1", "label": "horror metal"}]},
                       {"Q1": _ent("Q1", "horror metal", p31=["Q188451"], p279=["Q2"]), "Q2": _ent("Q2", "punk", p31=["Q188451"])})
    assert resolver("horror metal", wd, tax)[0] == "ninguno"
    with open(os.path.join(os.path.dirname(__file__), "datos/etiquetas_wikidata.json"), encoding="utf-8") as f:
        buenas = json.load(f)
    assert len(buenas) > 150 and [e for e, s in buenas.items() if not de_su_familia(e, set(s.split("|")), tax)] == []


def test_mapear_ciclos_en_la_jerarquia_no_cuelgan():
    wd = WikidataFalso({"a": [{"id": "Q1", "label": "a"}]},
                       {"Q1": _ent("Q1", "a", p31=["Q188451"], p279=["Q2"]),
                        "Q2": _ent("Q2", "b", p31=["Q188451"], p279=["Q1"])})
    assert resolver("a", wd, Taxonomia(TAXW))[0] == "ninguno"


def test_regla_sin_palabra_de_genero():
    from scraper.config import cargar_yaml
    from scraper.mapear import tiene_palabra_de_genero
    from tests.conftest import RAIZ
    t = cargar_yaml(f"{RAIZ}/data/taxonomia.yaml")
    tax, extra = Taxonomia(t), t["reglas"]["palabras_de_genero"]
    for nombre in ["Bart Billekens", "Alvin Youngblood Hart", "Abbey Road", "Ain't Wasting Time"]:
        assert not tiene_palabra_de_genero(nombre, tax, extra), nombre          # → "ninguno" sin LLM
    for genero in ["A24 OSDM", "noisegaze", "#acousticblues", "zydeco", "Blackened Crust", "deathcore"]:
        assert tiene_palabra_de_genero(genero, tax, extra), genero              # → se revisa (LLM o sesión)
