"""N7.2: scripts/subir.sh no sube nada si falla una prueba o el guardado."""
import os
import subprocess

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.parametrize("caso, sube", [("bien", True), ("prueba rota", False), ("commit rechazado", False)])
def test_solo_sube_si_todo_va_bien(tmp_path, caso, sube):
    """Repositorio de mentira con su remoto: el guion es el real; `python` contesta lo que diga el caso (antes el guion caía en su primera línea y la prueba pasaba siempre)."""
    copia, origen, bin_ = tmp_path / "copia", tmp_path / "origen", tmp_path / "bin"
    for d in (copia / "scripts", bin_):
        d.mkdir(parents=True)
    (copia / "scripts/subir.sh").write_text(open(os.path.join(RAIZ, "scripts/subir.sh"), encoding="utf-8").read(), encoding="utf-8")
    (bin_ / "python").write_text("#!/bin/sh\ncase \"$*\" in *pytest*) exit %d;; esac\n" % (caso == "prueba rota"))
    (bin_ / "python").chmod(0o755)
    env = {**os.environ, "RAMA": "rama", "PATH": f"{bin_}:{os.environ['PATH']}", **{f"GIT_{q}_{k}": "x@x" for q in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}}
    g = lambda *a: subprocess.run(["git", *a], cwd=copia, check=True, capture_output=True, text=True, env=env).stdout.strip()
    subprocess.run(["git", "init", "-q", "--bare", str(origen)], check=True)
    g("init", "-q", "-b", "rama"), g("remote", "add", "origin", str(origen)), g("add", "-A"), g("commit", "-qm", "uno"), g("push", "-q", "origin", "rama")
    if caso == "commit rechazado":
        (copia / ".git/hooks/pre-commit").write_text("#!/bin/sh\nexit 1\n")
        (copia / ".git/hooks/pre-commit").chmod(0o755)
    (copia / "nuevo.txt").write_text("x")
    r = subprocess.run(["bash", "scripts/subir.sh", "dos"], cwd=copia, capture_output=True, text=True, env=env)
    assert (r.returncode == 0, "Subido" in r.stdout) == (sube, sube), r.stderr
    assert (g("log", "-1", "--format=%s", "origin/rama") == "dos") is sube


def test_antes_de_subir_se_pasan_las_pruebas_de_los_modulos_cambiados():
    """26-dic: dos subidas seguidas en rojo en GitHub por una prueba que no se había pasado aquí."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("elige", os.path.join(RAIZ, "scripts/pruebas_de_lo_cambiado.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    pruebas = {"tests/test_a.py": "from scraper import disco, recoger\n", "tests/test_b.py": "    from scraper.recogida.disco import x\n", "tests/test_c.py": "# recoger\n",
               **{f"tests/test_u{n}.py": "from scraper.util import y\n" for n in range(m.TOPE + 1)}}
    assert m.elegir(["scraper/recoger.py", "docs/web.md"], pruebas) == ["tests/test_a.py"]
    assert m.elegir(["scraper/recogida/disco.py", "scraper/util.py", "tests/test_c.py"], pruebas) == ["tests/test_a.py", "tests/test_b.py", "tests/test_c.py"]
