"""N9.95 (B1 y B2 de docs/web.md «Detalle de artista»): el fichero de cada artista lleva sus discos y cada artista tiene una página estática."""
import json
import re

from scraper import web


def _indice():
    return [
        {"id": "a-uno", "artista": "Árbol & Co", "titulo": "Uno", "fecha": "2025-03-01", "portada": "img/caa/x.jpg"},
        {"id": "a-dos", "artista": "Árbol & Co", "titulo": "Dos <b>", "fecha": "2026-05-01", "portada": None},
        {"id": "b-uno", "artista": "Sin MusicBrainz", "titulo": "Solo", "fecha": "2026-01-01", "portada": None},
    ]


def test_el_fichero_del_artista_lleva_sus_discos_y_hay_pagina_estatica(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "URL_WEB", "https://x.test/")
    indice = _indice()
    discos = [{"id": x["id"], "artista": x["artista"], "mbid": None, "mbid_artistas": ["m1"] if x["id"].startswith("a-") else []} for x in indice]
    artistas = {"m1": {"origen": {"pais": "ES"}, "discografia": [{"t": "Uno", "a": "2025", "rg": "r"}]}}
    web._paginas_artista(str(tmp_path), discos, indice, artistas, indice=indice)
    f = json.loads((tmp_path / "data/artistas/arbol-co.json").read_text(encoding="utf-8"))
    assert [x["id"] for x in f["d"]] == ["a-dos", "a-uno"] and f["artistas"][0]["pais"] == "ES"      # más reciente primero
    s = json.loads((tmp_path / "data/artistas/sin-musicbrainz.json").read_text(encoding="utf-8"))
    assert s["artistas"] == [] and [x["id"] for x in s["d"]] == ["b-uno"]                           # sin ficha de MusicBrainz también abre sin pedir años
    h = (tmp_path / "a/arbol-co.html").read_text(encoding="utf-8")
    assert "<title>Árbol &amp; Co · Cara A</title>" in h and 'property="og:title"' in h and 'name="description"' in h
    assert '<link rel="canonical" href="https://x.test/a/arbol-co.html">' in h
    assert 'property="og:image" content="https://x.test/img/caa/x.jpg"' in h
    assert "Dos &lt;b&gt;" in h and "<b>" not in h                                                  # el título se escapa
    assert 'location.replace("../?"+p)' in h and 'p.set("artista","Árbol & Co")' in h and h.count("<li>") == 2
    assert re.search(r'<a href="\.\./\?artista=%C3%81rbol%20%26%20Co">', h)


def test_sin_indice_no_cambia_el_formato_anterior(tmp_path):
    discos = [{"id": "a-uno", "artista": "Árbol", "mbid_artistas": ["m1"]}]
    web._paginas_artista(str(tmp_path), discos, [{"id": "a-uno"}], {"m1": {"origen": {}, "discografia": []}})
    assert "d" not in json.loads((tmp_path / "data/artistas/arbol.json").read_text(encoding="utf-8")) and not (tmp_path / "a").exists()


def test_sitemap_lista_cada_pagina_de_artista_y_robots_lo_senala(tmp_path, monkeypatch):
    """N9.97: sitemap.xml con la portada y todas las páginas a/<clave>.html; robots.txt con la línea Sitemap."""
    monkeypatch.setattr(web, "URL_WEB", "https://x.test/")
    indice = _indice()
    discos = [{"id": x["id"], "artista": x["artista"], "mbid": None, "mbid_artistas": []} for x in indice]
    web._paginas_artista(str(tmp_path), discos, indice, {}, indice=indice)
    xml = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", xml)
    claves = sorted(p.stem for p in (tmp_path / "a").glob("*.html"))
    assert locs == ["https://x.test/"] + [f"https://x.test/a/{k}.html" for k in claves] and len(claves) == 2
    assert "Sitemap: https://x.test/sitemap.xml" in (tmp_path / "robots.txt").read_text(encoding="utf-8")
