"""N9.460: páginas reales de las fuentes, recortadas, y lo que el lector debe sacar de ellas. Las demás pruebas usan páginas inventadas, y un cambio en los
patrones podía dejar una fuente a cero sin que ninguna fallara. Se rehacen con scripts/muestras_lectores.py."""
import datetime as dt
import json
import os

import pytest

from scraper.config import RAIZ, cargar_yaml
from scripts.muestras_lectores import CARPETA, leer

FUENTES = {f["id"]: {**f, "_anio_ventana": 2025} for f in cargar_yaml("data/fuentes.yaml")["fuentes"]}
MUESTRAS = sorted(n[:-5] for n in os.listdir(CARPETA))


@pytest.mark.parametrize("ident", MUESTRAS)
def test_la_fuente_sigue_sacando_lo_mismo_de_su_pagina_real(ident):
    with open(os.path.join(CARPETA, f"{ident}.json"), encoding="utf-8") as f:
        m = json.load(f)
    assert m["espera"] and all(e.get("artista") or e.get("mencion") for e in m["espera"])
    assert leer(FUENTES[ident], m["pagina"], dt.date.fromisoformat(m["hoy"])) == m["espera"]


def test_hay_muestra_de_cada_lector_y_pesan_poco():
    assert {FUENTES[i]["lector"] for i in MUESTRAS} >= {"texto", "rss", "wp_rest", "shopify"} and len(MUESTRAS) >= 12
    assert sum(os.path.getsize(os.path.join(CARPETA, f"{i}.json")) for i in MUESTRAS) < 250_000 and CARPETA.startswith(RAIZ)
