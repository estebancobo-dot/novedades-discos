"""Qué subgénero nuestro es una etiqueta («nordicana», «blackgaze», «Finnish Death Metal»), sin red ni IA (N9.676).

`clasificar` la pregunta al leer cada disco: no hay una fase aparte ni etiquetas pendientes. En este orden:
  1. el árbol de géneros de MusicBrainz (data/generos_musicbrainz.txt): se sube de género en género hasta el primero que conocemos, y si no
     está con ese nombre, sin mirar los espacios («blackmetal»). Si además acaba en otro nuestro, valen los dos («post-britpop»). Si solo lleva a otros, es
     de fuera, acabe como acabe («afro-beat» no es «beat»; «UK garage» no es garage rock);
  2. si MusicBrainz no la conoce o no la cuelga de ninguno, un alias de la taxonomía al final de la etiqueta («Finnish Death Metal»).
data/mapeo_etiquetas.csv guarda además lo que ya respondieron personas, Claude y Wikidata: eso manda y no se recalcula.
Hasta el 26-dic-2026 las nuevas se consultaban en Wikidata una a una (33 min la última carga) y había que clasificar dos veces; medido con
709 discos de Wikipedia y la muestra revisada, sale lo mismo. Nunca se crean subgéneros: solo se apunta a los que ya existen.

    python -m scraper.mapear --propuestas     → data/propuestas_subgenero.yaml: géneros que no llegan a ninguno nuestro, con sus discos"""
from __future__ import annotations

import functools
import re
import sys
from collections import Counter

from .ficheros import escribir
from .clasificar import Taxonomia, _de_los_que_es_un_tipo, arbol_musicbrainz, cargar_mapeo
from .config import cargar_config, ruta
from .util import normalizar


def alias_final(etiqueta: str, tax: Taxonomia) -> str | None:
    """El alias de la taxonomía en que termina la etiqueta: en inglés el género va al final («Finnish Death Metal» → death metal; «female fronted punk» → punk;
    «punk funk» no es punk). Gana el más largo; si es de varios o es amplio («noise»), no responde. Con más de seis palabras es un título."""
    tk = normalizar(etiqueta).replace("#", " ").split()
    for a in (" ".join(tk[i:]) for i in range(len(tk) if len(tk) <= 6 else 0)):
        if a in tax.genericas or a in tax.amplios:
            return None
        if a in tax.alias:
            return a if len(tax.alias[a]) == 1 else None
    return None


def por_palabras(etiqueta: str, tax: Taxonomia) -> str | None:
    """Subgénero cuando la etiqueta termina en un alias de la taxonomía."""
    a = alias_final(etiqueta, tax)
    return next(iter(tax.alias[a])) if a else None


@functools.lru_cache(maxsize=1)
def _sin_espacios() -> dict[str, str]:
    """{«blackmetal»: «black metal»}: los nombres de MusicBrainz escritos juntos, si solo son de uno."""
    veces = Counter(g.replace(" ", "") for g in arbol_musicbrainz())
    return {g.replace(" ", ""): g for g in arbol_musicbrainz() if veces[g.replace(" ", "")] == 1}


def por_musicbrainz(etiqueta: str, tax: Taxonomia) -> tuple[set[str], str, list[str]] | None:
    """(subgéneros, familia, camino) del género más cercano que conocemos subiendo por el árbol; vacíos si no llega a ninguno y None si no es un género."""
    n, arbol = normalizar(etiqueta), arbol_musicbrainz()
    if n not in arbol:
        return None
    capa, vistos, camino = [n], {n}, [n]
    while capa:
        capa = [x for x in capa if x not in tax.ajenos]
        subs = {s for x in capa for s in tax.alias.get(x, ())}
        if subs:
            return subs, "", [*camino, *sorted(x for x in capa if x in tax.alias and x != n)]
        fams = [x for x in capa if x in tax.genericas]
        if fams:
            return set(), tax.genericas[fams[0]], [*camino, *(x for x in fams[:1] if x != n)]
        capa = sorted({p for x in capa for p in arbol.get(x, ())} - vistos)
        vistos |= set(capa)
        camino += [x for x in capa[:1] if not any(y in tax.alias or y in tax.genericas for y in capa)]
    return set(), "", camino


