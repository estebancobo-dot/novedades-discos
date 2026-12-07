"""N8.2: cada pantalla de la web tiene su fila en data/revision_web.csv (ok o fallo con tarea) y las filas cubren todas las
pantallas que visita tests/e2e/revision_web.mjs. Si se añade una pantalla a la revisión sin apuntar su resultado, falla."""
import csv
import os
import re

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_cada_pantalla_revisada_tiene_su_fila_y_cada_fallo_su_tarea():
    filas = list(csv.DictReader(open(os.path.join(RAIZ, "data/revision_web.csv"), encoding="utf-8")))
    js = open(os.path.join(RAIZ, "tests/e2e/revision_web.mjs"), encoding="utf-8").read()
    pantallas = re.findall(r"^\s*\['([a-z_]+)', '", js, re.M)
    assert len(pantallas) >= 14
    assert {f["pantalla"] for f in filas} == set(pantallas), "las pantallas del script y las del CSV deben ser las mismas"
    t = yaml.safe_load(open(os.path.join(RAIZ, "data/tareas.yaml"), encoding="utf-8"))
    ids = {x["id"] for x in (t["tareas"] if isinstance(t, dict) else t)}
    for f in filas:
        assert f["resultado"] in ("ok", "fallo"), f
        if f["resultado"] == "fallo":
            assert f["tarea"] in ids, f"{f['pantalla']}: el fallo no apunta a una tarea que exista"
