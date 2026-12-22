"""N9.503: portadas de cada año en su repositorio, solo de Cover Art Archive, reanudable y sin insistir cuando el sitio pide parar."""
import datetime as dt
import io
import json

from PIL import Image

from scraper.config import cargar_config
from scraper.http import Bloqueado, EstadoHTTP
from scraper.portadas_anio import cola_del_anio, copiar, navegador

A, B, C = ("a" * 8 + "-0000-0000-0000-" + x * 12 for x in "123")
HOY = dt.date(2026, 12, 22)
caa = lambda i: f"https://coverartarchive.org/release-group/{i}/front-250"
DISCOS = [{"fecha": "2025-01-01", "portada": caa(A), "resenas": []}, {"fecha": "2025-02-01", "portada": caa(B), "resenas": [1, 2]},
          {"fecha": "2026-02-01", "portada": caa(C), "resenas": [1]}, {"fecha": "2025-03-01", "portada": "https://cdn-images.dzcdn.net/images/cover/x/250x250.jpg"}]
PC = cargar_config()["portadas_anio"]


def _foto(lado):
    b = io.BytesIO()
    Image.new("RGB", (lado, lado), "red").save(b, "jpeg")
    return b.getvalue()


def test_la_cola_es_del_anio_sin_deezer_y_los_mas_resenados_primero():
    assert cola_del_anio(DISCOS, ["2025"], {}, {}, HOY, 60) == [B, A]
    assert cola_del_anio(DISCOS, ["2025"], {B: 800}, {A: "2026-12-01"}, HOY, 60) == []
    assert cola_del_anio(DISCOS, ["2025"], {B: 800}, {A: "2026-01-01"}, HOY, 60) == [A]


class Nav:
    def __init__(self, contesta):
        self.contesta, self.pedidas = contesta, []

    def flujo(self, url):
        self.pedidas.append(url)
        x = self.contesta(url)
        if isinstance(x, Exception):
            raise x
        return type("R", (), {"content": x, "close": lambda s: None})()


def test_copia_dos_tamanos_no_agranda_y_no_repite(tmp_path):
    nav = Nav(lambda u: _foto(1200 if B in u else 600))
    r = copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY)
    assert r["hechas"] == 2 and r["quedan"] == 0 and json.loads((tmp_path / "indice.json").read_text()) == {A: 600, B: 800}
    lado = lambda i, n: Image.open(tmp_path / "p" / i[:2] / f"{i}-{n}.avif").size
    assert lado(B, 400) == (400, 400) and lado(B, 800) == (800, 800) and lado(A, 800) == (600, 600)
    copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY)
    assert len(nav.pedidas) == 2


def test_un_bloqueo_para_y_un_404_se_apunta(tmp_path):
    nav = Nav(lambda u: EstadoHTTP("caa", 404) if B in u else Bloqueado("caa: HTTP 429"))
    muchos = DISCOS + [{"fecha": "2025-01-01", "portada": caa(f"{n:08d}-0000-0000-0000-000000000000")} for n in range(20)]
    r = copiar(str(tmp_path), muchos, ["2025"], {**PC, "a_la_vez": 1}, nav, HOY)
    assert "429" in r["parado"] and r["sin"] == 1 and r["hechas"] == 0 and len(nav.pedidas) <= 3
    assert list(json.loads((tmp_path / "sin.json").read_text())) == [B]


def test_ritmo_y_429_los_cumple_el_modulo_comun():
    nav = navegador(cargar_config())
    assert nav._intervalo("coverartarchive.org") >= 3 and nav.reintentos_429 == 0 and nav.robots
