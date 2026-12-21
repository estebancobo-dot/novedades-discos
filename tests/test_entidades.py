"""N9.325: una entidad de juguete añadida SOLO con YAML aparece en el almacén y en la web (índice, ficha, datos, sitemap, presupuesto),
sin tocar el núcleo. Todo en tmp_path: no escribe en data/ ni site/ reales."""
import os

import pytest

from scraper import almacen
from scraper.web import comun, escribir_entidades

YAML = """entidades:
  juguete:
    nombre: Juguetes
    clave: id
    titulo: nombre
    campos_ficha: [pais]
    carpeta: juguetes
    max_kb_pagina: 1
    max_kb_indice: 50
"""


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    y = tmp_path / "entidades.yaml"
    y.write_text(YAML, encoding="utf-8")
    monkeypatch.setattr(comun, "URL_WEB", "https://ejemplo.test/")
    monkeypatch.setattr(comun, "_ATOMICO", False)
    base = tmp_path / "site"
    base.mkdir()
    (base / "sitemap.xml").write_text('<?xml version="1.0"?><urlset>\n<url><loc>https://ejemplo.test/</loc></url>\n</urlset>\n', encoding="utf-8")
    return str(y), str(tmp_path / "a.db"), base


def test_migracion_5_solo_anade(tmp_path):
    with almacen.Almacen(str(tmp_path / "a.db")) as a:
        assert almacen.VERSION >= 5 and a.version == almacen.VERSION
        assert almacen.TABLAS == ("disco", "candidato", "descartado")                     # el núcleo no cambia
        assert a.c.execute("SELECT name FROM sqlite_master WHERE name='entidad'").fetchone()


def test_entidad_no_declarada_se_rechaza(entorno):
    y, db, _ = entorno
    with almacen.Almacen(db) as a, pytest.raises(ValueError, match="no declarada"):
        a.escribir_entidad("sello_raro", [{"id": "1"}], almacen.entidades_declaradas(y))


def test_registro_repetido_no_se_guarda_a_medias(entorno):
    y, db, _ = entorno
    d = almacen.entidades_declaradas(y)
    with almacen.Almacen(db) as a:
        a.escribir_entidad("juguete", [{"id": "a"}], d)
        with pytest.raises(ValueError):
            a.escribir_entidad("juguete", [{"id": "b"}, {"id": "b"}], d)
        assert [r["id"] for r in a.leer_entidad("juguete", d)] == ["a"]


def test_entidad_de_juguete_aparece_en_la_web(entorno):
    y, db, base = entorno
    d = almacen.entidades_declaradas(y)
    with almacen.Almacen(db) as a:
        a.escribir_entidad("juguete", [{"id": "uno", "nombre": "Ñandú <b>", "pais": "ES"}, {"id": "dos", "nombre": "Dos", "pais": "US"}], d)
    r = escribir_entidades(str(base), db, d)
    assert r == {"juguete": {"paginas": 3, "excedidas": []}}
    assert "Ñandú &lt;b&gt;" in (base / "juguetes" / "index.html").read_text(encoding="utf-8")        # escapado
    assert "<dd>ES</dd>" in (base / "juguetes" / "uno.html").read_text(encoding="utf-8")
    assert (base / "data" / "entidades" / "juguete.json").exists()
    mapa = (base / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://ejemplo.test/juguetes/uno.html" in mapa and mapa.count("juguetes/dos.html") == 1
    escribir_entidades(str(base), db, d)                                                                 # idempotente
    assert (base / "sitemap.xml").read_text(encoding="utf-8").count("juguetes/dos.html") == 1


def test_presupuesto_avisa_de_pagina_pesada(entorno):
    y, db, base = entorno
    d = almacen.entidades_declaradas(y)
    with almacen.Almacen(db) as a:
        a.escribir_entidad("juguete", [{"id": "x", "nombre": "N", "pais": "P" * 3000}], d)
    assert escribir_entidades(str(base), db, d)["juguete"]["excedidas"] == ["juguetes/x.html"]


def test_sin_registros_o_sin_almacen_no_escribe_nada(entorno):
    y, db, base = entorno
    d = almacen.entidades_declaradas(y)
    assert escribir_entidades(str(base), db, d) == {}                    # el almacén no existe
    almacen.Almacen(db).cerrar()
    assert escribir_entidades(str(base), db, d) == {} and not os.path.exists(base / "juguetes")


def test_entidades_reales_declaradas_son_validas():
    d = almacen.entidades_declaradas()
    assert "sello" in d and d["sello"]["carpeta"] == "sellos" and len(d["sello"]["fuentes"]) == 2