def resolver(etiqueta: str, tax: Taxonomia) -> dict:
    """La fila del mapeo de una etiqueta que nadie ha contestado antes."""
    final, mb, etiqueta_mb = alias_final(etiqueta, tax), por_musicbrainz(etiqueta, tax), etiqueta
    if mb is None and (junta := _sin_espacios().get(normalizar(etiqueta).replace(" ", ""))):
        etiqueta_mb, mb = junta, por_musicbrainz(junta, tax)
    if mb and (mb[0] or mb[1]):
        subs, fam, camino = mb
        if subs and final:
            subs = subs | tax.alias[final]
        return {"etiqueta": etiqueta, "subgenero": "|".join(sorted(subs)) or "ninguno", "origen": "musicbrainz", "tipo": "subgenero" if subs else "generica", "familia": fam,
                "nota": "MusicBrainz: " + " → ".join(camino)}
    # MusicBrainz no la coloca bajo ninguno («proto-punk»): decide el nombre. Y las de R&B («New Orleans R&B») cuentan como «R&B»: dan su subgénero, que solo vale si el disco dice más de blues
    padres = _de_los_que_es_un_tipo(normalizar(etiqueta_mb)) if mb else frozenset()
    if final and (not padres or any(x in tax.alias for x in {final, *padres} & tax.ajenos)):
        return {"etiqueta": etiqueta, "subgenero": next(iter(tax.alias[final])), "origen": "palabras", "tipo": "subgenero", "familia": "", "nota": "termina en un alias de la taxonomía"}
    return {"etiqueta": etiqueta, "subgenero": "ninguno", "origen": "musicbrainz", "tipo": "ajeno" if mb else "ninguno", "familia": "",
            "nota": f"género fuera de la taxonomía (MusicBrainz: {' → '.join(mb[2])})" if mb else "no es un género de MusicBrainz ni termina en uno nuestro"}


CALCULADAS = ("musicbrainz", "palabras", "regla")      # se rehacen en cada pasada: si cambia el árbol o un alias, cambian solas


def solo_contestadas(mapeo: dict) -> dict:
    """Las filas que no se calculan: lo que contestaron personas, Claude o Wikidata. De Wikidata, solo cuando dio algo: su «no lo conozco» lo dice mejor el árbol."""
    return {k: f for k, f in mapeo.items() if f.get("subgenero") != "pendiente" and (f.get("origen") or "") not in CALCULADAS
            and not (f.get("origen") == "wikidata" and f.get("subgenero") == "ninguno" and f.get("tipo") != "generica")}


def generica_de(etiqueta: str, nota: str, tax: Taxonomia, por_cadena: bool = True) -> str | None:
    """N9.102-2.1: familia si la etiqueta es una GENÉRICA de familia aunque se marcara «ninguno» (el mapeo la marcó antes de que
    la taxonomía la conociera o Wikidata la dejó «fuera de la taxonomía»). Tres vías, todas con datos que ya tenemos:
      1. la propia etiqueta es una genérica de la taxonomía («blues», «metal», «indie»);
      2. lo es sin el sufijo «music» («country music», «alternative music»);
      3. (Wikidata) su primer antepasado en la cadena es una genérica: «American metal → metal music → …» → metal."""
    n = normalizar(etiqueta)
    if n in tax.genericas:
        return tax.genericas[n]
    if n.endswith(" music") and n[:-6].strip() in tax.genericas:
        return tax.genericas[n[:-6].strip()]
    if por_cadena and nota.startswith("automático: género fuera de la taxonomía") and "→" in nota:
        cadena = [c.strip() for c in nota.split(":", 2)[-1].split("→")]
        if len(cadena) > 1 and normalizar(cadena[1]) in tax.genericas:
            return tax.genericas[normalizar(cadena[1])]
    return None


