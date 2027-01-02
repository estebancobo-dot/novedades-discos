"""Direcciones y tamaños de las portadas en la web."""
import re
from scraper import fotos
from scraper.web import fotos_del_disco as portadas, srcset_portada


def test_portadas_tamanos_y_respaldo(monkeypatch):
    monkeypatch.setitem(portadas.__globals__, "copias", lambda abrir: fotos.Copias({}, pc={}))
    dz = "https://cdn-images.dzcdn.net/images/cover/abc/{0}x{0}-000000-80-0-0.jpg"
    caa = "https://coverartarchive.org/release-group/x/front-{}"
    assert portadas({"portada": caa.format(250), "deezer": {"portada": dz.format(250)}}) == {      # aún sin copia nuestra: la que antes llega; la otra, de respaldo
        "portada": dz.format(250), "portada_grande": dz.format(1000), "portada_nitida": None, "portada_alt": caa.format(250)}
    assert portadas({"deezer": {"portada": dz.format(250)}}) == {"portada": dz.format(250), "portada_grande": dz.format(1000), "portada_nitida": None, "portada_alt": None}
    assert set(portadas({}).values()) == {None}
    p = portadas({"portada": "https://f4.bcbits.com/img/a123_10.jpg"})
    assert p["portada"].endswith("_2.jpg") and p["portada_grande"].endswith("_16.jpg")


def test_srcset_portada_coincide_con_la_web():
    assert srcset_portada("https://coverartarchive.org/release-group/x/front-250") == \
        "https://coverartarchive.org/release-group/x/front-250 250w, https://coverartarchive.org/release-group/x/front-500 500w"
    dz = srcset_portada("https://cdn-images.dzcdn.net/images/cover/a/250x250-000000-80-0-0.jpg")
    assert dz.endswith("/500x500-000000-80-0-0.webp 500w") and "/350x350-000000-80-0-0.webp 350w" in dz      # N9.94: webp (−46 % de bytes)
    assert srcset_portada("https://f4.bcbits.com/img/a123_2.jpg") == \
        "https://f4.bcbits.com/img/a123_2.jpg 350w, https://f4.bcbits.com/img/a123_16.jpg 700w"
    assert srcset_portada("https://otra.web/x.jpg") is None and srcset_portada(None) is None


def test_la_previa_de_index_no_lleva_direcciones_abreviadas(tmp_path, monkeypatch):
    """N9.94 (F1): discos.json lleva las portadas abreviadas ("dz:<id>", "caa:<id>"); la previa y la precarga de index.html las escribían tal cual
    (src="dz:…", que ningún navegador entiende: discos grises con el icono de imagen rota y precarga inútil). Tienen que salir con la dirección completa."""
    import json
    from scraper import web
    (tmp_path / "site/data").mkdir(parents=True)
    (tmp_path / "site/index.html").write_text("<html><!-- precarga:inicio --><!-- precarga:fin --><body><!-- previa:inicio --><!-- previa:fin --></body></html>", encoding="utf-8")
    dz, caa = "a" * 32, "12345678-1234-1234-1234-123456789abc"
    discos = [{"id": f"d{i}", "titulo": f"T{i}", "artista": f"A{i}", "fecha": "2026-12-08", "fama": 50 - i, "portada": p, "subgeneros": ["x"], "nota": None}
              for i, p in enumerate([f"dz:{dz}", f"caa:{caa}", "img/caa/propia.jpg", "https://otra.web/x.jpg"])]
    (tmp_path / "site/data/discos.json").write_text(json.dumps({"actualizado": "2026-12-12", "discos": discos}), encoding="utf-8")
    monkeypatch.setattr(web.comun, "ruta", lambda r: str(tmp_path / r))
    web.regenerar_previa()
    html = (tmp_path / "site/index.html").read_text(encoding="utf-8")
    assert "dz:" not in html.replace("dzcdn", "") and 'src="caa:' not in html and 'href="caa:' not in html and 'href="dz:' not in html
    assert f"https://cdn-images.dzcdn.net/images/cover/{dz}/250x250-000000-80-0-0.jpg" in html
    assert f"https://coverartarchive.org/release-group/{caa}/front-250" in html
    assert f"/{dz}/350x350-000000-80-0-0.webp 350w" in html           # el juego de imágenes en webp, también en la precarga
    for m in re.finditer(r'<(?:img|link)[^>]*?\b(?:src|href)="([^"]*)"', html):
        assert re.match(r"(https?://|img/|\./|/)", m.group(1)), m.group(1)
    assert 'class="t-estilo"' in html and "fantasma" in html          # F4: la previa mide lo mismo que la pantalla final


def test_portada_permitida_esquinas():
    from scraper.web.portadas import portada_permitida
    assert portada_permitida(None) is None and portada_permitida("") is None
    assert portada_permitida("img/p/abc.webp") == "img/p/abc.webp"           # copia propia
    assert portada_permitida("https://f4.bcbits.com/img/a1_10.jpg") and portada_permitida("https://malo.example.org/a.jpg") is None
