"""N9.102-4.9: `data/buscar/<clave>.json`, el buscador sin bajar los años enteros (1,5 MB).

La clave de una palabra son sus primeras `letras` letras (o la palabra entera si es más corta); cada fichero lleva los discos, en el formato del índice, que
tienen una palabra así en el artista, el título o el sello. La web pide solo el de la palabra más larga de lo buscado. Las claves muy corrientes («the», «records»)
van en `sin`: la web solo pide su fichero si no hay otra palabra (N9.563; antes no se escribían y se bajaban los años enteros).
Las palabras en otro alfabeto («金光兵», «ВОЛНА») comparten uno, `_` (N9.703: 438 discos)."""
from __future__ import annotations

import bisect
import json
import os
import re
import unicodedata

from ..ficheros import escribir
from ..util import LETRAS
from .comun import _carpeta_nueva

ESPACIOS = (",", ":")

PALABRA = re.compile(r"[^\W_]+")
OTRO = "_"


def norma(texto: str | None) -> str:
    """Igual que `norm` de site/js/01-base.js: sin tildes ni letras nórdicas o polacas («Røry» = «rory»), en minúsculas y con los guiones y apóstrofos del teclado (N9.534)."""
    s = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", texto or ""))
    return re.sub("[\u2019`]", "'", re.sub("[\u2010-\u2015\u2212\ufe58\ufe63\uff0d]", "-", s)).lower().translate(LETRAS)


def claves(disco: dict, letras: int) -> set[str]:
    texto = norma(f'{disco["artista"]} {disco["titulo"]} {disco.get("sello") or ""}')
    return {p[:letras] if re.fullmatch("[a-z0-9]+", p[:letras]) else OTRO for p in PALABRA.findall(texto)}


def ficheros_buscar(base: str, indice: list[dict], cfg: dict | None = None) -> dict:
    """Escribe los ficheros y devuelve lo que necesita la web: {"letras": n, "sin": [claves corrientes, solo si no hay otra], "otro": la de los demás alfabetos}."""
    cfg = cfg or {}
    letras, maximo = int(cfg.get("letras", 3)), int(cfg.get("trozo_max", 1000))
    trozos: dict[str, list[dict]] = {}
    for d in indice:
        for c in claves(d, letras):
            trozos.setdefault(c, []).append(d)
    carpeta = _carpeta_nueva(base, "data/buscar")
    sin = sorted(c for c, ds in trozos.items() if len(ds) > maximo and c != OTRO)
    for c, ds in trozos.items():
        with escribir(os.path.join(carpeta, f"{c}.json")) as f:
            f.write(json.dumps(ds, ensure_ascii=False, separators=ESPACIOS))
    return {"letras": letras, "sin": sin, **({"otro": OTRO} if OTRO in trozos else {})}


def _agrupar(pares) -> dict[str, dict]:
    """Un nombre escrito de dos formas («Nuclear Dudes», «NUCLEAR DUDES») es uno solo: se enseña la forma con más discos."""
    grupos: dict[str, dict] = {}
    for i, nombre in pares:
        g = grupos.setdefault(norma(nombre), {"formas": {}, "ids": []})
        g["formas"][nombre] = g["formas"].get(nombre, 0) + 1
        g["ids"].append(i)
    return grupos


def _forma(g: dict) -> str:
    return max(g["formas"], key=lambda n: g["formas"][n])


def _puestos(valores: dict[str, int]) -> dict[str, float]:
    """De 0 (el que menos o sin dato) a 1 (el que más), por posición: Deezer y ListenBrainz tienen escalas distintas."""
    orden = sorted(valores.values())
    return {k: bisect.bisect_left(orden, v) / len(orden) if v else 0.0 for k, v in valores.items()}


