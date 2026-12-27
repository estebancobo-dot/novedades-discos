"""data/imagenes.yaml (mensaje 695): un solo sitio para las fotos. Que el navegador hace lo mismo, en tests/test_vectores_web.py."""
import re
from pathlib import Path

import pytest

from scraper import imagenes

RAIZ = Path(__file__).resolve().parents[1]
CAA = "0a1b2c3d-1111-2222-3333-444455556666"


def test_la_tabla_del_navegador_esta_al_dia():
    lineas = (RAIZ / imagenes.JS).read_text(encoding="utf-8").splitlines(keepends=True)
    assert imagenes.linea_js() in lineas, "python -m scraper.imagenes"


def test_ninguna_otra_parte_del_codigo_escribe_la_direccion_de_un_servicio_de_fotos():
    """La de sw.js no puede leer la tabla (es otro programa); index.html y las páginas llevan fotos concretas, no reglas."""
    servicios = [re.escape(h.removeprefix(".")) for o in imagenes.tabla()["origenes"].values() for h in o.get("hosts", []) if "github.io" not in h] + [r"/portadas-(?:\$|\\d)"]
    rx, fuera = re.compile("|".join(servicios).replace(r"\.", r"\\?\.")), []
    for f in [*(RAIZ / "scraper").rglob("*.py"), *(RAIZ / "site/js").glob("*.js")]:
        if f.name in ("imagenes.py", "00b-imagenes.js"):
            continue
        for n, x in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            codigo = re.split(r"\s#\s|^\s*(?:#|//)|\s//\s", x)[0]
            if rx.search(codigo) and '"""' not in codigo:
                fuera.append(f"{f.relative_to(RAIZ)}:{n}: {x.strip()[:100]}")
    assert not fuera, "\n".join(fuera)


@pytest.mark.parametrize("u,origen,copiar", [
    (f"https://coverartarchive.org/release-group/{CAA}/front-250", "cover_art_archive", True), ("https://f4.bcbits.com/img/a1_2.jpg", "bandcamp", True),
    ("https://cdn-images.dzcdn.net/images/cover/0a/250x250-000000-80-0-0.jpg", "deezer", False), ("https://klofmag.com/a.jpg", "revista", True),
    ("img/sellos/a.webp", "propia", True), (None, None, False)])
def test_de_que_servicio_es_cada_foto_y_si_se_puede_copiar(u, origen, copiar):
    assert (imagenes.origen(u), imagenes.se_puede_copiar(u)) == (origen, copiar)


def test_ida_y_vuelta_de_la_abreviatura():
    for c in (f"pa:2026/{CAA}", f"caa:{CAA}", "dz:0123456789abcdef0123456789abcdef"):
        assert imagenes.corta(imagenes.expandir(c)) == c
    grande = imagenes.con_lado(imagenes.expandir(f"caa:{CAA}"), "grande")
    assert imagenes.corta(grande) == grande          # otro tamaño no se abrevia: al volver se perdería
    assert imagenes.repositorio("2026").endswith("/portadas-2026")
