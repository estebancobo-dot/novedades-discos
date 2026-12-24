"""Lo que comparten todas las comprobaciones: el registro, el contexto con los datos ya leídos y cómo se dice el resultado."""
from __future__ import annotations

import csv
import datetime as dt
import functools
import glob
import json
import os
import re
from functools import cached_property

import yaml

from .. import candidatos_io
from ..clasificar import Taxonomia, cargar_mapeo
from ..config import cargar_config, cargar_yaml, ruta
from ..consolidar import publicables
from ..util import clave_nombre


ORDEN = {"fallo": 0, "aviso": 1, "sin_datos": 2, "sin_comprobar": 3, "ok": 4}


ICONO = {"ok": "🟢", "aviso": "🟡", "fallo": "🔴", "sin_datos": "⚪", "sin_comprobar": "⚫"}


NOMBRE_ESTADO = {"ok": "cumple", "aviso": "aviso", "fallo": "no cumple", "sin_datos": "sin datos todavía",
                 "sin_comprobar": "sin comprobación automática"}


COMPROBACIONES = {}


def comprobacion(f):
    COMPROBACIONES[f.__name__] = f
    return f


def sobre_discos(f):
    """N9.103-7.3: una comprobación que recorre los discos NO puede dar «ok» sin discos (0 fallos de 0 casos no mide nada):
    sin discos devuelve «sin datos». Va por debajo de `@comprobacion`."""
    @functools.wraps(f)
    def envuelta(c):
        if not c.discos:
            return R("sin_datos", 0, "no hay discos que comprobar (sin datos no hay «ok»)")
        return f(c)
    return envuelta


def R(estado: str, valor=None, detalle: str = "", ejemplos: list | None = None) -> dict:
    return {"estado": estado, "valor": valor, "detalle": detalle, "ejemplos": (ejemplos or [])[:10]}


def _leer(rel, defecto=None):
    p = ruta(rel)
    if not os.path.exists(p):
        return defecto
    with open(p, encoding="utf-8") as f:
        return json.load(f) if p.endswith(".json") else f.read()


def _subgeneros_actuales(tax: dict) -> dict:
    """id de subgénero → familia, de data/taxonomia.yaml."""
    res = {}
    for fk, f in tax["familias"].items():
        grupos = f["grupos"]
        for g in (grupos.values() if isinstance(grupos, dict) else grupos):
            for s in g:
                res.setdefault(s, fk)
    return res


class Contexto:
    """Todo lo que miran las comprobaciones, cargado una vez."""

    def __init__(self):
        self.config = cargar_config()
        self.umb = self.config.get("validacion") or {}
        self.rutas = self.config["rutas"]
        self.tax_datos = cargar_yaml(self.rutas["taxonomia"])
        self.tax = Taxonomia(self.tax_datos)
        self.fuentes = {f["id"]: f for f in cargar_yaml(self.rutas["fuentes"])["fuentes"]}
        # N9.478: se valida lo que enseña la web; lo que la regla ya deja fuera al generarla se cuenta aparte (hasta que `clasificar` lo descarte)
        self.discos, self.no_discos = publicables(candidatos_io.leer(ruta(self.rutas["discos"]), []), self.config)
        self.descartados = _leer(self.rutas["descartados"], []) or []
        self.estado_fuentes = _leer(self.rutas["estado_fuentes"], {}) or {}
        self.mapeo = cargar_mapeo(ruta(self.rutas["mapeo_etiquetas"]))
        self.web = _leer("site/data/discos.json", {}) or {}
        self.web_pruebas = _leer("data/validacion_web.json", {}) or {}
        self.hoy = dt.date.today()

    @cached_property
    def fichas(self) -> dict:
        """El detalle de cada ficha publicada (site/data/d/<id>.json), leído una sola vez para todas las comprobaciones."""
        res = {}
        for p in glob.glob(ruta("site/data/d/*.json")):
            with open(p, encoding="utf-8") as f:
                res[os.path.basename(p)[:-5]] = json.load(f)["f"]
        return res


def leer_csv(rel: str) -> list[dict]:
    p = ruta(rel)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _mediana(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def _publicados(c):
    return [d for d in c.discos if d["fecha"] <= c.hoy.isoformat()]


def _yaml(rel, defecto=None):
    p = ruta(rel)
    return yaml.safe_load(open(p, encoding="utf-8")) if os.path.exists(p) else defecto


def _clave_titulo(t: str) -> str:
    return clave_nombre(re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", t or "")) or clave_nombre(t)


def _respuestas(c):
    return (_leer_yaml("data/respuestas.yaml") or {})


def _leer_yaml(rel):
    p = ruta(rel)
    return yaml.safe_load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def _documentado(clave):
    """K4: la respuesta dada al usuario sigue escrita en la documentación (data/respuestas.yaml)."""
    def f(c):
        r = (_respuestas(c).get("respuestas") or {}).get(clave)
        if not r:
            return R("sin_datos")
        texto = "\n".join((_leer(d, "") or "") for d in r["docs"]).lower()
        faltan = [t for t in r["contiene"] if t.lower() not in texto]
        return R("fallo" if faltan else "ok", len(r["contiene"]) - len(faltan),
                 f"{clave}: respuesta documentada en {', '.join(r['docs'])}", faltan)
    f.__name__ = f"respuesta_{clave.lower()}"
    f.__doc__ = f"K4: la respuesta de {clave} sigue en la documentación."
    return comprobacion(f)
