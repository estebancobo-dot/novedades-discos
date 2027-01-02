"""Consolidación de candidatos, antes de clasificar:
  1. Une duplicados que la recogida dejó separados:
     - mismo disco de MusicBrainz (MBID), p. ej. "Cosmic Country" y "Daniel Donato's Cosmic Country";
     - mismo artista, título casi igual (errata o espacios: "Vengeance"/"Vengence",
       "Deathbringer"/"Death Bringer") y fechas cercanas.
  2. Separa lo que no es un disco nuevo de un artista: recopilatorios de varios artistas, homenajes,
     bandas sonoras, "lo mejor de", antologías con rango de años, ediciones deluxe o redux.
Las reglas (expresiones y umbrales) están en data/config.yaml → consolidacion."""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

from rapidfuzz.distance import Levenshtein

from . import fotos, origenes
from .config import cargar_yaml, ruta
from .fusion import de_relleno, fusionar_etiquetas_extra, sin_repetir
from .resenas import completar_resenas
from .util import CIFRAS, canon, clave_nombre, de_una_lista, fraccion_no_latina, normalizar, similitud, sin_acentos, sin_la_edicion

LISTAS = ("fuentes", "resenas", "etiquetas_originales", "etiquetas_musicbrainz_bandcamp", "descripciones")


def _fecha(s: str | None) -> dt.date | None:
    try:
        return dt.date.fromisoformat(s) if s else None
    except ValueError:
        return None


def _dia(d: dict) -> dt.date | None:
    """La fecha con la que se compara con otro disco: ninguna si solo se sabe el año por una lista de fin de año (N9.665)."""
    return None if d.get("fecha_origen") == "lista" else _fecha(d.get("fecha"))


def _sin_dia_el_mismo_anio(d: dict, q: dict) -> bool:
    """De uno solo se sabe el año (MusicBrainz lo guarda como 1 de enero) y el otro salió ese año: con el título idéntico son el mismo, haya los días que haya
    («Progressives Rock Vol. I», 2026, y «Progressives Rock, Vol. 1», 25-sep-2026)."""
    solo_anio = [not x.get("fecha_exacta") and (x.get("fecha") or "").endswith("-01-01") for x in (d, q)]
    return any(solo_anio) and (d.get("fecha") or "")[:4] == (q.get("fecha") or "")[:4]


def _unir_lista(a: list, b: list) -> list:
    if any(isinstance(x, dict) for x in a + b):
        return sin_repetir(a + b)
    vistos, out = set(), []
    for x in a + b:
        k = normalizar(str(x))
        if k not in vistos:
            vistos.add(k)
            out.append(x)
    return out


def fusionar(base: dict, otro: dict) -> dict:
    """Une 'otro' en 'base'. La base es la que más fuentes tiene; sus datos mandan si los tiene."""
    if len(otro.get("fuentes", [])) > len(base.get("fuentes", [])) or (otro.get("mbid") and not base.get("mbid")):
        base, otro = otro, base
    res = dict(base)
    if res.get("titulo"):
        res["titulo"] = sin_la_edicion(res["titulo"], [otro.get("titulo")])
    for k in LISTAS:
        res[k] = _unir_lista(base.get(k) or [], otro.get(k) or [])
    res["enlaces"] = {**(otro.get("enlaces") or {}), **(base.get("enlaces") or {})}
    if base.get("etiquetas_extra") and otro.get("etiquetas_extra"):        # 26-dic: 36 discos perdían las de una de sus dos fichas (BODEGA «Rot in Helvetica» se quedaba sin género)
        res["etiquetas_extra"] = fusionar_etiquetas_extra(base["etiquetas_extra"], otro["etiquetas_extra"])
    for k, v in otro.items():
        if not origenes.es_origen(k) and res.get(k) in (None, "", [], {}) and v not in (None, "", [], {}):
            origenes.pasar(res, otro, k)
    if not base.get("fecha_exacta") and (otro.get("fecha_exacta") or base.get("fecha_origen") == "lista" and otro.get("fecha")):
        res["fecha"], res["fecha_exacta"], res["fecha_origen"] = otro["fecha"], bool(otro.get("fecha_exacta")), otro.get("fecha_origen")
    if "requiere_subgenero" in base and "requiere_subgenero" in otro:         # N9.586: basta con que una de las dos venga de una fuente de género
        res["requiere_subgenero"] = bool(base["requiere_subgenero"] and otro["requiere_subgenero"])
    pm = [x for x in (base.get("primera_mencion"), otro.get("primera_mencion")) if x]
    if pm:
        res["primera_mencion"] = min(pm)
    fotos.juntar(res, base, otro)
    res["unidos"] = sorted({base.get("id"), otro.get("id"), *base.get("unidos", []), *otro.get("unidos", [])} - {None, res.get("id")})
    return res


NUMERALES = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "vol", "volume", "part", "pt", "chapter"}


DISTINTIVAS = {"live", "demo", "demos", "acoustic", "remix", "remixes", "instrumental", "instrumentals", "unplugged", "sessions",
               "redux", "deluxe", "edition", "remastered", "remaster", "expanded", "anniversary", "reissue"}


def _solo_cambia_el_numero(t1: str, t2: str) -> bool:
    """Discos distintos aunque se parezcan: cambia un número, volumen o parte ('Vol. 3' / 'Vol. 4',
    'Eddie and the Cruisers' / '... II'), o uno es directo, maqueta, acústico o remezclas y el otro no.
    Ante la duda, mejor dos fichas que unir dos discos distintos."""
    a, b = set(normalizar(t1).split()), set(normalizar(t2).split())
    dif = a ^ b
    return any(x.isdigit() or x in NUMERALES or x in DISTINTIVAS for x in dif)


