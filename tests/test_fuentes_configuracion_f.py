"""Cambios de configuración de fuentes de la auditoría N9.81-F (12-dic-2026)."""
import re
from pathlib import Path

import yaml



def _fuentes():
    d = yaml.safe_load((Path(__file__).resolve().parent.parent / "data" / "fuentes.yaml").read_text(encoding="utf-8"))
    lista = d["fuentes"] if isinstance(d, dict) else d
    return {f["id"]: f for f in lista}


def test_listas_anuales_sin_anios_que_dan_404():
    f = _fuentes()
    assert f["scm_nominados"]["paginacion"]["anios"]["desde"] >= 2025   # F3-13
    assert f["holler_mejores"]["paginacion"]["anios"]["desde"] >= 2025  # F3-14
    assert f["hh_mejores"]["paginacion"]["anios"]["desde"] >= 2019      # F3-23


def test_paste_apagada_por_bloqueo():
    assert _fuentes()["paste_mejores"]["activa"] is False               # F3-22


def test_twangville_excluye_premiere():
    ex = re.compile(_fuentes()["twangville"]["excluir"])
    assert ex.search("Mine to Love – a Premiere from Ever More Nest")   # F1-19
    assert not ex.search("Ella Langley – Dandelion")


def test_folking_y_bpm_sin_www():
    f = _fuentes()
    for i in ("folking", "beatsperminute"):                             # F3-10
        todo = f[i]["urls"] + ([f[i]["paginacion"]["plantilla"]] if f[i].get("paginacion") else [])
        assert all("://www." not in u for u in todo), i
