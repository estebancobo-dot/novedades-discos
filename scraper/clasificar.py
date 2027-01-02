"""Clasificación con la taxonomía:  python -m scraper.clasificar

Para cada disco reúne sus etiquetas (pistas de la fuente, géneros de
MusicBrainz, etiquetas de Bandcamp, descripciones) y las traduce a subgéneros
de data/taxonomia.yaml mediante:
  1. los alias de la taxonomía,
  2. data/mapeo_etiquetas.csv (lo que contestaron personas, Claude o Wikidata, una sola vez por etiqueta),
  3. y las demás, al momento, con el árbol de géneros de MusicBrainz (scraper/mapear.py).
Nunca se crean subgéneros nuevos."""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache

from .ficheros import escribir
from . import datos_io, fotos, origenes
from .config import cargar_config, cargar_yaml, ruta
from .http import guardar_json
from .consolidar import (
    ampliaciones, enlaces_muertos, fecha_por_fuentes, ids_unicos, leer_artistas, motivo_no_nuevo, quitar_enlaces_muertos, quitar_etiquetas_sin_artista, unir_duplicados,
    versiones,
)
from .detalles_mb import generos_de_la_copia
from .idioma import motivo_idioma
from .util import de_una_lista, fraccion_no_latina, normalizar

# N9.102-2.5: pesos, umbrales y demás política viven en data/clasificacion.yaml (nada de cifras en el código).
RUTA_POLITICA = "data/clasificacion.yaml"
RUTA_GENEROS = "data/generos_musicbrainz.txt"
# 2.2: el mapeo crece con columnas nuevas al final; un CSV antiguo sin ellas se lee igual (valor vacío).
CAMPOS_CSV = ["etiqueta", "subgenero", "origen", "fecha", "veces", "ejemplo", "nota", "tipo", "familia"]
SIN_RESOLVER = ("pendiente", "", "ninguno")


def cargar_politica(p: str | None = None) -> dict:
    """data/clasificacion.yaml (o `p`). Si el fichero no existe devuelve {}: Taxonomia fallará en voz alta al faltar una clave."""
    try:
        return cargar_yaml(p or RUTA_POLITICA) or {}
    except (OSError, FileNotFoundError):
        return {}


class Taxonomia:
    def __init__(self, datos: dict, politica: dict | None = None):
        """`politica`: contenido de data/clasificacion.yaml; si no se da, se lee el fichero. Las `reglas` de la propia
        taxonomía (datos["reglas"]) tienen prioridad sobre las de la política (así las pruebas fijan lo suyo)."""
        self.politica = cargar_politica() if politica is None else politica
        self.reglas = {**(self.politica.get("reglas") or {}), **(datos.get("reglas") or {})}
        self.datos = datos
        self.generos_extra: set[str] = set()     # los de la copia mensual de MusicBrainz que aún no están en RUTA_GENEROS (los pone `main`)
        self._ruido: dict[str, bool] = {}
        self.largo_max = int(self.regla("etiqueta_largo_max"))
        self.rx_troceo = re.compile(self.regla("separadores_etiqueta"))
        self.pesos = {**(self.politica.get("reglas") or {}).get("pesos_origen", {}), **(datos.get("reglas") or {}).get("pesos_origen", {})}
        if not self.pesos:
            raise KeyError(f"falta reglas.pesos_origen en {RUTA_POLITICA}")
        self.sub: dict[str, dict] = {}
        self.alias: dict[str, set[str]] = defaultdict(set)
        self.genericas: dict[str, str] = {}
        self.ignorar = {normalizar(str(x)) for x in datos.get("ignorar", [])}
        # géneros de fuera de nuestra lista que MusicBrainz no trae con ese nombre, o que son ajenos aunque también sean alias (R&B): `es_ajeno`
        self.ajenos = {normalizar(str(x)) for x in self.reglas.get("generos_ajenos", [])}
        for fam, fd in datos["familias"].items():
            for g in fd.get("genericas", []):
                self.genericas[normalizar(str(g))] = fam
            for grupo, subs in fd["grupos"].items():
                for sid, sd in subs.items():
                    self.sub[sid] = {"id": sid, "nombre": sd.get("nombre", sid), "familia": fam, "grupo": grupo}
                    for a in [sid.replace("-", " ")] + list(sd.get("alias", [])):
                        self.alias[normalizar(str(a))].add(sid)
        # Alias «amplios» (N9.103-4.6): etiquetas demasiado generales para decidir un subgénero por sí solas (taxonomia.yaml → reglas.alias_amplios).
        self.amplios = {normalizar(str(a)): dict(m or {}) for a, m in (self.reglas.get("alias_amplios") or {}).items()}
        minp = int(self.regla("alias_en_texto_min_palabras"))
        largos = [a for a in self.alias if len(a.split()) >= minp or "-" in a]
        largos.sort(key=len, reverse=True)
        self.rx_texto = re.compile(r"\b(" + "|".join(re.escape(a) for a in largos) + r")\b") if largos else None

    def ruido_por_regla(self, n: str) -> bool:
        """N9.103-4.7: la regla «sin palabra de género → ninguno» se calcula al momento (no se guarda una fila por etiqueta en el mapeo)."""
        if n not in self._ruido:
            self._ruido[n] = not tiene_palabra_de_genero(n, self)
        return self._ruido[n]

    def regla(self, clave: str):
        """Una regla de la política; si no está en ningún sitio, error claro (no hay valores escondidos en el código)."""
        if clave not in self.reglas:
            raise KeyError(f"falta la regla «{clave}» en {RUTA_POLITICA} (reglas)")
        return self.reglas[clave]


@lru_cache(maxsize=1)
def arbol_musicbrainz() -> dict[str, frozenset[str]]:
    """Cada género de MusicBrainz con aquellos de los que es un tipo («barber beats» → vaporwave); vacío si no es de ninguno. Otro nombre cuelga del principal."""
    with open(ruta(RUTA_GENEROS), encoding="utf-8") as f:
        filas = [x.rstrip("\n").partition("\t") for x in f if x.strip()]
    arbol: dict[str, set[str]] = defaultdict(set)
    for g, _, p in filas:
        if normalizar(g):          # los que solo tienen nombre en otro alfabeto se quedan sin letras: eran todos el mismo género, vacío
            arbol[normalizar(g)] |= {normalizar(x) for x in p.split(" | ")} - {normalizar(g), ""}
    return {g: frozenset(p) for g, p in arbol.items()}


def generos_musicbrainz() -> frozenset[str]:
    return frozenset(arbol_musicbrainz())


def tiene_palabra_de_genero(etiqueta: str, tax: "Taxonomia") -> bool:
    """¿Nombra algún género? Si no, la etiqueta es casi siempre un músico, un grupo, un disco, un sello o un lugar y no se pregunta. Lo nombra si lleva dentro,
    como palabras enteras, un género de MusicBrainz (2.870 nombres, CC0) o uno de nuestros alias, o si pega una de `raices_de_genero` («jazzwave»).
    N9.676: antes eran 139 palabras puestas a mano aquí, en la taxonomía y en la configuración; con esto se preguntan menos (6.013 por 6.310) y se escapan menos discos (249 por 377)."""
    t = re.findall(r"[a-z0-9&'\-]+", normalizar(etiqueta).replace("#", " "))
    trozos = {" ".join(t[i:j]) for i in range(len(t)) for j in range(i + 1, min(len(t), i + 6) + 1)}
    if not trozos.isdisjoint(tax.alias) or not trozos.isdisjoint(tax.genericas) or not trozos.isdisjoint(tax.generos_extra) or not trozos.isdisjoint(generos_musicbrainz()):
        return not (t[-1] in tax.regla("finales_que_no_son_genero") and " ".join(t) not in generos_musicbrainz())
    pegado = "".join(t)
    return any(r in pegado for r in tax.regla("raices_de_genero"))


