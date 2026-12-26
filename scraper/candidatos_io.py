"""N9.81-A12/A13: capa única de lectura y escritura de los candidatos y, desde N9.658, de los discos (`data/discos/AAAA-MM.jsonl.gz`): discos.json
pesaba 64 MB con dos años y GitHub no admite ficheros de más de 100; por meses, otro año son doce ficheros más y los demás no cambian.

`data/candidatos.json` llegó al 99,85 % del aviso de 50 MiB de GitHub. Ahora los candidatos se guardan partidos por mes de
publicación en la carpeta `data/candidatos/` (un fichero `AAAA-MM.json` por mes, `sin-fecha.json` para los que no tienen fecha).
La ruta que se configura sigue siendo `rutas.candidatos` (p. ej. `data/candidatos.json`): la carpeta es esa ruta sin `.json`.
A12 (13-dic): cada trozo es ahora `AAAA-MM.jsonl.gz` (un candidato por línea, comprimido: de 52 MB a unos 6 MB, lejos del límite de 50 MiB de
GitHub). Se siguen leyendo los trozos `AAAA-MM.json` de antes y el fichero único antiguo (en una carpeta pueden convivir ambos formatos:
si un mes está en los dos, manda el `.jsonl.gz`, que es el más nuevo).

- Lectura: si existe la carpeta se leen sus trozos (en orden); si no, se lee el fichero único antiguo (compatible hacia atrás).
- Escritura: atómica. Los trozos nuevos se escriben en una carpeta temporal y se cambian por la anterior con renombrados;
  un corte deja o la versión anterior o la nueva entera. Al terminar se borra el fichero único antiguo, si lo había.
Todos los módulos pasan por aquí; nadie abre `candidatos.json` directamente.
"""
import glob
import gzip
import hashlib
import io
import json
import os
import shutil
import time

SIN_FECHA = "sin-fecha"
EXT_NUEVA = ".jsonl.gz"
EXT_ANTIGUA = ".json"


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
    """Trozos de la carpeta, en orden de mes; si un mes está en los dos formatos, gana `.jsonl.gz`."""
    d = carpeta(p)
    recuperar(p)
    if not os.path.isdir(d):
        return []
    por_mes = {}
    for f in sorted(os.listdir(d)):
        for ext in (EXT_ANTIGUA, EXT_NUEVA):          # el nuevo va después y pisa al antiguo
            if f.endswith(ext):
                por_mes[f[:-len(ext)]] = os.path.join(d, f)
    return [por_mes[m] for m in sorted(por_mes)]


def _leer_trozo(t: str) -> list:
    if t.endswith(EXT_NUEVA):
        with gzip.open(t, "rt", encoding="utf-8") as f:
            return [json.loads(linea) for linea in f if linea.strip()]
    with open(t, encoding="utf-8") as f:
        return json.load(f)


def existe(p: str) -> bool:
    return bool(_trozos(p)) or os.path.exists(p)


_FALTA = object()


def leer(p: str, defecto=_FALTA) -> list:
    """La lista entera (trozos o fichero antiguo; el antiguo con forma {"discos": [...]} también se admite). Si no hay nada: `defecto`, o FileNotFoundError."""
    trozos = _trozos(p)
    if trozos:
        out = []
        for t in trozos:
            out.extend(_leer_trozo(t))
        return out
    if defecto is not _FALTA and not os.path.exists(p):
        return defecto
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
    """Escribe la lista entera partida por mes (`AAAA-MM.jsonl.gz`), de forma atómica. `kw` va a json.dumps (default…;
    `indent` se ignora: una línea por candidato)."""
    kw.setdefault("ensure_ascii", False)
    kw.pop("indent", None)
    kw.setdefault("separators", (",", ":"))
    grupos = {}
    for d in discos:
        grupos.setdefault(_mes(d), []).append(d)
    dest = carpeta(p)
    tmp, viejo = f"{dest}.{os.getpid()}.nuevo", f"{dest}.{os.getpid()}.viejo"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    try:
        for mes, lista in grupos.items():
            # mtime=0: la misma lista da siempre los mismos bytes (la huella de clasificar no cambia sin motivo)
            with open(os.path.join(tmp, f"{mes}{EXT_NUEVA}"), "wb") as crudo, \
                    gzip.GzipFile(filename="", mode="wb", fileobj=crudo, compresslevel=6, mtime=0) as gz, \
                    io.TextIOWrapper(gz, encoding="utf-8") as f:
                for d in lista:
                    f.write(json.dumps(d, **kw) + "\n")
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
