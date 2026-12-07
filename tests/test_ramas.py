"""N1.1: la rama `datos` existe y tiene los datos; la lógica de comprobación falla cuando falta algo."""
import pytest

from scraper import ramas


def test_sin_rama_o_sin_datos_falla():
    assert ramas.problemas_de_datos(None)
    assert len(ramas.problemas_de_datos(["scraper/web.py"])) == 2


def test_con_datos_pasa():
    assert not ramas.problemas_de_datos(["site/data/discos.json", "data/discos.json", "scraper/web.py"])


def test_la_rama_datos_real_tiene_site_data_y_data_json():
    rutas = ramas.ficheros_de_datos()
    if rutas is None:
        pytest.skip("la rama datos no está descargada en este entorno")
    assert not ramas.problemas_de_datos(rutas)
