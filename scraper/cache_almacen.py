"""N9.102-P3: la caché de MusicBrainz vive en el almacén SQLite (tabla `cache` de `rutas.almacen`) y no en un JSON de 26 MB que se reescribía entero cada
2 minutos. Las páginas web las guarda requests-cache (http.py). La primera vez que se abre se importa el JSON; se borra al abrir de nuevo, si todas sus
entradas están en el almacén (N9.102-1h)."""
from __future__ import annotations

import datetime as dt
import json
import os

from . import almacen
from .config import ruta

NS_MB = "musicbrainz"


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
