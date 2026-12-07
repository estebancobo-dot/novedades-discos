"""N4.9: una fila por cada captura de referencia; todo «parcial/no» apunta a una tarea o a un rechazo."""
import csv
from pathlib import Path
from scraper import tareas

RAIZ = Path(__file__).resolve().parent.parent


def _filas():
    with open(RAIZ / "data/comparativa_referencias.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_una_fila_por_captura():
    caps = {f"{d.name}/{p.name}" for d in (RAIZ / "docs/referencias").iterdir() if d.is_dir()
            for p in d.glob("*.png")}
    assert {f["captura"] for f in _filas()} == caps and len(_filas()) == len(caps)


def test_lo_que_falta_tiene_tarea_o_rechazo():
    t, _ = tareas.cargar()
    ids = {x["id"] for x in t}
    for f in _filas():
        assert f["tenemos"] in ("sí", "parcial", "no"), f
        if f["tenemos"] != "sí":
            assert f["tarea"] in ids or f["tarea"].startswith("rechazada: "), f
