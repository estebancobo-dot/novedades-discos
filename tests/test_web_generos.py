"""N9.488: ficheros por género y año y su recuento (scraper/web/generos.py)."""
import json

from scraper.web.generos import ficheros_genero, meses_antes, recientes


def test_cada_disco_sale_en_sus_generos_y_su_anio(tmp_path):
    ds = [{"id": "a", "fecha": "2025-02-01", "subgeneros": ["folk", "punk"], "familias": ["folk"]},
          {"id": "b", "fecha": "2026-02-01", "subgeneros": ["folk"], "familias": ["folk"]},
          {"id": "c", "fecha": "2026-03-01", "subgeneros": [], "familias": []}]
    r = ficheros_genero(str(tmp_path), ds, "2026-03-10")
    assert r == {"f-folk": {"2025": 1, "2026": 1}, "s-_sin": {"2026": 1}, "s-folk": {"2025": 1, "2026": 1}, "s-punk": {"2025": 1}}
    carpeta = next(p for p in tmp_path.rglob("genero*") if p.is_dir())
    assert {f.name for f in carpeta.iterdir()} == {f"{c}-{a}.json" for c, x in r.items() for a in [*x, "reciente"]}
    assert [d["id"] for d in json.loads((carpeta / "s-folk-2026.json").read_text(encoding="utf-8"))] == ["b"]


def test_lo_reciente_lleva_meses_enteros_lo_anunciado_cercano_y_los_mejores():
    """N9.633: la web pinta la lista de un género con estos discos y no los mueve al llegar el año: tienen que estar todos los de cada mes que toca."""
    ds = [{"id": f, "fecha": f} for f in ("2026-05-02", "2026-04-20", "2026-04-02", "2026-03-30", "2026-03-01", "2026-02-10")]
    ds[5] |= {"nota": 9, "n_notas": 3, "portada": "x"}
    r = recientes(ds, "2026-04-15", discos=2, margen_dias=7)
    assert (r["desde"], [d["id"] for d in r["discos"]]) == ("2026-03-01", ["2026-04-20", "2026-04-02", "2026-03-30", "2026-03-01"])
    assert recientes(ds, "2026-04-15", discos=2, mejores=1)["discos"][-1]["id"] == "2026-02-10"
    assert recientes(ds, "2026-04-15", discos=9)["desde"] == "0000-00-00"      # no hay más: no se pide ningún año


def test_cuantos_discos_hay_en_cada_mes_de_lo_que_aun_no_se_ha_bajado():
    """N9.706: con esto la lista mide desde el principio lo que va a medir; en negativo, los meses que empiezan por un disco en grande (ocupa más)."""
    ds = [{"id": f"{m}{i}", "fecha": f"{m}-0{i + 1}", "interes": 5 - i, "portada": "x", "nota": n, "n_notas": 1} for m, n in (("2025-02", 8), ("2025-11", 6), ("2026-01", 8)) for i in range(3)]
    assert meses_antes(ds, "2026-01-01") == {"2025": [0, -3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 0]}
    assert meses_antes(ds[:2], "2026-01-01") == {"2025": [0, 2] + [0] * 10}      # con dos discos no hay grande
    assert recientes(ds, "2026-01-15", discos=3)["meses"] == meses_antes(ds, "2026-01-01")
