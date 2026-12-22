"""N9.104 (portadas propias en webp ≤ 12 KB), N9.103-6.1 (og:image y RSS con dirección completa), 6.5 (sin portada_alt si hay copia propia),
6.6 (data/discos.json no se publica) y N9.102-4.4 (la previa lleva las tarjetas visibles). Todo con datos sintéticos, sin red."""
import datetime as dt
import os
import random
import re
from io import BytesIO

import yaml

from scraper import portadas, web

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _imagen_ruidosa(lado=500) -> bytes:
    from PIL import Image
    random.seed(1)
    im = Image.new("RGB", (lado, lado))
    im.putdata([(random.randrange(256), random.randrange(256), random.randrange(256)) for _ in range(lado * lado)])
    b = BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def test_a_webp_cabe_en_el_tope_aunque_la_imagen_sea_ruido():
    from PIL import Image
    w = portadas.a_webp(_imagen_ruidosa(), 250, 12_000)
    assert len(w) <= 12_000
    im = Image.open(BytesIO(w))
    assert im.format == "WEBP" and max(im.size) <= 250


def test_a_webp_rechaza_lo_que_no_es_imagen():
    import pytest
    with pytest.raises(Exception) as e:
        portadas.a_webp(b"no soy una imagen")
    assert portadas.es_imagen_corrupta(e.value)


def test_la_fuente_y_el_nombre_coinciden_entre_portadas_y_web():
    dz = "https://cdn-images.dzcdn.net/images/cover/" + "a" * 32 + "/250x250-000000-80-0-0.jpg"
    assert portadas.fuente_pequena("https://coverartarchive.org/release-group/x/front-250", {"portada": dz}) == dz        # Deezer primero, como _portadas()
    assert portadas.fuente_pequena("https://f4.bcbits.com/img/a123_10.jpg", None) == "https://f4.bcbits.com/img/a123_2.jpg"
    assert portadas.fuente_pequena("img/caa/x.jpg", None) is None and portadas.fuente_pequena(None, None) is None
    assert portadas.url_de_descarga(dz).endswith("/500x500-000000-80-0-0.jpg")           # se reduce desde una mayor
    assert re.fullmatch(r"img/p/[0-9a-f]{16}\.webp", portadas.ruta_propia(dz))


def test_ventana_y_cola_de_pendientes_solo_de_la_ventana_y_las_cercanas_primero():
    hoy = dt.date(2026, 12, 13)
    desde = portadas.ventana_desde(hoy, 5)
    assert desde == "2026-06-24"                                      # la misma cuenta que el inicio.json publicado (desde_inicio)
    d = lambda i, f, u: {"id": i, "fecha": f, "portada": u}
    discos = [d("viejo", "2025-01-01", "https://x.test/1.jpg"), d("lejos", "2026-07-01", "https://x.test/2.jpg"),
              d("cerca", "2026-12-10", "https://x.test/3.jpg"), d("sin", "2026-12-11", None), d("repe", "2026-12-12", "https://x.test/3.jpg")]
    cola = portadas.pendientes_propias(discos, set(), {}, hoy, 60, desde)
    assert [f for f, _ in cola] == ["https://x.test/3.jpg", "https://x.test/2.jpg"]
    hecha = portadas.nombre_propia("https://x.test/3.jpg")
    assert [f for f, _ in portadas.pendientes_propias(discos, {hecha}, {}, hoy, 60, desde)] == ["https://x.test/2.jpg"]
    sin = {portadas.nombre_propia("https://x.test/2.jpg"): "2026-12-01"}
    assert portadas.pendientes_propias(discos, {hecha}, sin, hoy, 60, desde) == []                  # la que dio 404 no se repite hasta pasado el plazo


