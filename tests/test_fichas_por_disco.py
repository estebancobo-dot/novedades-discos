"""N9.102-4.5: data/d/<id>.json lleva el disco, su detalle y los relacionados ya elegidos (lo que la web pedía con trozos de mes y años enteros)."""
import json
import os

from scraper import web


def _d(id_, artista, fecha, subs):
    return {"id": id_, "artista": artista, "titulo": id_, "fecha": fecha, "subgeneros": subs, "familias": ["rock"]}


def test_un_fichero_por_disco_con_parecidos_y_mismo_artista(tmp_path):
    salida = [_d("a1", "Ana", "2026-01-10", ["folk", "indie"]), _d("a2", "Ána", "2026-03-01", ["folk"]),
              _d("b1", "Bruno", "2026-01-12", ["folk", "indie"]), _d("c1", "Carla", "2026-06-01", ["metal"])]
    indice = [dict(x) for x in salida]
    fichas = {"a1": {"resenas": [1]}}
    assert web._fichas_por_disco(str(tmp_path), salida, indice, fichas) == 4
    web._intercambiar_carpetas(str(tmp_path))
    x = json.load(open(os.path.join(tmp_path, "data/d/a1.json"), encoding="utf-8"))
    assert x["r"]["id"] == "a1" and x["f"] == {"resenas": [1]}
    assert [r["id"] for r in x["p"]] == ["b1"]                      # otro artista y algún subgénero en común (Ána es el mismo artista que Ana, sin acentos)
    assert [r["id"] for r in x["m"]] == ["a2"]
    y = json.load(open(os.path.join(tmp_path, "data/d/c1.json"), encoding="utf-8"))
    assert "p" not in y and "m" not in y and y["f"] == {}


def test_un_disco_sin_subgenero_ensena_los_de_su_genero_grande(tmp_path):
    """Man With A Mission, 26-dic: solo se sabía «Metal» y su ficha no enseñaba ningún parecido."""
    salida = [_d("a1", "Ana", "2026-01-10", []), _d("b1", "Bruno", "2026-06-12", ["punk"]), _d("c1", "Carla", "2026-01-12", ["indie"]),
              {**_d("m1", "Mara", "2026-01-10", []), "familias": ["metal"]}]
    web._fichas_por_disco(str(tmp_path), salida, [dict(x) for x in salida], {})
    web._intercambiar_carpetas(str(tmp_path))
    fichas = {i: json.load(open(os.path.join(tmp_path, f"data/d/{i}.json"), encoding="utf-8")) for i in ("a1", "m1")}
    assert [r["id"] for r in fichas["a1"]["p"]] == ["c1", "b1"] and "p" not in fichas["m1"]