def _nuestra(n: str, tax: "Taxonomia", mapeo: dict) -> frozenset[str]:
    """Géneros grandes nuestros que nombra esa palabra (por alias, genérica o tabla de etiquetas)."""
    if n in tax.alias:
        return frozenset(tax.sub[s]["familia"] for s in tax.alias[n])
    fam, fila = tax.genericas.get(n) or es_generica_mapeada(mapeo.get(n)), mapeo.get(n) or {}
    if fam:
        return frozenset({fam})
    return frozenset(tax.sub[s]["familia"] for s in fila.get("subgenero", "").split("|") if s in tax.sub) if fila.get("subgenero") not in SIN_RESOLVER else frozenset()


def de_que_es(n: str, tax: "Taxonomia", mapeo: dict) -> frozenset[str] | None:
    """N9.676: géneros grandes nuestros de esa palabra; {""} si es un género de fuera de la lista (pop, jazz, hip hop, house…) y None si no es un género. Lo dice MusicBrainz:
    antes solo contaban como de fuera 45 palabras puestas a mano, y un disco de pop y R&B con un «electropop» suelto salía en dark wave. Un tipo de algo nuestro es nuestro
    («barber beats» es vaporwave): se sube por el árbol hasta el primero que lo sea."""
    if n in tax.ignorar:
        return None
    arbol = arbol_musicbrainz()
    capa, vistos = {n}, set()
    while capa:
        nuestras = frozenset().union(*(_nuestra(x, tax, mapeo) for x in capa if x not in tax.ajenos))
        if nuestras:
            return nuestras
        vistos |= capa
        capa = {p for x in capa if x not in tax.ajenos for p in arbol.get(x, ())} - vistos
    return frozenset({""}) if n in arbol or n in tax.ajenos else None


@lru_cache(maxsize=None)
def _de_los_que_es_un_tipo(n: str) -> frozenset[str]:
    arbol, todos, capa = arbol_musicbrainz(), set(), {n}
    while capa:
        capa = {p for x in capa for p in arbol.get(x, ())} - todos
        todos |= capa
    return frozenset(todos)


def _resolver_amplios(amp: list, puntos: Counter, tax: Taxonomia) -> list[dict]:
    """Aplica los alias amplios sobre los puntos firmes (los de alias normales; no dependen del orden). Cada entrada de `amp` es
    (alias, subgénero, origen, etiqueta, peso, via). Modos (taxonomia.yaml → reglas.alias_amplios):
      con_apoyo : solo suma si el disco ya tiene otro subgénero firme de la misma familia (experimental sin rock no es experimental-rock);
      sin_mayor : solo suma si ningún otro subgénero firme tiene más puntos que el que recibiría (pop rock cede ante un género principal);
      sin_rival : no suma si alguno de `rivales` tiene puntos firmes (hard rock no es «clásico» si el disco es post-grunge o alternativo).
    Devuelve las evidencias de lo que sí suma."""
    firmes = dict(puntos)
    suma: Counter = Counter()
    for a, s, _o, _e, peso, _v in amp:
        suma[(a, s)] += peso
    ok = set()
    for (a, s), pts in suma.items():
        modo = tax.amplios[a].get("modo", "con_apoyo")
        otros = {k: v for k, v in firmes.items() if k != s}
        fam = {tax.sub[s]["familia"]}
        if modo == "con_apoyo":
            bien = any(tax.sub[k]["familia"] in fam for k in otros)
        elif modo == "sin_mayor":
            bien = max(otros.values(), default=0) <= firmes.get(s, 0) + pts
        elif modo == "sin_rival":
            bien = not any(r in firmes and r != s for r in tax.amplios[a].get("rivales", []))
        else:
            raise ValueError(f"alias_amplios «{a}»: modo «{modo}» desconocido (con_apoyo | sin_mayor | sin_rival)")
        if bien:
            ok.add((a, s))
    evid = []
    for a, s, o, e, peso, v in amp:
        if (a, s) in ok:
            puntos[s] += peso
            evid.append({"fuente": o, "etiqueta": e, "peso": peso, "subgenero": s, "via": v})
    return evid


def _trocear(etiqueta: str, rx) -> list[str]:
    partes = rx.split(etiqueta)
    return [etiqueta] + [p for p in partes if p and p != etiqueta]


def correcciones_etiquetas() -> dict[str, str]:
    """N9.422: etiqueta normalizada → subgénero (o «ninguno») de data/correcciones_etiquetas.yaml; manda sobre lo resuelto solo."""
    from .config import RAIZ, cargar_yaml
    p = os.path.join(RAIZ, "data/correcciones_etiquetas.yaml")      # vive en `main`, con las reglas: no es un dato de la máquina
    c = (cargar_yaml(p) or {}).get("correcciones") or {} if os.path.exists(p) else {}
    return {normalizar(e): sub for sub, es in c.items() for e in es}


def _corregir(mapeo: dict[str, dict]) -> dict[str, dict]:
    """Se corrige al leer. Una corrección que se quite del fichero deja de valer: la etiqueta vuelve a preguntarse (se quedaba escrita en la tabla para siempre)."""
    corr = correcciones_etiquetas()
    for k, r in mapeo.items():
        if r.get("origen") == "correccion" and k not in corr:
            r.update(subgenero="pendiente", origen="", nota="corrección retirada", tipo="", familia="")
    for k, sub in corr.items():
        r = mapeo.get(k)
        if r and r.get("subgenero") != sub:
            r.update(subgenero=sub, origen="correccion", nota="corregida a mano (data/correcciones_etiquetas.yaml)", tipo="ninguno" if sub == "ninguno" else "subgenero", familia="")
    return mapeo


def cargar_mapeo(p: str) -> dict[str, dict]:
    """Lee el mapeo. Retrocompatible (2.2): un CSV sin las columnas tipo / familia se lee igual, con valores vacíos."""
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8", newline="") as f:
        filas = {normalizar(r["etiqueta"]): r for r in csv.DictReader(f)}
    for r in filas.values():
        for c in CAMPOS_CSV:
            if r.get(c) is None:
                r[c] = ""
    return _corregir(filas)


def es_generica_mapeada(fila: dict | None) -> str | None:
    """Familia si la fila del mapeo es una genérica de familia (tipo «generica»); si no, None."""
    if fila and fila.get("tipo") == "generica" and fila.get("familia"):
        return fila["familia"]
    return None


def guardar_mapeo(p: str, mapeo: dict[str, dict]):
    """Escritura atómica (archivo temporal + renombrado): quien lea la tabla a la vez nunca ve
    un archivo a medias."""
    with escribir(p, newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_CSV)
        w.writeheader()
        for k in sorted(mapeo):
            w.writerow({c: mapeo[k].get(c, "") for c in CAMPOS_CSV})


