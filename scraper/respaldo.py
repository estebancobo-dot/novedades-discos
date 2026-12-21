"""N9.326: respaldo del almacén. Copia consistente (`VACUUM INTO`) comprimida en `.db.zst` y subida a una Release de GitHub con rotación.

Reglas: el `.db` nunca va a git; cada subida usa un nombre NUEVO (con fecha), nunca se pisa un asset (nada de `--clobber`);
solo se borran los antiguos DESPUÉS de comprobar que el nuevo está en la Release y siempre quedan los últimos `conservar`.
Si la subida falla, no se borra nada. Los ajustes están en `data/config.yaml` (`respaldo:`). Sin red en las pruebas: `gh` se inyecta."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from typing import Callable

import zstandard

from scraper import almacen
from scraper.config import cargar_config

_CFG = {"tag": "almacen-respaldo", "prefijo": "almacen", "conservar": 3, "nivel_zstd": 10}


def ajustes(config: dict | None = None) -> dict:
    c = dict(_CFG)
    c.update((config if config is not None else cargar_config()).get("respaldo") or {})
    return c


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _comprimir(origen: str, destino: str, nivel: int) -> None:
    with open(origen, "rb") as i, open(destino + ".tmp", "wb") as o:
        zstandard.ZstdCompressor(level=nivel, threads=-1).copy_stream(i, o)
    os.replace(destino + ".tmp", destino)


def crear(path_almacen: str, carpeta: str, config: dict | None = None, ahora: float | None = None) -> tuple[str, str]:
    """Snapshot comprimido del almacén en `carpeta`. Devuelve (`<prefijo>-<fecha>.db.zst`, `<prefijo>-<fecha>.json`).
    El JSON lleva la huella de las tablas (para comprobar la restauración) y el sha256 del `.db`."""
    cfg = ajustes(config)
    sello = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(ahora if ahora is not None else time.time()))
    base = os.path.join(carpeta, f"{cfg['prefijo']}-{sello}")
    os.makedirs(carpeta, exist_ok=True)
    with almacen.abrir(path_almacen, crear=False) as a:
        snap = base + ".db"
        almacen.instantanea(a, snap)          # VACUUM INTO + integrity_check
    try:
        with almacen.abrir(snap, crear=False) as s:
            meta = {"huella": almacen.huella_tablas(s), "sha256_db": _sha256(snap), "esquema": s.version, "creado": sello}
        _comprimir(snap, base + ".db.zst", int(cfg["nivel_zstd"]))
    finally:
        os.remove(snap)
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(meta, f)
    return base + ".db.zst", base + ".json"


def restaurar(zst: str, meta: str, destino: str) -> str:
    """Descomprime un snapshot en `destino`, comprueba integridad y que la huella coincide con la guardada. Si algo falla, no deja fichero."""
    m = json.load(open(meta, encoding="utf-8"))
    tmp = destino + ".tmp"
    os.makedirs(os.path.dirname(os.path.abspath(destino)), exist_ok=True)
    try:
        with open(zst, "rb") as i, open(tmp, "wb") as o:
            zstandard.ZstdDecompressor().copy_stream(i, o)
        if _sha256(tmp) != m["sha256_db"]:
            raise almacen.IntegridadFallida(f"{zst}: el contenido no coincide con el sha256 guardado")
        almacen.verificar_descarga(tmp)
        with almacen.abrir(tmp, crear=False) as a:
            if almacen.huella_tablas(a) != m["huella"]:
                raise almacen.IntegridadFallida(f"{zst}: la huella de las tablas no coincide")
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    os.replace(tmp, destino)
    return destino


# ---------------------------------------------------------------- GitHub Release
def _gh(args: list[str]) -> tuple[int, str]:
    p = subprocess.run(["gh", *args], capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def _assets(tag: str, gh: Callable) -> list[str]:
    rc, out = gh(["release", "view", tag, "--json", "assets", "--jq", ".assets[].name"])
    return [x for x in out.split("\n") if x.strip()] if rc == 0 else []


def _existe(tag: str, gh: Callable) -> bool:
    return gh(["release", "view", tag])[0] == 0


def _a_borrar(nombres: list[str], prefijo: str, conservar: int) -> list[str]:
    """Assets de snapshots más antiguos que los últimos `conservar` (por nombre = por fecha). Cada snapshot es un par `.db.zst` + `.json`."""
    pat = re.compile(rf"^({re.escape(prefijo)}-\d{{8}}T\d{{6}}Z)\.(db\.zst|json)$")
    pasos = sorted({m.group(1) for n in nombres if (m := pat.match(n))})
    viejos = set(pasos[:-conservar]) if conservar > 0 else set(pasos)
    return [n for n in nombres if (m := pat.match(n)) and m.group(1) in viejos]


def subir(zst: str, meta: str, config: dict | None = None, gh: Callable = _gh) -> list[str]:
    """Sube el par a la Release SIN pisar nada y, solo si el nuevo ya está en ella, borra los que sobren. Devuelve los borrados.
    Lanza RuntimeError si la subida falla (y entonces no se ha borrado nada)."""
    cfg = ajustes(config)
    tag = cfg["tag"]
    if not _existe(tag, gh):
        rc, out = gh(["release", "create", tag, "--title", "Respaldo del almacén", "--notes", "Snapshots .db.zst (N9.326). No borrar a mano."])
        if rc != 0 and not _existe(tag, gh):      # carrera con otro proceso: vale si ya existe
            raise RuntimeError(f"no se pudo crear la Release {tag}: {out.strip()[:300]}")
    rc, out = gh(["release", "upload", tag, zst, meta])      # sin --clobber: si el nombre existe, falla y no se toca lo anterior
    if rc != 0:
        raise RuntimeError(f"fallo al subir el respaldo: {out.strip()[:300]}")
    presentes = _assets(tag, gh)
    nuevos = {os.path.basename(zst), os.path.basename(meta)}
    if not nuevos <= set(presentes):
        raise RuntimeError("el respaldo nuevo no aparece en la Release tras subirlo; no se borra nada")
    borrados = []
    for n in _a_borrar(presentes, cfg["prefijo"], int(cfg["conservar"])):
        if gh(["release", "delete-asset", tag, n, "--yes"])[0] == 0:
            borrados.append(n)
    return borrados


def bajar_ultimo(destino_carpeta: str, config: dict | None = None, gh: Callable = _gh) -> tuple[str, str]:
    """Baja el snapshot más reciente de la Release. Devuelve (zst, json)."""
    cfg = ajustes(config)
    pat = re.compile(rf"^{re.escape(cfg['prefijo'])}-\d{{8}}T\d{{6}}Z\.db\.zst$")
    zsts = sorted(n for n in _assets(cfg["tag"], gh) if pat.match(n))
    if not zsts:
        raise RuntimeError(f"no hay respaldos en la Release {cfg['tag']}")
    ult = zsts[-1]
    os.makedirs(destino_carpeta, exist_ok=True)
    rc, out = gh(["release", "download", cfg["tag"], "-p", ult, "-p", ult[:-len(".db.zst")] + ".json", "-D", destino_carpeta, "--clobber"])
    if rc != 0:
        raise RuntimeError(f"fallo al bajar {ult}: {out.strip()[:300]}")
    return os.path.join(destino_carpeta, ult), os.path.join(destino_carpeta, ult[:-len(".db.zst")] + ".json")


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Respaldo del almacén (N9.326)")
    ap.add_argument("accion", choices=["subir", "restaurar"])
    ap.add_argument("--almacen", help="fichero .db (por defecto rutas.almacen_datos de la config)")
    a = ap.parse_args(argv)
    cfg = cargar_config()
    from scraper.config import ruta
    path = a.almacen or ruta((cfg.get("rutas") or {}).get("almacen_datos") or "data/almacen_datos.db")
    with tempfile.TemporaryDirectory() as t:
        if a.accion == "subir":
            z, m = crear(path, t, cfg)
            print("subidos; borrados:", subir(z, m, cfg) or "ninguno")
        else:
            z, m = bajar_ultimo(t, cfg)
            print("restaurado en", restaurar(z, m, path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
