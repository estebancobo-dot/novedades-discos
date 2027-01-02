"""El modelo de datos (data/modelo.yaml) contra lo que hay de verdad: lo guardado, sus uniones y lo que recibe el navegador (N9.618 y N9.692)."""
from __future__ import annotations

import glob
import itertools
import json
import os
from collections import Counter
from functools import lru_cache

import fastjsonschema
import yaml
from jsonschema import Draft202012Validator

from .. import fotos, imagenes
from ..config import ruta
from .comun import R, comprobacion, sobre_discos

_DEL_MODELO = ("que", "de", "apunta", "sale_de", "calculado")      # palabras nuestras: no son de JSON Schema


@lru_cache(maxsize=1)
def modelo() -> dict:
    return _abrir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "modelo.yaml"))      # va con el código, no con los datos


def _limpio(e):
    """El esquema sin nuestras palabras. Dentro de `properties` las claves son datos («de», «que»…), no palabras."""
    if isinstance(e, list):
        return [_limpio(x) for x in e]
    if not isinstance(e, dict):
        return e
    return {k: {n: _limpio(x) for n, x in v.items()} if k == "properties" else _limpio(v) for k, v in e.items() if k not in _DEL_MODELO}


def fallos_de_modelo(esquema: dict, filas, tope: int = 200) -> tuple[int, list[str]]:
    """Cuántas de las filas (clave, dato) hay y por qué no cumplen las que no cumplen. Son 1,5 millones: se miran con el esquema ya traducido a Python (fastjsonschema);
    jsonschema, 60 veces más lento, solo para decir todo lo que falla en las que no pasan."""
    limpio = _limpio(esquema)
    pasa, despacio = fastjsonschema.compile(limpio), Draft202012Validator(limpio)
    n, malos = 0, []
    for k, x in filas:
        n += 1
        try:
            pasa(x)
        except fastjsonschema.JsonSchemaValueException:
            if len(malos) < tope:
                malos += [f"{k}: {'.'.join(map(str, e.path)) or 'entero'}: {e.message[:120]}" for e in despacio.iter_errors(x)]
    return n, malos


def _abrir(p: str):
    with open(p, encoding="utf-8") as f:
        return yaml.load(f, getattr(yaml, "CSafeLoader", yaml.SafeLoader)) if p.endswith((".yaml", ".yml")) else json.load(f)


class Lector:
    """Sigue los caminos del modelo («data/artistas.json#*/origen/miembros/*», «disco/*/fuentes/*»); cada fichero se lee una vez."""

    def __init__(self, discos: list[dict]):
        self.discos, self.abiertos = {str(d.get("id")): d for d in discos}, {}

    def ficheros(self, patron: str) -> list[str]:
        if "*" not in patron:
            return [patron]
        return sorted(glob.glob(ruta(patron)))      # todos (28-dic): son 12 s, y mirando 400 de cada clase se escapaba un dato de 5 discos

    def raices(self, patron: str):
        if patron == "disco":
            yield "disco", self.discos
            return
        for p in self.ficheros(patron):
            if p not in self.abiertos:
                try:
                    self.abiertos[p] = _abrir(p if p.startswith("/") else ruta(p))
                except FileNotFoundError:
                    self.abiertos[p] = None
            yield p.rsplit("/", 1)[-1].rsplit(".", 1)[0], self.abiertos[p]

    def filas(self, camino: str):
        """(clave, fila) de cada cosa del camino. Lo que falta o es nulo no es una fila."""
        fichero, _, dentro = camino.partition("#") if "#" in camino else camino.partition("/")
        pasos = [p for p in dentro.split("/") if p] if fichero == "disco" or "#" in camino else []
        if fichero != "disco" and "#" not in camino:
            fichero = camino
        for nombre, dato in self.raices(fichero):
            yield from _seguir(nombre, dato, pasos)


def _seguir(clave: str, x, pasos: list[str]):
    if x is None:
        return
    if not pasos:
        yield clave, x
    elif pasos[0] != "*":
        yield from _seguir(clave, x.get(pasos[0]) if isinstance(x, dict) else None, pasos[1:])
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from _seguir(f"{clave}/{k}", v, pasos[1:])
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _seguir(f"{clave}/{i}", v, pasos[1:])


def mirar(definiciones: dict, lector: Lector) -> tuple[dict[str, int], list[str]]:
    """Filas de cada definición con sitio (`en`) y lo que no cumple."""
    n, malos = {}, []
    for nombre, e in definiciones.items():
        if e.get("en"):
            n[nombre], m = fallos_de_modelo(e["esquema"], itertools.chain.from_iterable(lector.filas(c) for c in e["en"]))
            malos += [f"{nombre} · {x}" for x in m]
    return n, malos


def _claves(ent: dict, nombre: str, lector: Lector) -> set[str]:
    """Con qué se une a una entidad: su `id` si lo tiene y, si no, la clave con la que está guardada."""
    hay = {f["id"] if nombre == "fuente" else k.rsplit("/", 1)[-1] for c in ent[nombre]["en"] for k, f in lector.filas(c)}
    return hay | {f["nombre"] for c in ent[nombre]["en"] for _, f in lector.filas(c)} if nombre == "lista" else hay      # al leer un disco, sus listas ya llevan el nombre


