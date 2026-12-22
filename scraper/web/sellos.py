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


def nombres_de_sello(discos: list[dict], cfg: dict | None) -> dict[str, str | None]:
    """{sello tal como viene: el que se enseña}. «[no label]» (así dice MusicBrainz que no hay sello) pasa a None."""
    cfg = cfg or {}
    finales = sorted((norma(f) for f in cfg.get("finales") or []), key=len, reverse=True)
    cuenta = Counter(d["sello"] for d in discos if d.get("sello"))
    fijos = {clave_sello(n, finales): grupo[0] for grupo in cfg.get("iguales") or [] for n in grupo}
    mejor: dict[str, str] = {}
    for nombre, _ in sorted(cuenta.items(), key=lambda x: (-x[1], x[0])):
        mejor.setdefault(clave_sello(nombre, finales), nombre)
    return {n: None if n.startswith("[") else fijos.get(clave_sello(n, finales)) or mejor[clave_sello(n, finales)] for n in cuenta}
