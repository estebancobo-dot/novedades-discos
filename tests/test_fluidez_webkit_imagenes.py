"""N9.328 (W): fluidez.cjs mide también con WebKit (se salta con aviso si no está instalado) y comprueba el tamaño de las portadas
(naturalWidth frente a clientWidth·dpr). Se prueba la parte pura con node, sin navegador ni red."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

E2E = Path(__file__).parent / "e2e"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")


def _node(codigo: str):
    r = subprocess.run(["node", "-e", codigo], cwd=E2E, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_comprobador_clasifica_borrosas_y_sobredimensionadas():
    m = [{"contenedor": "tarjeta", "natural": 400, "necesita": 480},    # 0,83 → borrosa
         {"contenedor": "tarjeta", "natural": 480, "necesita": 480},    # justa
         {"contenedor": "otro", "natural": 400, "necesita": 112},       # 3,6 → sobredimensionada
         {"contenedor": "otro", "natural": 200, "necesita": 112}]       # 1,8 → vale
    r = _node(f"console.log(JSON.stringify(require('./fluidez_imagenes.cjs').resumir({json.dumps(m)})))")
    assert (r["total"], r["borrosas"], r["sobredimensionadas"]) == (4, 1, 1)
    assert r["por_contenedor"]["tarjeta"]["borrosas"] == 1 and r["por_contenedor"]["otro"]["sobredimensionadas"] == 1


def test_umbrales_configurables():
    m = [{"contenedor": "tarjeta", "natural": 200, "necesita": 112}]
    r = _node(f"console.log(JSON.stringify(require('./fluidez_imagenes.cjs').resumir({json.dumps(m)}, {{alto: 1.5}})))")
    assert r["sobredimensionadas"] == 1


def test_motor_no_instalado_se_salta_con_aviso_sin_fallar():
    codigo = ("const {lanzarMotor}=require('./fluidez_imagenes.cjs');"
              "lanzarMotor({webkit:{launch:async()=>{throw new Error('Executable doesn\\'t exist')}}},'webkit')"
              ".then(r=>console.log(JSON.stringify({b:!!r.b,aviso:r.aviso})))")
    r = _node(codigo)
    assert r["b"] is False and "webkit" in r["aviso"] and "playwright install webkit" in r["aviso"]


def test_fluidez_acepta_motor_webkit_y_no_cambia_chromium_por_defecto():
    t = (E2E / "fluidez.cjs").read_text(encoding="utf-8")
    assert "--motor" in t and "lanzarMotor(playwright, MOTOR)" in t and "opt('--motor', 'chromium')" in t
