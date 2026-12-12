"""N9.38: los singles se piden y, si cambian los tipos pedidos, el artista se vuelve a leer."""
from scraper.artistas import discografia


def test_singles_en_la_discografia():
    g = [{"id": "1", "title": "A", "primary-type": "Album", "first-release-date": "2020-01-01"},
         {"id": "2", "title": "S", "primary-type": "Single", "first-release-date": "2021-02-02"},
         {"id": "3", "title": "X", "primary-type": "Broadcast"}]
    r = discografia(g, ["Album", "EP", "Single"])
    assert [x["tipo"] for x in r] == ["Single", "Album"]
    assert discografia(g, ["Album", "EP"]) == [{"t": "A", "a": "2020", "tipo": "Album", "rg": "1"}]


def test_la_configuracion_pide_singles():
    from scraper.config import cargar_config
    assert "Single" in cargar_config()["artistas"]["tipos_discografia"]
