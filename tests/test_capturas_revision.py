"""N2.4: las 6 pantallas × 3 contextos están capturadas (node tests/e2e/revision.mjs site) y ninguna sale en blanco."""
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = os.path.join(RAIZ, "docs/capturas/revision")
PANTALLAS = ["novedades", "mejor", "proximos", "mia", "ficha", "artista"]
CONTEXTOS = ["movil", "escritorio", "movil-en"]


def test_hay_18_capturas_y_ninguna_en_blanco():
    m = json.load(open(os.path.join(CARPETA, "manifiesto.json"), encoding="utf-8"))["capturas"]
    esperadas = {f"{p}-{c}.jpg" for p in PANTALLAS for c in CONTEXTOS}
    assert set(m) == esperadas
    for nombre in esperadas:
        ruta = os.path.join(CARPETA, nombre)
        assert os.path.exists(ruta) and os.path.getsize(ruta) > 8000, f"{nombre}: falta o parece en blanco"
