"""N9.103-5.9: tabla de acierto de TheAudioDB sobre una muestra REAL guardada (400 artistas, medida el 20-dic-2026) y la decisión."""
import json
import os

from scraper import theaudiodb_artistas as T

MUESTRA = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "theaudiodb_muestra.json"), encoding="utf-8"))


def test_la_tabla_de_la_muestra_guardada():
    t = T.acierto(MUESTRA)
    assert t["artistas"] == 400 and t["encontrados"] == 153 and t["validos"] == 149 and t["otro_nombre"] == 4
    assert t["pais"] == {"comparables": 115, "iguales": 111, "acuerdo": 96.5, "nuevo": 4}
    assert t["inicio"]["acuerdo"] == 84.6 and t["inicio_personas_no_comparado"] == 33
    assert t["con_bio"] == 0 and t["sin_pais_mb"] == 100 and t["pais_nuevo_pct_de_sin_pais"] == 4.0


def test_decision_razonada_sobre_la_muestra():
    d = T.decision(T.acierto(MUESTRA))
    assert d["decision"] == "solo_genero" and "4.0 %" in d["motivo"]          # acuerda bien, pero casi no añade país
    assert T.decision(T.acierto(MUESTRA), {"ganancia_pais_min": 3.0})["decision"] == "guardar_segunda_opinion"


def test_campos_normaliza_y_descarta_vacios():
    c = T.campos({"strCountryCode": "us", "intFormedYear": "0", "intDiedYear": None, "strGenre": "Rock", "strStyle": "Rock", "bio": False})
    assert c == {"pais": "US", "genero": ["Rock"]}
    assert T.campos(None) == {} and T.campos({"intFormedYear": "1999"}) == {"inicio": "1999"}


def test_un_nombre_distinto_no_cuenta_como_acierto():
    f = [{"nombre": "Abba", "mb": {"pais": "SE"}, "tadb": {"strArtist": "Zzzzz", "strCountryCode": "US"}}]
    t = T.acierto(f)
    assert t["otro_nombre"] == 1 and t["validos"] == 0 and t["pais"]["comparables"] == 0
