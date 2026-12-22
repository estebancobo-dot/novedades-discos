"""Radar de artistas con MusicBrainz (sin Spotify ni claves).

Técnica tomada de la integración de Home Assistant "Upcoming Music Releases"
(Thrasher2020/home-assistant-upcoming-music-releases): en vez de preguntar
artista por artista, se piden TODOS los álbumes con fecha de salida en un rango
(firstreleasedate) y se cruzan con los artistas que nos interesan.
  - Se trocea por meses y, si un trozo supera el tope de 500 resultados de
    MusicBrainz, se parte por la mitad hasta llegar a días sueltos.
  - Se excluyen las fechas que empiezan antes del trozo, porque un disco con
    solo el año ("2026") coincide con cualquier día de ese año.
Los artistas que interesan son los que MusicBrainz etiqueta con géneros de
nuestras familias (data/taxonomia.yaml) y los de los discos ya publicados."""
from __future__ import annotations

import datetime as dt
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor
import os
import urllib.parse

from .clasificar import Taxonomia
from . import cache_almacen
from .config import cargar_yaml, ruta
from .http import Bloqueado, guardar_json
from .lectores import Item, ResultadoFuente
from .util import normalizar

API = "https://musicbrainz.org/ws/2/release-group"
TOPE = 500           # MusicBrainz no devuelve más allá de offset+limit = 500
POR_PAGINA = 100


def _trozos_mensuales(lo: dt.date, hi: dt.date):
    inicio = lo
    while inicio <= hi:
        sig = dt.date(inicio.year, inicio.month, 1) + dt.timedelta(days=32)
        fin = min(dt.date(sig.year, sig.month, 1) - dt.timedelta(days=1), hi)
        yield inicio, fin
        inicio = fin + dt.timedelta(days=1)


def _consulta(lo: dt.date, hi: dt.date, offset: int, tipos: str) -> str:
    antes = (lo - dt.timedelta(days=1)).isoformat()
    q = (f"firstreleasedate:[{lo.isoformat()} TO {hi.isoformat()}] AND ({tipos}) "
         f"AND NOT firstreleasedate:[1000-01-01 TO {antes}]")
    return f"{API}?fmt=json&limit={POR_PAGINA}&offset={offset}&query=" + urllib.parse.quote(q)


def _paginas(nav, lo, hi, tipos, prof=0):
    r = nav.get(_consulta(lo, hi, 0, tipos), acepta="application/json")
    if r.estado != 200:
        return []
    d = json.loads(r.texto)
    n = int(d.get("count") or 0)
    if n > TOPE and lo < hi and prof < 12:
        mitad = lo + (hi - lo) // 2
        return _paginas(nav, lo, mitad, tipos, prof + 1) + _paginas(nav, mitad + dt.timedelta(days=1), hi, tipos, prof + 1)
    filas = list(d.get("release-groups", []))
    off = POR_PAGINA
    while off < min(n, TOPE):
        r = nav.get(_consulta(lo, hi, off, tipos), acepta="application/json")
        if r.estado != 200:
            break
        filas += json.loads(r.texto).get("release-groups", [])
        off += POR_PAGINA
    return filas


def artistas_de_interes(config: dict) -> tuple[set[str], set[str]]:
    """(ids de MusicBrainz, nombres normalizados) de los artistas de nuestras familias."""
    tax = Taxonomia(cargar_yaml(config["rutas"]["taxonomia"]))
    ids, nombres = set(), set()
    cache = cache_almacen.musicbrainz(config)      # N9.102-P3: del almacén (o del JSON si está apagado)
    for k, v in cache.items():
        if not k.startswith("art:"):
            continue
        etiquetas = [normalizar(e) for e in (v.get("generos") or []) + (v.get("etiquetas") or [])]
        if any(e in tax.alias for e in etiquetas):        # un subgénero concreto, no solo "rock"
            ids.add(k[4:])
            nombres.add(normalizar(v.get("nombre")))
    pd = ruta(config["rutas"]["discos"])
    if os.path.exists(pd):
        for d in json.load(open(pd, encoding="utf-8")):
            if d.get("subgeneros"):
                nombres.add(normalizar(d["artista"]))
                ids.update(d.get("mbid_artistas") or [])
    nombres.discard("")
    return ids, nombres


