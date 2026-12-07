"""N3.2: el detalle de cada disco está repartido en archivos pequeños; Python y la web calculan el mismo trozo para cada id."""
import glob
import json
import os
import re
import shutil
import subprocess

import pytest

from scraper.web import TROZOS_FICHA, trozo_ficha

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(shutil.which("node") is None, reason="sin node")
def test_python_y_la_web_calculan_el_mismo_trozo():
    js = open(os.path.join(RAIZ, "site/app.js"), encoding="utf-8").read()
    fn = re.search(r"function trozoFicha\(id\) \{.*?\n\}", js, re.S).group(0)
    ids = ["a-b-c", "beabadoobee-pylon", "sigur-rós-ágætis-byrjun", "日本-語", "x" * 80, "emoji-😀-id"]
    salida = subprocess.run(["node", "-e", fn + f"; console.log(JSON.stringify({json.dumps(ids)}.map(trozoFicha)))"], capture_output=True, text=True, check=True).stdout
    assert json.loads(salida) == [trozo_ficha(i) for i in ids]
    assert "% 32" in fn and TROZOS_FICHA == 32


def test_los_detalles_publicados_son_pequenos_y_estan_en_su_trozo():
    archivos = glob.glob(os.path.join(RAIZ, "site/data/fichas/*.json"))
    assert archivos, "no hay detalles publicados"
    assert all(re.search(r"\d{4}-\d{2}-\d{2}\.json$", a) for a in archivos)
    assert max(os.path.getsize(a) for a in archivos) < 250_000       # antes, un mes entero llegaba a 1,1 MB
    for a in archivos[:40]:
        n = int(a[-7:-5])
        assert all(trozo_ficha(i) == n for i in json.load(open(a, encoding="utf-8")))
