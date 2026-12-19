"""N9.107 (14-dic): los discos con título en alfabeto no latino no son «en inglés» y sus ids no pueden quedar cortos."""
from scraper import recoger
from scraper.util import fraccion_no_latina


def test_slug_sin_letras_latinas_lleva_huella_y_es_unico():
    a = recoger._slug("後 – キャンドルを7本灯した後")
    b = recoger._slug("後 – キャンドルを8本灯した後")
    assert len(a) >= 3 and len(b) >= 3 and a != b


def test_slug_normal_no_cambia():
    assert recoger._slug("Kacey Musgraves – Deeper Well") == "kacey-musgraves-deeper-well"


def test_fraccion_no_latina():
    assert fraccion_no_latina("Сироткин 24 года в аду") > 0.9
    assert fraccion_no_latina("後 キャンドルを7本灯した後") == 1.0
    assert fraccion_no_latina("Björk Fossora") == 0.0
    assert fraccion_no_latina("Ivy 7") == 0.0
