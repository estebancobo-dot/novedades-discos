"""Búsqueda inversa de reseñas (N0.30): solo vale un titular que nombra artista y disco enteros."""
import datetime as dt

from scraper.busqueda_inversa import _poner, coincide, elegir_discos


def test_coincide_exige_artista_y_titulo_enteros():
    assert coincide("Neon Macaw “Letters to Nora”", "Neon Macaw", "Letters to Nora")
    assert not coincide("Neon Macaw announces tour", "Neon Macaw", "Letters to Nora")
    assert not coincide("Letters to Nora review", "Neon Macaw", "Letters to Nora")
    assert not coincide("Sharon Van Etten: Eight Ball", "Shinedown", "Eight")


def test_elegir_solo_sin_resena_de_familia_y_ventana():
    hoy = dt.date(2026, 12, 11)
    d = [{"id": "a", "fecha": "2026-11-01", "familias": ["country"], "fuentes": [1, 2]},
         {"id": "b", "fecha": "2026-11-01", "familias": ["country"], "resenas": [{"url": "x"}]},
         {"id": "c", "fecha": "2026-11-01", "familias": ["metal"]},
         {"id": "d", "fecha": "2025-01-01", "familias": ["country"]},
         {"id": "e", "fecha": "2026-12-20", "familias": ["country"]}]
    assert [x["id"] for x in elegir_discos(d, hoy, 150, 0, 10, {"country"})] == ["a"]


def test_poner_no_duplica():
    d = {"id": "a"}
    f = {"id": "klof", "nombre": "KLOF"}
    assert _poner(d, f, "https://x/1", "2026-12-01") == 1
    assert _poner(d, f, "https://x/1", "2026-12-01") == 0
    assert d["resenas"][0]["via"] == "busqueda_inversa" and d["resenas"][0]["nota"] is None
