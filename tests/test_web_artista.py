"""N9.95 (B1 y B2 de docs/web.md «Detalle de artista»): el fichero de cada artista lleva sus discos y cada artista tiene una página estática."""
import json
import os
import re

from scraper import web


def _indice():
    return [
        {"id": "a-uno", "artista": "Árbol & Co", "titulo": "Uno", "fecha": "2025-03-01", "portada": "img/caa/x.jpg"},
        {"id": "a-dos", "artista": "Árbol & Co", "titulo": "Dos <b>", "fecha": "2026-05-01", "portada": None},
        {"id": "b-uno", "artista": "Sin MusicBrainz", "titulo": "Solo", "fecha": "2026-01-01", "portada": None},
    ]


def test_el_fichero_del_artista_lleva_sus_discos_y_hay_pagina_estatica(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "URL_WEB", "https://x.test/")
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
    monkeypatch.setattr(web.comun, "URL_WEB", "https://x.test/")
    indice = _indice()
    discos = [{"id": x["id"], "artista": x["artista"], "mbid": None, "mbid_artistas": []} for x in indice]
    web._paginas_artista(str(tmp_path), discos, indice, {}, indice=indice)
    xml = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", xml)
    claves = sorted(p.stem for p in (tmp_path / "a").glob("*.html"))
    assert locs == ["https://x.test/"] + [f"https://x.test/a/{k}.html" for k in claves] and len(claves) == 2
    assert "Sitemap: https://x.test/sitemap.xml" in (tmp_path / "robots.txt").read_text(encoding="utf-8")


def test_clave_de_respaldo_para_nombres_no_latinos():
    from scraper.web import clave_archivo
    assert clave_archivo("坂本龍一") == "u-34a19af6ae01f8e0"          # = claveRespaldo() de site/app.js
    assert clave_archivo("Låpsley") == "lapsley" and clave_archivo("坂本龍一") != clave_archivo("Ёлка")


def test_ics_estable_y_carpetas_atomicas(tmp_path):
    from scraper import web
    base = str(tmp_path)
    web._ics(base, [{"id": "a", "fecha": "2099-01-01", "artista": "A", "titulo": "T", "familias": ["country"], "sello": None}], {"country": {"nombre": "C"}}, "2026-12-13")
    a = (tmp_path / "cal/todo.ics").read_text()
    assert "DTSTAMP:20261213T000000Z" in a
    web.comun._ATOMICO = True
    try:
        os.makedirs(tmp_path / "d"); (tmp_path / "d/viejo.html").write_text("v")
        nueva = web._carpeta_nueva(base, "d")
        assert (tmp_path / "d/viejo.html").exists()                    # a mitad de la generación lo anterior sigue
        (tmp_path / "d").exists() and open(os.path.join(nueva, "n.html"), "w").write("n")
        web._intercambiar_carpetas(base)
    finally:
        web.comun._ATOMICO = False
    assert (tmp_path / "d/n.html").exists() and not (tmp_path / "d/viejo.html").exists() and not (tmp_path / ".nuevo").exists()


def test_entradas_ausentes_fallan(tmp_path):
    import pytest
    from scraper import web
    with pytest.raises(SystemExit):
        web.exigir_entradas([str(tmp_path / "no.json")], False)
    web.exigir_entradas([str(tmp_path / "no.json")], True)


def test_previa_marca_el_modo_y_completa_lo_cambia(tmp_path):
    from scraper import web
    web.marcar_modo(str(tmp_path), "previa")
    assert json.load(open(tmp_path / "data/generado.json"))["modo"] == "previa"


def test_colaboracion_en_pagina_del_integrante_solo_con_artistas_discos(tmp_path):
    """N9.103-5.6: con artistas_discos los discos «A & B» salen también en la página de B; sin el fichero, igual que antes."""
    from scraper import web
    discos = [{"id": "x-a", "artista": "Ana", "titulo": "Uno", "fecha": "2025-01-01", "mbid_artistas": ["m1", "m2"]},
              {"id": "x-b", "artista": "Beto", "titulo": "Dos", "fecha": "2025-02-01", "mbid_artistas": ["m2"]}]
    indice = [{"id": d["id"], "artista": d["artista"], "titulo": d["titulo"], "fecha": d["fecha"]} for d in discos]
    arts = {"m1": {"origen": {}, "discografia": []}, "m2": {"origen": {}, "discografia": []}}
    ad = {"m2": [{"d": "x-a", "p": 1, "colab": True, "metodo": "disco_mb", "confianza": 0.95},
                 {"d": "x-b", "p": 0, "metodo": "disco_mb", "confianza": 0.95}]}
    sin, con, baja = tmp_path / "sin", tmp_path / "con", tmp_path / "baja"
    for c in (sin, con, baja):
        c.mkdir()
    web._paginas_artista(str(sin), discos, indice, arts, indice=indice)
    web._paginas_artista(str(con), discos, indice, arts, indice=indice, artistas_discos=ad)
    ad_baja = {"m2": [{**ad["m2"][0], "confianza": 0.5}]}
    web._paginas_artista(str(baja), discos, indice, arts, indice=indice, artistas_discos=ad_baja)
    import json
    d = lambda c: [x["id"] for x in json.load(open(c / "data/artistas/beto.json"))["d"]]
    assert d(sin) == ["x-b"] and d(baja) == ["x-b"] and sorted(d(con)) == ["x-a", "x-b"]


def test_artista_identificado_sin_ficha_recogida_no_se_da_por_desconocido(tmp_path):
    """N9.478: con identificador de MusicBrainz pero sin ficha aún (Dolly Parton, 21-dic) sale con su mbid y `pendiente`; sin identificador, `artistas: []`."""
    indice = _indice()
    discos = [{"id": x["id"], "artista": x["artista"], "mbid": None, "mbid_artistas": ["m1"] if x["id"].startswith("a-") else []} for x in indice]
    web._paginas_artista(str(tmp_path), discos, indice, {}, indice=indice)
    a = json.loads((tmp_path / "data/artistas/arbol-co.json").read_text(encoding="utf-8"))["artistas"]
    assert [(x["mbid"], x["pendiente"], x["discografia"]) for x in a] == [("m1", True, [])]
    assert json.loads((tmp_path / "data/artistas/sin-musicbrainz.json").read_text(encoding="utf-8"))["artistas"] == []


def test_el_nombre_es_el_mas_escrito_y_no_el_que_va_entre_parentesis(tmp_path):
    """N9.642: un solo disco acreditado a «(Pink Floyd)» cambiaba el nombre de toda su página."""
    indice = [{"id": f"p-{i}", "artista": n, "titulo": str(i), "fecha": f"2026-0{i}-01", "portada": None} for i, n in ((1, "Pink Floyd"), (2, "Pink Floyd"), (3, "(Pink Floyd)"))]
    web._paginas_artista(str(tmp_path), [{**x, "mbid_artistas": []} for x in indice], indice, {}, indice=indice)
    assert json.loads((tmp_path / "data/artistas/pink-floyd.json").read_text(encoding="utf-8"))["nombre"] == "Pink Floyd"