def nombres_propios(discos: list[dict], tax: Taxonomia) -> set[str]:
    """Nombres de artistas y sellos del conjunto: como etiqueta no dicen nada del género. Menos los que son un género de la taxonomía (N9.585):
    hay un grupo «Outlaw Country» y otro «Dreamwave», y por ellos esas etiquetas dejaban de contar para todos los discos."""
    nombres = {normalizar(n) for d in discos for n in [d.get("artista"), *re.split(r"\s*[/,]\s*", d.get("sello") or "")]}
    return nombres - {""} - set(tax.alias) - set(tax.genericas)


def etiquetas_de(d: dict, tax: Taxonomia) -> list[tuple[str, str]]:
    """(etiqueta, origen) de un disco."""
    out = []
    for e in d.get("etiquetas_originales", []):
        out.append((e, "fuente"))
    mbbc = d.get("etiquetas_musicbrainz_bandcamp", [])
    nmb, ntop = int(tax.regla("max_etiquetas_musicbrainz")), int(tax.regla("musicbrainz_top_n"))
    for i, e in enumerate(mbbc[:nmb]):
        out.append((e, "musicbrainz_top" if i < ntop else "musicbrainz"))
    for x in d.get("etiquetas_extra", []):
        out.append((x["etiqueta"], x["origen"]))
    return out


def _conocida_entera(n: str, tax: Taxonomia, mapeo: dict) -> bool:
    """La etiqueta entera ya dice algo: no se trocea ("Folk, World, & Country" de Discogs es una
    categoría amplia; sus trozos "Folk" y "Country" dirían más de lo que dice)."""
    return (n in tax.ignorar or n in tax.alias or n in tax.genericas
            or (n in mapeo and (mapeo[n]["subgenero"] not in SIN_RESOLVER or es_generica_mapeada(mapeo[n]))))


def _sin_genero_ajeno(d: dict, tax: Taxonomia, r: dict) -> bool:
    """El disco no trae etiquetas de género de los servicios (MusicBrainz, Discogs, Deezer...) o
    solo genéricas nuestras ("blues", "rock"). Las de la propia fuente en estas webs son nombres de
    músicos y secciones ("Album Reviews"). Si trae "soul" o "jazz" de un servicio, no se le pone familia."""
    return r["familias_genericas"] != [] or not any(o != "fuente" for _, o in etiquetas_de(d, tax))


def historial_pasadas(previo: dict | None, actual: dict, maximo: int = 30) -> list[dict]:
    """N9.103-4.9: historial de pasadas de clasificar (version_reglas, discos, cambios de subgénero). Se conserva el de la
    pasada anterior y se añade la anterior misma; una pasada repetida (misma fecha y versión) sustituye a la suya en lugar de duplicarse."""
    hist = list((previo or {}).get("historial") or [])
    if previo:
        hist.append({k: previo.get(k) for k in ("fecha", "version_reglas", "huella", "discos", "cambian_subgenero", "acierto")})
    vistos, res = set(), []
    for h in reversed(hist):
        clave = (h.get("fecha"), h.get("version_reglas"), h.get("huella"))
        if clave not in vistos and clave != (actual.get("fecha"), actual.get("version_reglas"), actual.get("huella")):
            vistos.add(clave)
            res.append(h)
    return list(reversed(res))[-maximo:]


def acierto_muestra(discos: list[dict]) -> dict | None:
    """N9.103-4.9: % de acierto de esta pasada contra la muestra revisada (data/revision_clasificacion.csv), por conjunto
    (calibracion | prueba). Solo cuentan las filas revisadas; sin muestra o sin revisadas → None. Usa la medición de scraper.validar (import
    tardío: validar importa este módulo). Nunca hace fallar la clasificación, pero lo dice."""
    try:
        from .validar import leer_muestra, medir_muestra
        m = medir_muestra(leer_muestra(), discos)
    except Exception as e:                       # noqa: BLE001
        print(f"::warning title=Acierto de los géneros::no se ha podido medir con la muestra revisada: {type(e).__name__}: {e}", flush=True)
        return None
    res = {c: round(100 * v["bien"] / v["revisadas"], 1) for c, v in m.items() if v["revisadas"]}
    return res or None


MOTIVO_SIN_DATOS = "clasificación: sin datos aún (fuente mixta y ninguna etiqueta; se reintenta al llegar etiquetas)"
MOTIVO_NO_NUESTRO = "clasificación: fuente mixta y ningún subgénero de la taxonomía"


def motivo_fuente_mixta_sin_subgenero(r: dict) -> str:
    """N9.103-4.10: un disco de fuente mixta sin ninguna etiqueta es «sin datos» (puede entrar cuando lleguen etiquetas: clasificar
    se rehace entero desde los candidatos en cada pasada); con etiquetas que no apuntan a nuestra taxonomía es «no es nuestro»."""
    return MOTIVO_SIN_DATOS if r.get("motivo_sin_subgenero") == "sin_etiquetas" else MOTIVO_NO_NUESTRO


def interpretar(d: dict, tax: Taxonomia, mapeo: dict) -> dict:
    """Capa 1 de 3 (N9.103-4.13): LEE las etiquetas y descripciones del disco y las traduce a puntos por subgénero, familias genéricas y
    rastro de evidencias. No decide nada: no hay umbrales de salida aquí. Una etiqueta que no está en `mapeo` se resuelve al momento y se añade."""
    from .mapear import resolver          # import tardío: mapear importa este módulo
    puntos: Counter = Counter()
    evid: list[dict] = []
    amp: list[tuple] = []                      # alias amplios pendientes de resolver (N9.103-4.6)
    familias_gen, familias_gen_fuertes = set(), set()
    fuerte_min = int(tax.regla("generica_fuerte_min_peso"))
    voz: dict[str, dict] = defaultdict(dict)      # N9.676: lo que dice el disco de cada género grande y de lo ajeno (""): {género grande: {(palabra, fuente): peso}}
    suyo = {normalizar(d.get("artista") or ""), normalizar(d.get("titulo") or "")}

    def apunta(palabra: str, origen: str, peso: int):
        for fam in de_que_es(palabra, tax, mapeo) or ():
            if fam or palabra not in suyo:         # el grupo Darkside o el disco «MAD!» no son del género que se llama así
                voz[fam].setdefault((palabra, origen.replace("_top", "")), peso)      # la misma palabra de la misma fuente cuenta una vez
    for etiqueta, origen in etiquetas_de(d, tax):
        entera = normalizar(etiqueta)
        trozos = [etiqueta] if _conocida_entera(entera, tax, mapeo) else _trocear(etiqueta, tax.rx_troceo)
        peso = tax.pesos.get(origen, 1)
        for trozo in trozos:
            n = normalizar(trozo)
            if not n or n in tax.ignorar:
                continue
            if (len(trozos) == 1 or trozo != etiqueta) and n not in mapeo and n not in tax.alias and n not in tax.genericas and len(n) <= tax.largo_max and not tax.ruido_por_regla(n):      # la lista entera no: se resuelven sus partes. Un nombre, título, lugar o sello no se apunta (N9.103-4.7)
                mapeo[n] = {**resolver(trozo, tax), "ejemplo": f"{d['artista']} – {d['titulo']}"}
            fam_map = es_generica_mapeada(mapeo.get(n))
            apunta(n, origen, peso)
            if n in tax.alias:
                for s in tax.alias[n]:
                    if n in tax.amplios:
                        amp.append((n, s, origen, trozo, peso, "alias"))
                        continue
                    puntos[s] += peso
                    evid.append({"fuente": origen, "etiqueta": trozo, "peso": peso, "subgenero": s, "via": "alias"})
            elif n in tax.genericas or fam_map:
                fam = tax.genericas.get(n) or fam_map
                familias_gen.add(fam)
                if peso >= fuerte_min:
                    familias_gen_fuertes.add(fam)
                evid.append({"fuente": origen, "etiqueta": trozo, "peso": peso, "subgenero": None, "familia": fam,
                             "via": "generica" if n in tax.genericas else "mapeo_generica"})
            elif n in mapeo:
                for s in mapeo[n]["subgenero"].split("|"):
                    if s in tax.sub:
                        puntos[s] += peso
                        evid.append({"fuente": origen, "etiqueta": trozo, "peso": peso, "subgenero": s, "via": "mapeo"})
    if tax.rx_texto:
        for texto in d.get("descripciones", []):
            for m in sorted(set(tax.rx_texto.findall(normalizar(texto)))):
                apunta(m, "descripcion", tax.pesos["descripcion"])
                for s in tax.alias[m]:
                    if m in tax.amplios:
                        amp.append((m, s, "descripcion", m, tax.pesos["descripcion"], "descripcion"))
                        continue
                    puntos[s] += tax.pesos["descripcion"]
                    evid.append({"fuente": "descripcion", "etiqueta": m, "peso": tax.pesos["descripcion"], "subgenero": s, "via": "descripcion"})
    if amp:
        evid += _resolver_amplios(amp, puntos, tax)
    # si dice «synth-pop», su «pop» y su «electronic» son lo mismo dicho en general, no otro género
    generales = frozenset().union(*(_de_los_que_es_un_tipo(n) for f, v in voz.items() if f for n, _ in v))
    voz[""] = {k: p for k, p in voz[""].items() if k[0] not in generales}
    return {"puntos": puntos, "evid": evid, "familias_gen": familias_gen, "familias_gen_fuertes": familias_gen_fuertes,
            "voz": {f: sum(v.values()) for f, v in voz.items()}, "ajenas": sorted(voz[""])}


