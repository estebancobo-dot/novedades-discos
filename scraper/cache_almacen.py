"""N9.102-P3: las cachés de HTTP y de MusicBrainz viven en el almacén SQLite (tabla `cache`) y no en 127.357 ficheros ni en un JSON
de 26 MB que se reescribía entero cada 2 minutos.

- `data/config.yaml → almacen`: interruptor (`activo`) y qué cachés pasan (`caches: [http, musicbrainz]`).
- `rutas.almacen` (data/novedades.db): MusicBrainz y, más adelante, el resto de datos. `rutas.almacen_http` (por defecto
  `<cache_http>/almacen.db`): las páginas, aparte porque son GB y no van a git (viajan en la caché de Actions).
- Caducidad: una sola regla por servicio en `caducidad:` del config (`almacen.regla`).
- Migración: la primera vez que se abre, lo que haya en la caché antigua (JSON / un fichero por página) se importa y se
  deja de leer. El JSON de MusicBrainz se borra al abrir de nuevo, si todas sus entradas están en el almacén (N9.102-1h). Las páginas se importan una a una, al pedirlas (lazy); `importar_http` las pasa todas.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys

from . import almacen
from .config import cargar_config, ruta

NS_HTTP = "http"
NS_MB = "musicbrainz"


def clave_http(url: str) -> str:
    return hashlib.sha1(url.encode()).hexdigest()


def ruta_http(config: dict, raiz: str) -> str | None:
    """Fichero del almacén de páginas, o None si está apagado."""
    if not almacen.activo(config, "http"):
        return None
    r = config["rutas"]
    return os.path.join(raiz, r.get("almacen_http") or os.path.join(r["cache_http"], "almacen.db"))


def ruta_mb(config: dict, raiz: str) -> str | None:
    if not almacen.activo(config, "musicbrainz"):
        return None
    return os.path.join(raiz, (config.get("rutas") or {}).get("almacen") or "data/novedades.db")


def abrir_mb(path: str, ruta_json: str | None):
    """Almacén de MusicBrainz, con la caché antigua importada una vez (`INSERT OR IGNORE`: nunca pisa lo que ya está)."""
    a = almacen.compartido(path, autocheckpoint=False)
    if a.meta("migrado_musicbrainz") is None:
        n = 0
        if ruta_json and os.path.exists(ruta_json):
            with open(ruta_json, encoding="utf-8") as f:
                n = a.cache_poner_muchos(NS_MB, json.load(f), ignorar_existentes=True)
        a.meta("migrado_musicbrainz", f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} · {n} entradas")
    elif ruta_json:
        _quitar_json_importado(a, ruta_json)
    a.comprimir_cache()
    return a


def _quitar_json_importado(a, ruta_json: str) -> bool:
    """N9.102-1h: 26 MB repetidos en cada copia de la rama `datos`. Se borra solo si el almacén tiene todas sus entradas."""
    try:
        with open(ruta_json, encoding="utf-8") as f:
            claves = set(json.load(f))
    except (OSError, ValueError):
        return False
    if not claves or claves - set(a.cache_todo(NS_MB)):
        return False
    os.remove(ruta_json)
    print(f"Caché antigua de MusicBrainz: sus {len(claves)} entradas están en el almacén; se quita {os.path.basename(ruta_json)}.")
    return True


def musicbrainz(config: dict) -> dict:
    """Toda la caché de MusicBrainz (para quien solo la lee: radar, etiquetas extra). Del almacén si está activo; si no, del JSON."""
    p_json = ruta(config["rutas"]["cache_musicbrainz"])
    p_db = ruta_mb(config, _raiz())
    if p_db and os.path.exists(p_db):
        a = almacen.compartido(p_db, autocheckpoint=False)
        if a.cache_contar(NS_MB):
            return a.cache_todo(NS_MB)
    if os.path.exists(p_json):
        with open(p_json, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _raiz() -> str:
    from .config import RAIZ
    return RAIZ


def registro_guardado(nav, url: str) -> dict | None:
    """La respuesta guardada de una petición anterior (sin mirar su edad), con el almacén o con ficheros según el `nav`."""
    f = getattr(nav, "registro_guardado", None)
    if f:
        return f(url)
    ruta_cache = getattr(nav, "_ruta_cache", None)      # navegadores de prueba con solo la copia en fichero
    p = ruta_cache(url) if ruta_cache else None
    if not p or not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (ValueError, OSError):
        return None


def importar_http(directorio: str, path_db: str, lote: int = 2000) -> int:
    """Pasa TODAS las páginas guardadas como fichero al almacén (opcional: Navegador ya las importa al pedirlas). Devuelve cuántas."""
    a = almacen.compartido(path_db)
    n, buf = 0, []
    for nombre in os.listdir(directorio):
        if not nombre.endswith(".json") or len(nombre) != 45:
            continue
        p = os.path.join(directorio, nombre)
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (ValueError, OSError):
            continue
        if "fecha" not in d:
            d["fecha"] = dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc).isoformat(timespec="seconds")
        buf.append((nombre[:-5], d))
        if len(buf) >= lote:
            n += a.cache_poner_muchos(NS_HTTP, buf, ignorar_existentes=True)
            buf = []
    if buf:
        n += a.cache_poner_muchos(NS_HTTP, buf, ignorar_existentes=True)
    return n


if __name__ == "__main__":
    cfg = cargar_config()
    if sys.argv[1:2] == ["importar-http"]:
        p = ruta_http(cfg, _raiz()) or ""
        print(importar_http(os.path.join(_raiz(), cfg["rutas"]["cache_http"]), p), "páginas importadas a", p)
        almacen.cerrar_todos()
    else:
        print("uso: python -m scraper.cache_almacen importar-http")
