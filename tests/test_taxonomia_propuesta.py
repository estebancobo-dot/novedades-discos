"""Géneros pensados para discos (R48, aprobados el 5-dic-2026): la lista en uso es la aprobada, no se pierde ningún
subgénero antiguo, y la simulación y el traslado (scraper.simular_taxonomia, scraper.migrar_taxonomia) funcionan."""
import yaml

from scraper.config import ruta
from scraper.migrar_taxonomia import (_nuevas_familias, construir_familias, migrar_fuentes_texto, migrar_mapeo,
                                      mapa_ids)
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


def test_el_traslado_decide_la_familia_por_los_subgeneros():
    prop = _cargar("data/taxonomia_propuesta.yaml")
    assert _nuevas_familias(["rockmetal"], ["death-metal"], prop) == ["metal"]
    assert _nuevas_familias(["rockmetal"], ["classic-rock"], prop) == ["rock"]
    assert _nuevas_familias(["country"], ["contemporary-folk"], prop) == ["folk"]
    assert _nuevas_familias(["cantautores", "hardrock"], [], prop) == ["folk", "hardrock"]
    assert _nuevas_familias(["rockmetal"], [], prop, "todas") == ["metal", "rock"]
    assert _nuevas_familias(["rockmetal"], ["aor"], prop, "ninguna") == []


def test_el_traslado_de_etiquetas_y_fuentes():
    prop = _cargar("data/taxonomia_propuesta.yaml")
    ids, fuera = mapa_ids(prop), set(prop["principios"]["fuera_de_foco"])
    filas = [{"subgenero": "power-metal|melodic-metal|j-rock", "nota": ""}, {"subgenero": "j-rock", "nota": "x"},
             {"subgenero": "ninguno", "nota": ""}]
    assert migrar_mapeo(filas, ids, fuera) == 2
    assert filas[0]["subgenero"] == "heavy-metal"
    assert filas[1]["subgenero"] == "ninguno" and "fuera de foco" in filas[1]["nota"]
    texto = "- id: amg\n  familia: rockmetal   # comentario\n- id: rmr_folk\n  familia: country\n- id: x\n  familia: todas\n"
    nuevo, n = migrar_fuentes_texto(texto, prop)
    assert n == 2 and "familia: metal   # comentario" in nuevo and "familia: folk" in nuevo and "familia: todas" in nuevo


def test_los_alias_antiguos_pasan_al_subgenero_nuevo_y_las_etiquetas_nuevas_mandan():
    tax = {"familias": {"v": {"grupos": {"g": {
        "honky-tonk": {"nombre": "Honky tonk", "alias": ["honkytonk"]},
        "prog-rock": {"nombre": "Prog", "alias": ["art rock"]}}}}}}
    prop = {"principios": {}, "familias": {"n": {"nombre": "N", "grupos": {"G": {
        "traditional-country": {"nombre": "T", "antes": ["honky-tonk"]},
        "prog-rock": {"nombre": "P", "antes": ["prog-rock"]},
        "experimental-rock": {"nombre": "E", "antes": [], "etiquetas": ["art rock"]}}}}}}
    familias, _ = construir_familias(prop, tax)
    subs = familias["n"]["grupos"]["G"]
    assert {"honky tonk", "honkytonk", "Honky tonk"} & set(subs["traditional-country"]["alias"])
    assert "art rock" not in subs["prog-rock"]["alias"] and "art rock" in subs["experimental-rock"]["alias"]
    assert subs["traditional-country"]["antes"] == ["honky-tonk"]
