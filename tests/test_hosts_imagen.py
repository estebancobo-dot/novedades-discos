"""N9.102-4.2 (W2): hosts de portada cerrados. La lista vive en data/presupuesto_rendimiento.yaml y la usan scraper/web.py, site/js/*.js (respaldo) y fluidez.cjs."""
import re

from scraper import web
from scraper.config import cargar_yaml, codigo_web

HOSTS = ["cdn-images.dzcdn.net", "coverartarchive.org", ".bcbits.com", ".mzstatic.com", "estebancobo-dot.github.io"]


def test_portada_permitida_solo_hosts_de_la_lista_o_copias_propias():
    f = lambda u: web.portada_permitida(u, HOSTS)
    assert f("https://cdn-images.dzcdn.net/images/cover/x/250x250-000000-80-0-0.jpg")
    assert f("https://f4.bcbits.com/img/a1_2.jpg")                       # «.bcbits.com» vale para todo el dominio
    assert f("img/ext/0123456789abcdef.jpg") == "img/ext/0123456789abcdef.jpg"     # copia propia
    assert f("https://americana-uk.com/wp-content/uploads/Letters-To-Nora-cover-800x800.png") is None    # pesó 836 KB
    assert f("https://evilcoverartarchive.org/x") is None               # el host ha de ser exacto, no «termina en»
    assert f("https://x.bcbits.com.evil.net/a.jpg") is None
    assert f(None) is None


def test_sin_lista_no_se_cierra_nada():
    assert web.portada_permitida("https://americana-uk.com/a.png", []) == "https://americana-uk.com/a.png"


def test_la_lista_de_app_js_coincide_con_el_yaml():
    yaml = cargar_yaml("data/presupuesto_rendimiento.yaml")["imagen_hosts"]
    js = codigo_web()
    respaldo = re.search(r"HOSTS_IMAGEN_RESPALDO = \[([^\]]*)\]", js).group(1)
    assert re.findall(r'"([^"]+)"', respaldo) == yaml


def test_una_portada_de_revista_sin_copia_no_llega_a_la_web():
    # el caso del disco: portada de revista y Deezer como alternativa → la de Deezer pasa a principal
    peq, gra = web._portadas("https://americana-uk.com/a.png", {"portada": "https://cdn-images.dzcdn.net/images/cover/a/250x250-000000-80-0-0.jpg"})
    assert "dzcdn" in peq
    peq, gra = web._portadas("https://americana-uk.com/a.png", None)
    assert web.portada_permitida(peq, HOSTS) is None and web.portada_permitida(gra, HOSTS) is None


def test_sin_copia_propia_no_hay_color():
    """N9.500: el hueco de una foto se pinta de su color mientras llega (el de las nuestras, en tests/test_portadas_anio.py)."""
    from scraper.web import tono
    assert tono("dz:abc") is None and tono(None) is None
