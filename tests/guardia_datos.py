"""N9.305: guardia de que ninguna prueba escribe en data/, site/ ni docs/ reales.
Foto (hash) de los ficheros versionados al empezar la sesión y comparación al acabar. Los ficheros no versionados se ignoran."""
from __future__ import annotations

import hashlib
import os
import subprocess

CARPETAS = ("data", "site", "docs")


def foto(raiz: str, carpetas=CARPETAS) -> dict[str, str]:
    """{ruta relativa: hash} de los ficheros versionados (git ls-files) de esas carpetas; vacío si no hay git."""
    try:
        r = subprocess.run(["git", "ls-files", "-z", "--", *carpetas], cwd=raiz, capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return {}
    res = {}
    for rel in filter(None, r.stdout.decode("utf-8", "replace").split("\0")):
        p = os.path.join(raiz, rel)
        try:
            with open(p, "rb") as f:
                res[rel] = hashlib.sha1(f.read()).hexdigest()
        except OSError:
            res[rel] = "<ausente>"
    return res


def diferencias(antes: dict[str, str], despues: dict[str, str]) -> list[str]:
    return sorted(k for k in antes if despues.get(k) != antes[k])
