from scraper import mejoras


def test_mejoras_consistentes():
    assert mejoras.problemas(mejoras.cargar()) == []