def _misma_salida(d: dict, breve: str, largo: str, dias: int, equivalentes: dict | None) -> bool:
    """El disco de MusicBrainz y el mismo leído en otra fuente, que lo escribe distinto (23-dic: unos 40 salían dos veces):
    con el nombre del grupo delante («Hollywood Vampires at Montreux…»), solo uno dice que es en directo («Stage (Live)»), o solo uno
    lleva el nombre de la serie («Vaxis – Act III: The Father of Make Believe»)."""
    a = canon(d.get("artista"), equivalentes)
    sin = [t[len(a) + 1:] if t.startswith(a + " ") and " " in t[len(a) + 1:] else t for t in (breve, largo)]
    if sin[0] == sin[1]:
        return True
    if dias > 3 or not f" {largo} ".startswith(f" {breve} ") and not f" {largo} ".endswith(f" {breve} "):
        return False
    sobra = set(largo.replace(breve, " ", 1).split())
    if "live" in sobra:
        return not sobra & (DISTINTIVAS - {"live"})
    return largo.endswith(breve) and len(breve.split()) >= 3 and not sobra & DISTINTIVAS


def _mismo_titulo(d: dict, q: dict, umbral: float, dias_entre: int | None, equivalentes: dict | None = None) -> bool:
    t1, t2 = canon(d.get("titulo"), equivalentes), canon(q.get("titulo"), equivalentes)
    if t1 and t1.replace(" ", "") == t2.replace(" ", ""):      # «Hayward x Dälek» = «HAYWARDxDÄLEK» (la «x» no es un número)
        return True
    breve, largo = sorted((t1, t2), key=len)                    # «Dave's Picks Volume 61» = «Dave's Picks Vol. 61: Campus Stadium… 5/25/74» (mismo día)
    if dias_entre is not None and dias_entre <= 3 and re.search(r" volume \d+$", breve) and re.match(re.escape(breve) + r" (?!\d)", largo):
        return not DISTINTIVAS & set(largo[len(breve):].split())
    if t1 and t2 and dias_entre is not None and dias_entre <= 7 and bool(d.get("mbid")) != bool(q.get("mbid")) and _misma_salida(d, breve, largo, dias_entre, equivalentes):
        return True
    if not t1 or not t2 or _solo_cambia_el_numero(t1, t2):
        return False
    if similitud(t1, t2) >= umbral or t1.replace(" ", "") == t2.replace(" ", ""):
        return True
    # mismo día (o casi): basta con un título muy parecido o contenido en el otro
    # ("A Beaumont Bar" / "From a Beaumont Bar", "Songs of Rebellion & Redemption" / "Making Noise: Songs of ...")
    if dias_entre is not None and dias_entre <= 3 and min(len(t1), len(t2)) >= 8:
        return similitud(t1, t2) >= 0.75 or t1 in t2 or t2 in t1
    return False


CIFRAS_ROMANAS = {k: v for k, v in CIFRAS.items() if k != "i"}
SOBRAN_EN_EL_NOMBRE = {"and", "the", "feat", "featuring", "with", "band", "friends", "his", "her", "aka", "presents", "x", "vs", "s"}


def _nombres(artista: str | None) -> set[str]:
    return set(normalizar(re.sub(r"[’'`]s?(?!\w)", " ", artista or "")).split()) - SOBRAN_EN_EL_NOMBRE


def _mismos_nombres(a: str | None, b: str | None) -> bool:
    """«Keb’ Mo’ and Taj Mahal (TajMo)» = «Taj Mahal & Keb’ Mo», «Hackett & Rothery» = «Steve Hackett and Steve Rothery»: los nombres de uno están todos en el otro."""
    x, y = sorted((_nombres(a), _nombres(b)), key=len)
    return bool(x) and x <= y and max(map(len, x)) >= 4


def _mismo_con_subtitulo(d: dict, q: dict, entre: int | None, dias: int, equivalentes: dict | None = None) -> bool:
    """N9.606: el mismo disco escrito con el nombre del grupo delante («The Members at the Coach House»), con subtítulo o con el nombre de la serie
    («Fire & Dust: A Woody Guthrie Story»). El subtítulo va detrás de dos puntos, guion o paréntesis: «Lightspheres on Their Way» no se toca."""
    en_partes = lambda x: [c for c in (canon(y, equivalentes) for y in re.split(r"\s*[:–—(\[]\s*|\s+-\s+", x.get("titulo") or "")) if c]
    # el título y el subtítulo al revés («Every Flick in the Book: The Silver Scream 3», solo «2027», y «The Silver Scream 3: Every Flick in the Book», 4-jun; 28-dic)
    if len(en_partes(d)) > 1 and sorted(en_partes(d)) == sorted(en_partes(q)) and (entre is None or entre <= dias or _sin_dia_el_mismo_anio(d, q)):
        return True
    if entre is not None and entre > dias:
        return False
    sueltos = []
    for x in (d, q):
        c = canon(x.get("titulo"), equivalentes)
        for n in (canon(d.get("artista")), canon(q.get("artista"))):
            for prefijo in (f"{n} and friends ", f"{n} "):
                if n and c.startswith(prefijo) and len(c[len(prefijo):].split()) >= 2:
                    c = c[len(prefijo):]
        sueltos.append(c)
    if sueltos[0] and sueltos[0] == sueltos[1]:
        return True
    breve, largo = sorted((d, q), key=lambda x: len(canon(x.get("titulo"), equivalentes)))
    b, partes = canon(breve.get("titulo"), equivalentes), en_partes(largo)
    if len(partes) > 1 and len(b.split()) >= 2 and len(b) >= 8 and not _solo_cambia_el_numero(breve.get("titulo") or "", largo.get("titulo") or "") \
            and b in (partes[0], partes[-1], " ".join(partes[:-1]), " ".join(partes[1:])):
        return True
    cabezas = [re.split(r"\s*[:–—]\s*", x.get("titulo") or "") for x in (d, q)]                 # «Vaxis – Act III: The Father…» = «Vaxis III: The Father…»
    colas = {canon(x[-1], equivalentes) for x in cabezas}
    if min(map(len, cabezas)) < 2 or len(colas) != 1 or len(next(iter(colas)).split()) < 3:
        return False
    x, y = sorted(({CIFRAS_ROMANAS.get(w, w) for w in normalizar(" ".join(c[:-1])).split()} for c in cabezas), key=len)
    return bool(x) and x <= y and not any(w.isdigit() for w in y - x)


