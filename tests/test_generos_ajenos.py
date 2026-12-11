"""11-dic (N0.26): los discos de géneros ajenos (K-pop, hip hop, EDM…) no entran por una sola etiqueta que cae en nuestros subgéneros."""
import collections

import yaml

from scraper.clasificar import Taxonomia, cargar_mapeo, clasificar_disco

TAX = Taxonomia(yaml.safe_load(open("data/taxonomia.yaml", encoding="utf-8")))
MAPEO = cargar_mapeo("data/mapeo_etiquetas.csv")


def _clas(tags, **extra):
    d = {"artista": "A", "titulo": "T", "etiquetas_originales": [], "etiquetas_musicbrainz_bandcamp": tags, **extra}
    return clasificar_disco(d, TAX, MAPEO, collections.Counter(), {})


def test_kpop_con_electropop_no_es_synth_pop():
    r = _clas(["k-pop", "electropop", "pop rap", "trap", "trap edm", "boy group"])
    assert r["subgeneros"] == []


def test_synth_pop_con_algo_de_baile_sigue_dentro():
    r = _clas(["synth-pop", "electropop", "new wave", "dance-pop"])
    assert "synth-pop" in r["subgeneros"]


def test_un_disco_de_blues_con_una_etiqueta_de_rap_sigue_siendo_blues():
    r = _clas(["blues rock", "blues", "electric blues", "rap"])
    assert "blues-rock" in r["subgeneros"]
