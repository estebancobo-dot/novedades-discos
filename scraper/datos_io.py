"""N9.102-P4: candidatos, discos y descartados se leen y se escriben en el almacén SQLite (scraper/almacen.py); los JSON de siempre
siguen saliendo (DOBLE ESCRITURA) mientras `almacen.doble_escritura` sea true, para poder comparar las dos vías.

Sustituye a `candidatos_io` en las fases (recoger, enriquecer, criticas, busqueda_inversa, clasificar). `candidatos_io` es
el formato de trozos por mes (`data/candidatos/`, `data/discos/`): lo usan la doble escritura, `git_guardar`, la prueba de humo y las fases que solo leen los discos.

Contrato de las tres tablas (`candidato`, `disco`, `descartado`):
- Fichero del almacén: `rutas.almacen_datos` (por defecto `data/almacen_datos.db`), APARTE del de las cachés (`rutas.almacen`, que va a
  git en `datos`): estas tablas pesan unos 100 MB y no deben ir a git. Viaja con la caché de Actions; si falta, se rehace desde los JSON.
- Con la doble escritura el JSON es la referencia: si alguien lo cambia por fuera (una rama superpuesta, la prueba de humo que
  lo borra) la próxima lectura lo detecta (huella guardada en `meta`) y se vuelve a importar, así que el almacén nunca manda sobre un
  JSON más nuevo. Sin doble escritura (`false`) manda el almacén y los JSON dejan de escribirse (solo cuando todas las fases lo usen).
- Escritura: primero el JSON (atómico), luego el almacén en UNA transacción junto con la huella del JSON. Un corte entre las dos deja
  el JSON nuevo y el almacén antiguo: la siguiente lectura los reconcilia. Candidatos y discos: solo se reescriben los meses que cambian;
  descartados: solo las filas que cambian.
- Contratos: `preparar(config, fase)` al empezar (`almacen.exigir`) y `terminar(config, fase)` al acabar (`almacen.verificar`), según
  `data/contratos.yaml`.
- Sin sección `almacen` en la configuración (o `activo: false`) todo funciona con los JSON como antes.
"""
from __future__ import annotations

import hashlib
import json
import os

from . import almacen, candidatos_io
from .config import ruta
from .http import guardar_lineas
from .tablas import con_medio

CANDIDATO, DISCO, DESCARTADO = "candidato", "disco", "descartado"
_CLAVE_RUTA = {CANDIDATO: "candidatos", DISCO: "discos", DESCARTADO: "descartados"}
_FALTA = object()


# ---------------------------------------------------------------- interruptores
def _sec(config) -> dict:
    return (config or {}).get("almacen") or {}


def usa(config, t: str | None = None) -> bool:
    """¿Esta tabla vive en el almacén? (`almacen.activo` y `almacen.tablas`)."""
    s = _sec(config)
    tablas = s.get("tablas") or []
    return bool(s.get("activo")) and (bool(tablas) if t is None else t in tablas)


def doble(config) -> bool:
    return bool(_sec(config).get("doble_escritura", True))


def por_meses(config, t: str) -> bool:
    """¿Se guarda en trozos por mes? Los candidatos, siempre; las demás, las de `almacen.por_mes` (N9.658)."""
    return t == CANDIDATO or t in (_sec(config).get("por_mes") or [])


def ruta_db(config) -> str:
    return ruta((config.get("rutas") or {}).get("almacen_datos") or "data/almacen_datos.db")


def _db(config) -> almacen.Almacen:
    return almacen.compartido(ruta_db(config))


def _p(config, t: str) -> str:
    return ruta(config["rutas"][_CLAVE_RUTA[t]])


# ---------------------------------------------------------------- el JSON (la vía de siempre)
def _json_existe(config, t: str) -> bool:
    p = _p(config, t)
    return candidatos_io.existe(p) if por_meses(config, t) else os.path.exists(p)


def _json_leer(config, t: str) -> list:
    p = _p(config, t)
    if por_meses(config, t):
        return candidatos_io.leer(p)
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    return d["discos"] if isinstance(d, dict) and "discos" in d else d


def _json_huella(config, t: str) -> str:
    p = _p(config, t)
    if por_meses(config, t):
        return candidatos_io.huella(p).hex()
    try:
        h = hashlib.sha1()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        return h.hexdigest()
    except OSError:
        return ""


def _json_escribir(config, t: str, filas: list, default) -> None:
    p = _p(config, t)
    if por_meses(config, t):
        candidatos_io.escribir(p, filas, default=default)
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    guardar_lineas(p, filas, default=default)


