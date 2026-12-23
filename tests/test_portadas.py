"""Copias de portadas en la propia web (scraper/portadas.py): qué se copia, de dónde sale y qué pasa cuando un sitio corta. Sin red."""
import datetime as dt
import json
import os
import random
import re
from io import BytesIO

import pytest
from PIL import Image

from scraper import portadas
from scraper.config import cargar_config
from scraper.http import Bloqueado, EstadoHTTP, Prohibido

HOY = dt.date(2026, 12, 22)
CFG = {"portadas": {**cargar_config()["portadas"]}, "rutas": {"discos": "data/discos.json"}}


def foto(lado=700, color="red", formato="JPEG") -> bytes:
    b = BytesIO()
    Image.new("RGB", (lado, lado), color).save(b, formato)
    return b.getvalue()


class Nav:
    """Contesta lo que diga `que(url)`: bytes o una excepción."""

    def __init__(self, que):
        self.que, self.pedidas = que, []

    def flujo(self, url):
        self.pedidas.append(url)
        x = self.que(url)
        if isinstance(x, Exception):
            raise x
        return type("R", (), {"content": x, "close": lambda s: None})()


@pytest.fixture
def carpeta(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()
    return tmp_path


def _sin(carpeta):
    return json.load(open(carpeta / portadas.SIN))


def test_copia_y_miniatura_y_la_segunda_vez_no_pide_nada(carpeta):
    bc = "https://f4.bcbits.com/img/a123_10.jpg"
    nav = Nav(lambda u: foto())
    assert portadas.copiar([{"fecha": "2026-12-01", "portada": bc}], CFG, nav, HOY) == 1
    assert nav.pedidas == ["https://f4.bcbits.com/img/a123_16.jpg"]                    # la de 700 px: se reduce, no se amplía
    assert portadas.hacer_miniaturas(CFG) == 0                                          # N9.595: la miniatura se guarda antes que la portada, no al final de la fase
    base = carpeta / "site" / portadas.ruta_propia(portadas.fuente_pequena(bc, None))
    peq = str(base)[:-5] + "-200.webp"
    assert max(Image.open(base).size) == 600 and max(Image.open(peq).size) == 200 and os.path.getsize(peq) <= 10_000
    assert portadas.copiar([{"fecha": "2026-12-01", "portada": bc}], CFG, nav, HOY) == 0 and portadas.hacer_miniaturas(CFG) == 0 and len(nav.pedidas) == 1
    os.remove(peq)
    assert portadas.hacer_miniaturas(CFG) == 1 and os.path.exists(peq) and len(nav.pedidas) == 1          # las que un corte dejó sin ella se completan, sin red


def test_una_copia_pequena_se_rehace_mas_grande_con_el_mismo_nombre(carpeta):
    """N9.596: con 400 px se veía borrosa en el móvil. Sale del original de WordPress (sin «-250x250»); si ya no está, de la que enlaza la revista; y solo una vez."""
    d = [{"fecha": "2026-12-01", "portada": "https://r.example/a-250x250.jpg"}, {"fecha": "2026-11-01", "portada": "https://r.example/b-300x300.jpg"},
         {"fecha": "2026-10-01", "portada": "https://r.example/c.jpg"}]
    rutas = [carpeta / "site" / portadas.ruta_propia(x["portada"]) for x in d]
    os.makedirs(rutas[0].parent, exist_ok=True)
    for r in rutas:
        r.write_bytes(portadas.a_webp(foto(250), 250, 24_000))
    nav = Nav(lambda u: EstadoHTTP("r.example", 404) if u in ("https://r.example/b.jpg", "https://r.example/c.jpg") else foto(300 if "300x300" in u else 900))
    assert portadas.copiar(d, CFG, nav, HOY) == 2
    assert nav.pedidas == ["https://r.example/a.jpg", "https://r.example/b.jpg", "https://r.example/b-300x300.jpg", "https://r.example/c.jpg"]
    assert [max(Image.open(r).size) for r in rutas] == [600, 300, 250]                  # la que ya no está conserva la copia que tenía
    assert portadas.copiar(d, CFG, nav, HOY) == 0 and len(nav.pedidas) == 4


def test_solo_lo_que_se_puede_copiar_y_lo_mas_nuevo_primero():
    dz = "https://cdn-images.dzcdn.net/images/cover/" + "a" * 32 + "/250x250-000000-80-0-0.jpg"
    d = lambda f, u, dz=None: {"fecha": f, "portada": u, "deezer": {"portada": dz} if dz else None}
    discos = [d("2025-01-01", "https://x.test/1.jpg"), d("2026-12-10", "https://x.test/2.jpg"), d("2026-12-11", None), d("2026-12-12", "https://x.test/2.jpg"),
              d("2026-12-13", "https://x.test/3.jpg", dz), d("2026-12-14", dz)]
    pend = lambda hechas=(), sin=(): [f for f, _ in portadas.pendientes(discos, set(hechas), dict(sin), HOY, 60, ["dzcdn.net"])]
    assert pend() == ["https://x.test/2.jpg", "https://x.test/1.jpg"]                 # las de Deezer no: sus condiciones lo prohíben
    n = portadas.nombre_propia("https://x.test/2.jpg")
    assert pend([n]) == ["https://x.test/1.jpg"]
    assert len(pend(sin={n: "2026-12-01"})) == 1 and len(pend(sin={n: "2026-01-01"})) == 2      # la que dio 404 se repite pasado el plazo


@pytest.mark.parametrize("fallo,peticiones,apuntadas", [(Bloqueado("HTTP 403"), 1, 0), (EstadoHTTP("r", 503), 1, 0), (EstadoHTTP("r", 404), 3, 3),
                                                       (Prohibido("robots"), 3, 3), (ConnectionError("sin red"), 3, 0), (b"no es una imagen", 3, 3)])
def test_que_pasa_cuando_un_sitio_falla(carpeta, fallo, peticiones, apuntadas):
    """Un bloqueo para ese sitio y no se apunta; lo que no existe, no se deja leer o no se abre se apunta; un fallo de red se repite otro día (N9.502)."""
    discos = [{"fecha": f"2026-12-1{i}", "portada": f"https://revista.example/{i}.jpg"} for i in range(3)] + [{"fecha": "2026-12-01", "portada": "https://otra.example/a.jpg"}]
    nav = Nav(lambda u: fallo if "revista" in u else foto())
    assert portadas.copiar(discos, CFG, nav, HOY) == 1                                 # las demás siguen
    assert sum("revista" in u for u in nav.pedidas) == peticiones and len(_sin(carpeta)) == apuntadas


def test_la_copia_antigua_de_una_revista_se_aprovecha_sin_pedir_nada(carpeta):
    import hashlib
    u = "https://revista.example/a.jpg"
    os.makedirs(carpeta / "site/img/ext")
    (carpeta / f"site/img/ext/{hashlib.sha1(u.encode()).hexdigest()[:16]}.jpg").write_bytes(foto(500))
    nav = Nav(lambda u: pytest.fail("no hace falta"))
    assert portadas.copiar([{"fecha": "2026-12-01", "portada": u}], CFG, nav, HOY) == 1


def test_la_carga_no_pide_nada_a_cover_art_archive(carpeta, monkeypatch):
    """N9.503: esas portadas las copia el repositorio de su año, a su ritmo; la carga solo baja las listas."""
    from scraper import portadas_anio
    nav = Nav(lambda u: foto())
    monkeypatch.setattr(portadas_anio, "navegador", lambda cfg: nav)
    monkeypatch.setattr(portadas, "cargar_config", lambda: CFG)
    (carpeta / "data/discos.json").write_text(json.dumps([{"fecha": "2026-12-01", "portada": "https://coverartarchive.org/release-group/" + "0" * 8 + "-0000-0000-0000-" + "0" * 12 + "/front-250"}]))
    assert portadas.main() == 0 and nav.pedidas == []
    (carpeta / "data/discos.json").write_text("[]")
    with pytest.raises(SystemExit):                                                    # N9.106-B4
        portadas.main()


def test_a_webp_cabe_en_el_tope_aunque_la_imagen_sea_ruido():
    random.seed(1)
    im = Image.frombytes("RGB", (500, 500), random.randbytes(500 * 500 * 3))
    b = BytesIO()
    im.save(b, "PNG")
    w = portadas.a_webp(b.getvalue(), 250, 12_000)
    assert len(w) <= 12_000 and Image.open(BytesIO(w)).format == "WEBP" and max(Image.open(BytesIO(w)).size) <= 250


def test_nombres_y_fuentes():
    dz = "https://cdn-images.dzcdn.net/images/cover/" + "a" * 32 + "/250x250-000000-80-0-0.jpg"
    assert portadas.fuente_pequena("https://coverartarchive.org/release-group/x/front-250", {"portada": dz}) == dz        # Deezer primero, como _portadas()
    assert portadas.fuente_pequena("https://f4.bcbits.com/img/a123_10.jpg", None) == "https://f4.bcbits.com/img/a123_2.jpg"
    assert portadas.fuente_pequena("img/caa/x.jpg", None) is None and portadas.fuente_pequena(None, None) is None
    r = portadas.ruta_propia(dz)
    assert re.fullmatch(r"img/p/[0-9a-f]{16}\.webp", r) and portadas.ruta_variante(r, 200) == r[:-5] + "-200.webp" and portadas.ruta_variante(None, 200) is None
    assert portadas.es_base(portadas.nombre_propia("x")) and not portadas.es_base("0123456789abcdef-200")


def test_ninguna_portada_se_pide_fuera_de_la_capa_de_red():
    """N9.81-A8: ritmo, robots.txt y bloqueos los decide scraper/http.py para todos."""
    from scraper.config import RAIZ
    for f in ("portadas.py", "portadas_anio.py"):
        t = open(os.path.join(RAIZ, "scraper", f), encoding="utf-8").read()
        assert "urllib.request" not in t and "requests" not in t, f