def _con_errata(a: dict, b: dict, entre: int | None, dias: int) -> bool:
    """N9.610: una revista escribió mal una palabra del título («Live from Balise Session», «The Teadrop Throbs», «Tanzeid»): las demás son iguales y esa
    cambia en dos letras como mucho. Nunca si MusicBrainz conoce los dos («Encode» y «Decode») ni si lo que cambia es un número, «live», «acoustic»…"""
    if entre is not None and entre > dias or a.get("mbid") and b.get("mbid") or normalizar(a.get("artista")) != normalizar(b.get("artista")):
        return False
    x, y = (re.sub(r"\bno (?=\d)", "", canon(d.get("titulo"))).split() for d in (a, b))          # «Boots No. 3» = «Boots 3»
    if not x or len(x) != len(y):
        return False
    cambia = [(m, n) for m, n in zip(x, y) if m != n]
    if len(cambia) != 1:
        return not cambia
    corta, larga = sorted(cambia[0], key=len)
    if len(corta) >= 4 and larga in (corta + "s", corta + "ing"):          # «The Dublin Session(s) 2», «Strange Things Happen(ing)»
        return True
    if not (corta + larga).isalpha() or {corta, larga} & (NUMERALES | set(CIFRAS) | DISTINTIVAS):
        return False
    letras = Levenshtein.distance(corta, larga)
    return len(larga) >= 6 and letras <= 2 or len(larga) >= 4 and letras == 1 and len(x) >= 4


def _con_el_titulo_simple(res: dict, a: dict, b: dict) -> dict:
    """«Returning to Myself» y su «(Commentary Album)» son una ficha: se queda el nombre y la fecha del disco, no los de la edición."""
    corto, largo = sorted((a, b), key=lambda x: len(x.get("titulo") or ""))
    resto = re.fullmatch(r"(.+?)\s*[(\[].+[)\]]", largo.get("titulo") or "")
    if resto and canon(resto.group(1)) == canon(corto.get("titulo")) and corto.get("fecha"):
        res.update({k: corto.get(k) for k in ("titulo", "fecha", "fecha_exacta", "fecha_origen")})
    for x, y in ((a, b), (b, a)):                       # «Elefante, John» es «John Elefante» escrito como en un fichero
        if ", ".join(reversed((x.get("artista") or "").rsplit(" ", 1))) == y.get("artista"):
            res["artista"] = x["artista"]
    return res


def _dos_fichas_del_mismo(a: dict, b: dict, entre: int | None, equivalentes: dict | None = None) -> bool:
    """N9.574: MusicBrainz tiene a veces dos fichas del mismo disco, una por cada forma del nombre («Kai Hansen» y «Hansen – Born With a Hammer»). Lo son con el
    título idéntico, un nombre entero dentro del otro, de 3 palabras o más, y con tres meses de diferencia como mucho («Love/Hate – Punk Rock Fiesta!»).
    O con el mismo nombre, el mismo título y el mismo día, aunque el título sea corto («Shye Ben Tzur, Jonny Greenwood[,] and The Rajasthan Express – Ranjha»)."""
    ta, tb = (canon(x.get("titulo"), equivalentes) for x in (a, b))
    if ta and ta == tb and entre == 0 and clave_nombre(a.get("artista")) == clave_nombre(b.get("artista")):
        return True
    corto, largo = sorted((normalizar(a.get("artista")), normalizar(b.get("artista"))), key=len)
    return ta == tb and len(ta.split()) >= 3 and entre is not None and entre <= 90 and len(corto) >= 5 and f" {corto} " in f" {largo} "


def _unir_variantes(discos: list[dict], umbral: float, dias: int, dias_identico: int, dias_subtitulo: int, equivalentes: dict | None, dias_errata: int = 240) -> tuple[list[dict], int]:
    """N9.606: segunda vuelta, con los que quedan: el mismo artista escrito de otra manera, o el mismo título con otra forma. Dos que MusicBrainz separa,
    solo si son dos fichas del mismo (_dos_fichas_del_mismo)."""
    por_palabra, lista, uniones = defaultdict(list), list(discos), 0
    for i, d in enumerate(lista):
        for w in _nombres(d.get("artista")):
            if len(w) >= 4:
                por_palabra[w].append(i)
    por_titulo = defaultdict(list)
    for d in discos:
        if d.get("mbid"):
            por_titulo[canon(d.get("titulo"), equivalentes)].append(d)
    # «Ernest Meets Tubb – Deep Blue» cuando «Ernest» y «Tubb» tienen cada uno su «Deep Blue»: no se sabe de cuál es, no se toca
    dudoso = [not d.get("mbid") and len({q["mbid"] for q in por_titulo.get(canon(d.get("titulo"), equivalentes), []) if _mismos_nombres(d.get("artista"), q.get("artista"))}) > 1 for d in discos]
    for grupo in por_palabra.values():
        for n, i in enumerate(grupo):
            if dudoso[i]:
                continue
            for j in grupo[:n]:
                a, b = lista[i], lista[j]
                if a is None or b is None or a is b or dudoso[j] or canon(a.get("titulo")).startswith("untitled"):
                    continue
                fa, fb = _dia(a), _dia(b)
                entre = abs((fa - fb).days) if fa and fb else None
                dos_fichas = a.get("mbid") and b.get("mbid") and a["mbid"] != b["mbid"]
                if not (_dos_fichas_del_mismo(a, b, entre, equivalentes) if dos_fichas else _mismos_nombres(a.get("artista"), b.get("artista"))):
                    continue
                ta, tb = (canon(x.get("titulo"), equivalentes).replace(" ", "") for x in (a, b))
                igual = bool(ta) and ta == tb and (entre is None or entre <= dias_identico or _sin_dia_el_mismo_anio(a, b))
                if igual or (entre is None or entre <= dias) and _mismo_titulo(a, b, umbral, entre, equivalentes) or _mismo_con_subtitulo(a, b, entre, dias_subtitulo, equivalentes) or _con_errata(a, b, entre, dias_errata):
                    lista[j], lista[i] = _con_el_titulo_simple(fusionar(b, a), a, b), None
                    uniones += 1
                    break
    return [d for d in lista if d is not None], uniones


