"""N9.487: ningún fichero de `datos` llega al límite de GitHub (100 MB por fichero; si uno se pasa, rechaza la subida entera)."""
import json
import sqlite3

from scraper import almacen, cache_almacen, pipeline
from scraper.http import guardar_lineas
from tests.test_persistencia import _config_pruebas, _escribir, _git, _repo


def _entradas(n, desde=0):
    return {f"rg:{i}": {"id": f"{i:036d}", "titulo": f"Disco {i} ñ", "enlaces": {"spotify": "https://open.spotify.com/artist/x", "deezer": "https://www.deezer.com/artist/y"} , "etiquetas": ["indie rock", "folk"] * 3}
            for i in range(desde, desde + n)}


def test_la_cache_de_musicbrainz_se_comprime_sin_cambiar_nada(tmp_path):
    db = str(tmp_path / "n.db")
    a = almacen.Almacen(db)
    a.cache_poner_muchos("musicbrainz", {**_entradas(3000), "corta": None})
    a.meta("migrado_musicbrainz", "ya")
    a.checkpoint()
    antes, huella = (tmp_path / "n.db").stat().st_size, almacen.huella_tablas(a)
    a.cerrar()
    try:
        b = cache_almacen.abrir_mb(db, None)                       # la primera apertura con este código comprime lo que hay
        b.cache_poner_muchos("musicbrainz", _entradas(10, 3000))   # y lo nuevo ya entra comprimido
        b.checkpoint()
        assert (tmp_path / "n.db").stat().st_size < antes * 0.7
        assert b.cache_todo("musicbrainz") == {**_entradas(3010), "corta": None}
        assert b.cache_leer("musicbrainz", "rg:3005") == _entradas(1, 3005)["rg:3005"]
        for i in range(3000, 3010):
            b.cache_borrar("musicbrainz", f"rg:{i}")
        assert almacen.huella_tablas(b) == huella
        assert b.comprimir_cache() == 0                            # solo una vez
    finally:
        almacen.cerrar_todos()
    tipos = {t for (t,) in sqlite3.connect(db).execute("SELECT DISTINCT typeof(valor) FROM cache")}
    assert tipos == {"blob", "text"}                               # lo corto se queda como texto


def test_un_fichero_enorme_no_impide_guardar_lo_demas(tmp_path, monkeypatch, capsys):
    repo, _ = _repo(tmp_path)
    monkeypatch.setattr(pipeline, "RAIZ", str(repo))
    _escribir(repo, "data/discos.json", "version buena")
    _git(repo, "add", "-A", "-f", ".")
    _git(repo, "commit", "-q", "-m", "antes")
    _git(repo, "push", "-q", "-u", "origin", "datos")
    cfg = _config_pruebas()
    cfg["persistencia"] = {**cfg["persistencia"], "git_max_mb": 0.01}
    _escribir(repo, "data/discos.json", "x" * 20_000)
    _escribir(repo, "data/artistas.json", "{}")
    pipeline.git_guardar("Datos", config=cfg)
    assert _git(repo, "show", "origin/datos:data/artistas.json").stdout == "{}"
    assert _git(repo, "show", "origin/datos:data/discos.json").stdout == "version buena"
    assert "::error" in capsys.readouterr().out
    assert len((repo / "data/discos.json").read_text()) == 20_000     # en disco no se toca


def test_una_linea_por_disco(tmp_path):
    filas = [{"a": "ñ", "b": [1, 2]}, {"a": "x\ny"}]
    for f in (filas, []):
        guardar_lineas(str(tmp_path / "d.json"), f)
        assert json.loads((tmp_path / "d.json").read_text(encoding="utf-8")) == f
    guardar_lineas(str(tmp_path / "d.json"), filas)
    assert len((tmp_path / "d.json").read_text(encoding="utf-8").splitlines()) == 4
