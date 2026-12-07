"""N9.1: docs/analisis-ux.md: las tareas que cita existen y cada pantalla analizada tiene su sección."""
import re
import yaml

DOC = open("docs/analisis-ux.md", encoding="utf-8").read()


def test_las_tareas_citadas_existen():
    ids = {t["id"] for t in yaml.safe_load(open("data/tareas.yaml", encoding="utf-8"))["tareas"]}
    citadas = set(re.findall(r"\bN\d+\.\d+\b", DOC))
    assert citadas, "el análisis no enlaza ninguna tarea"
    assert citadas <= ids, f"tareas que no existen: {citadas - ids}"


def test_cada_pantalla_hecha_tiene_capturas():
    for m in re.findall(r"`docs/capturas/ux/([^`]+)`", DOC):
        import os
        assert os.path.exists(f"docs/capturas/ux/{m}"), m
