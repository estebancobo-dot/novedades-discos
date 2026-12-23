"""data/modelo.yaml (mensaje 524): el modelo está completo y cada caso de uso tiene requisitos y una prueba que existen de verdad."""
import glob
import os
import re

import yaml
from jsonschema import Draft202012Validator

from scraper.validar.discos import fallos_de_modelo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _yaml(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as f:
        return yaml.safe_load(f)


MODELO = _yaml("data/modelo.yaml")
ENT, CASOS = MODELO["entidades"], MODELO["casos_de_uso"]


def test_entidades_completas_y_relaciones_a_entidades_que_existen():
    for n, e in ENT.items():
        assert {"que", "guardado", "clave"} <= set(e), n
        if e.get("esquema"):
            Draft202012Validator.check_schema(e["esquema"])
            assert set(e["esquema"]["required"]) <= set(e["esquema"]["properties"]), n
        for r in e.get("relaciones") or []:
            assert {"con", "por", "cuantos", "obligatoria"} <= set(r) and r["con"] in ENT, (n, r)


def test_cada_caso_de_uso_cita_requisitos_y_prueba_que_existen():
    ids = {r["id"] for r in _yaml("data/requisitos.yaml")["requisitos"]}
    titulos = []
    for p in glob.glob(os.path.join(RAIZ, "tests/e2e/pantallas/*.spec.cjs")):
        with open(p, encoding="utf-8") as f:
            titulos += re.findall(r"^test\('([^']+)'", f.read(), re.M)
    for i, c in CASOS.items():
        assert c["requisitos"] and set(c["requisitos"]) <= ids, i
        assert set(c["entidades"]) <= set(ENT), i
        assert sum(t.startswith(c["prueba"]) for t in titulos) == 1, f"{i}: sin prueba «{c['prueba']}»"


def test_el_modelo_encuentra_lo_que_no_cumple():
    bien = {"id": "a", "artista": "A", "titulo": "T", "fecha": "2026-01-02", "fecha_exacta": True, "fecha_origen": "fuente", "estado": "publicado",
            "familias": ["rock"], "tipo": "álbum", "detectado": "2026-01-02", "fuentes": [{"id": "x", "nombre": "X", "rol": "resena", "url": "u"}]}
    assert fallos_de_modelo(ENT["disco"]["esquema"], [("a", bien)]) == []
    malo = {**bien, "fecha": "enero", "estado": None}
    del malo["artista"]
    assert len(fallos_de_modelo(ENT["disco"]["esquema"], [("a", malo)])) == 3