def decidir(d: dict, tax: Taxonomia, lectura: dict) -> dict:
    """Capa 2 de 3 (N9.103-4.13): con lo interpretado decide los subgéneros del disco (géneros ajenos, apoyo mínimo, máximo) y
    el motivo si se queda sin ninguno. Solo aplica la política (data/clasificacion.yaml); no toca el disco ni el mapeo."""
    puntos, evid = lectura["puntos"], lectura["evid"]
    familias_gen, familias_gen_fuertes = lectura["familias_gen"], lectura["familias_gen_fuertes"]
    voz = dict(lectura["voz"])
    de_fuera, mayor = voz.pop("", 0), max(voz.values(), default=0)
    cabe = lambda f: voz.get(f, 0) >= float(tax.regla("familia_minimo_ajeno")) * de_fuera
    # Dos fuentes o más dicen que es de otra música: tampoco vale el género de la revista que lo reseña (`aplicar`). Con una sola no basta: Deezer llama «Electro» al synth-pop.
    niega = {f for f in tax.datos["familias"] if not cabe(f)} if de_fuera >= int(tax.regla("ajenos_min")) and len({o for _, o in lectura["ajenas"]}) > 1 else set()
    # N0.26: un disco cuyas etiquetas son sobre todo de géneros ajenos (Stray Kids: k-pop, trap, pop rap… y un «electropop» que cae en
    # synth-pop) no es nuestro por esa sola etiqueta. Se compara el peso de lo ajeno con el del mejor subgénero propio.
    ajenos_et = [(e, o) for e, o in etiquetas_de(d, tax) if normalizar(e) in tax.ajenos]
    ajeno = sum(tax.pesos.get(o, 1) for e, o in ajenos_et)
    if puntos and ajeno >= max(int(tax.regla("ajenos_min")), float(tax.regla("ajenos_ratio")) * max(puntos.values())):
        evid += [{"fuente": o, "etiqueta": e, "peso": tax.pesos.get(o, 1), "subgenero": None, "via": "ajeno"} for e, o in ajenos_et]
        return {"subgeneros": [], "familias_genericas": sorted(filter(cabe, familias_gen)), "familias_suman": [], "puntos": dict(puntos), "niega": niega,
                "ajenos": ajeno, "evidencia": _evidencia_final(evid, set(), tax), "motivo_sin_subgenero": "ajenos" if d.get("requiere_subgenero") else "de_otro_genero"}
    orden = [s for s, _ in sorted(puntos.items(), key=lambda kv: (-kv[1], kv[0]))]
    # N9.676: de los géneros grandes se queda el del subgénero principal y los que tienen al menos `familia_minimo_relativo` de lo que se dice del más citado; y todos,
    # también ese, `familia_minimo_ajeno` de lo que se dice de los géneros de fuera de la lista. Si no queda ninguno, el disco entra pero no se le inventa un género.
    fijo = tax.sub[orden[0]]["familia"] if orden else None
    quedan = {f for f, v in voz.items() if (f == fijo or v >= float(tax.regla("familia_minimo_relativo")) * mayor) and cabe(f)}
    maxs = int(tax.regla("max_subgeneros"))
    # Un subgénero secundario necesita al menos esta parte del apoyo del principal: una etiqueta suelta
    # de MusicBrainz ("classic rock" en un disco de black metal) no basta (reglas.apoyo_minimo_relativo).
    tope = max(puntos.values(), default=0) * float(tax.regla("apoyo_minimo_relativo"))
    subs = [s for s in orden if puntos[s] >= tope and tax.sub[s]["familia"] in quedan][:maxs]
    suman = set(tax.regla("genericas_suman_familia") or [])
    entraba = puntos or familias_gen_fuertes & suman or (familias_gen and not d.get("requiere_subgenero"))
    familias_gen, familias_gen_fuertes = familias_gen & quedan, familias_gen_fuertes & quedan
    if entraba and not subs and (puntos or not familias_gen):
        evid += [{"fuente": o, "etiqueta": n, "peso": tax.pesos.get(o, 1), "subgenero": None, "via": "ajeno"} for n, o in lectura["ajenas"]]
        return {"subgeneros": [], "familias_genericas": [], "familias_suman": [], "puntos": dict(puntos), "niega": niega,
                "ajenos": de_fuera, "evidencia": _evidencia_final(evid, set(), tax), "motivo_sin_subgenero": "de_otro_genero"}
    motivo = None
    if not subs:
        if familias_gen:
            motivo = "solo_genericas"
        elif not etiquetas_de(d, tax) and not d.get("descripciones"):
            motivo = "sin_etiquetas"
        elif niega and not d.get("requiere_subgenero"):
            motivo = "de_otro_genero"
            evid += [{"fuente": o, "etiqueta": n, "peso": tax.pesos.get(o, 1), "subgenero": None, "via": "ajeno"} for n, o in lectura["ajenas"]]
        else:
            motivo = "sin_reconocer"
    return {"subgeneros": subs, "familias_genericas": sorted(familias_gen),
            "familias_suman": sorted(familias_gen_fuertes & suman), "puntos": dict(puntos), "niega": niega,
            "evidencia": _evidencia_final(evid, set(subs), tax), "motivo_sin_subgenero": motivo}


