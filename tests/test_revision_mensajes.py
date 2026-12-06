"""N2.1: cada petición de la web tiene su fila de revisión («¿la prueba mide lo pedido?») y lo que no mide abre una tarea real."""
import csv
import os

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar():
    filas = list(csv.DictReader(open(os.path.join(RAIZ, "data/revision_mensajes.csv"), encoding="utf-8")))
    reqs = {r["id"]: r for r in yaml.safe_load(open(os.path.join(RAIZ, "data/requisitos.yaml"), encoding="utf-8"))["requisitos"]}
    pet = yaml.safe_load(open(os.path.join(RAIZ, "data/peticiones.yaml"), encoding="utf-8"))["peticiones"]
    tareas = {t["id"] for t in yaml.safe_load(open(os.path.join(RAIZ, "data/tareas.yaml"), encoding="utf-8"))["tareas"]}
    return filas, reqs, pet, tareas


def test_ninguna_peticion_de_web_sin_fila():
    filas, reqs, pet, _ = _cargar()
    con_fila = {f["peticion"] for f in filas}
    de_web = [p["id"] for p in pet if any(reqs.get(r, {}).get("capa") == "web" for r in p.get("requisitos") or [])]
    falta = [p for p in de_web if p not in con_fila]
    assert not falta, f"peticiones de la web sin revisar en data/revision_mensajes.csv: {falta}"


def test_lo_que_no_mide_lo_pedido_abre_una_tarea_que_existe():
    filas, _, _, tareas = _cargar()
    for f in filas:
        assert f["mide_lo_pedido"] in ("sí", "parcial", "no"), f
        assert f["motivo"].strip(), f"{f['peticion']}: sin motivo"
        if f["mide_lo_pedido"] != "sí":
            assert f["tarea_abierta"] in tareas, f"{f['peticion']}: la tarea {f['tarea_abierta']!r} no existe"
        if f["captura"]:
            assert os.path.exists(os.path.join(RAIZ, f["captura"])), f"{f['peticion']}: falta {f['captura']}"
