"""N9.81-D-D.1.3: un corte a mitad de escritura no deja un fichero a medias, y nadie en `scraper/` escribe de otra forma."""
import ast
import glob
import os
import signal
import subprocess
import sys

import pytest

from scraper.config import RAIZ
from scraper.ficheros import escribir

# escriben en su propia carpeta o fichero temporal y lo cambian de nombre ellos (comprimen al vuelo)
PROPIO = {"scraper/ficheros.py", "scraper/volcado_mb.py", "scraper/candidatos_io.py"}


def test_un_fallo_a_mitad_deja_el_anterior(tmp_path, monkeypatch):
    p = tmp_path / "a.json"
    p.write_text("viejo")
    with pytest.raises(ValueError), escribir(p) as f:
        f.write("a medias")
        raise ValueError
    assert p.read_text() == "viejo" and os.listdir(tmp_path) == ["a.json"]
    a_disco = []
    monkeypatch.setattr("scraper.ficheros.os.fsync", lambda fd: a_disco.append(open(p).read()))
    with escribir(p, a_disco=True) as f:
        f.write("ñ")
    assert p.read_text(encoding="utf-8") == "ñ" and a_disco == ["viejo"]          # espera al disco antes de cambiar el nombre
    with escribir(tmp_path / "b.bin", "wb") as f:
        f.write(b"\x00")
    assert (tmp_path / "b.bin").read_bytes() == b"\x00"


def test_matar_el_proceso_a_mitad_deja_el_anterior(tmp_path):
    p = tmp_path / "a.json"
    p.write_text("viejo")
    codigo = f"import os, signal\nfrom scraper.ficheros import escribir\nwith escribir({str(p)!r}) as f:\n    f.write('x' * 10**6); f.flush()\n    os.kill(os.getpid(), signal.SIGKILL)"
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ)
    assert r.returncode == -signal.SIGKILL and p.read_text() == "viejo"


def test_nadie_escribe_un_fichero_directamente():
    mal = []
    for f in glob.glob(os.path.join(RAIZ, "scraper/**/*.py"), recursive=True):
        rel = os.path.relpath(f, RAIZ)
        if rel in PROPIO:
            continue
        for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
            if not isinstance(n, ast.Call):
                continue
            nombre = getattr(n.func, "id", getattr(n.func, "attr", ""))
            modo = next((a.value for a in [*n.args[1:2], *(k.value for k in n.keywords if k.arg == "mode")] if isinstance(a, ast.Constant)), "")
            if nombre == "dump" and getattr(n.func.value, "id", "") == "json":          # N9.680: la misma salida que `json.dumps`, pero sin el código en C: un tercio de lo que tardaba en montarse la web
                mal.append(f"{rel}:{n.lineno}: f.write(json.dumps(…))")
            if nombre in ("write_text", "write_bytes") or (nombre == "open" and isinstance(modo, str) and "w" in modo):
                mal.append(f"{rel}:{n.lineno}")
    assert mal == [], "usa scraper.ficheros.escribir"
