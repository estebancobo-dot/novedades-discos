"""Suma lo recién leído de un disco a lo que ya se sabía de él (N9.586). Lo usa la recogida incremental.

Regla: una lectura parcial nunca quita ni empeora. En una puesta al día un disco puede reaparecer solo por una lista de fin de año, y con eso se
rehacía su ficha entera: el 22-dic, 707 discos dejaron de contar como «de una fuente de género», 350 perdieron la descripción, 46 su
identificador y 73 cambiaron de fecha. Para empezar de cero está la carga completa sin `--fusionar`."""
from __future__ import annotations

import datetime as dt

from . import fotos, origenes
from .util import normalizar, sin_la_edicion

FECHA = ("fecha", "fecha_exacta", "fecha_origen")
IDENTIDAD = ("mbid", "mbid_artistas", "artista", "titulo", "tipo", "tipo_verificado")      # van juntas: son de un mismo disco de MusicBrainz
PROPIAS = {*FECHA, *IDENTIDAD, "id", "estado", "requiere_subgenero", "fuentes", "resenas", "descripciones", "primera_mencion", "enlaces", "artista_por_nombre", "no_es_artista",
           "familias", "etiquetas_originales", "etiquetas_musicbrainz_bandcamp", "portada", "imagenes"}             # con regla propia abajo; el resto: si hoy viene vacío, lo de antes


def de_relleno(d: dict) -> bool:
    """N9.593: MusicBrainz y Deezer ponen el 1 de enero cuando solo saben el año."""
    return (d.get("fecha") or "")[5:] == "01-01" and d.get("fecha_origen") in ("musicbrainz", "deezer", "lista")


def dia_de_la_lista(d: dict) -> bool:
    """N9.665: un disco que solo sale en listas de fin de año llevaba como fecha el día en que se publicó la lista (diciembre): no dice cuándo salió."""
    return d.get("fecha_origen") == "reseña" and not d.get("resenas") and bool(d.get("fuentes")) and all(x.get("rol") == "lista_anual" for x in d["fuentes"])


def seguridad_fecha(d: dict) -> int:
    """3: día exacto de MusicBrainz · 2: día exacto de una fuente o de Deezer · 1: aproximada (la fecha de una reseña) · 0: solo el año."""
    if de_relleno(d):
        return 1 if d.get("fecha_exacta") else 0
    return 1 if not d.get("fecha_exacta") else 3 if d.get("fecha_origen") == "musicbrainz" else 2


def conviene_fecha_nueva(nuevo: dict, viejo: dict, hoy: dt.date) -> bool:
    if dia_de_la_lista(viejo):
        return bool(nuevo.get("fecha"))
    n, v = seguridad_fecha(nuevo), seguridad_fecha(viejo)
    if n != v:
        return n > v
    if n == 1:
        return (nuevo.get("fecha") or "9999") < (viejo.get("fecha") or "9999")        # una reseña o lista posterior no retrasa el disco
    if n == 3 and nuevo.get("mbid") == viejo.get("mbid"):
        return True                                                                   # MusicBrainz corrigió su propia fecha
    return (viejo.get("fecha") or "") > hoy.isoformat()                               # un aplazamiento solo cabe en un disco que aún no ha salido


def sin_repetir(lista: list[dict]) -> list[dict]:
    """Cada reseña y cada fuente, una vez: es la misma reseña si es del mismo medio y de la misma página (144 discos la tenían dos veces, una con nota y otra sin ella), y la
    misma fuente si es la misma web. Vale la primera; lo que le falte lo pone la repetida (de otra página de la misma web, solo el día de salida)."""
    vistos: dict = {}
    for x in lista:
        k = (x["fuente"], x.get("nombre"), x.get("url")) if x.get("fuente") else x.get("id")
        q = vistos.setdefault(k, x)
        if q is not x:
            falta = {c: v for c, v in x.items() if v and not q.get(c) and (c == "salida" or x.get("url") == q.get("url"))}
            vistos[k] = {**q, **falta}
    return list(vistos.values())


