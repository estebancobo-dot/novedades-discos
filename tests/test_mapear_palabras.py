"""Alternativa sin IA para etiquetas nuevas (8-dic-2026): alias de la taxonomía como palabras enteras.
Se mide contra las respuestas que ya dio Claude (data/mapeo_etiquetas.csv, origen llm/wikidata)."""
import csv
import os

import pytest

from scraper.clasificar import Taxonomia
from scraper.config import RAIZ, cargar_yaml
from scraper.mapear import por_palabras

TAX = Taxonomia(cargar_yaml("data/taxonomia.yaml"))


def test_ejemplos():
    assert por_palabras("Finnish Death Metal", TAX) == "death-metal"
    assert por_palabras("Faceless Burial", TAX) is None
    assert por_palabras("", TAX) is None


def test_precision_frente_a_lo_que_clasifico_claude():
    p = os.path.join(RAIZ, "data/mapeo_etiquetas.csv")
    if not os.path.exists(p):
        pytest.skip("el mapeo vive en la rama datos")
    ref = [r for r in csv.DictReader(open(p, encoding="utf-8"))
           if r["origen"] in ("llm", "wikidata") and r["subgenero"] not in ("pendiente", "", "ninguno")]
    if len(ref) < 200:
        pytest.skip("referencia pequeña")
    resp = [(por_palabras(r["etiqueta"], TAX), r["subgenero"].split("|")) for r in ref]
    resp = [(a, b) for a, b in resp if a]
    acierto = sum(1 for a, b in resp if a in b) / len(resp)
    assert acierto >= 0.85, f"precisión {acierto:.0%}"
    assert len(resp) / len(ref) >= 0.4, "responde a menos del 40 %"


def test_audit_regla_ninguno_encuentra_falsos_ninguno_y_las_raices_nuevas_ya_cuentan():
    """T-M1: etiquetas con jerga de género que la regla dejó en «ninguno» se devuelven a pendiente; las raíces del config ya no caen en «ninguno»."""
    from scraper.config import cargar_config
    from scraper.mapear import auditar_regla_ninguno, tiene_palabra_de_genero
    extra = cargar_config()["reglas"]["palabras_de_genero_extra"]
    for e in ("DSBM", "jangly", "kosmiche", "countrypolitan"):
        assert tiene_palabra_de_genero(e, TAX, extra), e
    assert not tiene_palabra_de_genero("Faceless Burial", TAX, extra)
    mapeo = {"dsbm": {"etiqueta": "DSBM", "subgenero": "ninguno", "origen": "regla"},
             "faceless burial": {"etiqueta": "Faceless Burial", "subgenero": "ninguno", "origen": "regla"},
             "finnish death metal": {"etiqueta": "Finnish Death Metal", "subgenero": "ninguno", "origen": "llm"}}
    assert auditar_regla_ninguno(mapeo, TAX, extra) == ["dsbm"]          # el de origen llm no es de la regla

def test_ninguno_de_wikidata_se_reabre_escalonado():
    import datetime as dt
    from scraper.mapear import reabrir_ninguno_wikidata
    hoy = dt.date(2026, 12, 20)
    m = {"a": {"subgenero": "ninguno", "origen": "wikidata", "fecha": "2026-01-01"},
         "b": {"subgenero": "ninguno", "origen": "regla", "fecha": "2026-01-01"},
         "c": {"subgenero": "ninguno", "origen": "wikidata", "fecha": "2026-12-01"},
         "d": {"subgenero": "ninguno", "origen": "wikidata", "fecha": "2026-02-01"}}
    assert reabrir_ninguno_wikidata(m, {"reintento_ninguno_maximo": 1}, hoy) == 1
    assert m["a"]["subgenero"] == "pendiente" and m["d"]["subgenero"] == "ninguno"      # la más vieja primero
    assert m["b"]["subgenero"] == "ninguno" and m["c"]["subgenero"] == "ninguno"