def tipo_de(fila: dict, tax: Taxonomia, por_cadena: bool = True) -> tuple[str, str]:
    """(tipo, familia) de una fila del mapeo. tipo ∈ subgenero | generica | ajeno | entidad | ruido | ninguno | pendiente
    (data/clasificacion.yaml → mapeo.tipos). «familia» solo para «generica»."""
    sub = fila.get("subgenero") or "pendiente"
    if sub == "pendiente":
        return "pendiente", ""
    if sub != "ninguno":
        return "subgenero", ""
    nota = fila.get("nota") or ""
    fam = generica_de(fila.get("etiqueta", ""), nota, tax, por_cadena)
    if fam:
        return "generica", fam
    if nota.startswith("automático: género fuera de la taxonomía"):
        return "ajeno", ""
    if "no es un género musical" in nota:
        return "entidad", ""
    if fila.get("origen") == "regla":
        return "ruido", ""
    return "ninguno", ""


def completar_mapeo(mapeo: dict, tax: Taxonomia) -> int:
    """Rellena tipo y familia de las filas (idempotente; las de origen «manual» no se tocan). → filas cambiadas."""
    por_cadena = bool((tax.politica.get("mapeo") or {}).get("generica_por_cadena_wikidata", True))
    cambios = 0
    for f in mapeo.values():
        if f.get("origen") == "manual" and f.get("tipo"):
            continue
        tipo, fam = tipo_de(f, tax, por_cadena)
        if (f.get("tipo"), f.get("familia", "")) != (tipo, fam):
            f["tipo"], f["familia"] = tipo, fam
            cambios += 1
    return cambios


RX_FUERA = re.compile(r"género fuera de la taxonomía \((?:MusicBrainz|Wikidata Q\d+): (.*)\)")


def propuestas_subgenero(mapeo: dict, minimo: int = 1) -> list[dict]:
    """N9.103-4.8: etiquetas que son un género musical pero que no llegan a ningún subgénero de la
    taxonomía («ninguno»), ordenadas por nº de discos. Solo es una LISTA para que una persona decida; nunca toca la taxonomía."""
    res = []
    for k, f in mapeo.items():
        if f.get("subgenero") != "ninguno" or f.get("tipo") == "generica":        # «Country Music» ya da la familia country: no falta en la lista
            continue
        m = RX_FUERA.search(f.get("nota") or "")
        veces = int(f.get("veces") or 0)
        if m and veces >= minimo:
            res.append({"etiqueta": f.get("etiqueta") or k, "discos": veces, "cadena": [x.strip() for x in m.group(1).split("→")], "ejemplo": f.get("ejemplo") or ""})
    return sorted(res, key=lambda r: (-r["discos"], r["etiqueta"].lower()))


def escribir_propuestas(mapeo: dict, destino: str, minimo: int = 1) -> int:
    import yaml
    lista = propuestas_subgenero(mapeo, minimo)
    cab = ("# Generado por `python -m scraper.mapear --propuestas` (N9.103-4.8). NUNCA crea subgéneros: son candidatos con el nº de discos\n"
           "# que los tienen; la taxonomía (data/taxonomia.yaml) solo la cambia una decisión explícita.\n")
    with escribir(destino) as fh:
        fh.write(cab + yaml.safe_dump({"total": len(lista), "propuestas": lista}, allow_unicode=True, sort_keys=False, width=140))
    return len(lista)


def main(args: list[str] | None = None) -> int:
    if "--propuestas" not in (sys.argv[1:] if args is None else args):
        print(__doc__)
        return 2
    config = cargar_config()
    destino = ruta("data/propuestas_subgenero.yaml")
    print(f"Propuestas de subgénero: {escribir_propuestas(cargar_mapeo(ruta(config['rutas']['mapeo_etiquetas'])), destino)} etiquetas → {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
