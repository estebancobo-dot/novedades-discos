"""N9.108: sin candidatos, clasificar limpia los discos ya guardados (alfabeto no latino, identificador corto) en vez de fallar."""
import json
from scraper import clasificar, datos_io


def test_depura_sin_candidatos(tmp_path):
    cfg = {"rutas": {"almacen_datos": str(tmp_path / "a.db"), "discos": str(tmp_path / "discos.json"), "descartados": str(tmp_path / "desc.json"),
                     "candidatos": str(tmp_path / "cand")}, "reglas": {"max_no_latino": 0.5}}
    filas = [{"id": "7", "artista": "後", "titulo": "キャンドル7", "fecha": "2026-01-01"},
             {"id": "abc", "artista": "Привет", "titulo": "Мир", "fecha": "2026-01-01"},
             {"id": "ok-1", "artista": "Band", "titulo": "Record", "fecha": "2026-01-01"}]
    (tmp_path / "discos.json").write_text(json.dumps(filas), encoding="utf-8")
    assert clasificar.depurar_guardados(cfg) == 2
    restantes = json.loads((tmp_path / "discos.json").read_text(encoding="utf-8"))
    assert [d["id"] for d in restantes] == ["ok-1"]