def clasificar_disco(d: dict, tax: Taxonomia, mapeo: dict) -> dict:
    """Decide los subgéneros de un disco (modelo «puntos»): interpretar → decidir (N9.103-4.13). Además de la decisión devuelve su rastro
    (N9.102-2.3): `evidencia` (qué etiqueta, de qué fuente, con qué peso y a qué subgénero apunta) y `motivo_sin_subgenero`."""
    lectura = interpretar(d, tax, mapeo)
    if not lectura["puntos"] and not lectura["ajenas"]:            # nada dice de qué es: se mira en qué sección lo puso la revista («Punk Reviews»)
        sin = [" ".join(p[:-1]) if len(p := e.split()) > 1 and p[-1].lower() in tax.regla("secciones_de_genero") else e for e in d.get("etiquetas_originales", [])]
        if sin != d.get("etiquetas_originales", []):
            d = {**d, "etiquetas_originales": sin}
            lectura = interpretar(d, tax, mapeo)
    return decidir(d, tax, lectura)


def _evidencia_final(evid: list[dict], subs: set[str], tax: Taxonomia) -> list[dict]:
    """Rastro guardado por disco: cada evidencia con `usada` (¿apoya un subgénero que quedó? las genéricas y las de
    géneros ajenos cuentan como usadas si determinaron la familia o la salida). Recortado a evidencia.max_por_disco."""
    pol = tax.politica.get("evidencia") or {}
    if not pol.get("guardar", True):
        return []
    out = [{**e, "usada": (e["subgenero"] in subs) if e["subgenero"] else True} for e in evid]
    out.sort(key=lambda e: (not e["usada"], -e["peso"]))
    return out[:int(pol.get("max_por_disco", 40))]


def familias_de(subs: list[str], fam_fuentes: set[str], tax, regla: str = "si_no_hay_subgeneros_claros") -> set[str]:
    """Familias de un disco: las de sus subgéneros; la de sus fuentes especializadas solo cuenta si no tiene ninguno (decidido por el usuario el 29-nov:
    antes, Bryan Adams o Twisted Teens entraban en Country solo por la fuente). Con regla "siempre" (reglas.familia_de_la_fuente) siempre se suma."""
    fam_subs = {tax.sub[s]["familia"] for s in subs}
    return fam_subs if fam_subs and regla != "siempre" else fam_subs | set(fam_fuentes)


def aplicar(d: dict, r: dict, fuentes: dict, tax: Taxonomia, familia_fuente: str, min_resenas_album: int,
            listas_bastan: bool = False) -> tuple[set[str], str | None]:
    """Capa 3 de 3 (N9.103-4.13): aplica la decisión de `decidir` al disco según su fuente y su tipo: devuelve (familias, motivo de descarte o None).
    No escribe en el disco; quien llama lo hace (así la misma regla vale en la pasada y en las pruebas de equivalencia)."""
    subs = r["subgeneros"]
    fam_fuentes = {fuentes[x["id"]].get("familia") for x in d["fuentes"]
                   if x["id"] in fuentes and not fuentes[x["id"]].get("mixta")} - {None, "todas", "ninguna"}
    if r.get("motivo_sin_subgenero") == "de_otro_genero":      # N9.676: entra igual que antes; ni la revista ni nadie le pone un género que no tiene
        fam_fuentes = set()
    # Vince Staples y Jill Scott salían en Country porque los reseña Glide: siguen en la web, sin ese género
    fam_fuentes -= r.get("niega", set())
    familias = familias_de(subs, fam_fuentes, tax, familia_fuente)
    if familias:
        familias |= set(r["familias_suman"])
    if not familias and not d.get("requiere_subgenero"):
        familias = set(r["familias_genericas"])
    motivo = None
    elegido = r.get("motivo_sin_subgenero") == "de_otro_genero" or listas_bastan and any(x.get("rol") == "lista_anual" for x in d["fuentes"])      # N9.665: sale en una lista de lo mejor del año: entra aunque no sea de ninguno de nuestros géneros
    tipo_dz = (d.get("deezer") or {}).get("tipo")
    if descarta_tipo_deezer(d, min_resenas_album):
        motivo = f"clasificación: {tipo_dz.upper()} según Deezer"
    elif d.get("requiere_subgenero"):
        por_defecto = {fuentes[x["id"]].get("familia_sin_subgenero") for x in d["fuentes"] if x["id"] in fuentes} - {None}
        if not subs and r["familias_suman"]:
            familias = set(r["familias_suman"])       # "country" o "blues" explícito y con peso: basta
        elif not subs and por_defecto and _sin_genero_ajeno(d, tax, r):
            familias = por_defecto                    # sin ninguna etiqueta de género: la de la fuente
        elif elegido:
            pass
        elif not subs:
            motivo = motivo_fuente_mixta_sin_subgenero(r)
    if not familias and not motivo and not elegido:
        motivo = "clasificación: sin familia reconocible"
    return familias, motivo


_RX_DOS_CARAS = re.compile(r"\w[\"”’']?\s*/\s*[\"“‘']?\w")      # «Nothing But a Child / On The Road to Bethlehem»: un disco pequeño de dos canciones


def sencillo_de_adelanto(d: dict) -> bool:
    """N9.603: Deezer solo tiene el sencillo que se llama como el álbum. MusicBrainz confirma como álbum 155 de esos y de verdad solo llama sencillo a unas
    decenas en todo el catálogo; se descartaban 87 más («California Cowgirl»…). Solo se cree a Deezer si el disco lo trae él mismo o su título son dos canciones."""
    dz = d.get("deezer") or {}
    if dz.get("tipo") != "single" or (dz.get("pistas") == 2 and _RX_DOS_CARAS.search(d.get("titulo") or "")):
        return False
    return bool({x["id"] for x in d.get("fuentes") or []} - {"radar_deezer"})


def quitar_adelanto(d: dict) -> None:
    """Lo que era del sencillo (canciones, número de pistas, portada, enlace) no es del álbum."""
    dz = d["deezer"]
    if d.get("pistas") == dz.get("pistas") and not d.get("tipo_verificado"):
        origenes.poner(d, "pistas", None, None)
    if d.get("canciones_origen") != "musicbrainz":
        d["canciones"] = [c for c in d.get("canciones") or [] if len(d["canciones"]) > int(dz.get("pistas") or 1)]
    if (d.get("enlaces") or {}).get("deezer") == dz.get("url"):
        d["enlaces"] = {k: v for k, v in d["enlaces"].items() if k != "deezer"}
    d["deezer"] = {}
    fotos.quitar(d, dz.get("portada"))


def descarta_tipo_deezer(d: dict, min_resenas_album: int = 2) -> bool:
    """Deezer dice "single" o "EP" y nada lo contradice (ni varias reseñas ni `sencillo_de_adelanto`)."""
    if sencillo_de_adelanto(d):
        return False
    tipo = (d.get("deezer") or {}).get("tipo")
    n_resenas = len({r["fuente"].split(":")[0] for r in d.get("resenas", [])})
    return tipo in ("ep", "single") and not d.get("tipo_verificado") and n_resenas < min_resenas_album


