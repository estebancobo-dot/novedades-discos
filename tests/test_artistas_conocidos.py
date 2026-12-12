"""Un disco que MusicBrainz no encuentra no debe dejar a su artista sin ficha si ya lo conocemos por otro disco (caso Pretenders)."""
from scraper.musicbrainz import artistas_conocidos


def _rg(artista, ids):
    return {"rg": "x", "artista": artista, "artistas_id": ids}


def test_el_artista_se_conoce_por_sus_otros_discos():
    cache = {"rg:pretenders|alone": _rg("Pretenders", ["e9c8"]), "rg:pretenders|outlaw": {"no_encontrado": "2026-11-29"}}
    assert artistas_conocidos(cache)["pretenders"] == ["e9c8"]


def test_con_homonimos_distintos_no_se_adivina():
    cache = {"rg:a|1": _rg("Exile", ["aaa"]), "rg:a|2": _rg("Exile", ["bbb"])}
    assert "exile" not in artistas_conocidos(cache)


def test_ignora_entradas_sin_artista_o_no_encontradas():
    cache = {"rg:z|1": {"no_encontrado": "2026-12-01"}, "rg:z|2": {"rg": "y", "artista": "", "artistas_id": ["q"]}, "art:1": {"enlaces": {}}}
    assert artistas_conocidos(cache) == {}
