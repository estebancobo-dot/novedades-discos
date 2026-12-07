"""N1.1: la rama `datos` (7-dic-2026). Guarda lo que escribe la máquina (data/*.json, site/data, site/img, …) para que una
carga larga de datos y un cambio de la web no se estorben: el código vive en `main` y los datos en `datos`.

    python -m scraper.ramas          # comprueba que `datos` existe y tiene site/data y data/*.json
"""
from __future__ import annotations

import re
import subprocess
import sys

from .config import RAIZ

RAMA_DATOS = "datos"


def _git(*args: str) -> str | None:
    r = subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def ficheros_de_datos(rama: str = RAMA_DATOS) -> list[str] | None:
    """Rutas de la rama `datos` (la local o la remota); None si no existe o no está descargada."""
    for ref in (f"origin/{rama}", rama):
        salida = _git("ls-tree", "-r", "--name-only", ref)
        if salida is not None:
            return salida.split("\n")
    return None


def problemas_de_datos(rutas: list[str] | None) -> list[str]:
    if rutas is None:
        return ["la rama `datos` no existe (o no está descargada)"]
    p = []
    if not any(r.startswith("site/data/") for r in rutas):
        p.append("`datos` no tiene site/data")
    if not any(re.fullmatch(r"data/[^/]+\.json", r) for r in rutas):
        p.append("`datos` no tiene data/*.json")
    return p


def main() -> int:
    p = problemas_de_datos(ficheros_de_datos())
    print("rama datos: " + ("correcta" if not p else "; ".join(p)))
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
