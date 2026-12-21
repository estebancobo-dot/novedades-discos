"""N9.323: las fases del pipeline salen de data/fases.yaml (módulo + dependencias), no de una lista fija en el código.

  cargar_fases()  →  [(nombre, módulo, argumentos), ...] en orden topológico (graphlib); a igualdad, el orden del fichero.
Si data/fases.yaml no existe, se usa FASES_POR_DEFECTO (la lista de siempre): el comportamiento es idéntico."""
from __future__ import annotations

import graphlib
import importlib.util
import os

from .config import RAIZ, ruta

# Lista de siempre: solo se usa si falta data/fases.yaml (retrocompatible).
FASES_POR_DEFECTO = [
    ("recoger", "scraper.recoger", []),
    ("enriquecer", "scraper.enriquecer", []),
    ("criticas", "scraper.criticas_wikipedia", []),
    ("busqueda_inversa", "scraper.busqueda_inversa", []),
    ("clasificar", "scraper.clasificar", []),
    ("mapear", "scraper.mapear", []),
    ("clasificar_2", "scraper.clasificar", []),
    ("artistas", "scraper.artistas", []),
    ("informe", "scraper.informe", []),
    ("portadas", "scraper.portadas", []),
    ("web", "scraper.web", []),
    ("referencias", "scraper.referencias", []),
    ("validar", "scraper.validar", []),
    ("auditoria", "scraper.auditoria", []),
]
RUTA_FASES = "data/fases.yaml"


def leer_definicion(fichero: str | None = None) -> dict | None:
    """El bloque `fases:` de data/fases.yaml, o None si el fichero no existe."""
    import yaml
    p = fichero or ruta(RUTA_FASES)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        d = yaml.safe_load(f) or {}
    return d.get("fases") or {}


def ordenar(definicion: dict) -> list[tuple[str, str, list[str]]]:
    """Orden topológico estable: de las fases listas para ir, sale primero la que va antes en el fichero. ValueError si algo no cuadra."""
    nombres = list(definicion)
    posicion = {n: i for i, n in enumerate(nombres)}
    grafo = {}
    for n, d in definicion.items():
        if not isinstance(d, dict) or not d.get("modulo"):
            raise ValueError(f"fase «{n}»: falta `modulo`")
        deps = list(d.get("depende") or [])
        desconocidas = [x for x in deps if x not in posicion]
        if desconocidas:
            raise ValueError(f"fase «{n}» depende de fases que no existen: {', '.join(desconocidas)}")
        grafo[n] = deps
    ts = graphlib.TopologicalSorter(grafo)
    try:
        ts.prepare()
    except graphlib.CycleError as e:
        raise ValueError(f"las fases tienen un ciclo de dependencias: {e.args[1]}") from e
    listas: list[str] = []
    orden: list[str] = []
    while ts.is_active():
        listas += ts.get_ready()
        sig = min(listas, key=posicion.__getitem__)
        listas.remove(sig)
        orden.append(sig)
        ts.done(sig)
    return [(n, definicion[n]["modulo"], [str(a) for a in definicion[n].get("args") or []]) for n in orden]


def modulo_existe(modulo: str) -> bool:
    """¿Se puede importar el módulo por su nombre (importlib, sin ejecutarlo)? Los módulos del propio repo se buscan también por fichero."""
    try:
        if importlib.util.find_spec(modulo) is not None:
            return True
    except (ImportError, ValueError):
        pass
    return os.path.exists(os.path.join(RAIZ, *modulo.split(".")) + ".py")


def cargar_fases(fichero: str | None = None) -> list[tuple[str, str, list[str]]]:
    d = leer_definicion(fichero)
    if d is None:
        return [(n, m, list(a)) for n, m, a in FASES_POR_DEFECTO]
    return ordenar(d)


def particiones_de(nombre: str, fichero: str | None = None) -> dict | None:
    """`particiones:` de una fase en data/fases.yaml (None si no tiene)."""
    return ((leer_definicion(fichero) or {}).get(nombre) or {}).get("particiones")


def contratos_extra(fichero: str | None = None) -> dict:
    """`lee`/`escribe` que data/fases.yaml declara por fase (para completar data/contratos.yaml)."""
    return {n: {k: list(d[k]) for k in ("lee", "escribe") if d.get(k) is not None}
            for n, d in (leer_definicion(fichero) or {}).items() if isinstance(d, dict) and (d.get("lee") is not None or d.get("escribe") is not None)}