# ---------------------------------------------------------------- sincronía almacén <-> JSON
def _sincronizada(config, t: str) -> almacen.Almacen:
    """El almacén con la tabla `t` al día. Doble escritura: si el JSON no es el que dejamos nosotros, se reimporta (o se vacía si ya no está)."""
    a = _db(config)
    clave = f"json:{t}"
    if doble(config):
        h = _json_huella(config, t)
        if h != (a.meta(clave) or ""):
            if _json_existe(config, t):
                a.sincronizar(t, _json_leer(config, t), por_mes=por_meses(config, t), meta={clave: h})
            else:
                a.vaciar(t, meta={clave: h})
    elif a.contar(t) == 0 and _json_existe(config, t):      # primera vez sin doble escritura: se parte de lo que haya
        a.sincronizar(t, _json_leer(config, t), por_mes=por_meses(config, t))
    return a


# ---------------------------------------------------------------- API para las fases
def existe(config, t: str) -> bool:
    if not usa(config, t):
        return _json_existe(config, t)
    a = _sincronizada(config, t)
    return a.contar(t) > 0 or (doble(config) and _json_existe(config, t))


def cuantas(config, t: str) -> int:
    """Filas que tiene la tabla de verdad (0 si no hay ninguna aunque exista el directorio o el fichero vacío)."""
    if usa(config, t):
        return _sincronizada(config, t).contar(t)
    try:
        return len(_json_leer(config, t)) if _json_existe(config, t) else 0
    except (OSError, ValueError):
        return 0


def leer(config, t: str, defecto=_FALTA) -> list:
    """Todos los registros (candidatos: por mes, como los trozos). Sin datos: `defecto` si se da; si no, FileNotFoundError como antes."""
    if not usa(config, t):
        if defecto is not _FALTA and not _json_existe(config, t):
            return defecto
        return _json_leer(config, t)
    a = _sincronizada(config, t)
    if a.contar(t) == 0 and not (doble(config) and _json_existe(config, t)):
        if defecto is not _FALTA:
            return defecto
        raise FileNotFoundError(f"no hay «{t}» en el almacén ni en {_p(config, t)}")
    return a.leer(t, por_mes=por_meses(config, t))


def huella(config, t: str) -> bytes:
    """Resumen del contenido para saber si cambió; b'' si no hay nada."""
    if not usa(config, t):
        return candidatos_io.huella(_p(config, t)) if por_meses(config, t) else _json_huella(config, t).encode()
    return _sincronizada(config, t).huella(t, por_mes=por_meses(config, t)).encode()


class PerdidaDeDatos(RuntimeError):
    """Una fase iba a dejar muchos menos registros de los que había. Se para ANTES de escribir: lo guardado sigue como estaba."""


def _que_no_se_pierda(config, t: str, quedan: int) -> None:
    c = (config.get("almacen") or {}).get("freno") or {}
    if t not in (c.get("tablas") or []):
        return
    habia = cuantas(config, t)
    if habia >= int(c["desde"]) and quedan < habia * float(c["minimo"]):
        raise PerdidaDeDatos(f"{t}: había {habia} y se iban a guardar {quedan} (mínimo, el {float(c['minimo']):.0%}). No se ha escrito nada. "
                             "Si es a propósito, cambiar almacen.freno en data/config.yaml")


def escribir(config, t: str, filas, default=None) -> dict:
    """Guarda la lista entera: el JSON (si hay doble escritura) y el almacén, tocando en éste solo lo que cambió."""
    filas = list(filas)
    con_medio(filas)
    _que_no_se_pierda(config, t, len(filas))
    por_mes = por_meses(config, t)
    if not usa(config, t):
        _json_escribir(config, t, filas, default)
        return {"filas": len(filas), "cambiadas": len(filas)}
    a = _db(config)
    meta = None
    if doble(config):
        _json_escribir(config, t, filas, default)                     # 1.º el JSON (atómico)…
        meta = {f"json:{t}": _json_huella(config, t)}
    return a.sincronizar(t, filas, default=default, por_mes=por_mes, meta=meta)       # …2.º el almacén, con la huella, en una transacción


# ---------------------------------------------------------------- contratos (data/contratos.yaml)
def preparar(config, fase: str) -> None:
    """Al empezar la fase: el almacén al día con los JSON y `almacen.exigir(fase)` (ContratoIncumplido si falta lo que lee)."""
    if not usa(config):
        return
    for t in (CANDIDATO, DISCO, DESCARTADO):
        if usa(config, t):
            _sincronizada(config, t)
    _db(config).exigir(fase)


def terminar(config, fase: str) -> None:
    """Al acabar la fase: `almacen.verificar(fase)` (lo que escribe debe haber quedado) y el WAL pasado al fichero principal."""
    if not usa(config):
        return
    a = _db(config)
    a.verificar(fase)
    if not a.checkpoint():
        print(f"##[warning]{fase}: otro proceso tiene cogido el almacén; su fichero aún no tiene lo último (se vuelve a intentar antes de subirlo)", flush=True)
