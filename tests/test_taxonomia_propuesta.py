"""La propuesta de géneros (data/taxonomia_propuesta.yaml) no pierde ningún subgénero actual y la simulación funciona."""
import yaml

from scraper.config import ruta
from scraper.simular_taxonomia import _subgeneros_actuales, asignar, indice_propuesta, metricas


def _cargar(p):
    with open(ruta(p), encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_la_propuesta_traslada_cada_subgenero_actual_una_sola_vez():
    prop, tax = _cargar("data/taxonomia_propuesta.yaml"), _cargar("data/taxonomia.yaml")
    actuales = set(_subgeneros_actuales(tax))
    fuera = set((prop.get("principios") or {}).get("fuera_de_foco") or [])
    vistos = []
    for f in prop["familias"].values():
        for g in f["grupos"].values():
            for info in g.values():
                vistos += info.get("antes") or []
    assert len(vistos) == len(set(vistos)), "un subgénero actual aparece en dos sitios"
    assert actuales - fuera - set(vistos) == set(), "subgéneros actuales sin sitio en la propuesta"
    assert set(vistos) - actuales == set(), "la propuesta nombra ids que no existen"


def test_la_simulacion_asigna_por_subgenero_antiguo_por_etiqueta_y_por_generica():
    prop = _cargar("data/taxonomia_propuesta.yaml")
    discos = [
        {"id": "a", "familias": ["rockmetal"], "subgeneros": ["death-metal"]},
        {"id": "b", "familias": ["country"], "subgeneros": [], "etiquetas_originales": ["Bro Country"]},
        {"id": "c", "familias": ["rockmetal"], "subgeneros": [], "etiquetas_originales": ["metal"]},
        {"id": "d", "familias": ["country"], "subgeneros": ["singer-songwriter"]},
    ]
    r = {x["id"]: x for x in asignar(discos, prop)}
    assert r["a"] == {"id": "a", "subgeneros": ["death-metal"], "familias": ["metal"]}
    assert r["b"]["subgeneros"] == ["country-pop"] and r["b"]["familias"] == ["country"]
    assert r["c"]["subgeneros"] == [] and r["c"]["familias"] == ["metal"]
    assert r["d"]["familias"] == ["folk"]
    _, _, familia = indice_propuesta(prop)
    m = metricas(list(r.values()), familia, 1, 30)
    assert "metal" in m["grandes"] and m["sin_subgenero"] == 1
