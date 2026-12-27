"""N9.102-4.9: el buscador pide un trozo pequeño del índice y no los años enteros."""
import json

from scraper.web.buscar import claves, ficheros_buscar, ficheros_canciones, ficheros_nombres, norma


def d(i, artista, titulo, sello=None):
    return {"id": i, "artista": artista, "titulo": titulo, "sello": sello}


def test_claves_por_principio_de_palabra_sin_tildes():
    assert norma("Beyoncé") == "beyonce" and norma("RØRY") == "rory" and claves({"artista": "Røry", "titulo": "Æ"}, 3) == {"ror", "ae"}
    assert claves(d("a", "Björk", "U2 Té", "Één"), 3) == {"bjo", "u2", "te", "een"}
    assert claves(d("a", "R.E.M.", "Молчат"), 3) == {"r", "e", "m", "_"}          # N9.703: lo escrito en otro alfabeto, en un solo fichero

def test_lo_escrito_en_otro_alfabeto_va_junto_y_la_web_sabe_cual_es(tmp_path):
    r = ficheros_buscar(str(tmp_path), [d("a", "Uno", "Dos", "金光兵"), d("b", "ВОЛНА", "Tres"), d("c", "Uno", "Tres")], {"letras": 3, "trozo_max": 1})
    assert r["otro"] == "_" and "_" not in r["sin"]
    assert [x["id"] for x in json.loads(next(tmp_path.rglob("_.json")).read_text(encoding="utf-8"))] == ["a", "b"]



def test_cada_disco_esta_en_el_fichero_de_cada_palabra_y_lo_corriente_va_en_sin(tmp_path):
    ds = [d("a", "The Cure", "Songs"), d("b", "The Curtains", "One"), d("c", "The War", "Two")]
    r = ficheros_buscar(str(tmp_path), ds, {"letras": 3, "trozo_max": 2})
    assert r == {"letras": 3, "sin": ["the"]}
    fs = {p.stem: [x["id"] for x in json.loads(p.read_text(encoding="utf-8"))] for p in tmp_path.rglob("*.json")}
    assert fs["cur"] == ["a", "b"] and fs["war"] == ["c"] and fs["the"] == ["a", "b", "c"]          # N9.563: también se escribe; la web lo pide solo si no hay otra palabra


def test_nombres_por_fama_una_vez_cada_uno_y_titulos_alcanzables(tmp_path):
    (tmp_path / "data").mkdir()
    ds = [d("a", "Poco Oído", "Songs", None), d("b", "The Cure", "One", "Sub Pop"), d("c", "THE CURE", "Two", "SUB POP"), d("e", "The Cure", "The", None)]
    ficheros_nombres(str(tmp_path), ds, {"a": {"fans": 3}, "b": {"fans": 900}}, {"a": 5, "b": 80, "c": 90, "e": 1})
    x = json.loads((tmp_path / "data/nombres.json").read_text(encoding="utf-8"))
    assert x == {"a": [["The Cure", 3], "Poco Oído"], "s": [["Sub Pop", 2]]}
    assert json.loads((tmp_path / "data/titulos.json").read_text(encoding="utf-8")) == ["two", "one", "songs", "the"]


def test_canciones_la_mas_oida_primero_una_vez_por_artista_y_con_tope(tmp_path):
    ds = [{"id": "a", "artista": "Uno", "canciones": [{"t": "Love Song", "r": 5}, {"t": "Lovely", "r": 1}]},
          {"id": "b", "artista": "UNO", "canciones": [{"t": "Love song", "r": 9}, {"t": "", "r": 3}]}, {"id": "c", "artista": "Dos", "canciones": None}]
    assert ficheros_canciones(str(tmp_path), ds, 3, 1) == 2
    lee = lambda k: json.loads((tmp_path / f"data/canciones/{k}.json").read_text(encoding="utf-8"))
    assert lee("lov") == [["Love song", "b", "UNO"]] and lee("son") == [["Love song", "b", "UNO"]]


def test_lo_mejor_sale_en_el_mismo_orden_lleguen_como_lleguen_los_discos():
    """Dos discos empatados salían en el orden del fichero que llegase antes; ahora: puntos, fecha, escuchas y, al final, siempre el mismo."""
    from scraper.web.comun import por_puntos
    ds = [{"id": i, "puntos": p, "fecha": f, "fama": e} for i, p, f, e in
          [("c", 5, "2026-01-01", 3), ("a", 5, "2026-01-01", 3), ("b", 5, "2026-01-01", 9), ("d", 5, "2026-02-01", 0), ("e", 7, "2025-01-01", None)]]
    assert [x["id"] for x in por_puntos(ds)] == [x["id"] for x in por_puntos(ds[::-1])] == ["e", "d", "b", "a", "c"]
