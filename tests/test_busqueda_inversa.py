"""Búsqueda inversa de reseñas (N0.30): solo vale un titular que nombra artista y disco enteros."""
import datetime as dt

import pytest

from scraper.busqueda_inversa import SinBuscador, _poner, buscar, coincide, elegir_discos, pendiente, vale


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


HOY = dt.date(2026, 12, 11)
BLUES = {"id": "bb", "familia": "todas", "nombre": "Blues Blast", "web": "https://x"}
COUNTRY = {"id": "klof", "familia": "country", "nombre": "KLOF", "web": "https://y"}


def test_i1_familia_todas_vale_para_cualquier_disco():
    d = {"id": "a", "fecha": "2026-11-01", "familias": ["blues"], "fuentes": [1]}
    assert vale(BLUES, d) and not vale(COUNTRY, d)
    assert [x["id"] for x in elegir_discos([d], HOY, 150, 0, 10, [BLUES, COUNTRY])] == ["a"]
    assert elegir_discos([d], HOY, 150, 0, 10, [COUNTRY]) == []


def test_i2_lo_ya_preguntado_no_ocupa_plaza():
    discos = [{"id": str(i), "fecha": "2026-11-01", "familias": ["country"], "fuentes": [1] * (10 - i)} for i in range(6)]
    cache = {}
    primera = elegir_discos(discos, HOY, 150, 0, 3, [COUNTRY], cache)
    assert [d["id"] for d in primera] == ["0", "1", "2"]
    for d in primera:                                   # se preguntan y no se encuentra
        cache[f"{d['id']}|klof"] = {"fecha": HOY.isoformat(), "url": None}
    segunda = elegir_discos(discos, HOY, 150, 0, 3, [COUNTRY], cache)
    assert [d["id"] for d in segunda] == ["3", "4", "5"]
    # pasados 30 días vuelven a ser pendientes
    assert [d["id"] for d in elegir_discos(discos, HOY + dt.timedelta(days=31), 150, 0, 3, [COUNTRY], cache)] == ["0", "1", "2"]


def test_i2_lo_hallado_no_es_pendiente():
    d = {"id": "a"}
    assert not pendiente({"a|klof": {"fecha": "2026-01-01", "url": "https://x/1"}}, d, COUNTRY, HOY, 30)


def test_i3_error_pasajero_se_reintenta_a_un_dia_y_no_a_treinta():
    d = {"id": "a"}
    err = {"a|klof": {"fecha": HOY.isoformat(), "url": None, "error": True}}
    assert not pendiente(err, d, COUNTRY, HOY, 30)
    assert pendiente(err, d, COUNTRY, HOY + dt.timedelta(days=1), 30)
    no_hay = {"a|klof": {"fecha": HOY.isoformat(), "url": None}}
    assert not pendiente(no_hay, d, COUNTRY, HOY + dt.timedelta(days=1), 30)


def test_i3_web_sin_buscador_se_deja_90_dias():
    cache = {"_sin_buscador|klof": {"fecha": HOY.isoformat()}}
    assert not pendiente(cache, {"id": "a"}, COUNTRY, HOY + dt.timedelta(days=89), 30)
    assert pendiente(cache, {"id": "a"}, COUNTRY, HOY + dt.timedelta(days=91), 30)


class _R:
    def __init__(self, estado, texto=""):
        self.estado, self.texto = estado, texto


class _Nav:
    def __init__(self, r):
        self.r = r

    def get(self, url):
        return self.r


def test_i3_buscar_distingue_5xx_de_web_sin_buscador():
    with pytest.raises(ConnectionError):
        buscar(_Nav(_R(503)), "https://x", "a", "b")
    with pytest.raises(SinBuscador):
        buscar(_Nav(_R(404)), "https://x", "a", "b")
    with pytest.raises(SinBuscador):
        buscar(_Nav(_R(200, "<html>")), "https://x", "a", "b")
    assert buscar(_Nav(_R(200, '[{"link": "https://x/1", "title": {"rendered": "A &amp; B"}, "date": "2026-01-02T00:00"}]')),
                  "https://x", "a", "b") == [{"url": "https://x/1", "titular": "A & B", "fecha": "2026-01-02"}]