def uniones_rotas(ent: dict, lector: Lector) -> list[str]:
    """Las relaciones obligatorias que nombran algo que no existe (un subgénero que ya no está en la lista, una fuente borrada…)."""
    rotas = Counter()
    for nombre, e in ent.items():
        for r in e.get("relaciones") or []:
            if not r["obligatoria"] or r["por"] not in e["esquema"].get("properties", {}) or not e.get("en"):
                continue
            if not (hay := _claves(ent, r["con"], lector)):      # la tabla aún no está (datos de antes de tenerla): eso lo mira el contrato de cada fase
                continue
            for c in e["en"]:
                for _, f in lector.filas(c):
                    v = f.get(r["por"])
                    for x in v if isinstance(v, list) else [v] if v else []:
                        if x not in hay:
                            rotas[f"{nombre}.{r['por']} → {r['con']} «{x}»"] += 1
    return [f"{k}: no existe (en {n})" for k, n in rotas.most_common(50)]


def procedencia(discos: list[dict], props: dict) -> dict[str, float]:
    """De cada dato que puede venir de varios sitios, en qué parte de los discos que lo tienen está apuntado de cuál vino."""
    res = {}
    for campo, p in props.items():
        en = p.get("apunta")
        if en and (con := [d for d in discos if d.get(campo)]):
            res[campo] = 100 * sum(bool(d.get(en)) for d in con) / len(con)
    fotos = [d["portada"] for d in discos if d.get("portada")]
    if fotos:
        res["portada"] = 100 * sum(imagenes.origen(u) is not None for u in fotos) / len(fotos)
    return res


def fotos_fuera_de_orden(discos: list[dict], fichas: dict[str, dict], copias: fotos.Copias) -> list[str]:
    """Mensajes 686, 693 y 737: nuestra copia siempre que exista, Deezer solo si no hay otra y ningún disco sin foto si hay alguna que enseñar. Se mira lo que recibe el navegador
    (`fichas`). Y que la que guarda el disco es la primera de las suyas."""
    malos = []
    for d in discos:
        if (r := fichas.get(d.get("id"))) is None:
            continue
        suyas, toca, se_ve = fotos.de_disco(d), next(iter(fotos.para_ensenar(d, copias)), None), r.get("portada") or ""
        if toca and toca["copia"] and not se_ve.startswith("pa:"):
            mal = f"enseña «{se_ve or 'nada'}» y tenemos copia nuestra"
        elif toca and not se_ve:
            mal = f"sin foto, y la hay en {toca['origen']}"
        elif toca and toca["origen"] != "deezer" and se_ve.startswith("dz:"):
            mal = f"enseña la de Deezer y la hay en {toca['origen']}"
        elif suyas and d.get("portada") != suyas[0]["url"]:
            mal = f"guarda «{d.get('portada')}» y la primera de las suyas es «{suyas[0]['url']}»"
        else:
            continue
        malos.append(f"{d['artista']} – {d['titulo']}: {mal}")
    return malos


@comprobacion
@sobre_discos
def modelo_de_datos(c):
    """N9.618 y N9.692 (mensajes 524, 688 y 695): todo lo guardado y todo lo que recibe el navegador cumple data/modelo.yaml (tipos, obligatorios y ningún dato sin
    definir) y sus uniones apuntan a algo que existe."""
    m, lector = modelo(), Lector(c.discos)
    ent = m["entidades"]
    n, malos = mirar(ent, lector)
    web, malos_web = mirar(m["ficheros_web"], lector)
    malos += malos_web + uniones_rotas(ent, lector)
    artistas = _claves(ent, "artista", lector)
    solos = sum(1 for d in c.discos if d.get("mbid_artistas") and artistas.isdisjoint(d["mbid_artistas"]))
    de_quien, minimo = procedencia(c.discos, ent["disco"]["esquema"]["properties"]), float(c.umb.get("procedencia_pct_min", 99))
    malos += [f"{k}: solo se sabe de dónde sale en el {v:.1f} % de los discos (mínimo {minimo:g} %)" for k, v in de_quien.items() if v < minimo]
    fichas = {r["id"]: r for _, r in lector.filas("site/data/d/*.json#r")}
    malos += fotos_fuera_de_orden(c.discos, fichas, fotos.copias(ruta))
    origen = ", ".join(f"{k} {v:.1f} %" for k, v in de_quien.items())
    return R("fallo" if malos else "ok", len(malos),
             f"datos que no cumplen data/modelo.yaml, de {sum(n.values())} guardados ({len(n)} entidades) y {sum(web.values())} de los que recibe el navegador ({len(web)} clases de "
             f"fichero); discos sin artista {sum(not d.get('mbid_artistas') for d in c.discos)}, con un artista aún sin ficha {solos}; se sabe de quién es cada dato: {origen or 'sin datos'}", malos[:50])
