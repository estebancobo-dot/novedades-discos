"""N9.305: la guardia detecta que una prueba escribe en data/ (sin ella la prueba pasaría sin avisar)."""
import subprocess

import guardia_datos as g


def _repo(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "a.json").write_text("{}", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    return tmp_path


def test_sin_guardia_pasa_y_con_guardia_falla(tmp_path):
    raiz = _repo(tmp_path)
    antes = g.foto(str(raiz))
    (raiz / "data" / "a.json").write_text('{"escrito": "por una prueba"}', encoding="utf-8")   # la «prueba» que ensucia
    assert (raiz / "data" / "a.json").exists()                       # sin guardia: nada falla
    assert g.diferencias(antes, g.foto(str(raiz))) == ["data/a.json"]  # con guardia: se detecta


def test_ficheros_no_versionados_se_toleran(tmp_path):
    raiz = _repo(tmp_path)
    antes = g.foto(str(raiz))
    (raiz / "data" / "nuevo.json").write_text("{}", encoding="utf-8")
    assert g.diferencias(antes, g.foto(str(raiz))) == []


def test_la_red_esta_bloqueada_por_defecto():
    import socket
    import pytest
    with pytest.raises(Exception):
        socket.create_connection(("example.com", 80), timeout=1)
