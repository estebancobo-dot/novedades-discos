"""N9.490 y N9.644: un sello, un nombre, y la ficha de cada uno para su página. Junta las formas de escribir el mismo sello según `data/sellos.yaml`. El disco guarda el
nombre tal como vino (`sello`) y de qué sello es (`sello_id`); el nombre que se enseña, en data/sellos_info.json (N9.692)."""
from __future__ import annotations

import json
import os
import re
from collections import Counter

from ..ficheros import escribir
from .buscar import ESPACIOS, norma
from .comun import _carpeta_nueva
from .portadas import portada_permitida

TROZOS = 199      # en cuántos ficheros se reparten las fichas (la misma cuenta que `trozoSello` de site/js/03-listado.js; vectores en tests/vectores_web.json)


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


def apuntar(discos: list[dict], info: dict[str, dict], cfg: dict | None) -> dict[str, dict]:
    """Cada disco, a su sello (`sello_id`: `clave_sello` del nombre que se enseña), y cada sello, con ese nombre y todas las formas en que se ha visto escrito. Repetirlo da lo mismo."""
    nombres, finales = nombres_de_sello(discos, cfg), finales_de(cfg)
    ids = {forma: clave_sello(n, finales) for forma, n in nombres.items() if n}
    for d in discos:
        d.pop("sello_id", None)
        if d.get("sello") in ids:
            d["sello_id"] = ids[d["sello"]]
    for forma, i in sorted(ids.items()):
        x = info.setdefault(i, {})
        x["nombre"], x["formas"] = nombres[forma], sorted({forma, *(x.get("formas") or [])})
    return info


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


def trozo_sello(clave: str, trozos: int = TROZOS) -> int:
    n = 0
    for c in clave:
        n = (n * 31 + ord(c)) % trozos
    return n


def ficheros_sellos(base: str, info: dict[str, dict], nombres: dict[str, str | None], finales: list[str]) -> dict[str, str]:
    """`data/sello/<trozo>.json`: {clave: ficha} de los sellos que enseña la web (data/sellos_info.json, scraper/sellos.py). Solo lo que se sabe. El dueño y los sellos suyos
    van en `D` y `S` si tienen página aquí, y en `d` y `s` si no. Devuelve {sello: su logotipo pequeño}, para el índice."""
    propio = {clave_sello(n, finales): n for n in sorted({x for x in nombres.values() if x})}
    propio |= {k: n for forma, n in nombres.items() if n and (k := clave_sello(forma, finales))}
    trozos: dict[int, dict] = {}
    pequenos: dict[str, str] = {}
    for k, n in propio.items():
        x = info.get(k) or {}
        if not x.get("id"):
            continue
        logo = x.get("logo") or {}
        grande, peq = portada_permitida(logo.get("u")), portada_permitida(logo.get("p") or logo.get("u"))
        suyos = [(s, propio.get(clave_sello(s, finales))) for s in x.get("suyos") or []]
        dueno = propio.get(clave_sello(x["dueno"], finales)) if x.get("dueno") else None
        f = {"p": x.get("pais"), "a": x.get("desde"), "z": x.get("hasta"), "D": dueno if dueno != n else None, "d": x.get("dueno") if not dueno else None,
             "S": sorted({m for _, m in suyos if m and m != n}), "s": [s for s, m in suyos if not m][:12], "f": x.get("fundadores"), "w": x.get("web"), "r": x.get("redes"),
             "l": grande, "c": logo.get("c"), "lp": peq if peq != grande else None, "t": x.get("texto"), "u": x.get("texto_url"), "id": x["id"]}
        trozos.setdefault(trozo_sello(k), {})[k] = {c: v for c, v in f.items() if v}
        if peq:
            pequenos[n] = peq
    carpeta = _carpeta_nueva(base, "data/sello")
    for i in range(TROZOS):                      # todos, también los vacíos: «no hay ficha» no es un fallo de red
        with escribir(os.path.join(carpeta, f"{i}.json")) as f:
            f.write(json.dumps(trozos.get(i, {}), ensure_ascii=False, separators=ESPACIOS))
    return pequenos
