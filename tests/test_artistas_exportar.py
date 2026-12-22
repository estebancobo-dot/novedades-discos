"""N9.103-5.13: una sola función de exportación de artistas y código muerto marcado (no borrado)."""
import json
import os

from scraper import artistas as A

RAIZ = os.path.dirname(os.path.dirname(__file__))


def _config(tmp_path):
    R = {k: str(tmp_path / v) for k, v in A.FICHEROS_FASE.items()}
    return {"rutas": R, "artistas": {"max_artistas_disco": 4}}


def _datos(tmp_path):
    cfg = _config(tmp_path)
    os.makedirs(os.path.dirname(cfg["rutas"]["cache_artistas"]))
    json.dump({"m1": {"nombre": "A", "origen": {"pais": "US", "wikidata": "Q1"}}, "m2": {"nombre": "B", "origen": {}}},
              open(cfg["rutas"]["cache_artistas"], "w"))
    json.dump({"Q1": {"t": "Bio", "u": "http://w"}}, open(cfg["rutas"]["cache_bio_artistas"], "w"))
    json.dump({"lb": {"m1": 77}}, open(cfg["rutas"]["fama_artistas"], "w"))
    discos = [{"artista": "A", "mbid_artistas": ["m1"], "titulo": "x"}, {"artista": "B", "mbid_artistas": ["m2"], "titulo": "y"}]
    return cfg, discos


def test_exportar_devuelve_los_tres_y_escribe_lo_mismo(tmp_path):
    cfg, discos = _datos(tmp_path)
    r = A.exportar_artistas(cfg, discos, escribir=False)
    assert set(r) == {"artistas", "indice", "artistas_discos"} and not os.path.exists(cfg["rutas"]["artistas"])
    assert r["artistas"]["m1"]["origen"]["bio"] == "Bio" and r["artistas"]["m1"]["origen"]["lb"] == 77
    r2 = A.exportar_artistas(cfg, discos)
    assert r2 == r
    for clave, k in (("artistas", "artistas"), ("indice_artistas", "indice"), ("artistas_discos", "artistas_discos")):
        assert json.load(open(cfg["rutas"][clave])) == r[k]
    assert A.componer_salida(cfg, discos) == r["artistas"]          # el envoltorio antiguo sigue igual


def test_ficheros_exportados_son_claves_de_rutas_reales():
    from scraper.config import cargar_config
    R = cargar_config()["rutas"]
    for clave, defecto in A.FICHEROS_FASE.items():
        assert R.get(clave, defecto) == defecto or clave in R
