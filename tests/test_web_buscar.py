"""N9.102-4.9: el buscador pide un trozo pequeño del índice y no los años enteros."""
import json

from scraper.web.buscar import claves, ficheros_buscar, ficheros_nombres, norma


def d(i, artista, titulo, sello=None):
    return {"id": i, "artista": artista, "titulo": titulo, "sello": sello}


def test_claves_por_principio_de_palabra_sin_tildes():
    assert norma("Beyoncé") == "beyonce"
    assert claves(d("a", "Björk", "U2 Té", "Één"), 3) == {"bjo", "u2", "te", "een"}
    assert claves(d("a", "R.E.M.", "Молчат"), 3) == {"r", "e", "m"}          # otro alfabeto: sin fichero (la web baja los años)


def test_cada_disco_esta_en_el_fichero_de_cada_palabra_y_lo_corriente_no_se_escribe(tmp_path):
    ds = [d("a", "The Cure", "Songs"), d("b", "The Curtains", "One"), d("c", "The War", "Two")]
    r = ficheros_buscar(str(tmp_path), ds, {"letras": 3, "trozo_max": 2})
    assert r == {"letras": 3, "sin": ["the"]}
    fs = {p.stem: [x["id"] for x in json.loads(p.read_text(encoding="utf-8"))] for p in tmp_path.rglob("*.json")}
    assert fs["cur"] == ["a", "b"] and fs["war"] == ["c"] and "the" not in fs


def test_nombres_por_fama_una_vez_cada_uno_y_titulos_alcanzables(tmp_path):
    (tmp_path / "data").mkdir()
    ds = [d("a", "Poco Oído", "Songs", "[no label]"), d("b", "The Cure", "One", "Sub Pop"), d("c", "THE CURE", "Two", "SUB POP"), d("e", "The Cure", "The", None)]
    ficheros_nombres(str(tmp_path), ds, {"a": {"fans": 3}, "b": {"fans": 900}}, {"a": 5, "b": 80, "c": 90}, ["the"])
    x = json.loads((tmp_path / "data/nombres.json").read_text(encoding="utf-8"))
    assert x == {"a": [["The Cure", 3], ["Poco Oído", 1]], "s": [["Sub Pop", 2]]}
    assert json.loads((tmp_path / "data/titulos.json").read_text(encoding="utf-8")) == ["two", "one", "songs"]          # «The» no tiene fichero: no se podría abrir
