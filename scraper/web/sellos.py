"""N9.490: un sello, un nombre. Junta las formas de escribir el mismo sello según `data/sellos.yaml`; no toca los datos guardados."""
from __future__ import annotations

import re
from collections import Counter

from .buscar import norma


def clave_sello(nombre: str, finales: list[str]) -> str:
    """El nombre sin signos ni finales como «Records» o «Ltd.»; si no queda nada («Records»), el nombre entero."""
    palabras = " ".join(re.findall(r"[^\W_]+", norma(nombre)))
    corta = palabras
    while True:
        final = next((f for f in finales if corta.endswith(" " + f)), None)
        if not final:
            return corta.replace(" ", "") or norma(nombre)
        corta = corta[: -len(final) - 1]


def finales_de(cfg: dict | None) -> list[str]:
    """Los finales que no cuentan, del más largo al más corto (la web recibe esta misma lista: `claveSello` de site/js/01-base.js)."""
    return sorted((norma(f) for f in (cfg or {}).get("finales") or []), key=len, reverse=True)


def nombres_de_sello(discos: list[dict], cfg: dict | None) -> dict[str, str | None]:
    """{sello tal como viene: el que se enseña}. Lo de `sin_sello` («[no label]», así dice MusicBrainz que no hay) pasa a None."""
    cfg, finales = cfg or {}, finales_de(cfg)
    ninguno = {norma(x) for x in cfg.get("sin_sello") or []}
    cuenta = Counter(d["sello"] for d in discos if d.get("sello"))
    fijos = {clave_sello(n, finales): grupo[0] for grupo in cfg.get("iguales") or [] for n in grupo}
    mejor: dict[str, str] = {}
    for nombre, _ in sorted(cuenta.items(), key=lambda x: (-x[1], x[0])):
        if norma(nombre) not in ninguno:      # «Independent Co.» es un sello: no toma el nombre de los «Independent» que no lo son
            mejor.setdefault(clave_sello(nombre, finales), nombre)
    return {n: None if norma(n) in ninguno else fijos.get(clave_sello(n, finales)) or mejor.get(clave_sello(n, finales)) for n in cuenta}


def parecidos_sin_revisar(discos: list[dict], cfg: dict | None) -> list[list[str]]:
    """N9.619: sellos que la web enseña por separado y solo se diferencian en palabras como «Music» o «UK», si nadie ha decidido aún si son el mismo."""
    cfg, finales = cfg or {}, finales_de(cfg)
    flojas = {norma(x) for x in cfg.get("palabras_flojas") or []}
    vistos = [{clave_sello(n, finales) for n in g} for g in (cfg.get("distintos") or [])]
    grupos: dict[str, set[str]] = {}
    for n in {x for x in nombres_de_sello(discos, cfg).values() if x}:
        fuertes = [w for w in re.findall(r"[^\W_]+", norma(n)) if w not in flojas]
        if fuertes:
            grupos.setdefault(" ".join(fuertes), set()).add(n)
    return sorted(sorted(g) for g in grupos.values() if len(g) > 1 and not any({clave_sello(n, finales) for n in g} <= v for v in vistos))
