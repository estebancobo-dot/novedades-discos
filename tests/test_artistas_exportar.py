"""N9.103-5.13: una sola función de exportación de artistas y código muerto marcado (no borrado)."""
import glob
import importlib
import json
import os
import re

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


def test_codigo_muerto_sigue_muerto_y_existe():
    """Cada entrada existe y ningún camino de producción (scraper/) la usa: si alguien la usa, se saca de CODIGO_MUERTO."""
    for ref, motivo in A.CODIGO_MUERTO.items():
        modulo, nombre = ref.rsplit(".", 1)
        assert hasattr(importlib.import_module(modulo), nombre) and motivo
        usos = 0
        for f in glob.glob(os.path.join(RAIZ, "scraper", "**", "*.py"), recursive=True):
            for linea in open(f, encoding="utf-8"):
                if re.search(rf"\b{nombre}\b", linea) and not re.match(rf"\s*def {nombre}\b", linea) and f'"{ref}"' not in linea:
                    usos += 1
        assert usos == 0, f"{ref} ya se usa en producción: sácalo de CODIGO_MUERTO"
