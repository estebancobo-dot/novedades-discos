"""N9.102-4.2 (W2): la web solo pide portadas a los servidores de data/imagenes.yaml, o copias propias."""
from scraper import web


def test_portada_permitida_solo_hosts_de_la_lista_o_copias_propias():
    f = web.portada_permitida
    assert f("https://cdn-images.dzcdn.net/images/cover/x/250x250-000000-80-0-0.jpg")
    assert f("https://f4.bcbits.com/img/a1_2.jpg")                       # «.bcbits.com» vale para todo el dominio
    assert f("img/ext/0123456789abcdef.jpg") == "img/ext/0123456789abcdef.jpg"     # copia propia
    assert f("https://americana-uk.com/wp-content/uploads/Letters-To-Nora-cover-800x800.png") is None    # pesó 836 KB
    assert f("https://evilcoverartarchive.org/x") is None               # el host ha de ser exacto, no «termina en»
    assert f("https://x.bcbits.com.evil.net/a.jpg") is None
    assert f(None) is None


def test_una_portada_de_revista_sin_copia_no_llega_a_la_web():
    # el caso del disco: portada de revista y Deezer como alternativa → la de Deezer pasa a principal
    peq, gra = web._portadas("https://americana-uk.com/a.png", {"portada": "https://cdn-images.dzcdn.net/images/cover/a/250x250-000000-80-0-0.jpg"})
    assert "dzcdn" in peq
    peq, gra = web._portadas("https://americana-uk.com/a.png", None)
    assert web.portada_permitida(peq) is None and web.portada_permitida(gra) is None


def test_sin_copia_propia_no_hay_color():
    """N9.500: el hueco de una foto se pinta de su color mientras llega (el de las nuestras, en tests/test_portadas_anio.py)."""
    from scraper.web import tono
    assert tono("dz:abc") is None and tono(None) is None
