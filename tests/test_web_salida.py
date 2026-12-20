"""N9.103-6.1/6.5/6.7/6.10/6.11: salida de la web (og:image, RSS, índice, manifiesto, presupuesto). Sin red, con datos sintéticos."""
import json
import re

import pytest

from scraper import web
from scraper.web import manifiesto


def _disco(i, subs, fam="rock", portada="img/p/0123456789abcdef.webp"):
    return {"id": f"a{i}-t", "artista": "A", "titulo": "T", "fecha": "2026-12-01", "sello": None, "portada": portada, "portada_grande": "img/caa/x.jpg",
            "familias": [fam], "subgeneros": subs, "enlaces": {}, "nota": None, "n_notas": 0}


def test_rss_reducido_con_atom_self_e_imagenes_absolutas(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "URL_WEB", "https://x.test/")
    discos = [_disco(i, ["grande"]) for i in range(5)] + [_disco(9, ["pequeno"])]
    (tmp_path / "rss").mkdir()
    (tmp_path / "rss/viejo.xml").write_text("x")
    web._rss(str(tmp_path), discos, {"rock": {"nombre": "Rock"}}, {"grande": "Grande", "pequeno": "Pequeño"}, "2026-12-13", 40, 3)
    assert sorted(p.name for p in (tmp_path / "rss").iterdir()) == ["grande.xml", "rock.xml", "todo.xml"]          # el pequeño y el viejo no
    x = (tmp_path / "rss/grande.xml").read_text(encoding="utf-8")
    assert 'xmlns:atom="http://www.w3.org/2005/Atom"' in x and '<atom:link href="https://x.test/rss/grande.xml" rel="self"' in x
    assert not re.search(r'<img src="(?!https?://)', x)


def test_rss_respeta_el_maximo_de_ficheros(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "URL_WEB", "")
    subs = {f"s{i}": f"S{i}" for i in range(10)}
    discos = [_disco(i, [f"s{i}"]) for i in range(10)] + [_disco(99, ["s3"])]
    web._rss(str(tmp_path), discos, {"rock": {"nombre": "Rock"}}, subs, "2026-12-13", 5, 0)
    nombres = sorted(p.stem for p in (tmp_path / "rss").iterdir())
    assert len(nombres) == 5 and "s3" in nombres                        # todo + rock + los 3 mayores (s3 el primero)
    assert "atom:link" not in (tmp_path / "rss/todo.xml").read_text(encoding="utf-8")        # sin URL_WEB no hay dirección propia


def test_la_ficha_de_disco_tiene_canonical_h1_y_sitemap(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "URL_WEB", "https://x.test/")
    d = _disco(1, [])
    web._paginas_disco(str(tmp_path), [d], "es")
    h = (tmp_path / "d/a1-t.html").read_text(encoding="utf-8")
    assert '<link rel="canonical" href="https://x.test/d/a1-t.html">' in h and "<h1>" in h
    assert "https://x.test/d/a1-t.html" in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")


def test_el_indice_no_lleva_portada_alt_ni_grande():
    assert "portada_alt" in web.CAMPOS_FICHA and "portada_grande" in web.CAMPOS_FICHA        # van a la ficha, no al índice


def test_con_esquema_pone_el_campo_el_primero():
    assert list(manifiesto.con_esquema({"discos": [], "esquema": 0}))[0] == "esquema"
    assert manifiesto.con_esquema({"a": 1})["esquema"] == manifiesto.ESQUEMA


def test_manifiesto_mide_por_tipo_y_falla_si_se_pasa(tmp_path):
    (tmp_path / "data/anio").mkdir(parents=True)
    (tmp_path / "data/anio/2026.json").write_text("x" * 100)
    (tmp_path / "data/anio/2025.json").write_text("x" * 40)
    (tmp_path / "data/inicio.json").write_text("{}")
    m = manifiesto.escribir_manifiesto(str(tmp_path), "2026-12-13", {"anio": 1000})
    j = json.loads((tmp_path / "data/manifiesto.json").read_text())
    assert j["esquema"] == manifiesto.ESQUEMA and j["tipos"]["anio"] == {"ficheros": 2, "bytes": 140, "mayor": 100, "presupuesto": 1000} and "inicio" in m
    with pytest.raises(SystemExit) as e:
        manifiesto.escribir_manifiesto(str(tmp_path), "2026-12-13", {"anio": 99})
    assert "anio" in str(e.value)
