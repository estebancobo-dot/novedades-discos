"""N9.675: lo consultado a MusicBrainz va a git en ficheros de texto, uno por subida y solo con lo nuevo (cada subida del SQLite entero sumaba 27 MB al repositorio)."""
import json
import os

import pytest

from scraper import almacen, cache_almacen as C, pipeline
from tests.test_persistencia import _config_pruebas, _git, _repo

FICHAS = {f"rg:{i}": {"titulo": f"Disco {i} «ñ»\n\u2028", "etiquetas": ["folk"] * 40} for i in range(50)} | {"rg:nada": None}


@pytest.fixture(autouse=True)
def _cerrar():
    yield
    almacen.cerrar_todos()


def _almacen(carpeta, fichas=None):
    p = str(carpeta / "data/novedades.db")
    os.makedirs(carpeta / "data", exist_ok=True)
    a = almacen.compartido(p, autocheckpoint=False)
    a.comprimir_cache()
    if fichas:
        a.cache_poner_muchos(C.NS_MB, fichas)
    return p, a


def _trozos(p):
    return {os.path.basename(f): open(f, encoding="utf-8").read() for f in C._trozos(p)}


def test_en_otra_maquina_sale_lo_mismo_y_solo_se_escribe_lo_nuevo(tmp_path):
    p, a = _almacen(tmp_path / "a", FICHAS)
    assert C.partir(p) == 51 and C.partir(p) == 0
    uno = _trozos(p)
    a.cache_poner_muchos(C.NS_MB, {"rg:3": {"titulo": "cambiada"}, "rg:nueva": {"titulo": "N"}})      # sin pasar por `checkpoint`: aún está en el diario
    assert C.partir(p) == 2
    dos = _trozos(p)
    assert {k: dos[k] for k in uno} == uno and [json.loads(x)[0] for k in dos if k not in uno for x in dos[k].splitlines()] == ["rg:3", "rg:nueva"]
    otra = tmp_path / "b/data"
    os.makedirs(otra)
    os.symlink(tmp_path / "a/data/cache", otra / "cache")
    cfg = {"rutas": {"almacen": str(otra / "novedades.db"), "cache_musicbrainz": "no/existe.json"}}
    assert C.musicbrainz(cfg) == {**FICHAS, "rg:3": {"titulo": "cambiada"}, "rg:nueva": {"titulo": "N"}}
    assert C.montar(str(otra / "novedades.db")) == 0                                                      # ya los tiene: no los vuelve a leer


def test_la_ficha_mas_nueva_gana_y_nada_se_pierde_entre_dos_maquinas(tmp_path, monkeypatch):
    p, a = _almacen(tmp_path, {"rg:1": "vieja", "rg:2": "vieja"})
    C.partir(p)
    monkeypatch.setattr(almacen.time, "time", lambda: 4e9)
    a.cache_poner(C.NS_MB, "rg:1", "de aquí, más nueva")
    with open(os.path.join(C.carpeta_mb(p), "2099.jsonl"), "w", encoding="utf-8") as f:                    # lo que subió otra carga
        f.write('["rg:1",3000000000.0,"de la otra"]\n["rg:2",3000000000.0,"de la otra"]\n["rg:3",3000000000.0,"de la otra"]\n')
    assert C.partir(p) == 1
    assert a.cache_todo(C.NS_MB) == {"rg:1": "de aquí, más nueva", "rg:2": "de la otra", "rg:3": "de la otra"}


def test_al_llegar_al_tope_se_juntan_y_ninguno_pesa_demasiado(tmp_path):
    p, a = _almacen(tmp_path)
    for i in range(4):
        a.cache_poner(C.NS_MB, "rg:1", {"vez": i, "x": "x" * 300})
        a.cache_poner(C.NS_MB, f"rg:n{i}", {"x": "x" * 300})
        C.partir(p, max_ficheros=3)
    assert len(_trozos(p)) == 1 and sum(t.count("\n") for t in _trozos(p).values()) == 5                   # la ficha repetida, una vez
    a.cache_poner_muchos(C.NS_MB, {f"rg:m{i}": {"x": "x" * 300} for i in range(20)})
    assert C.partir(p, max_mb=0.002) == 20
    nuevos = sorted(_trozos(p).items())[1:]
    assert len(nuevos) == 4 and all(len(t) < 2700 for _, t in nuevos)


def test_un_trozo_cortado_para_la_carga(tmp_path):
    p, _ = _almacen(tmp_path, FICHAS)
    C.partir(p)
    f = C._trozos(p)[0]
    texto = open(f, encoding="utf-8").read()
    open(f, "w", encoding="utf-8").write(texto[:-20])
    with pytest.raises(ValueError):
        C.montar(p)


def test_a_datos_van_los_trozos_y_el_sqlite_sale(tmp_path, monkeypatch):
    repo, _ = _repo(tmp_path)
    cfg = _config_pruebas()
    monkeypatch.setattr(pipeline, "RAIZ", str(repo))
    monkeypatch.setattr("scraper.config.ruta", lambda r: str(repo / r))
    p, _ = _almacen(repo, FICHAS)
    almacen.checkpoint_todos()
    _git(repo, "add", "-A", "-f", "data/novedades.db")                                                    # como está hoy en la rama
    _git(repo, "commit", "-q", "-m", "antes")
    _git(repo, "push", "-q", "-u", "origin", "datos")
    cfg["persistencia"] = {**cfg["persistencia"], "fuera_de_git": [*(cfg["persistencia"].get("fuera_de_git") or []), "almacen"]}
    cfg["rutas"] = {**cfg["rutas"], "almacen": "data/novedades.db"}
    pipeline.git_guardar("Datos", config=cfg)
    en_datos = _git(repo, "ls-tree", "-r", "--name-only", "origin/datos").stdout.split()
    assert "data/novedades.db" not in en_datos and "data/novedades.db.trozos" not in en_datos and os.path.exists(p)
    assert len([x for x in en_datos if x.startswith("data/cache/musicbrainz/")]) == 1
