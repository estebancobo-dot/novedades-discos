"""7-dic: Wikipedia tiene una página por año o dos (enero–junio / julio–diciembre); hay que pedir las tres direcciones
posibles porque las que no existen dan 404 y se saltan. Pedir solo una forma dejó sin leer 2025 y 2027 (0 discos)."""
import os

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_la_fuente_wikipedia_pide_la_pagina_unica_y_las_dos_mitades():
    f = yaml.safe_load(open(os.path.join(RAIZ, "data/fuentes.yaml"), encoding="utf-8"))["fuentes"]
    w = next(x for x in f if x["id"] == "wikipedia")
    pl = w["paginacion"]["anios"]["plantillas"]
    assert any(p.endswith("List_of_{anio}_albums") for p in pl)
    assert any("January%E2%80%93June" in p for p in pl) and any("July%E2%80%93December" in p for p in pl)


def test_las_criticas_de_wikipedia_piden_las_mismas_tres_formas():
    c = yaml.safe_load(open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8"))["criticas_wikipedia"]["listas"]
    assert "List_of_{anio}_albums" in c and any("January" in x for x in c) and any("July" in x for x in c)
