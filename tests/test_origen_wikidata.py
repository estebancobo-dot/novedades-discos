"""N9.40: el origen del artista guarda su identificador de Wikidata (viene en la misma petición de MusicBrainz)."""
from scraper.artistas_ficha import origen
from scraper.config import cargar_config


def test_guarda_wikidata():
    info = {"type": "Group", "country": "US", "relations": [{"type": "official homepage", "url": {"resource": "https://x.com"}},
                                                           {"type": "wikidata", "url": {"resource": "https://www.wikidata.org/wiki/Q42"}}]}
    assert origen(info)["wikidata"] == "Q42" and origen(info)["pais"] == "US"
    assert "wikidata" not in origen({"type": "Person", "relations": []})


def test_enlaces_del_artista():
    """N9.686: su página oficial y sus perfiles, uno por servicio y en el orden de config.yaml; ni los acabados ni los que la web no enseña."""
    rel = lambda tipo, url, **k: {"type": tipo, "url": {"resource": url}, **k}
    info = {"type": "Group", "relations": [rel("social network", "https://www.instagram.com/x"), rel("streaming", "https://open.spotify.com/artist/1", ended=True),
                                           rel("free streaming", "https://open.spotify.com/artist/2"), rel("free streaming", "https://open.spotify.com/artist/3"),
                                           rel("official homepage", "http://grupo.com/"), rel("lyrics", "https://genius.com/x"), rel("social network", "javascript:alert(1)")]}
    e = origen(info, None, cargar_config()["artistas"])["enlaces"]
    assert list(e.items()) == [("web", "http://grupo.com/"), ("spotify", "https://open.spotify.com/artist/2"), ("instagram", "https://www.instagram.com/x")]
    assert "enlaces" not in origen(info)
