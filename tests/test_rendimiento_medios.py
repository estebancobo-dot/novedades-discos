"""N9.103-3.8: qué medio ganaría cuántos de los discos sin reseña (estimación sin red, con lo que hay en local)."""
import json
import os

import pytest

from scraper.medios_rendimiento import markdown, tabla


def _d(i, fam, medios):
    return {"id": i, "estado": "publicado", "familias": [fam],
            "resenas": [{"nombre": m, "nota": None} for m in medios]}


MUESTRA = [_d("a", "blues", ["Blues Blast", "Mojo"]), _d("b", "blues", ["Blues Blast"]), _d("c", "blues", []), _d("d", "blues", []),
           _d("e", "metal", ["Angry Metal Guy"]), _d("f", "metal", []),
           {**_d("g", "metal", []), "estado": "descartado"}]


def test_tabla_por_medio_sobre_muestra():
    t = tabla(MUESTRA, lectores={"blues-blast"})
    assert (t["sin_resena"], t["con_resena"]) == (3, 3)                       # el descartado no cuenta
    f = {x["medio_id"]: x for x in t["filas"]}
    # blues: 2 discos con reseña y 2 sin; Blues Blast está en 2 de 2 → gana 2; Mojo en 1 de 2 → 1; metal: AMG en 1 de 1 → gana 1
    assert f["blues-blast"]["ganancia_esperada"] == 2 and f["mojo"]["ganancia_esperada"] == 1 and f["angry-metal-guy"]["ganancia_esperada"] == 1
    assert f["blues-blast"]["tiene_lector"] is True and f["mojo"]["tiene_lector"] is False
    assert [x["medio_id"] for x in t["filas"]][0] == "blues-blast"             # ordenado por ganancia
    assert "| Mojo |" in markdown(t)


def test_un_medio_repetido_en_un_disco_cuenta_una_vez():
    t = tabla([_d("a", "blues", ["Mojo", "Mojo"]), _d("b", "blues", [])])
    assert t["filas"][0]["discos_con"] == 1 and t["filas"][0]["ganancia_esperada"] == 1


def test_con_los_datos_locales_si_existen():
    """Si hay data/discos.json (no se sube a main) la tabla sale y cuadra con la cobertura."""
    from scraper.config import ruta
    p = ruta("data/discos.json")
    if not os.path.exists(p):
        pytest.skip("sin data/discos.json en esta rama")
    discos = json.load(open(p, encoding="utf-8"))
    t = tabla(discos)
    pub = [d for d in discos if d.get("estado") == "publicado"]
    assert t["sin_resena"] == sum(1 for d in pub if not d.get("resenas")) and t["filas"]