def etiqueta_de_interes(rg: dict, etiquetas: set[str]) -> bool:
    """¿El propio disco (release-group) lleva en MusicBrainz una de las etiquetas de `etiquetas_disco`?
    Sirve para géneros pequeños (synthwave) cuyos artistas casi nunca tienen etiquetas propias: el 8-dic-2026
    MusicBrainz tenía 100 álbumes de synthwave de 2025 y solo 5 estaban en la web."""
    return bool(etiquetas) and any(normalizar(t.get("name") if isinstance(t, dict) else t) in etiquetas for t in rg.get("tags") or [])


def _indice_para_radar(cfg: dict, config: dict, lo: dt.date):
    """N9.310: el índice del volcado si sirve para esta lectura (existe, es del formato con etiquetas y cubre desde `lo`); si no, None y se usa la API."""
    if not cfg.get("desde_indice"):
        return None, None
    from .volcado_mb import FORMATO_INDICE, Indice
    p = ruta(((config or {}).get("rutas") or {}).get("indice_volcado_mb", "data/cache/volcado_mb.jsonl.gz"))
    try:
        ind = Indice.cargar(p)
        # el índice solo guarda álbumes y EP desde `volcados.desde_anio`: una ventana anterior no cabe
        if ind.formato < FORMATO_INDICE or lo.year < int(((config or {}).get("volcados") or {}).get("desde_anio", 2023)):
            return None, None
        return ind, {"volcado": ind.version}
    except (OSError, ValueError, TypeError):
        return None, None


def _fecha_inicio(f: str | None) -> dt.date | None:
    """Primer día que cubre una fecha de MusicBrainz ('2026' → 1-ene, '2026-03' → 1-mar); None si no es una fecha."""
    try:
        partes = [int(x) for x in (f or "").split("-")]
        return dt.date(partes[0], partes[1] if len(partes) > 1 else 1, partes[2] if len(partes) > 2 else 1)
    except (ValueError, IndexError):
        return None


def _filas_del_indice(ind, lo: dt.date, hi: dt.date, tipos: set[str]):
    """Las filas del índice con tipo principal en `tipos` y fecha de salida entre lo y hi (misma regla que la consulta a la API)."""
    for fila in (r for v in ind.idx.values() for r in v):
        ini = _fecha_inicio(fila.get("first-release-date"))
        if fila.get("primary-type") in tipos and ini and lo <= ini <= hi:
            yield fila


def _corte(res: ResultadoFuente, cortes: list, hay_algo: bool) -> None:
    """N9.403: lo que no contestó se dice en el aviso y lo leído se conserva; si no se leyó nada, la fuente falla como siempre."""
    if cortes and not hay_algo:
        raise cortes[0]
    if cortes:
        res.aviso = f"{len(cortes)} consultas sin respuesta; se conserva lo leído: {cortes[0]}"


def leer_radar(nav, cfg, hoy, desde=None, config=None) -> ResultadoFuente:
    res = ResultadoFuente(cfg["id"])
    ids, nombres = artistas_de_interes(config)
    if not ids and not nombres:
        res.detalle = "sin artistas de interés todavía"
        return res
    lo = desde or hoy - dt.timedelta(days=30)
    hi = hoy + dt.timedelta(days=int(cfg.get("dias_adelante", 180)))
    tipos = cfg.get("tipos", "primarytype:album")
    etiquetas_rg = {normalizar(str(e)) for e in cfg.get("etiquetas_disco") or []}
    vistos = set()
    ind, meta = _indice_para_radar(cfg, config, lo)
    if ind is not None:                       # N9.310: 0 peticiones a musicbrainz.org (el índice tiene hasta ~7 días de retraso)
        filas = list(_filas_del_indice(ind, lo, hi, set(cfg.get("tipos_indice") or ["Album"])))
        resultados, desde_indice = [filas], True
    else:
        tramos, cortes = list(_trozos_mensuales(lo, hi)), []

        def tramo(t):                         # N9.403: si un mes falla, los demás se conservan
            try:
                return _paginas(nav, t[0], t[1], tipos)
            except (Bloqueado, ConnectionError) as e:
                cortes.append(e)
                return []
        # MusicBrainz tarda segundos en responder: varios tramos a la vez, sin pasar de su ritmo (candado por web)
        with ThreadPoolExecutor(max_workers=max(1, int(cfg.get("hilos", 4)))) as ex:
            resultados = list(ex.map(tramo, tramos))
        _corte(res, cortes, any(resultados))
        desde_indice = False
    for filas in resultados:
        res.paginas += 0 if desde_indice else 1
        for rg in filas:
            if rg["id"] in vistos or rg.get("secondary-types"):
                continue
            credito = rg.get("artist-credit", [])
            aids = {c["artist"]["id"] for c in credito if c.get("artist")}
            nombre = "".join((c.get("name") or "") + (c.get("joinphrase") or "") for c in credito)
            if not (aids & ids or normalizar(nombre) in nombres or etiqueta_de_interes(rg, etiquetas_rg)):
                continue
            vistos.add(rg["id"])
            fecha = rg.get("first-release-date") or ""
            try:
                f = dt.date.fromisoformat(fecha) if len(fecha) == 10 else None
            except ValueError:
                f = None
            res.items.append(Item(fuente=cfg["id"], artista=nombre, titulo=rg.get("title") or "", fecha=f,
                                  fecha_tipo="lanzamiento", tipo=rg.get("primary-type"),
                                  url=f"https://musicbrainz.org/release-group/{rg['id']}", mbid=rg["id"]))
    res.detalle = f"{len(ids)} artistas por id y {len(nombres)} por nombre" + (f" · desde el índice del volcado {meta.get('volcado')} (0 peticiones)" if desde_indice else "")
    return res


