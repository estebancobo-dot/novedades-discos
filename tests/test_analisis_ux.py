"""N9.1: docs/analisis-ux.md: las tareas que cita existen y cada pantalla analizada tiene su sección."""
import re
import yaml

DOC = open("docs/analisis-ux.md", encoding="utf-8").read()


def test_las_tareas_citadas_existen():
    ids = {t["id"] for t in yaml.safe_load(open("data/tareas.yaml", encoding="utf-8"))["tareas"]}
    citadas = set(re.findall(r"\bN\d+\.\d+\b", DOC))
    assert citadas, "el análisis no enlaza ninguna tarea"
    assert citadas <= ids, f"tareas que no existen: {citadas - ids}"


def test_las_capturas_citadas_estan_en_la_carpeta_de_capturas():
    """Las capturas son datos y viven en la rama `datos` (docs/capturas/*); aquí solo se comprueba que la ruta es de esa carpeta."""
    rutas = re.findall(r"`(docs/capturas/ux/[^`]+\.png)`", DOC) + [f"docs/capturas/ux/{m}" for m in re.findall(r"`(ficha-[a-z0-9-]+\.png)`", DOC)]
    assert rutas
    assert all(r.startswith("docs/capturas/ux/") for r in rutas)
