"""N9.106-A11: tope de gasto. Ningún workflow activa el exceso de caché ni el almacenamiento de pago de Actions (solo lectura de .github/workflows)."""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FLUJOS = sorted((RAIZ / ".github/workflows").glob("*.yml"))
# Endpoints y ajustes de GitHub que suben el límite de caché (más de 10 GB de la cuota gratuita) o activan gasto: prohibidos en CI.
PROHIBIDO = re.compile(
    r"actions/cache/(?:storage-limit|retention-limit|usage-policy)"       # API de política de caché del repositorio/organización
    r"|max[_-]?cache[_-]?size|cache[_-]?storage[_-]?limit|cache[_-]?size[_-]?limit"
    r"|actions/billing|spending[_-]?limit|budgets?\b"
    r"|runs-on:\s*\S*(?:larger|[0-9]+-core|gpu)"                           # runners de pago
    r"|-X\s*(?:PUT|PATCH|POST)\s+\S*actions/cache", re.I)


def _sin_comentarios(texto: str):
    for n, linea in enumerate(texto.splitlines(), 1):
        yield n, re.sub(r"(^|\s)#.*$", "", linea)


def test_hay_workflows_que_revisar():
    assert FLUJOS, "no se encontraron workflows"


def test_ningun_workflow_activa_exceso_de_cache_ni_gasto():
    malas = []
    for p in FLUJOS:
        for n, linea in _sin_comentarios(p.read_text(encoding="utf-8")):
            if PROHIBIDO.search(linea):
                malas.append(f"{p.name}:{n}: {linea.strip()[:100]}")
    assert not malas, "tope de gasto roto:\n" + "\n".join(malas)


def test_runners_estandar():
    for p in FLUJOS:
        for m in re.finditer(r"runs-on:\s*(\S+)", p.read_text(encoding="utf-8")):
            assert m.group(1).startswith("ubuntu-"), f"{p.name}: runner no estándar {m.group(1)}"


def test_la_regla_esta_escrita():
    s = (RAIZ / "docs/arquitectura.md").read_text(encoding="utf-8")
    assert "Tope de gasto cero" in s and "tests/test_tope_gasto.py" in s


def test_el_detector_detecta():
    assert PROHIBIDO.search("gh api -X PUT repos/o/r/actions/cache/storage-limit")
    assert not PROHIBIDO.search("uses: actions/cache/restore@v4")
