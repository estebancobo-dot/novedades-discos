"""N9.103-4.8: la lista de propuestas sale de los «ninguno» de Wikidata con recuentos y no toca la taxonomía."""
import hashlib

import yaml

from scraper import mapear
from scraper.config import ruta

MAPEO = {
    "nordic folk": {"etiqueta": "Nordic Folk", "subgenero": "ninguno", "veces": "7", "ejemplo": "A - B",
                    "nota": "automático: género fuera de la taxonomía (Wikidata Q123: nordic folk → folk music → music genre)"},
    "dream x": {"etiqueta": "dream x", "subgenero": "ninguno", "veces": "20",
                "nota": "automático: género fuera de la taxonomía (Wikidata Q9: dream x → genre)"},
    "madrid": {"etiqueta": "Madrid", "subgenero": "ninguno", "veces": "50",
               "nota": "automático: en Wikidata no es un género musical (lugar, persona, sello, tema…)"},
    "country music": {"etiqueta": "Country Music", "subgenero": "ninguno", "veces": "81", "tipo": "generica", "familia": "country",       # ya da la familia: no falta
                      "nota": "automático: género fuera de la taxonomía (Wikidata Q83440: country music → music genre)"},
    "punk": {"etiqueta": "punk", "subgenero": "punk", "veces": "99", "nota": "x"},
}


def test_propuestas_ordenadas_por_discos_y_sin_lo_que_no_es_genero():
    r = mapear.propuestas_subgenero(MAPEO)
    assert [x["etiqueta"] for x in r] == ["dream x", "Nordic Folk"]
    assert r[1]["wikidata"] == "Q123" and r[1]["cadena"] == ["nordic folk", "folk music", "music genre"] and r[1]["discos"] == 7
    assert [x["etiqueta"] for x in mapear.propuestas_subgenero(MAPEO, minimo=10)] == ["dream x"]


def test_escribir_propuestas_no_toca_la_taxonomia(tmp_path):
    antes = hashlib.sha256(open(ruta("data/taxonomia.yaml"), "rb").read()).hexdigest()
    d = tmp_path / "p.yaml"
    assert mapear.escribir_propuestas(MAPEO, str(d)) == 2
    y = yaml.safe_load(d.read_text(encoding="utf-8"))
    assert y["total"] == 2 and y["propuestas"][0]["discos"] == 20
    assert hashlib.sha256(open(ruta("data/taxonomia.yaml"), "rb").read()).hexdigest() == antes
