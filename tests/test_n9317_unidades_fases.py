"""N9.317 (seguimiento): las fases vuelcan `unidades` (hechas y totales) y el orquestador las recoge para estimar el restante."""
import json
import os
import subprocess
import sys

from scraper import estado, pipeline, punto_control

FASE_JUGUETE = """
import sys
from scraper.punto_control import volcar_unidades
for i in range(1, 11):
    volcar_unidades(i, 10, forzar=i in (5, 10))
"""


def test_volcar_unidades_sin_fichero_no_hace_nada(monkeypatch):
    monkeypatch.delenv("NOVEDADES_METRICAS_FASE", raising=False)
    punto_control.volcar_unidades(1, 2, forzar=True)          # no falla ni escribe


def test_fase_de_juguete_vuelca_unidades_y_el_orquestador_las_recoge(tmp_path):
    vol = tmp_path / "juguete.json"
    env = dict(os.environ, NOVEDADES_METRICAS_FASE=str(vol), PYTHONPATH=pipeline.RAIZ)
    r = subprocess.run([sys.executable, "-c", FASE_JUGUETE], env=env, cwd=pipeline.RAIZ, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    vol_json = json.loads(vol.read_text(encoding="utf-8"))
    u = vol_json["unidades"]
    assert (u["hechas"], u["total"]) == (10, 10) and len(u["muestras"]) >= 2
    # lo mismo que hace pipeline.py: copia `unidades` a la fase; estado.py estima con ellas
    fase: dict = {}
    if vol_json.get("unidades"):
        fase["unidades"] = vol_json["unidades"]
    assert pipeline.cargar_estado(str(vol)).get("unidades") == fase["unidades"]
    assert estado.estimar_restante([[0, 0], [10, 5]], 10) == 10.0


def test_las_unidades_sobreviven_al_volcado_de_contadores(tmp_path):
    destino = str(tmp_path / "m.json")
    punto_control._escribir_metricas(destino, {"unidades": {"hechas": 3, "total": 9, "muestras": []}})
    punto_control._escribir_metricas(destino, {"hosts": {}, "peticiones": 0})
    d = json.load(open(destino, encoding="utf-8"))
    assert d["unidades"]["hechas"] == 3 and d["peticiones"] == 0
