"""N9.106-B11: el bloque `odcs` de contratos.yaml trae esquema, calidad y SLA, y lo anterior sigue leyéndose igual."""
from pathlib import Path

import yaml

from scraper import almacen

RAIZ = Path(__file__).resolve().parents[1]
C = yaml.safe_load((RAIZ / "data/contratos.yaml").read_text(encoding="utf-8"))


def test_odcs_tiene_esquema_calidad_y_sla():
    o = C["odcs"]
    assert o["kind"] == "DataContract" and o["apiVersion"].startswith("v3")
    assert {t["name"] for t in o["schema"]} == {"disco", "candidato", "descartado"}
    assert o["quality"] and all("rule" in q for q in o["quality"])
    assert o["slaProperties"] and all("property" in s for s in o["slaProperties"])
    assert almacen.validar_contrato_odcs() == []


def test_lo_anterior_sigue_igual():
    assert set(C) >= {"fases", "claves", "odcs", "metricas", "limites"}
    assert C["fases"]["clasificar"] == {"lee": ["tabla:candidato"], "escribe": ["tabla:disco"]}
    assert C["claves"]["version"] == 2 and "titulo" in C["claves"]["item"]
    assert C["metricas"]["caida_maxima_pct"] == 10
