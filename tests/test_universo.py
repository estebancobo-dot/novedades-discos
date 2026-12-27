"""N0.20: cuántos álbumes hay en el mundo y cuáles son de nuestros géneros, contados con el índice de la copia semanal de MusicBrainz."""
import gzip
import json

from scraper import universo
from scraper.config import cargar_config
from scraper.volcado_mb import _fila


def _disco(i, tipo="Album", fecha="2026-11-13", otros=(), etiquetas=("country", "polka")):
    return _fila({"id": i, "title": f"Disco {i}", "artist-credit": [{"name": "Uno", "joinphrase": " & ", "artist": {"id": "x"}}, {"name": "Dos", "artist": {"id": "y"}}],
                  "primary-type": tipo, "secondary-types": list(otros), "first-release-date": fecha, "tags": [{"name": e, "count": 1} for e in etiquetas]})


def test_resumen_cuenta_albumes_y_etiquetas_nuestras():
    r = universo.resumen([_disco("a"), _disco("b", otros=["Live"]), _disco("c", tipo="EP"), _disco("d", fecha="2020-01-01"), _disco("e", etiquetas=["polka"]),
                          _disco("f", fecha="2026"), _disco("g", fecha=""), _disco("h", fecha="2026-11")], "2025-01-01", lambda e: e == "country")
    assert r["meses"] == {"2026-00": {"albumes": 1, "con_etiquetas_nuestras": 1}, "2026-11": {"albumes": 3, "con_etiquetas_nuestras": 2}}
    assert [(d["mbid"], d["fecha"]) for d in r["discos"]] == [("f", "2026-00"), ("h", "2026-11"), ("a", "2026-11-13")]
    assert r["discos"][2] == {"mbid": "a", "artista": "Uno & Dos", "titulo": "Disco a", "fecha": "2026-11-13", "etiquetas": ["country"]}


def test_sin_indice_se_queda_el_recuento_de_antes_y_con_el_se_rehace(tmp_path):
    cfg, sale, indice = cargar_config(), tmp_path / "universo.json", tmp_path / "indice.jsonl.gz"
    cfg = {**cfg, "universo": {"desde": "2025-01-01", "salida": str(sale)}, "rutas": {**cfg["rutas"], "indice_volcado_mb": str(indice)}}
    sale.write_text("de antes")
    assert not universo.actualizar(cfg) and sale.read_text() == "de antes"
    with gzip.open(indice, "wt", encoding="utf-8") as f:
        f.write(json.dumps(_disco("a")) + "\n")
    assert universo.actualizar(cfg) and [d["mbid"] for d in json.loads(sale.read_text())["discos"]] == ["a"]
