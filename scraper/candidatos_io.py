"""N9.81-A12/A13: capa única de lectura y escritura de los candidatos y, desde N9.658, de los discos (`data/discos/AAAA-MM.jsonl`): discos.json
pesaba 64 MB con dos años y GitHub no admite ficheros de más de 100; por meses, otro año son doce ficheros más y los demás no cambian.

`data/candidatos.json` llegó al 99,85 % del aviso de 50 MiB de GitHub. Ahora los candidatos se guardan partidos por mes de
publicación en la carpeta `data/candidatos/` (un fichero `AAAA-MM.json` por mes, `sin-fecha.json` para los que no tienen fecha).
La ruta que se configura sigue siendo `rutas.candidatos` (p. ej. `data/candidatos.json`): la carpeta es esa ruta sin `.json`.
N9.675 (26-dic): cada trozo es `AAAA-MM.jsonl`, un disco por línea y SIN comprimir. Comprimido (`.jsonl.gz`, del 13 al 26-dic), git no puede guardar solo lo que
cambia entre dos versiones y las guardaba enteras: dos tercios de los 430 MB que creció el repositorio en dos días. Medido con las mismas 60 versiones de tres meses: 48 MB → 7.
Se siguen leyendo los formatos de antes (`.json`, `.jsonl.gz` y el fichero único); si un mes está en varios, manda el más nuevo.

- Lectura: si existe la carpeta se leen sus trozos (en orden); si no, se lee el fichero único antiguo (compatible hacia atrás).
- Escritura: atómica. Los trozos nuevos se escriben en una carpeta temporal y se cambian por la anterior con renombrados;
  un corte deja o la versión anterior o la nueva entera. Al terminar se borra el fichero único antiguo, si lo había.
Todos los módulos pasan por aquí; nadie abre `candidatos.json` directamente.
"""
import contextlib
import glob
import gzip
import hashlib
import json
import os
import shutil
import time

from . import fotos
from .tablas import Tablas

SIN_FECHA = "sin-fecha"
EXT_NUEVA = ".jsonl"
EXTENSIONES = (".json", ".jsonl.gz", EXT_NUEVA)      # de más vieja a más nueva


def carpeta(p: str) -> str:
    """Carpeta de trozos de una ruta de candidatos (`data/candidatos.json` → `data/candidatos`)."""
    return p[:-5] if p.endswith(".json") else p + ".d"


def _vieja(ruta: str, seg: float = 120) -> bool:
    """Solo se toca lo que lleva un rato quieto o es de un proceso que ya no existe (su número va en el nombre): uno que escribe ahora mismo no debe perder su carpeta
    temporal, y tras un corte los datos tienen que volver ya, no a los dos minutos (si alguien escribía entonces, se perdían)."""
    try:
        os.kill(int(ruta.rsplit(".", 2)[1]), 0)
    except (ProcessLookupError, OverflowError):
        return True
    except (ValueError, IndexError, PermissionError):
        pass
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
    """Trozos de la carpeta, en orden de mes; si un mes está en varios formatos, gana el más nuevo."""
    d = carpeta(p)
    recuperar(p)
    if not os.path.isdir(d):
        return []
    por_mes, nombres = {}, sorted(os.listdir(d))
    for ext in EXTENSIONES:                     # la más nueva va la última y pisa a las demás
        for f in nombres:
            if f.endswith(ext):
                por_mes[f[:-len(ext)]] = os.path.join(d, f)
    return [por_mes[m] for m in sorted(por_mes)]


def al_dia(d):
    """Una ficha en el formato de hoy, la escribiera quien la escribiera (también la carga que empezó con el programa de antes)."""
    if isinstance(d, dict) and "imagenes" not in d and ("portada" in d or "deezer" in d):
        with contextlib.suppress(AttributeError, TypeError):      # una ficha dañada se queda como está: la aparta `clasificar`
            fotos.de_antes(d)
    return d


def _tablas(p: str) -> Tablas:
    return Tablas(os.path.dirname(carpeta(p)))


def _leer_trozo(t: str) -> list:
    if not t.endswith(".json"):
        with (gzip.open if t.endswith(".gz") else open)(t, "rt", encoding="utf-8") as f:
            return [json.loads(linea) for linea in f if linea.strip()]
    with open(t, encoding="utf-8") as f:
        return json.load(f)


def existe(p: str) -> bool:
    return bool(_trozos(p)) or os.path.exists(p)


_FALTA = object()


def leer(p: str, defecto=_FALTA) -> list:
    """La lista entera (trozos o fichero antiguo; el antiguo con forma {"discos": [...]} también se admite). Si no hay nada: `defecto`, o FileNotFoundError."""
    trozos, tablas = _trozos(p), _tablas(p)
    if trozos:
        return [al_dia(tablas.desplegar(d)) for t in trozos for d in _leer_trozo(t)]
    if defecto is not _FALTA and not os.path.exists(p):
        return defecto
    with open(p, encoding="utf-8") as f:
        datos = json.load(f)
    return [al_dia(tablas.desplegar(d)) for d in (datos["discos"] if isinstance(datos, dict) else datos)]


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


def _lineas(discos, tablas: Tablas, **kw) -> dict:
    """{mes: sus líneas}, tal como se guardan."""
    kw = {"ensure_ascii": False, "separators": (",", ":"), **{k: v for k, v in kw.items() if k != "indent"}}
    grupos = {}
    for d in discos:
        grupos.setdefault(_mes(d), []).append(json.dumps(tablas.plegar(d), **kw) + "\n")
    return grupos


def al_dia_en_disco(p: str, discos) -> bool:
    """¿Lo guardado es, letra por letra, lo que se escribiría hoy con estas fichas?"""
    tablas = _tablas(p)
    tablas.conocer(discos)
    nuevas = _lineas(discos, tablas)
    if tablas.cambian or sorted(os.path.basename(t) for t in _trozos(p)) != sorted(f"{mes}{EXT_NUEVA}" for mes in nuevas):
        return False
    for mes, lineas in nuevas.items():
        with open(os.path.join(carpeta(p), f"{mes}{EXT_NUEVA}"), encoding="utf-8", newline="") as f:
            if f.read() != "".join(lineas):
                return False
    return True


def escribir(p: str, discos, **kw) -> None:
    """Escribe la lista entera partida por mes (`AAAA-MM.jsonl`), de forma atómica. `kw` va a json.dumps (default…;
    `indent` se ignora: una línea por candidato)."""
    tablas = _tablas(p)
    tablas.conocer(discos)
    grupos = _lineas(discos, tablas, **kw)
    os.makedirs(tablas.carpeta or ".", exist_ok=True)
    tablas.guardar()                # antes que los datos: ninguno puede apuntar a una fila que aún no está
    dest = carpeta(p)
    tmp, viejo = f"{dest}.{os.getpid()}.nuevo", f"{dest}.{os.getpid()}.viejo"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    try:
        for mes, lineas in grupos.items():
            with open(os.path.join(tmp, f"{mes}{EXT_NUEVA}"), "w", encoding="utf-8", newline="\n") as f:
                f.writelines(lineas)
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