def _leer_json_o(p: str, defecto):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def _sha(*partes) -> str:
    h = hashlib.sha1()
    for p in partes:
        h.update(p if isinstance(p, bytes) else str(p).encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()[:12]


def version_reglas(tax_datos: dict, mapeo: dict, reglas_config: dict | None = None, politica: dict | None = None) -> str:
    """T-C4: huella de todo lo que decide una clasificación (taxonomía + mapeo de etiquetas resuelto + reglas de config).
    Cambiar un alias, un peso o una fila del mapeo cambia la huella; el orden de las claves, las cifras de «veces» y las filas que se calculan solas, no."""
    from .mapear import solo_contestadas
    mapeo = solo_contestadas(mapeo)
    fijo = {e: m.get("subgenero", "") for e, m in sorted(mapeo.items()) if m.get("subgenero")}
    fijo.update({e: "generica:" + m["familia"] for e, m in sorted(mapeo.items()) if es_generica_mapeada(m)})
    politica = cargar_politica() if politica is None else politica          # los pesos y umbrales también deciden
    return _sha(json.dumps(tax_datos, sort_keys=True, default=str, ensure_ascii=False),
                json.dumps(fijo, sort_keys=True, ensure_ascii=False), json.dumps(reglas_config or {}, sort_keys=True, default=str),
                json.dumps(politica, sort_keys=True, default=str, ensure_ascii=False))


def _bytes(p: str) -> bytes:
    try:
        with open(p, "rb") as f:
            return f.read()
    except OSError:
        return b""


def _huella_entradas(config: dict, rutas: dict, version: str, ventana) -> str:
    """T-D2: huella de lo que lee `clasificar` (reglas + entradas) y del propio programa: con código nuevo y los mismos datos decía «sin cambios» y se quedaba el
    resultado viejo, también en las Pruebas. Si no cambia nada, repetir la pasada da lo mismo."""
    try:
        desc = [x for x in datos_io.leer(config, "descartado", []) if not x["motivo"].startswith(("clasificación:", "no es un disco"))]       # lo que la propia clasificación añade no cuenta
    except (ValueError, KeyError, TypeError):
        desc = None
    aqui = os.path.dirname(os.path.abspath(__file__))
    codigo = _sha(*(_bytes(os.path.join(aqui, f)) for f in ("clasificar.py", "consolidar.py", "fusion.py", "mapear.py", "util.py")))
    return _sha(version, codigo, datos_io.huella(config, "candidato"), json.dumps(desc, sort_keys=True, ensure_ascii=False), _bytes(ruta(rutas["fuentes"])),
                _bytes(ruta("data/revision_descartes.csv")), _bytes(ruta(RUTA_GENEROS)), json.dumps(sorted(generos_de_la_copia(config))), json.dumps(config.get("consolidacion") or {}, sort_keys=True, default=str),
                json.dumps(ventana))


def depurar_guardados(config) -> int:
    """N9.108/N9.107: sin candidatos (solo viven en la caché de Actions, no en `datos`) no se puede reclasificar, pero sí aplicar a los discos ya
    guardados las reglas de descarte que no necesitan reclasificar: alfabeto no latino y identificador de menos de 3 caracteres.
    Devuelve cuántos quita."""
    discos = datos_io.leer(config, "disco")
    tope = (config.get("reglas") or {}).get("max_no_latino")
    tope = float(tope) if tope is not None else None
    quedan, fuera = [], []
    listas = bool((config.get("recogida") or {}).get("listas_de_cualquier_idioma"))
    for d in discos:
        motivo, otra_lengua = "", listas and de_una_lista(d)
        if len(str(d.get("id", ""))) < 3:
            motivo = "identificador demasiado corto (alfabeto no latino)"
        elif not otra_lengua and tope is not None and fraccion_no_latina(f"{d['artista']} {d['titulo']}") > tope:
            motivo = "alfabeto no latino (no es un disco en inglés)"
        motivo = motivo or ("" if otra_lengua else motivo_idioma(d, config.get("reglas") or {}))
        (fuera if motivo else quedan).append((d, motivo))
    # un mismo id dos veces (p. ej. «Afton Wolfe» + «& the Snake Hunters…» frente a «Afton Wolfe and The Snake Hunters»): queda la fila con el artista más
    # completo (el corte en «&» es el fallo conocido) y, a igualdad, la que tiene más campos rellenos
    por_id: dict = {}
    for d, _ in quedan:
        por_id.setdefault(d["id"], []).append(d)
    for rep in (v for v in por_id.values() if len(v) > 1):
        mejor = max(rep, key=lambda x: (len(x["artista"]), sum(1 for v in x.values() if v not in (None, "", [], {}))))
        for d in rep:
            if d is not mejor:
                quedan = [(q, m) for q, m in quedan if q is not d]
                fuera.append((d, "duplicado (mismo identificador)"))
    if fuera:
        descartados = datos_io.leer(config, "descartado", [])
        descartados += [{"artista": d["artista"], "titulo": d["titulo"], "motivo": "clasificación: " + m} for d, m in fuera]
        _guardar_discos(config, [d for d, _ in quedan])
        datos_io.escribir(config, "descartado", sorted(descartados, key=lambda x: x["motivo"]))
    datos_io.terminar(config, "clasificar")
    print(f"Depuración de los discos guardados (sin candidatos): {len(fuera)} fuera, {len(quedan)} se quedan.")
    return len(fuera)


def _guardar_discos(config: dict, discos: list[dict]) -> None:
    from .sellos import apuntar_discos      # aquí: trae toda la web, y solo hace falta al guardar
    apuntar_discos(config, discos)
    datos_io.escribir(config, "disco", discos)                  # N9.102-P4: almacén (solo las filas que cambian) + JSON si hay doble escritura


MOTIVO_DAÑADO = "clasificación: registro dañado"


def _registro_dañado(d, error: str) -> dict:
    """Entrada de `descartados` para un candidato roto (con d.get: puede faltar cualquier clave)."""
    d = d if isinstance(d, dict) else {}
    return {"artista": str(d.get("artista")), "titulo": str(d.get("titulo")), "motivo": MOTIVO_DAÑADO,
            "fuentes": [x.get("id") for x in d.get("fuentes") or [] if isinstance(x, dict)] if isinstance(d.get("fuentes"), list) else [],
            "fecha": str(d.get("fecha") or ""), "error": error}


def _apartar_dañados(discos: list) -> tuple[list, list]:
    """(discos íntegros, descartados «registro dañado»): sin artista, título o fecha de texto, o con `fuentes` que no es una lista."""
    buenos, malos = [], []
    for d in discos:
        falta = [k for k in ("artista", "titulo", "fecha") if not isinstance(d, dict) or not isinstance(d.get(k), str) or not d.get(k)] \
            if isinstance(d, dict) else ["registro"]
        if isinstance(d, dict) and not isinstance(d.get("fuentes", []), list):
            falta.append("fuentes")
        (malos if falta else buenos).append(_registro_dañado(d, "falta o no es válido: " + ", ".join(falta)) if falta else d)
    return buenos, malos


def informe_simulacion(antes: list[dict], despues: list[dict], ejemplos: int = 15) -> dict:
    """N9.423: qué discos entran, salen o cambian de género con las reglas de ahora frente a lo guardado, y el acierto en la muestra revisada."""
    clave = lambda d: (normalizar(d.get("artista")), normalizar(d.get("titulo")))
    a, b = {clave(d): d for d in antes}, {clave(d): d for d in despues}
    nombre = lambda d: f"{d['artista']} – {d['titulo']}"
    res = {"antes": len(a), "despues": len(b), "salen": [nombre(a[k]) for k in a if k not in b], "entran": [nombre(b[k]) for k in b if k not in a],
           "cambian": [f"{nombre(b[k])}: {', '.join(a[k].get('subgeneros') or []) or '—'} → {', '.join(b[k]['subgeneros']) or '—'}"
                       for k in b if k in a and a[k].get("subgeneros") != b[k]["subgeneros"]]}
    print(f"SIMULACIÓN (no se escribe nada): {res['antes']} discos → {res['despues']}")
    for q in ("salen", "entran", "cambian"):
        print(f"\n{q}: {len(res[q])}" + "".join(f"\n  {x}" for x in res[q][:ejemplos]))
    res["acierto"] = {"antes": acierto_muestra(antes), "despues": acierto_muestra(despues)}
    print(f"\nacierto en la muestra revisada: {res['acierto']['antes']} → {res['acierto']['despues']}")
    return res


def main():
    config = cargar_config()
    rutas = config["rutas"]
    n_cand, n_disc = datos_io.cuantas(config, "candidato"), datos_io.cuantas(config, "disco")
    print(f"Filas guardadas: {n_cand} candidatos, {n_disc} discos ({datos_io.ruta_db(config)}).")
    if n_cand == 0 and n_disc > 0:
        depurar_guardados(config)          # sin candidatos no hay reclasificación posible; se limpia lo ya guardado
        return
    datos_io.preparar(config, "clasificar")       # N9.102-P4: contrato (lee candidatos del almacén)
    tax_datos = cargar_yaml(rutas["taxonomia"])
    tax = Taxonomia(tax_datos)
    tax.generos_extra = generos_de_la_copia(config)
    if not arbol_musicbrainz():      # se lee ya: si falta, la fase para aquí. Dentro del bucle, cada disco daba el mismo error y se apartaban todos por «dañados»
        raise SystemExit(f"clasificar: {RUTA_GENEROS} está vacío; se para sin escribir nada")
    fuentes = {f["id"]: f for f in cargar_yaml(rutas["fuentes"])["fuentes"]}
    p_mapeo = ruta(rutas["mapeo_etiquetas"])
    mapeo = cargar_mapeo(p_mapeo)
    from .mapear import completar_mapeo, solo_contestadas          # import tardío: mapear importa este módulo
    mapeo = solo_contestadas(mapeo)          # las demás se calculan otra vez al leer los discos
    simular = "--simular" in sys.argv[1:]        # N9.423: repite toda la clasificación sin escribir nada y dice qué cambiaría
    completar_mapeo(mapeo, tax)              # 2.1 / 2.2: tipo y familia de cada fila (idempotente)
    # T-C4 / T-D2: huella de las reglas y de las entradas; si nada cambió desde la última pasada, no se repite: ahorra el tiempo y el commit. `--forzar` la repite siempre.
    estado_p = ruta(rutas["estado_fuentes"])
    estado_prev = _leer_json_o(estado_p, {})
    ventana = estado_prev.get("ventana") or ["", "9999"]
    version = version_reglas(tax_datos, mapeo, config.get("reglas"))
    huella = _huella_entradas(config, rutas, version, ventana)
    prev_c = estado_prev.get("clasificacion") or {}
    if not simular and "--forzar" not in sys.argv[1:] and prev_c.get("huella") == huella and datos_io.existe(config, "disco"):
        print(f"Clasificación sin cambios (reglas {version}): no se repite. (--forzar para repetirla)")
        return                                    # no se escribe nada: no hay nada que verificar
    discos_prev = datos_io.leer(config, "disco", []) if prev_c.get("candidatos") == _sha(datos_io.huella(config, "candidato")) else None
    discos = quitar_etiquetas_sin_artista(datos_io.leer(config, "candidato"), config)
    descartados = [x for x in datos_io.leer(config, "descartado") if not x["motivo"].startswith("clasificación:")]
    # N9.81-C-T-C1: un candidato sin artista, título o fecha (o con fuentes rotas) no puede parar la fase en la consolidación:
    # se aparta ya con su motivo y el resto sigue.
    discos, danados = _apartar_dañados(discos)
    descartados += danados

    # Consolidación: unir duplicados que la recogida dejó separados y apartar lo que no es un
    # disco nuevo de un artista (recopilatorios, bandas sonoras, deluxe...). Ver scraper/consolidar.py
    cons = config.get("consolidacion") or {}
    equivalentes = {normalizar(k): normalizar(v) for k, v in (cons.get("titulos_equivalentes") or {}).items()}
    discos, uniones = unir_duplicados(discos, float(cons.get("similitud_titulo", 0.95)), int(cons.get("dias_maximos", 45)),
                                      int(cons.get("dias_maximos_titulo_identico", 200)), equivalentes, int(cons.get("dias_maximos_subtitulo", 60)))
    print(f"enlaces a páginas que ya no existen, quitados: {quitar_enlaces_muertos(discos, enlaces_muertos(config))}")
    misma_mano = {i: f["fecha_de"] for i, f in fuentes.items() if f.get("fecha_de")}
    discos = [fecha_por_fuentes(d, misma_mano, dt.date.today(), int(cons.get("fuentes_que_ganan_la_fecha", 2))) for d in discos]      # N9.678
    ampliadas = ampliaciones(discos, int(cons.get("dias_minimos_ampliacion", 30)), equivalentes, int(cons.get("titulos_de_una_serie", 4))) \
        if cons.get("descartar_ampliaciones", True) else {}
    otras = versiones(discos, cons, leer_artistas(config))          # N9.674
    nuevos = []
    max_no_latino = (config.get("reglas") or {}).get("max_no_latino")
    max_no_latino = float(max_no_latino) if max_no_latino is not None else None
    for i, d in enumerate(discos):
        motivo = ampliadas.get(i) or motivo_no_nuevo(d, cons) or otras.get(i)
        otra_lengua = bool((config.get("recogida") or {}).get("listas_de_cualquier_idioma")) and de_una_lista(d)      # mensaje 631
        if not motivo and not otra_lengua and max_no_latino is not None and fraccion_no_latina(f"{d.get('artista')} {d.get('titulo')}") > max_no_latino:
            motivo = "alfabeto no latino (no es un disco en inglés)"       # N9.107: también aquí, para limpiar lo que ya estaba guardado
        motivo = motivo or ("" if otra_lengua else motivo_idioma(d, config["reglas"]))
        if motivo:
            descartados.append({"artista": d.get("artista"), "titulo": d.get("titulo"), "motivo": "clasificación: " + motivo,
                                "fuentes": [x.get("id") for x in d.get("fuentes") or [] if isinstance(x, dict)], "fecha": d.get("fecha")})
        else:
            nuevos.append(d)
    discos = ids_unicos(nuevos)          # N9.309: dos discos distintos no pueden compartir id (18.091 discos daban 18.088 páginas)
    print(f"Consolidación: {uniones} duplicados unidos · {sum(1 for x in descartados if 'disco nuevo' in x['motivo'] or 'recopilatorio' in x['motivo'] or 'ampliada' in x['motivo'])} no son discos nuevos")

    # Corte exacto de la ventana (por si la recogida se hizo con otra configuración).
    # nombres de artistas y sellos del propio conjunto: como etiqueta no dicen nada del género
    tax.ignorar |= nombres_propios(discos, tax)
    quedan = []
    rx_no_disco = re.compile(config["reglas"]["no_es_disco"]) if config["reglas"].get("no_es_disco") else None
    rx_generico = re.compile(config["reglas"]["artista_generico"]) if config["reglas"].get("artista_generico") else None
    min_resenas_album = int(config["reglas"].get("resenas_que_confirman_album", 2))
    listas_bastan = bool((config.get("recogida") or {}).get("listas_de_cualquier_genero", True))
    familia_fuente = config["reglas"].get("familia_de_la_fuente", "si_no_hay_subgeneros_claros")
    # discos que ya se revisaron a mano y su descarte es correcto (data/revision_descartes.csv): no vuelven a publicarse
    revisados = {}
    p_rev = ruta("data/revision_descartes.csv")
    if os.path.exists(p_rev):
        with open(p_rev, encoding="utf-8", newline="") as f:
            revisados = {(normalizar(r["artista"]), normalizar(r["titulo"])): r["motivo_real"]
                         for r in csv.DictReader(f) if r.get("veredicto") == "descarte correcto"}
    def procesar(d):
        rev = revisados.get((normalizar(d["artista"]), normalizar(d["titulo"])))
        if rev:
            descartados.append({"artista": d["artista"], "titulo": d["titulo"], "fuentes": [x["id"] for x in d["fuentes"]],
                                "motivo": f"clasificación: revisado a mano, {rev}", "fecha": d["fecha"]})
            return
        if not (ventana[0] <= d["fecha"] <= ventana[1]):
            descartados.append({"artista": d["artista"], "titulo": d["titulo"], "fuentes": [x["id"] for x in d["fuentes"]],
                                "motivo": f"clasificación: fuera de la ventana {ventana[0]} – {ventana[1]} ({d['fecha']})",
                                "fecha": d["fecha"]})
            return
        if d.get("fecha_origen") == "lista" and all(fuentes.get(x["id"], {}).get("anio_dudoso") for x in d["fuentes"]):      # una lista de lo más radiado del año lleva discos del anterior
            descartados.append({"artista": d["artista"], "titulo": d["titulo"], "fuentes": [x["id"] for x in d["fuentes"]],
                                "motivo": "clasificación: sin fecha conocida (solo sale en listas que mezclan años)", "fecha": None})
            return
        if rx_no_disco and rx_no_disco.search(f"{d['artista']} – {d['titulo']}"):     # también se mira en la recogida
            descartados.append({"artista": d["artista"], "titulo": d["titulo"], "fuentes": [x["id"] for x in d["fuentes"]],
                                "motivo": "no es un disco: titular de noticia (estreno, fichaje, anuncio)", "fecha": d["fecha"]})
            return
        if rx_generico and rx_generico.match(d["artista"]):      # también se mira en la recogida
            descartados.append({"artista": d["artista"], "titulo": d["titulo"], "fuentes": [x["id"] for x in d["fuentes"]],
                                "motivo": f"no es un disco de un artista: recopilatorio de varios («{d['artista']}»)", "fecha": d["fecha"]})
            return
        r = clasificar_disco(d, tax, mapeo)
        subs = r["subgeneros"]
        familias, motivo = aplicar(d, r, fuentes, tax, familia_fuente, min_resenas_album, listas_bastan)
        if motivo:
            descartados.append({"artista": d["artista"], "titulo": d["titulo"], "motivo": motivo,
                                "fuentes": [x["id"] for x in d["fuentes"]], "fecha": d["fecha"],
                                "etiquetas": (d.get("etiquetas_originales", []) + d.get("etiquetas_musicbrainz_bandcamp", []))[:10]})
            return
        if sencillo_de_adelanto(d):
            quitar_adelanto(d)
        d["subgeneros"] = subs
        d["evidencia"] = r["evidencia"]
        d["motivo_sin_subgenero"] = None if subs else r["motivo_sin_subgenero"]
        d["version_reglas"] = version
        d["familias"] = sorted(familias)
        d.pop("subgeneros_frontera", None)          # hasta el 26-dic-2026; ningún subgénero lo era
        quedan.append(d)
    for d in discos:
        try:
            procesar(d)
        except Exception as e:          # T-C1: un disco dañado no para la fase; se aparta con su motivo
            descartados.append(_registro_dañado(d, f"{type(e).__name__}: {e}"))

    if simular:
        return informe_simulacion(datos_io.leer(config, "disco", []) or [], quedan)
    hoy = dt.date.today().isoformat()
    # en cuántos discos sale hoy cada etiqueta: se quedaba en lo que hubiera el día que se resolvió («Classical Period», 1, y son 134) y las propuestas salían mal ordenadas
    discos_con = Counter(n for d in discos for n in {normalizar(t) for e, _ in etiquetas_de(d, tax) for t in (e, *_trocear(e, tax.rx_troceo))})
    for n, fila in mapeo.items():
        fila["veces"] = discos_con[n]
    guardar_mapeo(p_mapeo, mapeo)
    for d in quedan:                                            # unir dos fichas o fiarse de una reseña cambia la fecha; el estado sale siempre de ella
        d["estado"] = "proximamente" if (d.get("fecha") or "") > hoy else "publicado"
    _guardar_discos(config, quedan)
    datos_io.escribir(config, "descartado", sorted(descartados, key=lambda x: x["motivo"]))
    # T-D1: con los mismos candidatos, cuántos discos cambian de subgénero respecto a la pasada anterior: lo que ha hecho un cambio de reglas
    cambian = None
    if isinstance(discos_prev, list):
        antes = {(normalizar(x.get("artista")), normalizar(x.get("titulo"))): x.get("subgeneros") for x in discos_prev}
        cambian = sum(1 for x in quedan if (normalizar(x["artista"]), normalizar(x["titulo"])) in antes
                      and antes[(normalizar(x["artista"]), normalizar(x["titulo"]))] != x["subgeneros"])
    estado_nuevo = _leer_json_o(estado_p, {})
    previo = estado_nuevo.get("clasificacion")
    estado_nuevo["clasificacion"] = {"version_reglas": version, "huella": huella, "candidatos": _sha(datos_io.huella(config, "candidato")),
                                     "fecha": hoy, "discos": len(quedan), "cambian_subgenero": cambian,
                                     "acierto": acierto_muestra(quedan),
                                     "descartes_por_motivo": dict(Counter(x["motivo"] for x in descartados if x["motivo"].startswith("clasificación:")))}
    estado_nuevo["clasificacion"]["historial"] = historial_pasadas(previo, estado_nuevo["clasificacion"])
    guardar_json(estado_p, estado_nuevo, ensure_ascii=False, indent=1)
    if cambian is not None:
        print(f"Con los mismos candidatos, {cambian} discos cambian de subgénero")
    con = sum(1 for d in quedan if d["subgeneros"])
    n_dan = sum(1 for x in descartados if x["motivo"] == MOTIVO_DAÑADO)
    print(f"Discos: {len(quedan)} · con subgénero: {con} · etiquetas resueltas con MusicBrainz: {sum(1 for f in mapeo.values() if f['origen'] == 'musicbrainz')} · registros dañados apartados: {n_dan}")
    if quedan:
        datos_io.terminar(config, "clasificar")   # N9.102-P4: contrato (debe haber discos en el almacén)
    else:                                         # 0 discos no es un fallo del almacén (pruebas con un solo registro dañado); lo vigilan humo y validar
        print("##[warning]clasificar dejó 0 discos: el contrato de la fase (tabla:disco no vacía) no se verifica", flush=True)


if __name__ == "__main__":
    main()