def _unir_artista_con_errata(discos: list[dict], dias: int = 7, parecido: float = 0.83) -> tuple[list[dict], int]:
    """N9.656: una fuente escribió mal el artista («Hoverii», «Victorious», «Angel Du$t», «THORBJORN RISAGER»): el mismo título, la misma semana y el nombre
    casi igual, o el corto es el principio del largo («Eximperitus»). Medido el 24-dic: 20 parejas en el catálogo, miradas una a una, y las 20 eran el mismo disco."""
    lista, por_titulo, uniones = list(discos), defaultdict(list), 0
    for i, d in enumerate(lista):
        t = canon(d.get("titulo")).replace(" ", "")
        if len(t) >= 4 and not t.startswith("untitled"):
            por_titulo[t].append(i)
    for grupo in por_titulo.values():
        for n, i in enumerate(grupo):
            for j in grupo[:n]:
                a, b = lista[i], lista[j]
                if a is None or b is None or a.get("mbid") and b.get("mbid"):
                    continue
                fa, fb = _fecha(a.get("fecha")), _fecha(b.get("fecha"))
                x, y = sorted((normalizar(d.get("artista")).replace(" ", "") for d in (a, b)), key=len)
                if not fa or not fb or abs((fa - fb).days) > dias or len(x) < 4:
                    continue
                if similitud(x, y) >= parecido or len(x) >= 8 and y.startswith(x):
                    lista[j], lista[i] = fusionar(b, a), None
                    uniones += 1
                    break
    return [d for d in lista if d is not None], uniones


def _solo_resenas_posterior(d: dict, q: dict, fa, fb) -> bool:
    """Uno de los dos solo viene de reseñas (sin MusicBrainz ni listados) y es posterior al otro: su fecha es la de la
    reseña, no la de salida («Wheel of Time – Asymmetry»: salió el 12-nov-2025 y una reseña de ago-2026 lo cuenta)."""
    if not fa or not fb:
        return False
    for solo, otro, f_solo, f_otro in ((d, q, fa, fb), (q, d, fb, fa)):
        fuentes = solo.get("fuentes") or []
        if fuentes and not solo.get("mbid") and all(f.get("rol") == "resena" for f in fuentes) and f_solo > f_otro:
            return True
    return False


