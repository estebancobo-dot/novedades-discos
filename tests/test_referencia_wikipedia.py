"""N9.626: la lista de discos conocidos de Wikipedia (R43) solo se probaba de rebote; si se rompe, `famosos_presentes` deja de avisar de los que se pierden."""
import datetime as dt
import json

from scraper import referencia_wikipedia as rw
from scraper.config import cargar_config


def _config(tmp_path, items):
    cfg = cargar_config()
    (tmp_path / "lecturas").mkdir()
    if items is not None:
        (tmp_path / "lecturas/wikipedia.json").write_text(json.dumps({"items": items}, ensure_ascii=False), encoding="utf-8")
    return {**cfg, "rutas": {**cfg["rutas"], "cache_lecturas": str(tmp_path / "lecturas"), "referencia_wikipedia": str(tmp_path / "ref.json")}}


def test_solo_cuenta_el_nombre_entero_de_un_genero():
    class Tax:
        alias, genericas = {"metalcore": "metalcore"}, {"rock"}
    si = lambda g, ambiguos=(): rw.es_de_nuestras_familias(g, Tax, ambiguos)
    assert si("Metalcore") and si("Pop, rock") and si("Pop/Rock") and si("Pop; metalcore") and si("Jazz and rock")
    assert not si("Experimental rock music") and not si("Pop") and not si("") and not si(None)
    assert not si("Rock", {"rock"}), "lo ambiguo, solo, no es nuestro"
    assert si("rock, metalcore", {"rock"}), "un ambiguo no tapa al que sí lo es"


def test_guarda_los_que_tienen_articulo_una_vez_con_su_genero_y_fecha(tmp_path):
    fila = lambda artista, titulo, genero: {"artista": artista, "titulo": titulo, "genero": genero, "fecha": "2026-03-06"}
    cfg = _config(tmp_path, [fila("Uno", "Título", "Metalcore"), fila("UNO", "Titulo", "Pop"), fila("Dos", "Algo EP", "Hip hop"), fila("Tres", "Sin artículo", "Rock"), {}])
    rw.guardar_referencia(cfg, {rw.clave_disco("uno", "titulo"): "Uno (album)", rw.clave_disco("Dos", "Algo EP"): "Algo"})
    x = json.loads((tmp_path / "ref.json").read_text(encoding="utf-8"))
    assert x == {"fecha": dt.date.today().isoformat(), "discos": [
        {"artista": "Uno", "titulo": "Título", "articulo": "Uno (album)", "fecha": "2026-03-06", "genero": "Metalcore", "nuestro": True, "ep": False},
        {"artista": "Dos", "titulo": "Algo EP", "articulo": "Algo", "fecha": "2026-03-06", "genero": "Hip hop", "nuestro": False, "ep": True}]}


def test_sin_haber_leido_wikipedia_no_se_pisa_la_lista_que_hay(tmp_path):
    cfg = _config(tmp_path, None)
    (tmp_path / "ref.json").write_text("la de ayer", encoding="utf-8")
    rw.guardar_referencia(cfg, {})
    assert (tmp_path / "ref.json").read_text(encoding="utf-8") == "la de ayer"


def test_la_clave_no_depende_de_tildes_ni_mayusculas():
    assert rw.clave_disco("Björk", "Título") == rw.clave_disco("BJORK", "titulo") != rw.clave_disco("titulo", "BJORK")
