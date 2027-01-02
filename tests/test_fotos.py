"""Mensaje 737: todas las fotos que se conocen de un disco se guardan, y una sola regla dice cuál se enseña y cuál se copia."""
import pytest

from scraper import fotos, imagenes
from scraper.consolidar import fusionar, quitar_bandcamp_ajeno
from scraper.fusion import sumar
from scraper.servicios.deezer import quitar_deezer

A, B = ("a" * 8 + "-0000-0000-0000-" + x * 12 for x in "12")
CAA = lambda i=A: f"https://coverartarchive.org/release-group/{i}/front-250"
BC, RV, DZ = "https://f4.bcbits.com/img/a123_2.jpg", "https://r.example/a.jpg", "https://cdn-images.dzcdn.net/images/cover/abc/250x250-000000-80-0-0.jpg"
PC = {"lado_min": 400, "lado_borroso": 300}
I = lambda u: fotos._sabido(fotos.corta(u))["id"]


def disco(*urls, dz=None, **k):
    d = {"mbid": A, **({"deezer": {"portada": dz}} if dz else {}), **k}
    for u in urls:
        fotos.anadir(d, u)
    return d


def copias(fallos=(), **lados):
    u = {"caa": CAA(), "bc": BC, "rv": RV, "dz": DZ}
    return fotos.Copias({"2026": {I(u[k]): f"aabbcc||{v}" for k, v in lados.items()}}, {"2026": dict.fromkeys(map(I, fallos), "2026-12-01")}, PC)


TODAS = (RV, BC, CAA())


@pytest.mark.parametrize("suyas, c, se_ve", [
    (TODAS, copias(), [CAA(), BC, DZ]),                                           # sin copia: las de fuera que se dejan enseñar, Deezer la última; la de la revista no se pide fuera
    (TODAS, copias(rv=800), [RV, CAA(), BC, DZ]),                                 # la que está en nuestro servidor, antes que ninguna
    (TODAS, copias(rv=800, bc=400, caa=300), [CAA(), BC, RV, DZ]),                # varias nuestras: por el orden de siempre
    (TODAS, copias(rv=399, bc=399, caa=299), [DZ, CAA(), BC, RV]),                # todas pequeñas: se verían borrosas; solo si no hay otra
    ((RV,), copias(rv=400), [RV, DZ]),
    ((RV,), copias(rv=399), [DZ, RV]),
    ((CAA(),), copias([CAA()]), [DZ]),                                            # la que ya no está en su sitio no se pide
    ((RV,), copias(), [DZ]),
    ((), copias(dz=800), [DZ]),                                                   # de Deezer no se guarda copia, aunque quede una vieja
])
def test_la_nuestra_siempre_antes_y_deezer_la_ultima(suyas, c, se_ve):
    fs = fotos.para_ensenar(disco(*suyas, dz=DZ), c)
    assert [x["url"] for x in fs] == se_ve and all(bool(x["copia"]) == (x["id"] in c.ids and x["url"] != DZ) for x in fs)


def test_toda_foto_que_se_conoce_se_queda_y_portada_es_la_primera():
    d = disco(RV, dz=DZ)
    assert d["portada"] == RV and d["imagenes"][0]["via"] == "fuente" and len(d["imagenes"][0]["vista"]) == 10
    fotos.anadir(d, BC, pagina="https://x.bandcamp.com/album/y")
    fotos.anadir(d, CAA())
    fotos.anadir(d, CAA().replace("250", "500"))                                  # la misma a otro tamaño
    assert d["portada"] == CAA() and [x["u"] for x in d["imagenes"]] == [RV, BC, f"caa:{A}"] and d["imagenes"][1]["pagina"].endswith("/y") and "via" not in d["imagenes"][2]
    assert [x["origen"] for x in fotos.de_disco(d)] == ["cover_art_archive", "bandcamp", "revista", "deezer"]
    assert fotos.de_disco(disco(CAA(B), CAA()))[0]["id"] == A, "de dos de Cover Art Archive, la de su identificador"
    otra = DZ.replace("abc", "zzz")
    assert [x["url"] for x in fotos.de_disco(disco(otra, dz=DZ))] == [DZ, otra], "de dos de Deezer, la de su ficha"


