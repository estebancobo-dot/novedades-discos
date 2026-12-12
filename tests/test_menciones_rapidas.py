"""R1/R2 (N9.85): emparejar menciones con textos normalizados una vez, y escritura atómica de las salidas de recoger."""
import json
import random
import time

import pytest

from scraper import recoger
from scraper.recoger import emparejar_mencion, indexar_discos
from scraper.util import normalizar


def _antiguo(texto, discos):
    """La función de antes (O(M·N), dos `normalizar` por par): referencia de que las parejas no cambian."""
    t = f" {normalizar(texto)} "
    for s in discos:
        na, nt = normalizar(s["artista"]), normalizar(s["titulo"])
        if len(na) >= 3 and len(nt) >= 3 and f" {na} " in t and f" {nt} " in t:
            return s
    return None


def _discos(n):
    rnd = random.Random(1)
    pal = "night river stone velvet ghost iron gold wolf ember pine dust hollow rain echo fox mesa".split()
    out = []
    for i in range(n):
        out.append({"id": str(i), "artista": " ".join(rnd.sample(pal, 2)).title() + f" {i}",
                    "titulo": " ".join(rnd.sample(pal, 2)).title() + f" {i}"})
    return out


def test_mismas_parejas_que_la_funcion_antigua():
    discos = _discos(600)
    indice = indexar_discos(discos)
    rnd = random.Random(2)
    textos = []
    for d in rnd.sample(discos, 150):
        textos.append(f"Review: {d['artista']} – “{d['titulo']}” is out now")
    textos += ["Nothing to see here", "The Ghost Wolf 3 announces tour", "Velvet Ghost 5 and more"]
    for t in textos:
        a, b = _antiguo(t, discos), emparejar_mencion(t, indice)
        assert (a and a["id"]) == (b and b["id"]), t
    assert sum(1 for t in textos if emparejar_mencion(t, indice)) >= 150


def test_si_encajan_varios_gana_el_nombre_mas_largo():
    discos = [{"id": "a", "artista": "Neon Macaw", "titulo": "Nora"},
              {"id": "b", "artista": "Neon Macaw", "titulo": "Letters to Nora"}]
    assert emparejar_mencion("Neon Macaw: Letters to Nora", indexar_discos(discos))["id"] == "b"


def test_rapido_con_muchos_discos():
    discos = _discos(18000)
    indice = indexar_discos(discos)
    textos = [f"{d['artista']} {d['titulo']} review" for d in discos[:5000]]
    t0 = time.time()
    hallados = sum(1 for t in textos if emparejar_mencion(t, indice))
    seg = time.time() - t0
    assert hallados == 5000
    assert seg < 60, f"5.000 menciones sobre 18.000 discos tardaron {seg:.1f} s (antes ≈ 10 min; local 3 s, en GitHub con carga 12 s)"


def test_escribir_es_atomico(tmp_path, monkeypatch):
    p = str(tmp_path / "candidatos.json")
    recoger._escribir(p, {"discos": [1]})

    class Roto:
        def __iter__(self):
            raise OSError("corte a mitad")

    with pytest.raises(Exception):
        recoger._escribir(p, {"discos": Roto()})
    assert json.load(open(p)) == {"discos": [1]}
    assert [f.name for f in tmp_path.iterdir()] == ["candidatos.json"]