def fusionar_etiquetas_extra(previas: list[dict] | None, nuevas: list[dict]) -> list[dict]:
    """N9.103-2.3: las etiquetas extra se ACUMULAN (no se rehacen de cero): lo ya guardado se conserva y se añade lo nuevo, sin repetir
    (misma etiqueta normalizada y mismo origen). Idempotente: aplicarla dos veces da lo mismo. Así un disco no pierde las de
    TheAudioDB cuando esa pasada llega a su tope de consultas."""
    salida, vistas = [], set()
    for e in list(previas or []) + list(nuevas or []):
        clave = (normalizar(e.get("etiqueta")), e.get("origen"))
        if clave in vistas:
            continue
        vistas.add(clave)
        salida.append(e)
    return salida


def _sumar(a: list, b: list) -> list:
    return a + [x for x in b if x not in a]


def sumar(nuevo: dict, viejo: dict, hoy: dt.date, max_descripciones: int = 5) -> dict:
    """`nuevo` con todo lo que ya se sabía en `viejo` y hoy no ha venido. Cambia `nuevo` y lo devuelve."""
    vacio = (None, "", [], {}, False)
    otro = bool(nuevo.get("mbid") and viejo.get("mbid") and nuevo["mbid"] != viejo["mbid"])       # hoy se ha confundido con otro disco: vale el de antes
    if otro or not conviene_fecha_nueva(nuevo, viejo, hoy):
        nuevo.update({k: viejo.get(k) for k in FECHA})
    nuevo["estado"] = "proximamente" if (nuevo.get("fecha") or "") > hoy.isoformat() else "publicado"
    if viejo.get("mbid") and nuevo.get("mbid") != viejo["mbid"]:
        nuevo.update({k: viejo[k] for k in IDENTIDAD if k in viejo})
    if nuevo.get("titulo"):
        nuevo["titulo"] = sin_la_edicion(nuevo["titulo"], [viejo.get("titulo")])
    for k in viejo:
        if k not in PROPIAS and not origenes.es_origen(k) and viejo[k] not in vacio and (otro or nuevo.get(k) in vacio):
            origenes.pasar(nuevo, viejo, k)
    ids = {x["id"] for x in nuevo["fuentes"]}
    antes = {x.get("id"): x for x in viejo.get("fuentes") or []}
    for x in nuevo["fuentes"]:
        for c in ("sello", "salida"):
            if not x.get(c) and antes.get(x["id"], {}).get(c):
                x[c] = antes[x["id"]][c]
    nuevo["fuentes"] += [x for x in viejo.get("fuentes") or [] if x.get("id") not in ids]
    de_hoy = {r["fuente"]: r for r in nuevo["resenas"]}
    for r in viejo.get("resenas") or []:
        if r.get("fuente") not in de_hoy:
            nuevo["resenas"].append(r)
        else:
            de_hoy[r["fuente"]].update({k: v for k, v in r.items() if v and not de_hoy[r["fuente"]].get(k)})
    nuevo["fuentes"], nuevo["resenas"] = sin_repetir(nuevo["fuentes"]), sin_repetir(nuevo["resenas"])
    de_listas = {x["nombre"] for x in nuevo["fuentes"] if x.get("rol") == "lista_anual"} | set(nuevo.get("listas_anuales") or [])
    nuevo["descripciones"] = sorted(_sumar(viejo.get("descripciones") or [], nuevo.get("descripciones") or []),
                                    key=lambda x: x in de_listas)[:max_descripciones]
    nuevo["etiquetas_originales"] = _sumar(nuevo.get("etiquetas_originales") or [], viejo.get("etiquetas_originales") or [])
    k = "etiquetas_musicbrainz_bandcamp"
    nuevo[k] = _sumar([] if otro else nuevo.get(k) or [], viejo.get(k) or [])
    nuevo["familias"] = sorted({*(nuevo.get("familias") or []), *(viejo.get("familias") or [])})
    de_hoy_e = {} if otro else {k: v for k, v in (nuevo.get("enlaces") or {}).items() if v}
    nuevo["enlaces"] = {**(viejo.get("enlaces") or {}), **de_hoy_e}
    # «solo entra con un género nuestro»: no hace falta si antes o ahora lo trae una fuente de género
    nuevo["requiere_subgenero"] = bool(nuevo.get("requiere_subgenero") and viejo.get("requiere_subgenero", True))
    fotos.juntar(nuevo, viejo, *([] if otro else [nuevo]))
    menciones = [m for m in (nuevo.get("primera_mencion"), viejo.get("primera_mencion")) if m]
    nuevo["primera_mencion"] = min(menciones, default=None)
    return nuevo
