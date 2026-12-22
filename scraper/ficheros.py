"""Escribir un fichero sin dejarlo nunca a medias (N9.81-D-D.1.3): se escribe al lado y se cambia de nombre al terminar. Si el proceso se
corta, el fichero anterior queda intacto. Es la única forma de escribir datos o páginas en `scraper/` (lo comprueba tests/test_ficheros.py)."""
from __future__ import annotations

import contextlib
import os
import threading


@contextlib.contextmanager
def escribir(ruta: str, modo: str = "w", a_disco: bool = False, **kw):
    """`with escribir(p) as f:` en lugar de `with open(p, "w", encoding="utf-8") as f:`. `a_disco`: espera a que esté en el disco (fsync)."""
    ruta = os.fspath(ruta)
    if "b" not in modo:
        kw.setdefault("encoding", "utf-8")
    tmp = f"{ruta}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(tmp, modo, **kw) as f:
            yield f
            if a_disco:
                f.flush()
                os.fsync(f.fileno())
        os.replace(tmp, ruta)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.remove(tmp)
        raise
