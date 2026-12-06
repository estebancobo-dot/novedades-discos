"""N7.2: scripts/subir.sh no hace push si pytest falla."""
import os
import stat
import subprocess
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_subir_ejecuta_pytest_antes_de_hacer_push():
    txt = open(os.path.join(RAIZ, "scripts/subir.sh"), encoding="utf-8").read()
    assert "set -euo pipefail" in txt
    assert txt.index("python -m pytest") < txt.index("git push")
    assert os.stat(os.path.join(RAIZ, "scripts/subir.sh")).st_mode & stat.S_IXUSR


def test_subir_para_si_pytest_falla():
    """En un repositorio de mentira con una prueba rota, el script sale con error y no llega al push."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "scripts"))
        os.makedirs(os.path.join(d, "tests"))
        sh = open(os.path.join(RAIZ, "scripts/subir.sh"), encoding="utf-8").read()
        open(os.path.join(d, "scripts/subir.sh"), "w").write(sh)
        open(os.path.join(d, "tests/test_rota.py"), "w").write("def test_rota():\n    assert False\n")
        r = subprocess.run(["bash", "scripts/subir.sh"], cwd=d, capture_output=True, text=True)
        assert r.returncode != 0 and "Subido" not in r.stdout