# ---------------------------------------------------------------- radar Deezer
def leer_radar_deezer(nav, cfg, hoy, desde=None, config=None) -> ResultadoFuente:
    """Discografía al día de cada artista de interés en Deezer (API pública, sin clave).
    Idea de ydniM/Music-Releases-Feed. El artista se identifica por nombre exacto
    (normalizado) y solo se aceptan lanzamientos de tipo álbum.

    Vecinos (30-nov): también los "artistas relacionados" de Deezer que salen relacionados con al menos
    `vecinos.min_coincidencias` de los nuestros (Caitlyn Smith: relacionada con Kacey Musgraves, Lori McKenna y
    Maren Morris, y ninguna fuente la había nombrado). El número de Deezer de cada artista y sus relacionados se
    guardan en `cache_radar_deezer` para no repetir la búsqueda cada semana."""
    res = ResultadoFuente(cfg["id"])
    _ids, nombres_norm = artistas_de_interes(config)
    cache = cache_almacen.musicbrainz(config)
    nombres = sorted({v.get("nombre") for k, v in cache.items() if k.startswith("art:") and v.get("nombre")
                      and normalizar(v.get("nombre")) in nombres_norm})
    lo = desde or hoy - dt.timedelta(days=45)
    hi = hoy + dt.timedelta(days=int(cfg.get("dias_adelante", 180)))
    maximo = int(cfg.get("max_artistas", 1000))
    vec = cfg.get("vecinos") or {}
    p_rd = ruta(config["rutas"].get("cache_radar_deezer", "data/cache/radar_deezer.json"))
    try:
        with open(p_rd, encoding="utf-8") as f:
            rd = json.load(f)
    except (OSError, ValueError):       # no existe, o quedó a medias por un corte: se empieza de nuevo en vez de dejar la fuente rota para siempre
        rd = {}
    ids_dz, relacionados = rd.setdefault("ids", {}), rd.setdefault("relacionados", {})
    dias_rel = int(vec.get("refrescar_dias", 30))
    # N9.103-1.5: presupuesto de peticiones por carga (None = sin tope) y recuerdo de «sin novedades» por artista
    presupuesto = int(cfg["presupuesto_peticiones"]) if cfg.get("presupuesto_peticiones") else None
    frac_artistas = float(cfg.get("presupuesto_fraccion_artistas", 0.75))      # el resto es para los discos de los vecinos
    dias_sn = int(cfg.get("sin_novedades_dias", 14))
    sin_nov, consultado = rd.setdefault("sin_novedades", {}), rd.setdefault("consultado", {})
    omitidos = {"sin_novedades": 0, "presupuesto": 0}

    def quedan(fraccion: float = 1.0) -> bool:
        return presupuesto is None or res.paginas < presupuesto * fraccion

    def reciente(f: str | None, dias: int) -> bool:
        try:
            return bool(f) and (hoy - dt.date.fromisoformat(f)).days < dias
        except ValueError:
            return False

    candado = threading.Lock()

    cortes: list = []

    def json_dz(url):
        try:
            r = nav.get(url, acepta="application/json")
        except ConnectionError as e:             # N9.403: se pierde este artista, no los demás
            cortes.append(e)
            return None
        if not r.desde_cache:                    # el presupuesto es de peticiones de verdad
            with candado:
                res.paginas += 1
        if r.estado != 200:
            return None
        try:
            return json.loads(r.texto)
        except ValueError:
            return None

    def albumes(aid, nombre) -> list[Item]:
        """Los álbumes de la ventana; recuerda si el artista no tiene ninguno (no se vuelve a preguntar en `sin_novedades_dias`)."""
        if reciente(sin_nov.get(str(aid)), dias_sn):
            with candado:
                omitidos["sin_novedades"] += 1
            return []
        d, out = json_dz(f"https://api.deezer.com/artist/{aid}/albums?limit=50"), []
        for a in (d or {}).get("data", []):
            if a.get("record_type") != "album" or not a.get("release_date"):
                continue
            try:
                f = dt.date.fromisoformat(a["release_date"])
            except ValueError:
                continue
            if lo <= f <= hi:
                out.append(Item(fuente=cfg["id"], artista=nombre, titulo=a.get("title") or "", fecha=f,
                                fecha_tipo="lanzamiento", url=a.get("link"), portada=a.get("cover_medium")))
        if out:
            sin_nov.pop(str(aid), None)
        elif d is not None:
            sin_nov[str(aid)] = hoy.isoformat()
        return out

    def artista(nombre) -> tuple[list[Item], list]:
        """(álbumes, relacionados) de un artista nuestro."""
        if not quedan(frac_artistas):
            with candado:
                omitidos["presupuesto"] += 1
            return [], []
        k = normalizar(nombre)
        consultado[k] = hoy.isoformat()
        if k not in ids_dz:
            d = json_dz(f"https://api.deezer.com/search/artist?limit=5&q={urllib.parse.quote(nombre)}")
            if d is None:
                return [], []
            cands = [a for a in d.get("data", []) if normalizar(a.get("name")) == k]
            ids_dz[k] = cands[0]["id"] if len(cands) == 1 else None        # homónimos: no se adivina
        aid = ids_dz.get(k)
        if not aid:
            return [], []
        discos = albumes(aid, nombre)
        e = relacionados.get(str(aid))
        if vec.get("activo") and (not e or (hoy - dt.date.fromisoformat(e["fecha"])).days > dias_rel):
            d = json_dz(f"https://api.deezer.com/artist/{aid}/related?limit=20")
            if d is not None:
                e = relacionados[str(aid)] = {"fecha": hoy.isoformat(), "lista": [[a["id"], a["name"]] for a in d.get("data", []) if a.get("id")]}
        return discos, (e or {}).get("lista", []) if vec.get("activo") else []

    def vecino(vid) -> list[Item]:
        if quedan():
            return albumes(vid, nombre_vecino[vid])
        with candado:
            omitidos["presupuesto"] += 1
        return []

    vecinos, nombre_vecino = {}, {}
    elegidos = []
    # N9.401: varios a la vez; el ritmo lo pone la capa de red (peticiones.intervalos.api.deezer.com), igual con uno que con cuatro
    ex = ThreadPoolExecutor(int(cfg.get("hilos", 4)))
    try:
        # los artistas consultados hace más (o nunca) primero: con presupuesto agotado, la carga siguiente sigue por donde se quedó
        for discos, lista in ex.map(artista, sorted(nombres[:maximo], key=lambda n: (consultado.get(normalizar(n), ""), n))):
            res.items += discos
            for vid, vnombre in lista:
                if normalizar(vnombre) not in nombres_norm:
                    vecinos[vid] = vecinos.get(vid, 0) + 1
                    nombre_vecino[vid] = vnombre
        if vec.get("activo"):
            minimo = int(vec.get("min_coincidencias", 2))
            elegidos = sorted((v for v, n in vecinos.items() if n >= minimo), key=lambda v: -vecinos[v])[:int(vec.get("max", 3000))]
            for discos in ex.map(vecino, elegidos):
                res.items += discos
    except Bloqueado as e:                       # no se insiste (la capa de red ya no pide más a esa web)
        cortes.insert(0, e)
    finally:
        ex.shutdown(cancel_futures=True)
        # N9.511: atómico y también si Deezer bloquea o la red cae a mitad: antes se perdía todo lo preguntado en esa lectura
        os.makedirs(os.path.dirname(p_rd), exist_ok=True)
        guardar_json(p_rd, rd, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    _corte(res, cortes, bool(res.items))
    res.detalle = (f"{min(len(nombres), maximo)} artistas y {len(elegidos)} relacionados (vecinos); {res.paginas} peticiones"
                   + (f" de {presupuesto}" if presupuesto else "") + f"; omitidos: {omitidos['sin_novedades']} sin novedades recientes, "
                   f"{omitidos['presupuesto']} por presupuesto")
    return res


# ---------------------------------------------------------------- radar ListenBrainz (lanzamientos del mundo)
LB_FRESCOS = "https://api.listenbrainz.org/1/explore/fresh-releases/"
RX_GRABACION = re.compile(r"^\d{4}[-\u2010]\d{2}[-\u2010]\d{2}\b")


def leer_radar_listenbrainz(nav, cfg, hoy, desde=None, config=None) -> ResultadoFuente:
    """Los lanzamientos de todo el mundo por semana (ListenBrainz «fresh releases», API pública, sin clave), no solo los
    que nombra alguna reseña o calendario (N0.20). Se queda con los álbumes cuyo propio disco lleva una etiqueta de
    nuestra taxonomía (`release_tags`) o cuyo artista ya conocemos; el resto del mundo no nos aplica.
    El 8-dic-2026, en una semana, MusicBrainz tenía 1.318 álbumes; 40 con etiqueta de nuestros géneros y solo 2 estaban en la web."""
    res = ResultadoFuente(cfg["id"])
    ids, nombres = artistas_de_interes(config)
    tax = Taxonomia(cargar_yaml(config["rutas"]["taxonomia"]))
    lo = desde or hoy - dt.timedelta(days=int(cfg.get("dias_atras", 28)))
    hi = hoy + dt.timedelta(days=int(cfg.get("dias_adelante", 90)))
    dias = min(int(cfg.get("dias_por_peticion", 7)), int(cfg.get("dias_maximo_peticion", 90)))     # la API admite hasta 90 días por petición
    vistos = set()
    fin = lo + dt.timedelta(days=dias - 1)
    while True:
        fin = min(fin, hi)
        url = f"{LB_FRESCOS}?release_date={fin.isoformat()}&days={dias}&past=true&future={'true' if fin >= hoy else 'false'}&sort=release_date"
        # las respuestas de 90 días pesan decenas de MB: con `guardar_en_cache: false` no se meten en la caché HTTP (N9.315)
        r = nav.get(url, acepta="application/json", **({} if cfg.get("guardar_en_cache", True) else {"guardar": False, "usar_cache": False}))
        res.paginas += 1
        if r.estado == 200:
            try:
                lanzamientos = (json.loads(r.texto).get("payload") or {}).get("releases", [])
            except ValueError:                  # cuerpo vacío o no JSON en 200: se salta esta ventana, no se tira toda la fuente
                lanzamientos = []
                res.ventanas_sin_json = getattr(res, "ventanas_sin_json", 0) + 1
            for x in lanzamientos:
                if (x.get("release_group_primary_type") or "").lower() != "album" or x.get("release_group_mbid") in vistos:
                    continue
                if RX_GRABACION.match(x.get("release_name") or "") or normalizar(x.get("artist_credit_name")) == "various artists":
                    continue            # grabaciones de conciertos antiguos («1992-03-11: Nassau Coliseum») y recopilatorios
                aids = set(x.get("artist_mbids") or [])
                etiquetas = [normalizar(e) for e in x.get("release_tags") or []]
                if not (aids & ids or normalizar(x.get("artist_credit_name")) in nombres or any(e in tax.alias for e in etiquetas)):
                    continue
                try:
                    f = dt.date.fromisoformat((x.get("release_date") or "")[:10])
                except ValueError:
                    continue
                if not lo <= f <= hi:
                    continue
                vistos.add(x.get("release_group_mbid"))
                res.items.append(Item(fuente=cfg["id"], artista=x.get("artist_credit_name") or "", titulo=x.get("release_name") or "",
                                      fecha=f, fecha_tipo="lanzamiento", tipo="Album",
                                      url=f"https://musicbrainz.org/release-group/{x.get('release_group_mbid')}",
                                      genero=", ".join(x.get("release_tags") or []) or None, mbid=x.get("release_group_mbid") or None))
        if fin >= hi:
            break
        fin += dt.timedelta(days=dias)
    res.detalle = f"{len(res.items)} álbumes de nuestros géneros o artistas entre {lo} y {hi}"
    if getattr(res, "ventanas_sin_json", 0):
        res.detalle += f" ({res.ventanas_sin_json} ventanas sin JSON válido, saltadas)"
    return res
