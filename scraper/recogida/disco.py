"""De las líneas que cada fuente da de un disco a una sola ficha: nombre, fecha, sello, enlaces, reseñas y descartes."""
from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import json
import re

from .. import fotos, fusion, imagenes, origenes
from ..lectores import Item, primera_frase
from ..resenas import es_anuncio_por_url, es_resena_por_url
from ..util import clave, limpiar, normalizar, sin_la_edicion
from .lecturas import _iso


def _fecha_mb(s: str | None) -> tuple[dt.date | None, bool]:
    """'2026-09-25' → (fecha, exacta). '2026-09' o '2026' → (primer día, aproximada)."""
    if not s:
        return None, False
    p = s.split("-")
    try:
        if len(p) == 3:
            return dt.date(int(p[0]), int(p[1]), int(p[2])), True
        if len(p) == 2:
            return dt.date(int(p[0]), int(p[1]), 1), False
        return dt.date(int(p[0]), 1, 1), False
    except ValueError:
        return None, False


def _fin_periodo(s: str | None) -> dt.date | None:
    """Último día que cubre una fecha de MusicBrainz ('2026' → 31-dic-2026)."""
    if not s:
        return None
    p = s.split("-")
    try:
        if len(p) == 3:
            return dt.date(int(p[0]), int(p[1]), int(p[2]))
        if len(p) == 2:
            return (dt.date(int(p[0]), int(p[1]), 28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)      # un mes 13 no existe: antes daba enero
        return dt.date(int(p[0]), 12, 31)
    except ValueError:
        return None


def _mayusculas(s: str) -> bool:
    letras = [c for c in s if c.isalpha()]
    return len(letras) > 3 and sum(c.isupper() for c in letras) / len(letras) > 0.8


_RX_PALABRA = re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*")
_SIEMPRE_ASI = re.compile(r"(?:[IVX]+|DJ|UK|USA|TV|LP)$")
_ENLACES_DEL_TITULO = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"}


def sin_mayusculas(s: str) -> str:
    """«THE HEART WANTS WHAT IT WANTS» → «The Heart Wants What It Wants»: solo para revistas que titulan entero en mayúsculas (`titulares_en_mayusculas`)."""
    def palabra(m):
        p = m[0]
        if m.start() and p.lower() in _ENLACES_DEL_TITULO and s[m.start() - 1] == " ":
            return p.lower()
        return p if _SIEMPRE_ASI.match(p) or "/" in s[max(0, m.start() - 1):m.end() + 1] else p[0] + p[1:].lower()
    return _RX_PALABRA.sub(palabra, s) if _mayusculas(s) else s


def artista_desde_etiquetas(artista: str, etiquetas: list[str], rx_resto: re.Pattern) -> str:
    """Si el titular se leyó entero como artista ("Jack Barksdale Finds His Place on"), el artista es la etiqueta
    de la fuente que lo empieza ("Jack Barksdale"), siempre que lo que sobra encaje en `rx_resto` (regla
    reglas.artista_resto_titular). Solo etiquetas de 2 palabras o más; si no, se deja como estaba."""
    a = artista or ""
    palabras = list(re.finditer(r"\S+", a))
    cortes = {}                                     # «dylan gossett» → dónde acaba en el titular; «Muscadine Bloodline’s» también es «muscadine bloodline»
    for m in palabras:
        fin = m.end() - (2 if re.search(r"[’']s$", m.group()) else 0)
        cortes[normalizar(a[:fin])] = fin
    for e in sorted((normalizar(e) for e in etiquetas if e), key=len, reverse=True):
        fin = cortes.get(e)
        if fin and len(e.split()) >= 2 and fin < len(a) and rx_resto.match(a[fin:]):
            return a[:fin]
    return a


def sencillo_previo(m: dict, fecha_fuente: dt.date | None, dias: int) -> bool:
    """N9.603: MusicBrainz solo tiene el sencillo que se llama como el álbum: salió semanas antes que el disco que anuncia la fuente («Arion – Like The
    Phoenix I Will Rise», 17-ene y 28-feb). Si las fechas casi coinciden, es de verdad un sencillo."""
    f, exacta = _fecha_mb(m.get("primera_fecha"))
    return (m.get("tipo") or "").lower() == "single" and bool(f and exacta and fecha_fuente) and (fecha_fuente - f).days >= dias


def _args_bandcamp(d: dict, por_id: dict):
    """(título, enlace al disco, enlace del artista) con los que `_disco` pedirá la página de Bandcamp; None si no hay enlace."""
    grupo, m = d["items"], d.get("mb") or {}
    cand = sorted(grupo, key=lambda i: (_mayusculas(i.artista) or _mayusculas(i.titulo), por_id[i.fuente].get("rol") != "listado"))
    titulo = m.get("titulo") or cand[0].titulo
    if _mayusculas(titulo) and not _mayusculas(cand[0].titulo):
        titulo = cand[0].titulo
    titulo = sin_la_edicion(titulo, [m.get("titulo"), *(i.titulo for i in cand)])
    enl = (m.get("enlaces") or {}).get("bandcamp")
    art = {}
    for a in d.get("mb_artistas") or []:
        for k, v in (a.get("enlaces") or {}).items():
            art.setdefault(k, v)
    if not (enl or art.get("bandcamp")):
        return None
    return titulo, enl if "/album/" in (enl or "") else None, art.get("bandcamp")


def _bc_seguro(bc, titulo, url_disco, url_artista) -> None:
    try:
        bc.disco(titulo, url_disco, url_artista)
    except Exception:            # noqa: BLE001 — la lectura adelantada nunca tumba la recogida; `_disco` lo reintentará
        pass


def completar_con_la_copia(discos: list[dict], copia, idiomas: set[str], conocidos: set[str] = frozenset()) -> dict[str, int]:
    """N9.653: rellena lo que falta (no pisa lo que hay si se sabe de quién es; la portada, primero la de Cover Art Archive) con los detalles de la copia completa de MusicBrainz, también en los discos que hoy no se
    han leído. Un idioma que no es de los nuestros solo se cuenta: quitar un disco no se decide aquí.
    N9.672: las canciones son siempre las suyas (dominio público); las que se guardaron de Deezer se quitan, que sus condiciones prohíben tener copia."""
    n = {"sellos": 0, "números de canciones": 0, "idiomas": 0, "créditos": 0, "en otro idioma": 0, "listas de canciones": 0, "listas de Deezer quitadas": 0, "portadas de Cover Art Archive": 0}
    for d in discos:
        de_deezer = bool(d.get("canciones")) and d.get("canciones_origen") != "musicbrainz"
        if de_deezer:
            d["canciones"] = []
            n["listas de Deezer quitadas"] += 1
        x = copia.de(d["mbid"]) if d.get("mbid") else None
        origenes.deducir(d, x or {})
        if not x:
            continue
        for campo, valor, nombre in (("sello", next(iter(x["sellos"]), None), "sellos"), ("pistas", x["pistas"], "números de canciones"), ("creditos", x["creditos"], "créditos")):
            if valor and (not d.get(campo) or origenes.sin_dueno(d, campo)):
                d[campo] = valor
                n[nombre] += 1
            if campo in origenes.CON_ORIGEN and valor and d[campo] == valor:      # también el que ya estaba y no decía de quién era
                d[campo + "_origen"] = "musicbrainz"
        if x["portada"] and not imagenes.es_de(d.get("portada"), "cover_art_archive"):      # mensaje 686: la suya va primero aunque ya hubiera otra
            fotos.anadir(d, x["portada"])
            n["portadas de Cover Art Archive"] += 1
        if lista := copia.canciones(d["mbid"]):
            # sus títulos dicen el idioma si antes ya lo decían los de Deezer o si el disco es nuevo: rellenar uno que ya estaba no lo quita
            if de_deezer or (d.get("canciones_origen") != "musicbrainz" and d["mbid"] not in conocidos):
                d["titulos_dicen_idioma"] = True
            n["listas de canciones"] += lista != d.get("canciones")
            d["canciones"], d["canciones_origen"] = lista, "musicbrainz"
        if x["idioma"] and (not d.get("idioma") or origenes.sin_dueno(d, "idioma")):
            nuestro = x["idioma"] in idiomas | {"zxx", "mul"}
            if not d.get("idioma"):
                n["idiomas" if nuestro else "en otro idioma"] += 1
            if nuestro:
                d["idioma"] = x["idioma"]
        if x["idioma"] and d.get("idioma") == x["idioma"]:
            d["idioma_origen"] = "musicbrainz"
        d["enlaces"] = {**x["enlaces"], **{k: v for k, v in (d.get("enlaces") or {}).items() if v}}
    return n


def fechas_de_la_copia(discos: list[dict], indice, hoy: dt.date, dias: int) -> int:
    """N9.675: un disco anunciado que hoy no ha salido en ninguna lectura no se enteraba de un aplazamiento. Se mira en el índice local de MusicBrainz, sin
    preguntar, el día de los que aún no han salido o salieron hace menos de `dias`, si el que tienen ya era de MusicBrainz."""
    n, desde = 0, (hoy - dt.timedelta(days=dias)).isoformat()
    for d in discos:
        if d.get("mbid") and d.get("fecha_origen") == "musicbrainz" and (d.get("fecha") or "") >= desde:
            nueva = (indice.por_id(d["mbid"]) or {}).get("first-release-date") or ""
            if len(nueva) == 10 and not nueva.endswith("-01-01") and nueva != d["fecha"]:
                d["fecha"], d["fecha_exacta"], d["estado"] = nueva, True, "proximamente" if nueva > hoy.isoformat() else "publicado"
                n += 1
    return n


def sale_del_catalogo(motivo: str, previo: dict, pistas_max_ep: int = 6, resenas_album: int = 2) -> bool:
    """N9.654: un disco que ya está y que hoy la recogida rechazaría, ¿sale? Solo si lo dice algo del propio disco y nada de lo guardado lo desmiente;
    lo que hoy no se ha leído no cuenta en contra (el 24-dic, 106 publicados salían a la vez como rechazados y en 98 faltaban por leer fuentes)."""
    resenas = len(previo.get("resenas") or [])
    if motivo.startswith("tipo excluido"):      # MusicBrainz lo llama recopilatorio: se le cree si no lo nombra ninguna revista ni calendario
        return not resenas and all(str(f.get("id")).startswith("radar_") for f in previo.get("fuentes") or [])
    if motivo.startswith(("EP ", "SINGLE ", "probable EP")):
        album = "según MusicBrainz" not in motivo and previo.get("tipo_verificado")
        return not album and resenas < resenas_album and int(previo.get("pistas") or 0) <= pistas_max_ep
    return False


def separar_conocidos(descartados: list[dict], previos: dict, pistas_max_ep: int = 6, resenas_album: int = 2) -> tuple[list[dict], set[str]]:
    """(descartados de verdad, ids que salen del catálogo): un disco que se queda no puede salir a la vez como rechazado."""
    quedan, fuera = [], set()
    for x in descartados:
        ident = _slug(clave(x.get("artista"), x.get("titulo")))
        if ident not in previos:
            quedan.append(x)
        elif sale_del_catalogo(x["motivo"], previos[ident], pistas_max_ep, resenas_album):
            quedan.append(x)
            fuera.add(ident)
    return quedan, fuera


def _fusionar(nuevos: list[dict], previos: dict, limite: dt.date, hoy: dt.date, max_descripciones: int = 5, fuera: set | None = None) -> list[dict]:
    """Modo incremental: conserva lo recogido antes (si sigue en la ventana y no está en `fuera`; lo que cae por fecha lo apunta `caducados`) y lo suma a lo recién leído de cada disco (fusion.sumar)."""
    por_id = {d["id"]: d for d in nuevos}
    for pid, p in previos.items():
        if pid in (fuera or ()):
            continue
        if pid in por_id:
            fusion.sumar(por_id[pid], p, hoy, max_descripciones)
        elif p.get("fecha", "") >= limite.isoformat():
            por_id[pid] = p
    return list(por_id.values())


def caducados(salida: list[dict], previos: dict, fuera: set | None = None) -> list[dict]:
    """N9.679: el candidato guardado que `_fusionar` deja caer (se le corrigió la fecha a antes de la ventana) queda apuntado como descarte. Antes no quedaba en ningún
    sitio. Sin el prefijo «clasificación:», que `clasificar` rehace desde los candidatos."""
    quedan = {d["id"] for d in salida} | set(fuera or ())
    return [{"artista": p.get("artista"), "titulo": p.get("titulo"), "motivo": f"fuera de la ventana ({p.get('fecha') or 'sin fecha'})",
             "fuentes": sorted({f["id"] for f in p.get("fuentes") or [] if f.get("id")}), "fecha": p.get("fecha"), "familia": p.get("familias") or []}
            for pid, p in previos.items() if pid not in quedan]


def sin_rastro(leidos: list, antes: list[dict], salida: list[dict], descartados: list[dict], de_listas=(), maximo: int = 20) -> dict:
    """N9.679: lo leído en esta carga y lo que ya estaba (`antes`: candidatos y descartes) que no acaba ni entre los candidatos, ni descartado con su motivo, ni en una
    lista de fin de año. Tiene que ser 0; lo mira la comprobación `lo_leido_deja_rastro`."""
    ident = lambda a, t: _slug(clave(a or "", t or ""))
    hay = {d["id"] for d in salida} | {ident(d.get("artista"), d.get("titulo")) for d in [*salida, *descartados]} | {_slug(k) for k in de_listas}
    faltan = {}
    for i in leidos:
        if not i.mencion and (k := ident(i.artista, i.titulo)) not in hay:
            faltan.setdefault(k, f"{i.artista} – {i.titulo} (leído en {i.fuente})")
    for d in antes:
        if d.get("id") not in hay and (k := ident(d.get("artista"), d.get("titulo"))) not in hay:
            faltan.setdefault(k, f"{d.get('artista')} – {d.get('titulo')} (ya estaba)")
    return {"total": len(faltan), "ejemplos": list(faltan.values())[:maximo]}


def fusionar_descartados(previos: list[dict], nuevos: list[dict], aceptados: list[dict], leidas: set | None, leido_desde: str = "") -> list[dict]:
    """Lecturas parciales (la semanal solo relee las últimas semanas; --solo, unas pocas fuentes): se conservan los
    descartes anteriores para que siga apuntado por qué falta un disco. Antes se sobrescribían (4-dic). Se quita un
    descarte anterior si el disco ya entró, si se ha vuelto a descartar ahora o si viene solo de fuentes releídas
    con --solo. El que es de antes de la ventana se queda: su motivo es justo ese (N9.679). Lo de antes de `leido_desde` no se ha vuelto a leer (--fechas, o las tres
    semanas de la semanal): no se quita aunque su fuente se haya leído; lo que no tiene fecha, tampoco."""
    clave_d = lambda x: clave(x.get("artista") or "", x.get("titulo") or "")
    fuera = {clave_d(x) for x in aceptados} | {clave_d(x) for x in nuevos}
    quedan = [x for x in previos if clave_d(x) not in fuera
              and not (leidas and set(x.get("fuentes") or []) <= leidas and (x.get("fecha") or ("" if leido_desde else "9999")) >= leido_desde)]
    return quedan + nuevos


def _descartado(grupo, motivo, por_id):
    i = grupo[0]
    return {"artista": i.artista, "titulo": i.titulo, "motivo": motivo,
            "fuentes": sorted({g.fuente for g in grupo}),
            "fecha": _iso(i.fecha), "familia": sorted({str(por_id[g.fuente].get("familia")) for g in grupo})}


def _mixta(f: dict) -> bool:
    """Fuente que mezcla géneros: las marcadas como mixtas y las listas de fin de año generales (cuando
    aportan discos, solo entran los de nuestros géneros)."""
    return bool(f.get("mixta")) or (f.get("rol") == "lista_anual" and f.get("familia") in (None, "todas"))


def _slug(s):
    r = re.sub(r"[^a-z0-9]+", "-", normalizar(s.replace("|", " – "))).strip("-")[:90]
    if len(r) < 3:     # 14-dic (N9.107): un título sin letras latinas dejaba ids como «7» o vacíos, y discos distintos se fundían; se añade una huella
        r = (r + "-" if r else "") + hashlib.sha1(s.encode("utf-8")).hexdigest()[:8]
    return r


def _anadir_fuente(disco, it: Item, por_id):
    f = por_id[it.fuente]
    if not any(x["id"] == f["id"] for x in disco["fuentes"]):
        disco["fuentes"].append({"id": f["id"], "nombre": f["nombre"], "rol": f.get("rol"), "url": it.url or f.get("web"), **({"sello": it.sello} if it.sello else {}),
                                 "fecha": _iso(it.fecha_publicacion or (it.fecha if it.fecha_tipo != "lanzamiento" else None)),
                                 **({"salida": _iso(it.fecha)} if it.fecha and it.fecha_tipo == "lanzamiento" else {})})      # N9.678: el día de salida que dice esta fuente
    if ((f.get("rol") == "resena" and not es_anuncio_por_url(f, it.url)) or es_resena_por_url(f, it.url)) and not it.resenas_extra:
        if not it.frase and it.extra:       # lectores de páginas: la descripción de la entrada
            it.frase = primera_frase(it.extra, quitar=f.get("frase_quitar"), artista=it.artista, titulo=it.titulo)
        previa = next((r for r in disco["resenas"] if r["fuente"] == f["id"]), None)
        if not previa:
            disco["resenas"].append({"fuente": f["id"], "nombre": f["nombre"], "url": it.url, "nota": it.nota,
                                     "fecha": _iso(it.fecha_publicacion or it.fecha),
                                     **({"frase": it.frase} if it.frase else {})})
        else:                                   # una lectura nueva completa la reseña guardada antes
            for campo in ("frase", "nota"):
                if getattr(it, campo) and not previa.get(campo):
                    previa[campo] = getattr(it, campo)
    for rx in it.resenas_extra:      # reseñas de otros medios citadas por un agregador
        clave_r = f"{f['id']}:{normalizar(rx['medio'])}"
        if not any(r["fuente"] == clave_r for r in disco["resenas"]):
            disco["resenas"].append({"fuente": clave_r, "nombre": f"{rx['medio']} (vía {f['nombre'].split(' –')[0]})",
                                     "url": it.url, "nota": rx.get("nota"), "fecha": _iso(it.fecha_publicacion)})
    for e in it.etiquetas + ([it.genero] if it.genero else []):
        if e and e not in disco["etiquetas_originales"]:
            disco["etiquetas_originales"].append(e)
    fp = it.fecha_publicacion or (it.fecha if it.fecha_tipo == "publicacion" else None)
    if fp and (not disco.get("primera_mencion") or _iso(fp) < disco["primera_mencion"]):
        disco["primera_mencion"] = _iso(fp)


def _disco(d, fecha, exacta, origen, pistas, sec, por_id, hoy, previos, bc, max_descripciones: int = 5):
    grupo, m = d["items"], d.get("mb") or {}
    # nombre a mostrar: MusicBrainz, o la versión de la fuente que no esté en mayúsculas
    cand = sorted(grupo, key=lambda i: (_mayusculas(i.artista) or _mayusculas(i.titulo), por_id[i.fuente].get("rol") != "listado"))
    # sin MusicBrainz, el artista lo escribe mejor un catálogo (los radares) que una lista a mano: con «NODEGA» (Pause & Play) BODEGA perdía su artista y su género
    catalogo = next((i.artista for i in cand if str(por_id[i.fuente].get("lector", "")).startswith("radar")
                     and (_mayusculas(cand[0].artista) or not _mayusculas(i.artista))), None)
    artista = m.get("artista") or catalogo or cand[0].artista
    titulo = m.get("titulo") or cand[0].titulo
    if _mayusculas(artista) and not _mayusculas(cand[0].artista):
        artista = cand[0].artista
    if _mayusculas(titulo) and not _mayusculas(cand[0].titulo):
        titulo = cand[0].titulo
    titulo = sin_la_edicion(titulo, [m.get("titulo"), *(i.titulo for i in cand)])
    if not m.get("artista") and por_id[cand[0].fuente].get("titulares_en_mayusculas"):      # nadie más lo escribe de otra manera
        artista, titulo = sin_mayusculas(artista), sin_mayusculas(titulo)
    sello = (m.get("sellos") or [None])[0] or next((i.sello for i in cand if i.sello), None) \
        or next((por_id[i.fuente].get("sello") for i in grupo if por_id[i.fuente].get("sello")), None)
    pistas_origen = "musicbrainz" if m.get("pistas") else "fuente" if pistas else "bandcamp"
    enlaces = dict(m.get("enlaces") or {})
    art_enl = {}
    etiquetas = []
    for a in d.get("mb_artistas") or []:
        for k, v in (a.get("enlaces") or {}).items():
            art_enl.setdefault(k, v)
        for e in (a.get("generos") or []) + (a.get("etiquetas") or []):
            if e not in etiquetas:
                etiquetas.append(e)
    if m.get("rg"):
        enlaces["musicbrainz"] = f"https://musicbrainz.org/release-group/{m['rg']}"
    # Bandcamp
    bcd = None
    if bc and (enlaces.get("bandcamp") or art_enl.get("bandcamp")):
        bcd = bc.disco(titulo, enlaces.get("bandcamp") if "/album/" in (enlaces.get("bandcamp") or "") else None,
                       art_enl.get("bandcamp"))
    if bcd:
        enlaces["bandcamp"] = bcd["url"]
        pistas = pistas or bcd.get("pistas")
        for e in bcd.get("etiquetas") or []:
            if e not in etiquetas:
                etiquetas.append(e)
    ident = _slug(d["clave"])
    previo = previos.get(ident, {})
    de_listas = {i.extra for i in grupo if por_id[i.fuente].get("rol") == "lista_anual"}
    disco = {
        "id": ident,
        "artista": limpiar(artista), "titulo": limpiar(titulo),
        "fecha": fecha.isoformat(), "fecha_exacta": exacta, "fecha_origen": origen,
        "estado": "proximamente" if fecha > hoy else "publicado",
        "sello": sello, "sello_origen": ("musicbrainz" if m.get("sellos") else "fuente") if sello else None,
        "familias": sorted({por_id[i.fuente].get("familia") for i in grupo
                            if por_id[i.fuente].get("familia") not in (None, "todas", "ninguna")}),
        "subgeneros": previo.get("subgeneros", []),
        "etiquetas_originales": [],
        # N9.569: los nombres de las listas de fin de año, al final: empiezan por mayúscula y ocupaban las 5 plazas (247 discos perdían su descripción)
        "descripciones": sorted({i.extra for i in grupo if i.extra and len(i.extra) > 3},
                                key=lambda x: (x in de_listas, x))[:max_descripciones],
        "etiquetas_musicbrainz_bandcamp": etiquetas,
        "portada": None, "imagenes": [],
        "pistas": pistas, "pistas_origen": pistas_origen if pistas else None,
        "tipo": "álbum (directo)" if "Live" in sec else "álbum",
        "tipo_verificado": bool(m.get("tipo")),
        "idioma": m.get("idioma"), "idioma_origen": "musicbrainz" if m.get("idioma") else None,
        "creditos": m.get("creditos") or [],        # N9.100: productor y músicos (relaciones de MusicBrainz)
        "fuentes": [], "resenas": [],
        "enlaces": enlaces,
        "enlace_artista_bandcamp": art_enl.get("bandcamp"),
        "en_bandcamp": bool(enlaces.get("bandcamp") or art_enl.get("bandcamp")),
        "mbid": m.get("rg"),
        "mbid_artistas": m.get("artistas_id", []),
        "requiere_subgenero": all(_mixta(por_id[i.fuente]) for i in grupo),
        "primera_mencion": None,
        "detectado": previo.get("detectado") or hoy.isoformat(),
    }
    for it in grupo:
        _anadir_fuente(disco, it, por_id)
    for u, pagina in ((m.get("portada"), None), ((bcd or {}).get("portada"), (bcd or {}).get("url")), *((i.portada, i.url) for i in grupo)):
        if u:
            fotos.anadir(disco, u, pagina=pagina)
    return disco


def orden_emparejado(discos: list[dict]) -> list[dict]:
    """Primero los que más valen si la carga se corta (N9.403): los que ya traen su identificador de MusicBrainz y, dentro de cada grupo, los más recientes."""
    fecha = lambda d: max((i.fecha for i in d["items"] if i.fecha), default=dt.date.min)
    return sorted(discos, key=lambda d: (mbid_rg_de(d) is None, -fecha(d).toordinal()))


def mbid_rg_de(d: dict) -> str | None:
    """N9.311: el mbid del release-group que traen los items del grupo (los radares de MusicBrainz y ListenBrainz), o None."""
    return next((i.mbid for i in d["items"] if getattr(i, "mbid", None)), None)


def claves_item() -> list[str]:
    """N9.103-1.9: las claves de un Item (lo que leen los lectores), en orden de declaración."""
    return [f.name for f in dataclasses.fields(Item)]


def claves_candidato() -> list[str]:
    """N9.103-1.9: las claves con las que `_disco` crea un candidato (sin las opcionales que se añaden después, como `listas_anuales`)."""
    it = Item("x", "A", "T", dt.date(2000, 1, 1))
    d = _disco({"clave": "a|t", "items": [it]}, dt.date(2000, 1, 1), True, "fuente", None, set(),
               {"x": {"id": "x", "nombre": "X", "familia": "f"}}, dt.date(2000, 1, 2), {}, None)
    return list(d)


def huella_contrato(item: list[str], candidato: list[str]) -> str:
    """N9.103-1.9: huella corta de las claves de Item y candidato (la versión del contrato se fija a esta huella en data/contratos.yaml)."""
    return hashlib.sha256(json.dumps([list(item), list(candidato)]).encode()).hexdigest()[:16]
