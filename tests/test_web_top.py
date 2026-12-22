"""N9.482: «Lo mejor» de un año sale de un fichero con solo los discos que enseña."""
import json

from scraper.web.principal import ficheros_top


def test_top_por_anio_y_familia_en_el_orden_del_ranking(tmp_path, monkeypatch):
    d = lambda i, f, p, fam: {"id": i, "fecha": f, "puntos": p, "familias": fam}
    indice = [d("a", "2026-01-01", 5, ["rock"]), d("b", "2026-02-01", 9, ["folk"]), d("c", "2026-03-01", 5, ["rock"]), d("x", "2025-03-01", 10, ["rock"])]
    assert ficheros_top(str(tmp_path), indice, ["rock", "folk"], ["2026"], 2) == 3
    ids = lambda n: [x["id"] for x in json.loads(next(tmp_path.rglob(n)).read_text(encoding="utf-8"))]
    assert ids("2026-todas.json") == ["b", "c"]          # más puntos primero; a igualdad, el más reciente; tope de 2
    assert ids("2026-rock.json") == ["c", "a"] and ids("2026-folk.json") == ["b"]
