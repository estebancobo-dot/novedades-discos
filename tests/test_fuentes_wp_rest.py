"""Segunda ronda de fuentes (12-dic): las fuentes WordPress pasadas a `wp_rest` tienen la configuración mínima válida."""
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
FUENTES = {f["id"]: f for f in yaml.safe_load((RAIZ / "data" / "fuentes.yaml").read_text(encoding="utf8"))["fuentes"]}
WP = ["scm_resenas", "scm_noticias", "whiskeyriff", "twangville", "klof", "metalplanet", "folking"]


def test_fuentes_wp_rest_configuradas():
    for i in WP:
        f = FUENTES[i]
        assert f["lector"] == "wp_rest", i
        assert f["urls"][0].endswith("/wp-json/wp/v2/posts"), i
        assert "paginacion" not in f, i
        w = f["wp_rest"]
        assert str(w["despues"]) == "2025-01-01" and 1 <= w["per_page"] <= 100 and w["max_paginas"] >= 1, i


def test_whiskeyriff_filtra_para_no_pasar_de_60_peticiones():
    w = FUENTES["whiskeyriff"]["wp_rest"]
    assert w["buscar"] == "album" and w["max_paginas"] <= 60


def test_louder_fecha_por_enlace_y_publicacion():
    f = FUENTES["louder"]
    assert f["fecha_por_enlace"] is True and f["fecha_es"] == "publicacion"
