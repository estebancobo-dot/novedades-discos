"""Une main en la rama de trabajo sin intervención:  python -m scraper.unir_main

Los datos generados (data/, site/data, rss, calendarios, docs de estado y validación) los escriben las ejecuciones de
GitHub tanto en main (semanal) como en la rama (recogida completa): al unir chocan siempre. Para esos archivos gana la
rama (acaba de recoger toda la ventana; lo que solo viera main vuelve en la siguiente recogida semanal). Un conflicto en
cualquier otro archivo (código, configuración, requisitos) NO se resuelve solo: sale con error y lo resuelve una sesión.
Los patrones están en data/config.yaml → publicacion.datos_de_la_rama."""
from __future__ import annotations

import fnmatch
import subprocess
import sys

from .config import cargar_config


def clasificar_conflictos(archivos: list[str], patrones: list[str]) -> tuple[list[str], list[str]]:
    """(resolubles con la versión de la rama, conflictos reales)."""
    sol = [f for f in archivos if any(fnmatch.fnmatch(f, p) for p in patrones)]
    return sol, [f for f in archivos if f not in sol]


def git(*a: str, ok: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], capture_output=True, text=True, check=not ok)


def resolver_union_en_curso() -> bool:
    """Tras un `git merge`/`git pull` con conflictos: los de datos generados se resuelven con la versión propia y se
    termina la unión; si hay alguno que no es de datos, se aborta la unión y devuelve False."""
    patrones = (cargar_config().get("publicacion") or {}).get("datos_de_la_rama") or []
    conflictos = [f for f in git("diff", "--name-only", "--diff-filter=U", ok=True).stdout.split() if f]
    if not conflictos:
        return True
    sol, reales = clasificar_conflictos(conflictos, patrones)
    if reales:
        git("merge", "--abort", ok=True)
        return False
    for f in sol:
        git("checkout", "--ours", "--", f, ok=True)
        git("add", "--", f, ok=True)
    git("commit", "-q", "--no-edit", ok=True)
    return True


def main() -> int:
    patrones = (cargar_config().get("publicacion") or {}).get("datos_de_la_rama") or []
    r = git("merge", "origin/main", "--no-edit", ok=True)
    print(r.stdout.strip())
    if r.returncode == 0:
        return 0
    conflictos = [f for f in git("diff", "--name-only", "--diff-filter=U").stdout.split() if f]
    sol, reales = clasificar_conflictos(conflictos, patrones)
    if reales:
        print("Conflictos que no son de datos generados (hay que resolverlos a mano):", *reales, sep="\n  ")
        git("merge", "--abort", ok=True)
        return 1
    for f in sol:
        git("checkout", "--ours", "--", f)
        git("add", "--", f)
    git("commit", "-q", "--no-edit")
    print(f"Unida main: {len(sol)} archivos de datos generados con la versión de la rama.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
