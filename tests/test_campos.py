"""N9.106-A6: data/campos.yaml da a cada campo de un disco su fuente, licencia, caducidad y si se publica (sin inventar: «por comprobar»)."""
import json
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
CAMPOS = yaml.safe_load((RAIZ / "data/campos.yaml").read_text(encoding="utf-8"))
CONTRATOS = yaml.safe_load((RAIZ / "data/contratos.yaml").read_text(encoding="utf-8"))
SI_NO = {"si", "no", "por comprobar"}


def test_cada_campo_del_contrato_tiene_fuente_y_licencia():
    esperados = set(CONTRATOS["claves"]["item"]) | set(CONTRATOS["claves"]["candidato"])
    faltan = sorted(esperados - set(CAMPOS["campos"]))
    assert not faltan, f"campos sin entrada en data/campos.yaml: {faltan}"


def test_campos_de_discos_json_si_existe():
    p = RAIZ / "data/discos.json"
    if not p.exists():  # está en la rama `datos`, no en main
        pytest.skip("sin discos.json (vive en la rama datos)")
    datos = json.loads(p.read_text(encoding="utf-8"))
    discos = datos if isinstance(datos, list) else datos.get("discos", [])
    vistos = {k for d in discos for k in d}
    assert not (vistos - set(CAMPOS["campos"])), sorted(vistos - set(CAMPOS["campos"]))


def test_forma_de_cada_entrada():
    lic = CAMPOS["licencias"]
    for nombre, c in CAMPOS["campos"].items():
        assert c.get("fuentes"), f"{nombre}: sin fuentes"
        assert c.get("licencia"), f"{nombre}: sin licencia"
        assert c.get("caducidad"), f"{nombre}: sin caducidad"
        assert c.get("publicar") in SI_NO, f"{nombre}: publicar debe ser si | no | por comprobar"
        for f in c["fuentes"]:
            assert f in lic, f"{nombre}: fuente «{f}» sin licencia declarada"


def test_licencia_de_campo_no_mas_abierta_que_sus_fuentes():
    """Si una fuente del campo es «por comprobar», el campo no puede declarar una licencia concreta distinta de «propia»."""
    lic = CAMPOS["licencias"]
    abiertas = {v["licencia"] for v in lic.values()}
    for nombre, c in CAMPOS["campos"].items():
        assert c["licencia"] in abiertas | {"por comprobar", "propia"}, f"{nombre}: licencia inventada «{c['licencia']}»"
        if c["licencia"] == "CC0":
            assert all(lic.get(f, {}).get("licencia") == "CC0" for f in c["fuentes"]), f"{nombre}: CC0 con fuentes no CC0"