def test_una_foto_de_otro_disco_se_apunta_y_no_vuelve():
    d = disco(RV, BC)
    fotos.quitar(d, BC, "de otro disco")
    assert d["portada"] == RV and [x.get("no") for x in d["imagenes"]] == [None, "de otro disco"]
    assert sumar(disco(BC, fuentes=[], resenas=[]), {**d, "fuentes": [], "resenas": []}, __import__("datetime").date(2026, 1, 1))["portada"] == RV, "ni al leerla otra vez"
    fotos.quitar(d, RV, "x")
    assert d["portada"] is None and len(d["imagenes"]) == 2
    de = lambda t, **k: {"titulo": t, "enlaces": {"bandcamp": "https://x.bandcamp.com/album/uno"}, "portada": BC, **k}
    suyo, ajeno = de("Uno"), de("Otro", deezer={"portada": DZ})
    assert quitar_bandcamp_ajeno([suyo, ajeno]) == 1 and suyo["portada"] == BC and ajeno["portada"] == DZ and ajeno["imagenes"][0]["no"]


def test_al_unir_dos_fichas_no_se_pierde_ninguna():
    """De 317 discos se perdía la foto de una de sus fichas; 54 solo enseñaban la de Deezer."""
    a = {"id": "a", "fuentes": [{"id": "1"}, {"id": "2"}], "portada": RV, "deezer": {"id": 1, "portada": DZ}}
    b = {"id": "b", "fuentes": [{"id": "3"}], "imagenes": [{"u": f"caa:{A}"}, {"u": BC, "pagina": "https://p"}], "portada": CAA(), "deezer": {"id": 2, "portada": DZ.replace("abc", "zzz")}}
    for x, y in ((a, b), (b, a)):
        r = fusionar(x, y)
        assert r["portada"] == CAA() and {f["u"] for f in r["imagenes"]} == {RV, f"caa:{A}", BC, "dz:zzz"} and fotos.de_disco(r)[-1]["origen"] == "deezer"
    assert a["portada"] == RV and "imagenes" not in a, "las de partida no se tocan"


def test_si_la_ficha_de_deezer_era_de_otro_se_va_su_foto_y_vale_la_siguiente():
    d = {"portada": DZ, "imagenes": [{"u": RV, "no": "x"}, {"u": BC}], "deezer": {"id": 1, "url": "u", "portada": DZ}, "enlaces": {"deezer": "u"}}
    quitar_deezer(d)
    assert d["portada"] == BC and len(d["imagenes"]) == 2 and "deezer" not in d


def test_que_foto_toca_copiar():
    d, ids = disco(*TODAS, dz=DZ), {k: I(u) for k, u in (("caa", CAA()), ("bc", BC), ("rv", RV))}
    toca = lambda hechas, sin=(), d=d: (fotos.por_copiar(d, {ids[k]: v for k, v in hechas.items()}, {ids[k] for k in sin}, PC) or [None])[0]
    assert toca({}) == ids["caa"] and toca({"caa": 300}) is None and toca({}, ["caa"]) == ids["bc"]
    assert toca({"caa": 299}) == ids["bc"] and toca({"caa": 299, "bc": 399}) == ids["rv"] and toca({"caa": 299, "bc": 400}) is None, "si salió pequeña, la siguiente"
    assert toca({}, d=disco(dz=DZ)) is None, "de Deezer no se copia"
    assert fotos.por_copiar(disco(BC), {}, (), PC)[1] == [BC.replace("_2", "_10"), BC]


def test_la_foto_de_un_sello():
    perfil, logo = {"u": "https://f4.bcbits.com/img/1_25.jpg", "p": "https://f4.bcbits.com/img/1_23.jpg"}, {"u": "img/sellos/x.png", "c": "X.svg"}
    s = {"logo": perfil}
    fotos.de_sello(s, logo)
    assert s["logo"] == logo and s["imagenes"] == [logo, perfil]
    fotos.de_sello(s, {**perfil, "p": "otra"})
    assert s["logo"] == logo and len(s["imagenes"]) == 2
    vacio = {}
    fotos.de_sello(vacio)
    assert vacio == {}


def test_el_orden_lo_dice_el_yaml(monkeypatch):
    usos = imagenes.tabla()["usos"]["portada"]
    assert usos["elegir"][-1] == "deezer"
    monkeypatch.setitem(usos, "elegir", ["revista", "cover_art_archive", "bandcamp", "deezer"])
    assert disco(*TODAS)["portada"] == RV