def _artista_dentro_del_titular(discos: list[dict], dias: int, equivalentes: dict | None = None) -> list[dict]:
    """Un titular leído como artista («Gary Louris Reflects on Love and Time in» – «Dark Country») es el disco de verdad si el catálogo ya
    tiene ese mismo título de un artista cuyo nombre entero está dentro del titular: pasa a ser de ese artista y se une a su ficha, con su reseña.
    También une «Bob Corritore & Friends» con «Bob Corritore» (N9.574)."""
    por_titulo = defaultdict(list)
    for d in discos:
        if canon(d.get("titulo"), equivalentes):
            por_titulo[canon(d["titulo"], equivalentes)].append(d)
    out = []
    for d in discos:
        a = f" {normalizar(re.sub(r"[’']s(?![\w])", "", d.get('artista') or ''))} "
        buenos = [] if d.get("mbid") else [
            q for q in por_titulo.get(canon(d.get("titulo"), equivalentes), [])
            if len(normalizar(q.get("artista"))) >= 4 and f" {normalizar(q['artista'])} " in a and normalizar(q["artista"]) != a.strip()
            and _cerca(d, q, dias)]
        out.append({**d, "artista": buenos[0]["artista"]} if len({clave_nombre(q["artista"]) for q in buenos}) == 1 else d)
    return out


def fecha_por_resenas(d: dict, dias: int = 30, max_dias: int = 400) -> dict:
    """N9.594: un disco fechado por una reseña o por una lista de fin de año pasa a la primera de sus reseñas («Zero Again», en enero y no en diciembre).
    N9.593: un 1 de enero que solo significa «este año» («Eliza Gilkyson – Dark Ages», reseñado en agosto) pasa a la fecha de su primera reseña
    de ese año, como aproximada. Si MusicBrainz dice el día, solo cuando nadie lo reseñó en el primer mes: hay discos que sí salen el 1 de enero."""
    propias = [r["fecha"] for r in d.get("resenas") or [] if r.get("fecha") and not r["fecha"].endswith("-01-01")]
    if d.get("fecha_origen") == "reseña" and _fecha(d.get("fecha")):
        primera = min((f for f in propias if 0 < (_fecha(d["fecha"]) - _fecha(f)).days <= max_dias), default=None)
        return {**d, "fecha": primera} if primera else d
    if not de_relleno(d):
        return d
    primera = min((f for f in propias if f[:4] == d["fecha"][:4]), default=None)
    if not primera or (d.get("fecha_exacta") and (_fecha(primera) - _fecha(d["fecha"])).days < dias):
        return d
    return {**d, "fecha": primera, "fecha_exacta": False, "fecha_origen": "reseña"}


def fecha_por_fuentes(d: dict, misma_mano: dict[str, str], hoy: dt.date, minimo: int = 2) -> dict:
    """N9.678: MusicBrainz mandaba siempre, y 93 de 3.502 discos llevaban su fecha aunque dos o más fuentes coincidieran en otra («The Mountain», de Gorillaz; «Arcade», de
    Deb Never, un año antes). Cada fuente da un voto a su día de salida y MusicBrainz otro; `misma_mano` ({fuente: de quién copia la fecha}) evita contar dos veces al mismo."""
    votos = defaultdict(set)
    for x in d.get("fuentes") or []:
        if x.get("salida"):
            votos[x["salida"]].add(misma_mano.get(x["id"], x["id"]))
    if d.get("fecha_origen") == "musicbrainz" and d.get("fecha_exacta"):
        votos[d["fecha"]].add("musicbrainz")
    mejor = max(sorted(votos), key=lambda f: len(votos[f]), default=None)
    if not mejor or mejor == d.get("fecha") or len(votos[mejor]) < minimo or len(votos[mejor]) <= len(votos.get(d.get("fecha"), ())):
        return d
    return {**d, "fecha": mejor, "fecha_exacta": True, "fecha_origen": "fuente", "estado": "proximamente" if mejor > hoy.isoformat() else "publicado"}


def _cerca(d: dict, q: dict, dias: int) -> bool:
    fa, fb = _dia(d), _dia(q)
    return not (fa and fb) or abs((fa - fb).days) <= dias


def _unir_escritos_al_reves(discos: list[dict], dias: int) -> tuple[list[dict], int]:
    """Alguna lista de lo mejor del año escribe «título – artista»: «Goldstar – Imperial Triumphant» salía aparte de «Imperial Triumphant – Goldstar» (26-dic).
    Solo se une el que nadie más trae (listas, sin MusicBrainz) a otro que tiene los dos nombres cambiados de sitio y una fecha cercana."""
    clave = lambda d: (clave_nombre(d.get("artista")), clave_nombre(d.get("titulo")))
    donde = {clave(d): i for i, d in enumerate(discos)}
    quitar = set()
    for i, d in enumerate(discos):
        a, t = clave(d)
        j = donde.get((t, a))
        if a == t or j is None or j in quitar or d.get("mbid") or any(f.get("rol") != "lista_anual" for f in d.get("fuentes") or [{}]):
            continue
        fa, fb = _dia(d), _dia(discos[j])
        if fa is None or fb is None or abs((fa - fb).days) <= dias:
            discos[j] = fusionar(discos[j], d)
            quitar.add(i)
    return [d for i, d in enumerate(discos) if i not in quitar], len(quitar)


def _album_deezer(d: dict) -> str | None:
    m = re.search(r"/album/(\d+)", (d.get("enlaces") or {}).get("deezer") or "")
    return m.group(1) if m else None


def _mismo_album_deezer(a: dict, b: dict, equivalentes: dict | None = None) -> bool:
    """N9.677: dos discos nuestros con el mismo álbum de Deezer son el mismo, se escriban como se escriban («Knots & Chains» y «Knots 8 Chains»). Salvo que el enlace de uno
    esté mal: si son dos volúmenes («Camera Obscura Volume I» y «II»), o si MusicBrainz los tiene por separado con otro título. Cuando solo uno lleva número o dice
    ser acústico, remezcla…, han de salir a la vez."""
    ta, tb = (canon(x.get("titulo"), equivalentes) for x in (a, b))
    dos_fichas = bool(a.get("mbid") and b.get("mbid") and a["mbid"] != b["mbid"])
    if dos_fichas:
        return ta == tb
    na, nb = ({m[0] or m[1] for m in re.findall(r"\b(?:volume|part|chapter|act|book) (\d{1,2})\b|\b(\d{1,2})$", t)} for t in (ta, tb))
    fa, fb = _dia(a), _dia(b)
    a_la_vez = bool(fa and fb and abs((fa - fb).days) <= 3)
    if na != nb and (na and nb or not a_la_vez):
        return False
    return a_la_vez or not (DISTINTIVAS - {"live"}) & (set(ta.split()) ^ set(tb.split()))


def _unir_mismo_deezer(discos: list[dict], equivalentes: dict | None = None) -> tuple[list[dict], int]:
    lista, vistos, uniones = [], defaultdict(list), 0
    for d in discos:
        n = _album_deezer(d)
        i = next((i for i in vistos[n] if _mismo_album_deezer(lista[i], d, equivalentes)), None) if n else None
        if i is None:
            if n:
                vistos[n].append(len(lista))
            lista.append(d)
        else:
            lista[i] = fusionar(lista[i], d)
            uniones += 1
    return lista, uniones


def quitar_bandcamp_ajeno(discos: list[dict]) -> int:
    """N9.668: MusicBrainz pone a veces a un disco la página de Bandcamp de otro («Amber Road» abría «A Quiet Place For Broken Satellites»). Si dos discos la comparten y
    la dirección es, palabra por palabra, el título de uno solo, es de ese; los demás se quedan sin ese enlace (y sin la portada que salió de él)."""
    palabras = lambda t: [p for p in normalizar(t).split() if p != "and"]
    de, quitados = defaultdict(list), 0
    for d in discos:
        if m := re.search(r"/album/([^/?#]+)", (d.get("enlaces") or {}).get("bandcamp") or ""):
            de[d["enlaces"]["bandcamp"]].append((d, palabras(d.get("titulo") or "") == palabras(m[1].replace("-", " "))))
    for ds in de.values():
        if len(ds) > 1 and sum(suyo for _, suyo in ds) == 1:
            for d, suyo in ds:
                if not suyo:
                    del d["enlaces"]["bandcamp"]
                    for x in fotos.de_disco(d):
                        if x["origen"] == "bandcamp":
                            fotos.quitar(d, x["url"], "de otro disco")
                    quitados += 1
    return quitados


def enlaces_muertos(config: dict) -> set[str]:
    """Las páginas de Bandcamp y de Tidal que contestaron que ya no existen (lo apunta `enriquecer`)."""
    leer = lambda k: json.loads(p.read_text(encoding="utf-8")) if (p := Path(ruta((config.get("rutas") or {}).get(k) or ""))).is_file() else {}
    de_bandcamp = {u for u, x in leer("cache_bandcamp").items() if isinstance(x, dict) and "_no_existe" in x}
    return de_bandcamp | {k.removeprefix("tidal:") for k, x in leer("cache_etiquetas_extra").items() if k.startswith("tidal:") and x.get("vivo") is False}


def quitar_enlaces_muertos(discos: list[dict], muertos: set[str]) -> int:
    """Un enlace que se sabe muerto no se publica, venga de donde venga: MusicBrainz lo vuelve a dar en cada lectura y `enriquecer` solo mira Tidal en los discos sin género (28-dic: 28 seguían)."""
    quitados = 0
    for d in discos:
        malos = [k for k, u in (d.get("enlaces") or {}).items() if u in muertos]
        for k in malos:
            del d["enlaces"][k]
        quitados += len(malos)
    return quitados


def unir_duplicados(discos: list[dict], umbral: float = 0.95, dias: int = 45,
                    dias_identico: int = 200, equivalentes: dict | None = None, dias_subtitulo: int = 60) -> tuple[list[dict], int]:
    """→ (discos sin duplicados, nº de uniones). Con el título idéntico (tras quitar abreviaturas,
    espacios y signos) se admite más distancia entre fechas: una fuente da la fecha del anuncio y
    otra la de salida ("Imaginos IV: Rhyme of the Starclock" / "... Star Clock", 50 días)."""
    uniones = 0
    # 0) un titular mal partido («Robin Trower – One Moment In Time» como artista y «Live In The USA» como título):
    #    si lo que va antes del guion es el artista de otro disco, ese es el artista y el resto pasa al título
    #    (si el nombre entero firma más de un disco, es que se llama así)
    artistas = Counter(clave_nombre(d.get("artista")) for d in discos)
    reparados = []
    for d in discos:
        d = {**d, **{k: sin_repetir(d[k]) for k in ("fuentes", "resenas") if d.get(k)}}
        a = d.get("artista") or ""
        m = re.match(r"^(.+?)\s+[–—-]\s+(.+)$", a)
        if m and artistas[clave_nombre(a)] < 2 and clave_nombre(m.group(1)) in artistas:
            d = {**d, "artista": m.group(1).strip(), "titulo": f"{m.group(2).strip()} {d.get('titulo') or ''}".strip()}
        reparados.append(d)
    discos = _artista_dentro_del_titular([fecha_por_resenas(d) for d in reparados], dias_identico, equivalentes)
    # 1) mismo MBID
    por_mbid, sin_mbid = {}, []
    for d in discos:
        m = d.get("mbid")
        if m and m in por_mbid:
            por_mbid[m] = fusionar(por_mbid[m], d)
            uniones += 1
        elif m:
            por_mbid[m] = d
        else:
            sin_mbid.append(d)
    lista = list(por_mbid.values()) + sin_mbid
    lista, al_reves = _unir_escritos_al_reves(lista, dias_identico)
    # 2) mismo artista + título casi igual + fechas cercanas (y que no sean dos MBID distintos)
    por_artista = defaultdict(list)
    for d in lista:     # "Neil Young & The Chrome Hearts" y "Neil Young & Chrome Hearts" son el mismo artista
        por_artista[clave_nombre(d.get("artista"))].append(d)
    salida = []
    for grupo in por_artista.values():
        quedan = []
        for d in grupo:
            for i, q in enumerate(quedan):
                fa, fb = _dia(d), _dia(q)
                entre = abs((fa - fb).days) if fa and fb else None
                identico = canon(d.get("titulo"), equivalentes).replace(" ", "") == canon(q.get("titulo"), equivalentes).replace(" ", "")
                cerca = entre is None or entre <= (dias_identico if identico else dias)
                if identico and not cerca and (_sin_dia_el_mismo_anio(d, q) or _solo_resenas_posterior(d, q, fa, fb)):      # N0.11: la fecha de una reseña no es la de salida
                    cerca = True
                parecido = _mismo_titulo(d, q, umbral, entre, equivalentes)
                mbids_distintos = d.get("mbid") and q.get("mbid") and d["mbid"] != q["mbid"]
                if parecido and cerca and not mbids_distintos:
                    quedan[i] = fusionar(q, d)
                    uniones += 1
                    break
            else:
                quedan.append(d)
        salida.extend(quedan)
    salida, mas = _unir_variantes(salida, umbral, dias, dias_identico, dias_subtitulo, equivalentes)
    salida, erratas = _unir_artista_con_errata(salida)
    salida, deezer = _unir_mismo_deezer(salida, equivalentes)
    quitar_bandcamp_ajeno(salida)
    return salida, uniones + mas + erratas + al_reves + deezer


def ids_unicos(discos: list[dict]) -> list[dict]:
    """N9.309: dos discos distintos no comparten identificador (el id da el nombre de su página `d/<id>`). Causas vistas: el id se corta a 90 letras
    (tres «White Noise Sleep Machine … Vol. 1/2/3» daban el mismo) y el mismo disco con el artista escrito distinto («Afton Wolfe» + «& the Snake Hunters…»).
    En cada grupo repetido se queda con el id el primero por (fecha, título, mbid) y los demás lo reciben con una huella corta de sus datos; no se pierde ningún disco
    y el resultado no depende del orden de entrada."""
    grupos = defaultdict(list)
    for d in discos:
        grupos[d.get("id")].append(d)
    for ident, rep in grupos.items():
        if len(rep) < 2 or not ident:
            continue
        for d in sorted(rep, key=lambda x: (x.get("fecha") or "", x.get("titulo") or "", x.get("mbid") or "", x.get("artista") or ""))[1:]:
            huella = hashlib.sha1("|".join(str(d.get(k) or "") for k in ("artista", "titulo", "fecha", "mbid")).encode("utf-8")).hexdigest()[:6]
            d["id"] = f"{ident}-{huella}"
    return discos


def _lo_trae_una_revista(d: dict) -> bool:
    return any(f.get("rol") in ("resena", "lista_anual") for f in d.get("fuentes") or [] if isinstance(f, dict))


def ampliaciones(discos: list[dict], dias_minimos: int = 30, equivalentes: dict | None = None, serie: int = 4) -> dict[int, str]:
    """Ediciones ampliadas de un disco anterior del mismo artista: el título empieza por el del
    disco anterior y añade algo ("Magnolia Sage (In Full Bloom)", "Musick: Encore"), y sale al menos
    'dias_minimos' después. No cuenta si cambia un número o parte ("Imaginos" / "Imaginos IV")
    ni si es un directo o una maqueta (eso ya es otro disco), ni si es una serie: `serie` o más títulos en fechas distintas con el mismo comienzo y otro
    nombre detrás de «:» (Vince Gill, «50 Years From Home: Brown's Diner Bar», «…: Marty and Me»). Tampoco si lo trae una revista o una lista del año y
    MusicBrainz lo tiene como disco propio: «Eusexua Afterglow», en las listas de 2025, no es «Eusexua» ampliado (27-dic). → {posición en la lista: motivo}."""
    def entregas(idx, tj):
        return {str(discos[k].get("fecha")) for k in idx if ":" in (discos[k].get("titulo") or "") and canon(discos[k]["titulo"].split(":")[0], equivalentes) == tj}

    por_artista = defaultdict(list)
    for i, d in enumerate(discos):
        por_artista[clave_nombre(d.get("artista"))].append(i)
    out = {}
    for idx in por_artista.values():
        for i in idx:
            ti, fi = canon(discos[i].get("titulo"), equivalentes), _fecha(discos[i].get("fecha"))
            if discos[i].get("mbid") and _lo_trae_una_revista(discos[i]):
                continue
            for j in idx:
                tj, fj = canon(discos[j].get("titulo"), equivalentes), _fecha(discos[j].get("fecha"))
                if i == j or not fi or not fj or len(tj) < 4 or not ti.startswith(tj + " "):
                    continue
                if (fi - fj).days >= dias_minimos and not _solo_cambia_el_numero(ti, tj) and len(entregas(idx, tj)) < serie:
                    out[i] = f"edición ampliada de «{discos[j]['titulo']}» ({discos[j]['fecha']})"
                    break
    return out


def _plano(t: str | None) -> str:
    """El título en minúsculas y sin signos, con todo: `normalizar` borra «(… Edition)» y así una edición parecía el propio disco (N9.674)."""
    return " ".join(re.findall(r"\w+", sin_acentos(t or "").lower()))


def _titulos_sin_version(titulo: str, rx: re.Pattern) -> set[str]:
    """Lo que queda del título al quitar la parte que dice qué versión es: «Woe (Instrumental Version)» → {«woe»}. Vacío si esa palabra es parte del nombre («Deluxe Company»)."""
    cortes = re.finditer(r"\s*[(\[]|\s+[-–—:]\s+|:\s+|\s+(?=\w+\s*$)", titulo)
    return {_plano(titulo[:m.start()]) for m in cortes if rx.search(titulo[m.start():])} - {""}


def versiones(discos: list[dict], reglas: dict, artistas: dict) -> dict[int, str]:
    """N9.674: los discos que son otra versión de uno que ya existía, sin listas de discos escritas a mano. → {posición: motivo}.
    La palabra del título (`otra_version`) solo dice dónde mirar; decide si el original está en la discografía de MusicBrainz del artista (`artistas`) o entre los
    nuestros, o si MusicBrainz no lo tiene como disco propio. Las sesiones de radio, por el nombre del programa. No se quita lo que trae una revista o una lista del año."""
    rx, sesion = (re.compile(reglas[k]) if reglas.get(k) else None for k in ("otra_version", "sesion_de_radio"))
    nuestros = defaultdict(dict)
    for i, d in enumerate(discos):
        nuestros[clave_nombre(d.get("artista"))].setdefault(_plano(d.get("titulo")), i)
    out = {}
    for i, d in enumerate(discos):
        titulo = d.get("titulo") or ""
        if _lo_trae_una_revista(d):
            continue
        if sesion and (m := sesion.search(titulo)):
            out[i] = f"sesión de radio («{m.group(0)}»)"
        elif rx and rx.search(titulo) and (sin := _titulos_sin_version(titulo, rx)):
            suyos = [g for m in d.get("mbid_artistas") or [] for g in (artistas.get(m) or {}).get("discografia") or []]
            original = next((f"{g['t']} ({g.get('a')})" for g in suyos if g.get("rg") != d.get("mbid") and (g.get("a") or "9999") <= (d.get("fecha") or "")[:4]
                             and _plano(g.get("t")) in sin), None)
            j = next((j for t, j in nuestros[clave_nombre(d.get("artista"))].items() if t in sin and j != i), None)
            if original or j is not None:
                out[i] = f"otra versión de «{original or discos[j]['titulo']}»"
            elif not d.get("mbid"):
                out[i] = "otra versión de un disco: MusicBrainz no lo tiene como disco propio"
    return out


def leer_artistas(config: dict) -> dict:
    try:
        with open(ruta((config.get("rutas") or {}).get("artistas", "data/artistas.json")), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def motivo_no_nuevo(d: dict, reglas: dict) -> str | None:
    """Por qué no es un disco nuevo de un artista (o None)."""
    rx_artista = reglas.get("artista_recopilatorio")
    rx_titulo = reglas.get("titulo_no_nuevo")
    if rx_artista and re.search(rx_artista, d.get("artista") or ""):
        return "recopilatorio de varios artistas u homenaje"
    if rx_titulo:
        m = re.search(rx_titulo, d.get("titulo") or "")
        if m:
            return f"no es un disco nuevo («{m.group(0).strip()}» en el título)"
    rx_etq = reglas.get("etiquetas_no_nuevo")
    if rx_etq:
        for e in d.get("etiquetas_originales") or []:
            if re.search(rx_etq, e):
                return f"no es un disco nuevo (la fuente lo etiqueta «{e}»)"
    return None


def sin_confirmar(d: dict, esperas: dict, hoy: dt.date, fechas: dict | None = None) -> bool:
    """N9.571: solo lo dice una fuente de las que se equivocan a menudo (reglas.fuentes_a_confirmar) y nadie más lo confirma,
    o la fecha es una de las que esa fuente dio mal (reglas.fechas_a_confirmar, N9.589)."""
    fuentes = {f.get("id") for f in d.get("fuentes") or []}
    if not fuentes or d.get("mbid") or d.get("resenas") or len(fuentes) > 1:
        return False
    unica = next(iter(fuentes))
    if d["fecha"] in ((fechas or {}).get(unica) or []):
        return True
    if unica not in esperas:
        return False
    espera = esperas[unica]
    return espera == "siempre" or d["fecha"] < (hoy - dt.timedelta(days=int(espera))).isoformat()


def solo_por_etiquetas_corregidas(d: dict, correcciones: dict) -> bool:
    """N9.422: todas las etiquetas que le dieron género están corregidas a «ninguno» (Mendelssohn como post-rock por «symphonic music»)."""
    ev = [e for e in d.get("evidencia") or [] if e.get("usada") and e.get("subgenero")]
    return bool(ev) and all(correcciones.get(normalizar(e.get("etiqueta") or "")) == "ninguno" for e in ev)


def quitar_artistas_especiales(discos: list[dict], config: dict) -> list[dict]:
    """N9.549: «[unknown]», «Various Artists»… no son artistas (reglas.mbid_sin_artista): el disco se queda sin ese identificador."""
    no = set((config.get("reglas") or {}).get("mbid_sin_artista") or [])
    for d in discos:
        if no & set(d.get("mbid_artistas") or []):
            d["mbid_artistas"] = [m for m in d["mbid_artistas"] if m not in no]
    return discos


def quitar_etiquetas_sin_artista(discos: list[dict], config: dict) -> list[dict]:
    """N9.609: fuera las etiquetas de la ficha «Various Artists» de MusicBrainz (reglas.etiquetas_sin_artista) en los discos que las llevan pegadas."""
    r = (config.get("reglas") or {}).get("etiquetas_sin_artista") or {}
    k, quitar = "etiquetas_musicbrainz_bandcamp", set(r.get("quitar") or [])
    for d in discos:
        if r.get("marca") in (d.get(k) or []):
            d[k] = [e for e in d[k] if e not in quitar]
    return discos


def ep_segun_resena(d: dict, patrones: list[re.Pattern]) -> bool:
    """23-dic: la propia revista dice que es un EP («EP This is a 5-song…») y MusicBrainz no dice lo contrario: fuera, como los demás EP."""
    return not d.get("mbid") and any(rx.search(r.get("frase") or "") for r in d.get("resenas") or [] for rx in patrones)


def canciones_sueltas(discos: list[dict], cfg: dict | None) -> set[str]:
    """N9.603: un calendario anuncia el sencillo como si fuera el disco («Arion – Like The Phoenix I Will Rise»). Solo si nadie lo confirma (ni MusicBrainz, ni una
    reseña, ni su lista de pistas, ni una segunda fuente) y es una canción de otro disco suyo de fechas cercanas."""
    if not cfg:
        return set()
    suyos: dict[str, list[dict]] = {}
    for d in discos:
        suyos.setdefault(normalizar(d.get("artista")), []).append(d)
    dias = lambda a, b: abs((dt.date.fromisoformat(a["fecha"]) - dt.date.fromisoformat(b["fecha"])).days)
    return {d["id"] for g in suyos.values() if len(g) > 1 for d in g
            if not (d.get("mbid") or d.get("resenas") or d.get("pistas") or d.get("canciones")) and len(d.get("fuentes") or []) < 2
            and any(o is not d and len(o.get("canciones") or []) >= int(cfg["canciones_min"]) and dias(d, o) <= int(cfg["dias"])
                    and normalizar(d["titulo"]) in {normalizar(c.get("t")) for c in o["canciones"]} for o in g)}


def publicables(discos: list[dict], config: dict) -> tuple[list[dict], list[dict]]:
    """N9.478: (los que se publican, los que no). «No es un disco» = lo que nadie confirma (`sin_confirmar`), lo que descarta `reglas.no_es_disco` o `consolidacion.titulo_no_nuevo`, o un descarte ya revisado a mano
    (data/revision_descartes.csv). `clasificar` aplica lo mismo, pero solo cuando se ejecuta: aquí se usa al generar la web y al validar, para que una regla
    nueva valga en la siguiente publicación sin esperar a una carga."""
    patron = (config.get("reglas") or {}).get("no_es_disco")
    rx = re.compile(patron) if patron else None
    viejo = (config.get("consolidacion") or {}).get("titulo_no_nuevo")
    rx_viejo = re.compile(viejo) if viejo else None
    revisados, p = set(), ruta("data/revision_descartes.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8", newline="") as f:
            revisados = {(normalizar(r["artista"]), normalizar(r["titulo"])) for r in csv.DictReader(f) if r.get("veredicto") == "descarte correcto"}
    otras = versiones(discos, config.get("consolidacion") or {}, leer_artistas(config))
    quitar_artistas_especiales(discos, config)
    esperas, hoy = (config.get("reglas") or {}).get("fuentes_a_confirmar") or {}, dt.date.today()
    fechas_mal = (config.get("reglas") or {}).get("fechas_a_confirmar") or {}
    from .clasificar import correcciones_etiquetas          # import tardío: clasificar importa este módulo
    corr, tope_titulo = correcciones_etiquetas(), float((config.get("reglas") or {}).get("max_no_latino_titulo", 1))
    otra_lengua = bool((config.get("recogida") or {}).get("listas_de_cualquier_idioma"))
    rx_ep = [re.compile(p) for k in ("ep_en_descripcion", "ep_en_resena") if (p := (config.get("reglas") or {}).get(k))]
    recop = (config.get("consolidacion") or {}).get("titulo_recopilatorio")
    rx_recop = re.compile(recop) if recop else None
    si, no = [], []
    sueltas = canciones_sueltas(discos, (config.get("reglas") or {}).get("cancion_de_otro_disco"))
    for i, d in enumerate(discos):
        malo = d.get("id") in sueltas or ep_segun_resena(d, rx_ep) or (rx_recop and not d.get("mbid") and rx_recop.search(d["titulo"] or "")) or (rx and rx.search(f"{d['artista']} – {d['titulo']}")) or (normalizar(d["artista"]), normalizar(d["titulo"])) in revisados \
            or (rx_viejo and rx_viejo.search(d["titulo"] or "")) or sin_confirmar(d, esperas, hoy, fechas_mal) \
            or i in otras \
            or solo_por_etiquetas_corregidas(d, corr) \
            or (fraccion_no_latina(d["titulo"] or "") > tope_titulo and not (otra_lengua and de_una_lista(d)))
        (no if malo else si).append(d)
    fuentes = {f["id"]: f for f in cargar_yaml((config.get("rutas") or {}).get("fuentes", "data/fuentes.yaml"))["fuentes"]}
    for d in si:
        completar_resenas(d, fuentes)
    # dos registros con el mismo identificador son una sola página: queda el que más reseñas y fuentes tiene
    peso = lambda d: (len(d.get("resenas") or []), len(d.get("fuentes") or []))
    mejor: dict[str, dict] = {}
    for d in si:
        i = d.get("id")
        if i and (i not in mejor or peso(d) > peso(mejor[i])):
            mejor[i] = d
    unicos = [d for d in si if not d.get("id") or mejor[d["id"]] is d]
    return unicos, no + [d for d in si if d.get("id") and mejor[d["id"]] is not d]
