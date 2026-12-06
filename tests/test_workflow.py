"""N7.4: la carga larga se para sola antes del límite de GitHub, para que se guarde lo hecho."""
import os
import re

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_la_recogida_se_para_sola_antes_del_limite_del_trabajo():
    txt = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    wf = yaml.safe_load(txt)
    limite_trabajo = wf["jobs"]["datos"]["timeout-minutes"]
    m = re.search(r"timeout -s TERM (\d+)m", txt)
    assert m, "el paso de la recogida debe usar timeout"
    assert int(m.group(1)) < limite_trabajo - 10
    assert "-eq 124" in txt                      # el paro a propósito no es un fallo
    # y la memoria de páginas se guarda siempre, también si algo falla
    guardar = [p for p in wf["jobs"]["datos"]["steps"] if str(p.get("uses", "")).startswith("actions/cache/save")]
    assert guardar and guardar[0].get("if") == "always()"
