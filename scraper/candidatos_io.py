"""N9.81-A12/A13: capa única de lectura y escritura de los candidatos.

`data/candidatos.json` llegó al 99,85 % del aviso de 50 MiB de GitHub. Ahora los candidatos se guardan partidos por mes de
publicación en la carpeta `data/candidatos/` (un fichero `AAAA-MM.json` por mes, `sin-fecha.json` para los que no tienen fecha).
La ruta que se configura sigue siendo `rutas.candidatos` (p. ej. `data/candidatos.json`): la carpeta es esa ruta sin `.json`.

- Lectura: si existe la carpeta se leen sus trozos (en orden); si no, se lee el fichero único antiguo (compatible hacia atrás).
- Escritura: atómica. Los trozos nuevos se escriben en una carpeta temporal y se cambian por la anterior con renombrados;
  un corte deja o la versión anterior o la nueva entera. Al terminar se borra el fichero único antiguo, si lo había.
Todos los módulos pasan por aquí; nadie abre `candidatos.json` directamente.
"""
import glob
import hashlib
import json
import os
import shutil
import time

SIN_FECHA = "sin-fecha"


def carpeta(p: str) -> str:
    """Carpeta de trozos de una ruta de candidatos (`data/candidatos.json` → `data/candidatos`)."""
    return p[:-5] if p.endswith(".json") else p + ".d"


def _vieja(ruta: str, seg: float = 120) -> bool:
    """Solo se toca lo que lleva un rato quieto (un proceso que escribe ahora mismo no debe perder su carpeta temporal)."""
    try:
        return time.time() - os.path.getmtime(ruta) > seg
    except OSError:
        return False


def recuperar(p: str) -> None:
    """Un corte (SIGTERM) entre los dos renombrados de `escribir` deja la carpeta sin su nombre y la anterior como `….viejo`:
    se devuelve la última versión completa. Las carpetas `….nuevo` huérfanas (escritura a medias) se borran."""
    d = carpeta(p)
    for huerfana in glob.glob(glob.escape(d) + ".*.nuevo"):
        if _vieja(huerfana):
            shutil.rmtree(huerfana, ignore_errors=True)
    viejas = sorted((v for v in glob.glob(glob.escape(d) + ".*.viejo") if _vieja(v)), key=os.path.getmtime)
    if viejas and not os.path.isdir(d):
        os.rename(viejas[-1], d)
        viejas = viejas[:-1]
    for v in viejas:
        shutil.rmtree(v, ignore_errors=True)


def _trozos(p: str) -> list:
    d = carpeta(p)
    recuperar(p)
    if not os.path.isdir(d):
        return []
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".json"))


def existe(p: str) -> bool:
    return bool(_trozos(p)) or os.path.exists(p)


def leer(p: str) -> list:
    """Lista de candidatos (trozos o fichero antiguo; el antiguo con forma {"discos": [...]} también se admite)."""
    trozos = _trozos(p)
    if trozos:
        out = []
        for t in trozos:
            with open(t, encoding="utf-8") as f:
                out.extend(json.load(f))
        return out
    with open(p, encoding="utf-8") as f:
        datos = json.load(f)
    return datos["discos"] if isinstance(datos, dict) else datos


def huella(p: str) -> bytes:
    """Resumen del contenido (para saber si cambió); vale igual con trozos o con el fichero antiguo; b'' si no existe."""
    h = hashlib.sha1()
    ficheros = _trozos(p) or ([p] if os.path.exists(p) else [])
    for t in ficheros:
        h.update(os.path.basename(t).encode())
        with open(t, "rb") as f:
            for bloque in iter(lambda: f.read(1 << 20), b""):
                h.update(bloque)
    return h.digest() if ficheros else b""


def _mes(d) -> str:
    f = str((d.get("fecha") if isinstance(d, dict) else "") or "")
    return f[:7] if len(f) >= 7 and f[4] == "-" and f[:4].isdigit() and f[5:7].isdigit() else SIN_FECHA


def escribir(p: str, discos, **kw) -> None:
    """Escribe todos los candidatos partidos por mes, de forma atómica. `kw` va a json.dump (indent, default…)."""
    kw.setdefault("ensure_ascii", False)
    grupos = {}
    for d in discos:
        grupos.setdefault(_mes(d), []).append(d)
    dest = carpeta(p)
    tmp, viejo = f"{dest}.{os.getpid()}.nuevo", f"{dest}.{os.getpid()}.viejo"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    try:
        for mes, lista in grupos.items():
            with open(os.path.join(tmp, f"{mes}.json"), "w", encoding="utf-8") as f:
                json.dump(lista, f, **kw)
        if os.path.isdir(dest):
            os.rename(dest, viejo)
        os.rename(tmp, dest)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.isdir(viejo) and not os.path.isdir(dest):
            os.rename(viejo, dest)
        raise
    shutil.rmtree(viejo, ignore_errors=True)
    if os.path.exists(p):           # el fichero único antiguo ya no manda
        os.remove(p)


def migrar(p: str) -> bool:
    """Si todavía existe el fichero único antiguo (cerca del límite de GitHub), lo parte en trozos ya (también en las paradas
    parciales, no solo al terminar `recoger`). Devuelve True si migró."""
    if not os.path.exists(p):
        return False
    discos = leer(p)
    escribir(p, discos, indent=1)
    return True