def test_copiar_propias_respeta_el_tope_de_tiempo(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()
    hoy = dt.date(2026, 12, 13)
    discos = [{"id": f"d{i}", "fecha": "2026-12-10", "portada": f"https://x.test/{i}.jpg"} for i in range(5)]
    tiempos = iter([0, 0, 999, 999, 999, 999, 999])                 # el reloj salta pasado el tope tras la primera
    visitas = []
    monkeypatch.setattr(portadas.urllib.request, "urlopen", lambda req, **k: (visitas.append(1) if not req.full_url.endswith("/robots.txt") else None) or (_ for _ in ()).throw(OSError("sin red")))   # N9.308: el robots.txt no cuenta como imagen
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    portadas.copiar_propias(discos, {"portadas": {"propias_max_seg": 10}}, hoy, reloj=lambda: next(tiempos))
    assert len(visitas) == 1


def test_la_web_usa_la_copia_propia_y_quita_el_respaldo(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "ruta", lambda r: str(tmp_path / r))
    dz = "https://cdn-images.dzcdn.net/images/cover/" + "b" * 32 + "/250x250-000000-80-0-0.jpg"
    sin_copia = web._portadas(None, {"portada": dz})
    assert sin_copia[0] == dz
    propia = portadas.ruta_propia(dz)
    os.makedirs(os.path.dirname(tmp_path / "site" / propia))
    (tmp_path / "site" / propia).write_bytes(b"x")
    peq, gra = web._portadas(None, {"portada": dz})
    assert peq == propia and gra                                    # la grande sigue siendo la remota (la ficha la pide detrás)
    assert web.portada_permitida(peq, ["cdn-images.dzcdn.net"]) == propia      # una copia propia nunca la cierra la lista de hosts


def test_og_image_y_rss_con_direccion_completa(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "URL_WEB", "https://x.test/")
    d = {"id": "a-b", "artista": "A", "titulo": "B", "fecha": "2026-12-01", "nota": None, "n_notas": 0, "sello": None, "portada": "img/p/0123456789abcdef.webp",
         "portada_grande": "img/caa/x.jpg", "familias": [], "subgeneros": [], "enlaces": {}}
    web._paginas_disco(str(tmp_path), [d], "es")
    h = (tmp_path / "d/a-b.html").read_text(encoding="utf-8")
    assert 'og:image" content="https://x.test/img/caa/x.jpg"' in h and '<link rel="canonical" href="https://x.test/d/a-b.html">' in h
    web._rss(str(tmp_path), [d], {}, {}, "2026-12-13")
    x = (tmp_path / "rss/todo.xml").read_text(encoding="utf-8")
    assert '<img src="https://x.test/img/p/0123456789abcdef.webp"' in x
    # N9.103-6.7: contenido propio (h1), sin meta refresh y con su entrada en el sitemap
    assert "<h1>B</h1>" in h and "http-equiv=\"refresh\"" not in h
    assert "<loc>https://x.test/d/a-b.html</loc>" in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    monkeypatch.setattr(web.comun, "URL_WEB", "")
    web._paginas_disco(str(tmp_path), [d], "es")
    assert "og:image" not in (tmp_path / "d/a-b.html").read_text(encoding="utf-8")            # sin dirección de la web no se escribe una relativa


def test_la_previa_solo_lleva_las_tarjetas_que_la_web_enseña(tmp_path):
    (tmp_path / "index.html").write_text("<html><!-- previa:inicio --><!-- previa:fin --></html>", encoding="utf-8")
    ds = [{"id": f"d{i:02d}", "titulo": f"T{i}", "artista": f"A{i}", "fecha": "2026-12-08", "fama": 90 - i, "interes": 5 if i < 11 else 1, "portada": "img/p/x.webp"}
          for i in range(30)]
    web._previa_portada(str(tmp_path), ds, "2026-12-13", 24)
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count('class="tarjeta"') == 11        # los de 3+ puntos (11) > MIN_VISIBLES: el resto va plegado
    web._previa_portada(str(tmp_path), ds[11:], "2026-12-13", 24)
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count('class="tarjeta"') == web.MIN_VISIBLES
    # N9.498: de un artista poco conocido, dos como mucho; de uno conocido, todos
    web._previa_portada(str(tmp_path), [{**d, "artista": "Uno"} for d in ds[11:]], "2026-12-13", 24)
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count('class="tarjeta"') == 2
    web._previa_portada(str(tmp_path), [{**d, "artista": "Uno"} for d in ds[:11]], "2026-12-13", 24)
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count('class="tarjeta"') == 11


def test_publicar_no_despliega_discos_json_y_el_tamano_esta_en_la_config():
    txt = open(os.path.join(RAIZ, ".github/workflows/publicar.yml"), encoding="utf-8").read()
    sin = "\n".join(l for l in txt.splitlines() if not l.strip().startswith("#"))
    assert sin.index("python -m scraper.web") < sin.index("rm -f site/data/discos.json") < sin.index("upload-pages-artifact")
    cfg = yaml.safe_load(open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8"))
    assert cfg["portadas"]["propia_max_bytes"] <= 24_000 and cfg["web"]["previa_tarjetas"] >= 24
    from scraper.config import codigo_web
    app = codigo_web()
    assert not re.search(r"fetch\([^)]*discos\.json", app)                  # la web no lo pide nunca
