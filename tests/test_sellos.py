"""N9.490: un sello escrito de varias formas es uno solo, sin juntar los que son distintos."""
import json

import yaml

from scraper.web.sellos import nombres_de_sello


def _cfg():
    with open("data/sellos.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _de(*sellos):
    return nombres_de_sello([{"sello": s} for s in sellos], _cfg())


def test_junta_finales_mayusculas_e_iguales_y_ensena_la_forma_con_mas_discos():
    r = _de("Nuclear Blast", "Nuclear Blast", "Nuclear Blast Records", "New West Records, LLC", "New West Records", "New West Records", "Frontiers", "Season Of Mist", "Season of Mist", "Season of Mist")
    assert r["Nuclear Blast Records"] == "Nuclear Blast" and r["New West Records, LLC"] == "New West Records"
    assert r["Frontiers"] == "Frontiers Music Srl" and r["Season Of Mist"] == "Season of Mist"


def test_no_junta_sellos_distintos_ni_inventa_uno_donde_no_hay():
    r = _de("Warner Records", "Warner Music Group", "Sub Pop", "Pop", "Records", "[no label]", None)
    assert len({r["Warner Records"], r["Warner Music Group"], r["Sub Pop"], r["Pop"], r["Records"]}) == 5
    assert r["[no label]"] is None and r.get(None) is None


def test_los_nombres_fijos_no_se_repiten_entre_grupos():
    todos = [n for g in _cfg()["iguales"] for n in g]
    assert len(todos) == len(set(todos)), json.dumps(todos)
