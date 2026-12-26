"""N9.328 (W): fluidez.cjs mide también con WebKit (se salta con aviso si no está instalado) y vivo.mjs cuenta las fotos borrosas
de la web publicada. Se prueba la parte pura con node, sin navegador ni red."""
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


def test_borrosa_es_la_que_tiene_pocos_puntos_para_su_hueco():
    m = [{"natural": 400, "necesita": 552}, {"natural": 250, "necesita": 552}, {"natural": 0, "necesita": 552}]
    r = _node(f"console.log(JSON.stringify(require('./fluidez_imagenes.cjs').borrosas({json.dumps(m)}).map(x => x.natural)))")
    assert r == [250, 0]


def test_motor_no_instalado_se_salta_con_aviso_sin_fallar():
    codigo = ("const {lanzarMotor}=require('./fluidez_imagenes.cjs');"
              "lanzarMotor({webkit:{launch:async()=>{throw new Error('Executable doesn\\'t exist')}}},'webkit')"
              ".then(r=>console.log(JSON.stringify({b:!!r.b,aviso:r.aviso})))")
    r = _node(codigo)
    assert r["b"] is False and "webkit" in r["aviso"] and "playwright install webkit" in r["aviso"]


def test_en_el_iphone_simulado_se_baja_sin_rueda_de_raton():
    """El WebKit de móvil no tiene rueda: la medida se rompía al empezar y, al ser informativa, nadie lo veía (26-dic)."""
    codigo = ("const {bajar}=require('./fluidez_imagenes.cjs');const h=[];"
              "const p={evaluate:async(f,y)=>h.push(['pagina',y]),mouse:{wheel:async(x,y)=>h.push(['rueda',y])}};"
              "bajar(p,'webkit',1000).then(()=>bajar(p,'chromium',500)).then(()=>console.log(JSON.stringify(h)))")
    assert _node(codigo) == [["pagina", 1000], ["rueda", 500]]
    assert "mouse.wheel(" not in (E2E / "fluidez.cjs").read_text(encoding="utf-8")
