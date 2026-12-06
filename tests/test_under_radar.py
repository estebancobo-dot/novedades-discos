"""N5.3: el criterio de «Under the radar» vive en data/config.yaml y llega a la web."""
import json
import os

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_criterio_en_configuracion_y_en_la_web():
    cfg = yaml.safe_load(open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8"))["web"]["under_radar"]
    assert cfg["resenas"] >= 2 and 0 < cfg["fama_max"] <= 100 and cfg["max"] >= 5
    datos = json.load(open(os.path.join(RAIZ, "site/data/discos.json"), encoding="utf-8"))
    assert datos["under_radar"] == cfg
