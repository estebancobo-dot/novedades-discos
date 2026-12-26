"""N9.104 (portadas propias en webp ≤ 12 KB), N9.103-6.1 (og:image y RSS con dirección completa), 6.5 (sin portada_alt si hay copia propia),
6.6 (data/discos.json no se publica) y N9.102-4.4 (la previa lleva las tarjetas visibles). Todo con datos sintéticos, sin red."""
import os
import re

import yaml

from scraper import portadas, web

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_la_web_usa_la_copia_propia_y_quita_el_respaldo(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "ruta", lambda r: str(tmp_path / r))
    foto = "https://americanahighways.org/wp-content/uploads/a.jpg"
    assert web._portadas(foto, None)[0] == foto
    propia = portadas.ruta_propia(foto)
    os.makedirs(os.path.dirname(tmp_path / "site" / propia))
    (tmp_path / "site" / propia).write_bytes(b"x")
    peq, gra = web._portadas(foto, None)
    assert peq == propia and gra                                    # la grande sigue siendo la remota (la ficha la pide detrás)
    assert web.portada_permitida(peq, ["cdn-images.dzcdn.net"]) == propia      # una copia propia nunca la cierra la lista de hosts
    # N9.503: las condiciones de Deezer prohíben guardar copia: aunque quede una vieja, su foto se enseña desde Deezer
    dz = "https://cdn-images.dzcdn.net/images/cover/" + "b" * 32 + "/250x250-000000-80-0-0.jpg"
    (tmp_path / "site" / portadas.ruta_propia(dz)).write_bytes(b"x")
    assert web._portadas(None, {"portada": dz})[0] == dz and "500w" in web.srcset_portada(dz)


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
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count('class="tarjeta') == 11        # los de 3+ puntos (11) > MIN_ESTA_SEMANA: el resto va plegado
    web._previa_portada(str(tmp_path), ds[11:], "2026-12-13", 24)
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count('class="tarjeta') == web.MIN_ESTA_SEMANA
    # N9.498: de un artista poco conocido, dos como mucho; de uno conocido, todos
    web._previa_portada(str(tmp_path), [{**d, "artista": "Uno"} for d in ds[11:]], "2026-12-13", 24)
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count('class="tarjeta') == 2
    web._previa_portada(str(tmp_path), [{**d, "artista": "Uno"} for d in ds[:11]], "2026-12-13", 24)
    assert (tmp_path / "index.html").read_text(encoding="utf-8").count('class="tarjeta') == 11


def test_las_portadas_de_la_primera_pantalla_se_pintan_con_su_tarjeta(tmp_path):
    """N9.680: con «async», el motor del iPhone enseñaba el vinilo gris de 0,8 a 2,4 s con la foto ya descargada (14 de 14 vídeos de la web publicada)."""
    import re
    from pathlib import Path
    from scraper.web import previa
    (tmp_path / "index.html").write_text("<!-- previa:inicio --><!-- previa:fin -->", encoding="utf-8")
    ds = [{"id": f"d{i}", "titulo": f"T{i}", "artista": f"A{i}", "fecha": "2026-12-11", "portada": f"https://x/{i}-400.avif", "anadido": "2026-12-01", "fama": 90 - i, "interes": 5} for i in range(9)]
    previa._previa_portada(str(tmp_path), ds, "2026-12-13", 24)
    fotos = re.findall(r"<img [^>]+>", (tmp_path / "index.html").read_text(encoding="utf-8"))
    primeras = ['loading="eager"' in f for f in fotos]
    assert any(primeras) and not all(primeras) and ['decoding="sync"' in f for f in fotos] == primeras
    js = Path("site/js/01-base.js").read_text(encoding="utf-8")
    assert '${carga} decoding="sync"' in js and '<img loading="lazy" src="${esc(url)}"${srcset}${alt} alt="" decoding="async"' in js


def test_la_previa_lleva_las_tarjetas_de_cada_uno_de_los_proximos_dias(tmp_path):
    """N9.587: un disco que sale al día siguiente (o una semana nueva) corría de puesto todas las portadas y el navegador las volvía a crear."""
    from scraper.web import previa
    d = lambda i, fecha, fama: {"id": i, "titulo": i, "artista": i, "fecha": fecha, "fama": fama, "portada": f"img/p/{i}.webp", "subgeneros": []}
    discos = [d("lunes", "2026-12-21", 90), d("martes", "2026-12-22", 80), d("jueves", "2026-12-24", 99), d("otra-semana", "2026-12-28", 10)]
    (tmp_path / "index.html").write_text("<!-- previa:inicio --><!-- previa:fin -->", encoding="utf-8")
    previa._previa_portada(str(tmp_path), discos, "2026-12-22", n=2)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    de = [(i, dias.split()) for i, dias in re.findall(r'data-id="([^"]+)"[^>]*? data-dias="([^"]+)"', html)]      # un disco sale dos veces si unos días es el protagonista y otros no (N9.629)
    ese_dia = lambda dia: {i for i, dias in de if dia in dias}
    assert ese_dia("1222") == ese_dia("1223") == {"lunes", "martes"}
    assert ese_dia("1224") == {"jueves", "lunes"}                       # dos por día: el que sale el jueves quita el sitio al martes
    assert ese_dia("1228") == {"otra-semana"} and not ese_dia("1229")     # siete días escritos


def test_publicar_no_despliega_discos_json_y_el_tamano_esta_en_la_config():
    txt = open(os.path.join(RAIZ, ".github/workflows/publicar.yml"), encoding="utf-8").read()
    sin = "\n".join(l for l in txt.splitlines() if not l.strip().startswith("#"))
    assert sin.index("python -m scraper.web") < sin.index("rm -f site/data/discos.json") < sin.index("upload-pages-artifact")
    cfg = yaml.safe_load(open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8"))
    assert cfg["portadas"]["propia_lado"] >= 483 and cfg["portadas"]["propia_max_bytes"] <= 45_000 and cfg["web"]["previa_tarjetas"] >= 24
    from scraper.config import codigo_web
    app = codigo_web()
    assert not re.search(r"fetch\([^)]*discos\.json", app)                  # la web no lo pide nunca
