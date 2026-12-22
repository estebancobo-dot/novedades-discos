"""N9.40: el origen del artista guarda su identificador de Wikidata (viene en la misma petición de MusicBrainz)."""
from scraper.artistas_ficha import origen


def test_guarda_wikidata():
    info = {"type": "Group", "country": "US", "relations": [{"type": "official homepage", "url": {"resource": "https://x.com"}},
                                                           {"type": "wikidata", "url": {"resource": "https://www.wikidata.org/wiki/Q42"}}]}
    assert origen(info)["wikidata"] == "Q42" and origen(info)["pais"] == "US"
    assert "wikidata" not in origen({"type": "Person", "relations": []})
