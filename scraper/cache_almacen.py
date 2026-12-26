"""N9.102-P3: la caché de MusicBrainz vive en el almacén SQLite (tabla `cache` de `rutas.almacen`) y no en un JSON de 26 MB que se reescribía entero cada
2 minutos. Las páginas web las guarda requests-cache (http.py). La primera vez que se abre se importa el JSON; se borra al abrir de nuevo, si todas sus
entradas están en el almacén (N9.102-1h)."""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import sqlite3

from . import almacen
from .config import ruta

NS_MB = "musicbrainz"


def ruta_mb(config: dict, raiz: str) -> str | None:
    if not almacen.activo(config, "musicbrainz"):
        return None
    return os.path.join(raiz, (config.get("rutas") or {}).get("almacen") or "data/novedades.db")


# A git no va el SQLite, sino sus filas en ficheros de texto (N9.675): cada subida escribe uno nuevo solo con lo que ha cambiado y los anteriores no se tocan.
# El repositorio pesaba 2,1 GB porque GitHub se guardaba el SQLite entero (44 MB) en cada una de sus 90 versiones.
def carpeta_mb(path: str) -> str:
    """Carpeta de los trozos de un almacén (`data/novedades.db` → `data/cache/musicbrainz`)."""
    return os.path.join(os.path.dirname(os.path.abspath(path)), "cache", NS_MB)


def _trozos(path: str) -> list[str]:
    return sorted(glob.glob(os.path.join(carpeta_mb(path), "*.jsonl")))


def _firma(path: str) -> str:
    return almacen._dumps([(os.path.basename(f), (e := os.stat(f)).st_size, e.st_mtime_ns) for f in _trozos(path)])


def _lineas(ficheros: list[str]):
    """(clave, cuándo, valor) de cada línea. Una que no se lee para la carga: seguir sin ella sería volver a preguntar miles de discos sin que nadie lo viera."""
    for p in ficheros:
        with open(p, encoding="utf-8") as f:
            for linea in f:
                yield json.loads(linea)


def partir(path: str, max_mb: float = 20, max_ficheros: int = 200) -> int:
    """Escribe en un trozo nuevo las fichas que aún no están en los trozos, o que han cambiado, y devuelve cuántas. Lo llama el orquestador antes de subir, con
    la fase en marcha: lee por su propia conexión, que ve también lo que está en el diario (-wal). Pasados `max_ficheros`, los junta."""
    if not os.path.exists(path):
        return 0
    montar(path)                          # si los trozos traen algo que este almacén no tiene, entra antes
    viejos = _trozos(path)
    guardado: dict[str, float] = {}
    if len(viejos) < max_ficheros:
        for k, creado, _ in _lineas(viejos):
            guardado[k] = max(creado, guardado.get(k, 0))
    c = sqlite3.connect(path, timeout=30)
    try:
        nuevas = [f"[{almacen._dumps(k)},{creado:.3f},{almacen._valor(v)}]\n" for k, v, creado in
                  c.execute("SELECT clave, valor, creado FROM cache WHERE ns=? ORDER BY creado, clave", (NS_MB,)) if round(creado, 3) > guardado.get(k, 0)]
    finally:
        c.close()
    if not nuevas:
        return 0
    os.makedirs(carpeta_mb(path), exist_ok=True)
    nombre, partes, peso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%S.%f"), [[]], 0
    for x in nuevas:
        if peso > max_mb * 1e6:
            partes.append([])
            peso = 0
        partes[-1].append(x)
        peso += len(x.encode())
    for n, parte in enumerate(partes):
        almacen._escribir_atomico(os.path.join(carpeta_mb(path), f"{nombre}-{n:02d}.jsonl"), "".join(parte))
    if len(viejos) >= max_ficheros:
        for f in viejos:                  # ya están enteros en los nuevos
            os.remove(f)
    almacen._escribir_atomico(path + ".trozos", _firma(path))
    return len(nuevas)


def montar(path: str) -> int:
    """Mete en el almacén lo que traen los trozos, si no son los que ya tiene (máquina nueva, o datos recién bajados). De cada ficha queda la más nueva."""
    ficheros = _trozos(path)
    if not ficheros:
        return 0
    try:
        with open(path + ".trozos", encoding="utf-8") as f:
            if os.path.exists(path) and f.read() == _firma(path):
                return 0
    except OSError:
        pass
    a = almacen.compartido(path, autocheckpoint=False)
    a.comprimir_cache()
    filas = [(NS_MB, k, a._empaquetar(almacen._dumps(v)), creado) for k, creado, v in _lineas(ficheros)]
    with a._tx():
        a.c.executemany("INSERT INTO cache VALUES (?,?,?,?,NULL) ON CONFLICT(ns, clave) DO UPDATE SET valor=excluded.valor, creado=excluded.creado "
                        "WHERE excluded.creado > cache.creado", filas)
    if a.meta("migrado_musicbrainz") is None:
        a.meta("migrado_musicbrainz", f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} · {len(filas)} entradas, de sus trozos")
    almacen._escribir_atomico(path + ".trozos", _firma(path))
    return len(filas)


def abrir_mb(path: str, ruta_json: str | None):
    """Almacén de MusicBrainz, con la caché antigua importada una vez (`INSERT OR IGNORE`: nunca pisa lo que ya está)."""
    montar(path)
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
    if p_db and (montar(p_db) or os.path.exists(p_db)):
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
