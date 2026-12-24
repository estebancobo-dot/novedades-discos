"""N9.659, de una sola vez: las páginas guardadas hasta el 24-dic-2026 (tabla `cache` de almacen.db y, antes, un fichero por página) pasan al almacén de
requests-cache y lo viejo se quita. Sin esto, la primera carga volvería a pedirlo todo. Se borra este fichero cuando haya corrido una carga real."""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import sqlite3
import zlib
from collections.abc import Iterator
from contextlib import closing

from requests_cache import CachedRequest, CachedResponse

from .config import RAIZ, cargar_config
from .http import Navegador


def _viejas(carpeta: str) -> Iterator[tuple[str, dict]]:
    vistas, tabla = set(), os.path.join(carpeta, "almacen.db")
    if os.path.exists(tabla):
        with closing(sqlite3.connect(tabla)) as con:
            for k, v in con.execute("SELECT clave, valor FROM cache WHERE ns='http'"):
                vistas.add(k)
                yield k, json.loads(zlib.decompress(v) if isinstance(v, bytes) else v)
    for f in glob.iglob(os.path.join(glob.escape(carpeta), "*.json")):
        k = os.path.basename(f)[:-5]
        if len(k) == 40 and k not in vistas:
            try:
                with open(f, encoding="utf-8") as fh:
                    yield k, {"fecha": dt.datetime.fromtimestamp(os.path.getmtime(f), dt.timezone.utc).isoformat(), **json.load(fh)}
            except (ValueError, TypeError):
                continue                      # copia dañada: se vuelve a pedir


def importar(config: dict, raiz: str) -> int:
    carpeta, horas, n = os.path.join(raiz, config["rutas"]["cache_http"]), float(config["caducidad"]["http"]["horas"]), 0
    viejos = [f for f in glob.glob(os.path.join(glob.escape(carpeta), "*")) if os.path.basename(f).startswith("almacen.db") or f.endswith(".json")]
    if not viejos:
        return 0
    cache = Navegador(config, raiz).guardada.cache
    with cache.responses.bulk_commit():
        for k, d in _viejas(carpeta):
            fecha = dt.datetime.fromisoformat(d.get("fecha") or "2026-01-01").astimezone(dt.timezone.utc)
            cab = {"Content-Type": "text/plain; charset=utf-8", "ETag": d.get("etag"), "Last-Modified": d.get("last_modified")}
            r = CachedResponse(content=d["texto"].encode("utf-8", "replace"), encoding="utf-8", headers={c: v for c, v in cab.items() if v}, status_code=d["estado"],
                               url=d["url"], created_at=fecha, expires=fecha + dt.timedelta(hours=horas), request=CachedRequest(method="GET", url=d["url"]))
            cache.responses[k] = r
            n += 1
    if len(cache.responses) < n:
        raise RuntimeError(f"solo {len(cache.responses)} de {n} páginas guardadas pasaron al almacén nuevo: no se quita el viejo")
    for f in viejos:
        os.remove(f)
    print(f"{n} páginas guardadas pasan al almacén nuevo", flush=True)
    return n


if __name__ == "__main__":
    importar(cargar_config(), RAIZ)
