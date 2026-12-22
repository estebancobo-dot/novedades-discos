"""N9.488: ficheros por género y año y su recuento (scraper/web/generos.py)."""
import json

from scraper.web.generos import ficheros_genero


def test_cada_disco_sale_en_sus_generos_y_su_anio(tmp_path):
    ds = [{"id": "a", "fecha": "2025-02-01", "subgeneros": ["folk", "punk"], "familias": ["folk"]},
          {"id": "b", "fecha": "2026-02-01", "subgeneros": ["folk"], "familias": ["folk"]},
          {"id": "c", "fecha": "2026-03-01", "subgeneros": [], "familias": []}]
    r = ficheros_genero(str(tmp_path), ds)
    assert r == {"f-folk": {"2025": 1, "2026": 1}, "s-_sin": {"2026": 1}, "s-folk": {"2025": 1, "2026": 1}, "s-punk": {"2025": 1}}
    carpeta = next(p for p in tmp_path.rglob("genero*") if p.is_dir())
    assert {f.name for f in carpeta.iterdir()} == {f"{c}-{a}.json" for c, x in r.items() for a in x}
    assert [d["id"] for d in json.loads((carpeta / "s-folk-2026.json").read_text(encoding="utf-8"))] == ["b"]
