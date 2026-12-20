"""Géneros pensados para discos (R48, aprobados el 5-dic-2026): la lista en uso es la aprobada, no se pierde ningún
subgénero antiguo, y la simulación y el traslado (scraper.simular_taxonomia) funcionan."""
import yaml

from scraper.config import ruta
from scraper.simular_taxonomia import asignar, indice_propuesta, metricas


def _cargar(p):
    with open(ruta(p), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _subs(tax):
    return {sid: (fk, sd) for fk, f in tax["familias"].items() for g in f["grupos"].values() for sid, sd in g.items()}


def test_la_lista_en_uso_es_la_aprobada_y_no_pierde_ningun_subgenero_antiguo():
    prop, tax = _cargar("data/taxonomia_propuesta.yaml"), _cargar("data/taxonomia.yaml")
    sp, st = _subs(prop), _subs(tax)
    assert {k: v[0] for k, v in sp.items()} == {k: v[0] for k, v in st.items()}
    antes = [a for _, sd in st.values() for a in sd.get("antes") or []]
    assert len(antes) == len(set(antes)), "un subgénero antiguo está en dos nuevos"
    assert len(antes) + len(prop["principios"]["fuera_de_foco"]) == 156, "la lista anterior tenía 156 subgéneros"
    for sid, (_, sd) in st.items():
        assert sd.get("nombre_en") and sd.get("descripcion") and sd.get("descripcion_en"), sid
        assert set(sd.get("antes") or []) == set(sp[sid][1].get("antes") or []), sid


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