def ficheros_nombres(base: str, discos: list[dict], senales: dict, famas: dict, letras: int = 3) -> None:
    """N9.491: lo que el buscador necesita para sugerir y para las erratas sin bajar los años enteros.

    `data/nombres.json`: artistas [nombre, nº de discos] del más al menos conocido, y sellos [nombre, nº de discos] del que más tiene al que menos; con un solo
    disco (tres de cada cuatro), solo el nombre.
    `data/titulos.json`: los títulos ya normalizados, del disco más conocido al menos; solo se pide si lo buscado no aparece en ningún sitio."""
    arts = _agrupar((d["id"], d["artista"]) for d in discos if norma(d["artista"]) and not d["artista"].startswith("["))
    medida = {campo: _puestos({k: max((senales.get(i) or {}).get(campo) or 0 for i in g["ids"]) for k, g in arts.items()}) for campo in ("fans", "oyentes_artista")}
    orden = sorted(arts, key=lambda k: (-max(m[k] for m in medida.values()), -len(arts[k]["ids"]), k))
    sellos = _agrupar((d["id"], d["sello"]) for d in discos if norma(d.get("sello")))
    fila = lambda g: [_forma(g), len(g["ids"])] if len(g["ids"]) > 1 else _forma(g)
    datos = {"a": [fila(arts[k]) for k in orden],
             "s": [fila(g) for k, g in sorted(sellos.items(), key=lambda x: (-len(x[1]["ids"]), x[0]))]}
    titulos: dict[str, int] = {}
    for d in discos:
        t = norma(d["titulo"])
        if claves({"artista": "", "titulo": t}, letras):          # sin una palabra que tenga fichero no se podría llegar al disco
            titulos[t] = max(titulos.get(t, 0), famas.get(d["id"]) or 0)
    for nombre, x in (("nombres", datos), ("titulos", sorted(titulos, key=lambda t: (-titulos[t], t)))):
        with escribir(os.path.join(base, f"data/{nombre}.json")) as f:
            f.write(json.dumps(x, ensure_ascii=False, separators=ESPACIOS))


def fichero_sellos(base: str, indice: list[dict], maximo: int = 300, logos: dict[str, str] | None = None) -> None:
    """N9.631: `data/sellos.json`, las cuatro portadas más conocidas de cada uno de los `maximo` sellos con más discos, para el índice de Sellos. Solo lo pide esa pantalla.
    Cover Art Archive tarda segundos en cada foto: solo si no hay otra. El nombre es el mismo que en `nombres.json`; los demás sellos salen sin foto. `f`: portadas; `l`: el
    logotipo de los que lo tienen (N9.644), que va delante."""
    por_id = {d["id"]: d for d in indice}
    sellos = _agrupar((d["id"], d["sello"]) for d in indice if norma(d.get("sello")))
    con_mas = sorted(sellos.items(), key=lambda x: (-len(x[1]["ids"]), x[0]))[:maximo]
    fotos = {_forma(g): [d["portada"] for d in sorted((por_id[i] for i in g["ids"] if por_id[i].get("portada")), key=lambda d: (d["portada"].startswith("caa:"), -(d.get("fama") or 0), d["id"]))[:4]] for _, g in con_mas}
    with escribir(os.path.join(base, "data/sellos.json")) as f:
        f.write(json.dumps({"f": {k: v for k, v in fotos.items() if v}, "l": {k: logos[k] for k in fotos if k in (logos or {})}}, ensure_ascii=False, separators=ESPACIOS))


def ficheros_canciones(base: str, discos: list[dict], letras: int = 3, maximo: int = 400) -> int:
    """N9.563: `data/canciones/<clave>.json`, las canciones con una palabra que empieza así: [título, id del disco, artista], de la más a la menos oída
    (escuchas en ListenBrainz). Una canción en varios discos del mismo artista sale una vez, en el que más se oye. De cada clave se
    guardan las `maximo` más oídas: una canción poco oída se encuentra por su palabra menos corriente. Devuelve cuántas canciones distintas hay."""
    mejor: dict[tuple[str, str], tuple] = {}
    for d in discos:
        for c in d.get("canciones") or []:
            titulo = (c.get("t") or "").strip()
            k = (norma(titulo), norma(d["artista"]))
            if titulo and (k not in mejor or (c.get("r") or 0) > mejor[k][0]):
                mejor[k] = (c.get("r") or 0, titulo, d["id"], d["artista"])
    trozos: dict[str, list[tuple]] = {}
    for (t, _), x in mejor.items():
        for c in claves({"artista": "", "titulo": t}, letras):
            trozos.setdefault(c, []).append(x)
    carpeta = _carpeta_nueva(base, "data/canciones")
    for c, xs in trozos.items():
        with escribir(os.path.join(carpeta, f"{c}.json")) as f:
            f.write(json.dumps([list(x[1:]) for x in sorted(xs, key=lambda x: (-x[0], x[1], x[2]))[:maximo]], ensure_ascii=False, separators=ESPACIOS))
    return len(mejor)
