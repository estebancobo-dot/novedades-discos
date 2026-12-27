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
from . import cache_almacen, candidatos_io
from .config import cargar_yaml, ruta
from .http import Bloqueado, guardar_json
from .lectores import Item, ResultadoFuente
from .util import normalizar, similitud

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
    for d in candidatos_io.leer(pd, []):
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
RX_PARENTESIS = re.compile(r"[(\[].*?[)\]]")


def titulo_base(t: str | None) -> str:
    """El título sin lo que va entre paréntesis («Disco (Deluxe Edition)» → «disco»); si no queda nada, entero."""
    return normalizar(RX_PARENTESIS.sub("", t or "")) or normalizar(t)


def url_buscar_artista(nombre: str) -> str:
    return f"https://api.deezer.com/search/artist?limit=5&q={urllib.parse.quote(nombre)}"


def url_discos_artista(aid) -> str:
    return f"https://api.deezer.com/artist/{aid}/albums?limit=50"


def mismo_artista(titulos: set[str], suyos: set[str]) -> bool:
    """¿Algún disco de esa ficha de Deezer es uno de los que conocemos del artista? Es lo que distingue a dos con el mismo nombre."""
    return bool(titulos & suyos) or any(similitud(a, b) >= 0.86 for a in titulos for b in suyos)


def conocidos(config: dict, cache: dict, nombres_norm: set[str], firmas: dict | None = None) -> tuple[dict[str, str], dict[str, dict[str, int]], set[str]]:
    """({nombre normalizado: nombre}, {nombre normalizado: {título de cada disco suyo: año en que salió}}, los que tienen algún disco que nombra una revista, un calendario o
    una lista, y no solo una base de datos). N9.652: antes solo salían los que tienen ficha de MusicBrainz guardada (faltaban 1.949)."""
    rutas = config.get("rutas") or {}
    nombres = {normalizar(v["nombre"]): v["nombre"] for k, v in sorted(cache.items()) if k.startswith("art:") and v.get("nombre")}
    titulos: dict[str, dict[str, int]] = {}
    apoyados: set[str] = set()

    def apuntar(k, titulo, fecha):
        t, anio = titulo_base(titulo), int(str(fecha)[:4]) if str(fecha or "")[:4].isdigit() else 9999
        titulos.setdefault(k, {})[t] = min(anio, titulos.get(k, {}).get(t, 9999))

    def fichas():
        try:
            with open(ruta(rutas["cache_artistas"]), encoding="utf-8") as f:
                return json.load(f)
        except (KeyError, OSError, ValueError):
            return {}
    for d in candidatos_io.leer(ruta(rutas["discos"]), []) if rutas.get("discos") else []:
        k = normalizar(d.get("artista"))
        nombres.setdefault(k, d.get("artista"))
        apuntar(k, d.get("titulo"), d.get("fecha"))
        if firmas is not None:
            firmas.setdefault(titulo_base(d.get("titulo")), []).append((d.get("fecha") or "", d.get("artista")))
        if d.get("resenas") or d.get("listas_anuales") or any(not f["id"].startswith("radar_") for f in d.get("fuentes") or []):
            apoyados.add(k)
    for a in fichas().values():
        if isinstance(a, dict) and a.get("discografia"):
            for x in a["discografia"]:
                apuntar(normalizar(a.get("nombre")), x.get("t"), x.get("a"))
    return {k: n for k, n in nombres.items() if k and k in nombres_norm}, titulos, apoyados


def como_se_llama(titulo: str, fecha: dt.date, nombre: str, firmas: dict[str, list[tuple[str, str]]]) -> str:
    """El nombre con el que ya está ese disco si lo tenemos con otra firma («Mhaol» y «M(h)aol», «Tommy Castro» y «Tommy Castro & the Painkillers»): el mismo
    título, el mismo día (±3) y parte del nombre igual, o un título de dos palabras o más. `firmas`: {título: [(fecha, artista)]}. Si no, `nombre`."""
    k = normalizar(nombre)
    for f, a in firmas.get(titulo_base(titulo), []):
        n = normalizar(a)
        if len(f) == 10 and abs((dt.date.fromisoformat(f) - fecha).days) <= 3 and (
                set(n.split()) & set(k.split()) or n.replace(" ", "") == k.replace(" ", "") or " " in titulo_base(titulo)):
            return a
    return nombre


def leer_radar_deezer(nav, cfg, hoy, desde=None, config=None) -> ResultadoFuente:
    """Discografía al día de cada artista de interés en Deezer (API pública, sin clave).
    Idea de ydniM/Music-Releases-Feed. El artista se identifica por nombre exacto (normalizado) y porque alguno de sus discos sea de los que
    conocemos; solo se aceptan lanzamientos de tipo álbum.

    Da la vuelta entera a los artistas (N9.652): cada carga gasta `presupuesto_peticiones` y empieza por los que hace más que no se miran. Como entre
    dos visitas pasan semanas, se aceptan los discos de toda la ventana (`ventana_entera`), no solo los de los últimos días.

    Vecinos (30-nov): también los "artistas relacionados" de Deezer que salen relacionados con al menos
    `vecinos.min_coincidencias` de los nuestros (Caitlyn Smith: relacionada con Kacey Musgraves, Lori McKenna y
    Maren Morris, y ninguna fuente la había nombrado). El número de Deezer de cada artista y sus relacionados se
    guardan en `cache_radar_deezer` para no repetir la búsqueda cada semana."""
    res = ResultadoFuente(cfg["id"])
    _ids, nombres_norm = artistas_de_interes(config)
    firmas: dict = {}
    nombres, titulos, apoyados = conocidos(config, cache_almacen.musicbrainz(config), nombres_norm, firmas)
    if cfg.get("solo_con_apoyo"):
        nombres = {k: n for k, n in nombres.items() if k in apoyados}
    lo = desde or hoy - dt.timedelta(days=45)
    anio = int(cfg.get("_anio_ventana") or lo.year)
    if cfg.get("ventana_entera"):
        lo = min(lo, dt.date(anio, 1, 1))
    hi = hoy + dt.timedelta(days=int(cfg.get("dias_adelante", 180)))
    vec = cfg.get("vecinos") or {}
    p_rd = ruta(config["rutas"].get("cache_radar_deezer", "data/cache/radar_deezer.json"))
    try:
        with open(p_rd, encoding="utf-8") as f:
            rd = json.load(f)
    except (OSError, ValueError):       # no existe, o quedó a medias por un corte: se empieza de nuevo en vez de dejar la fuente rota para siempre
        rd = {}
    if cfg.get("ventana_entera") and int(rd.get("desde_anio") or 9999) > anio:      # lo mirado antes con un tramo más corto no vale: se vuelve a preguntar
        rd["consultado"], rd["sin_novedades"], rd["desde_anio"] = {}, {}, anio
    ids_dz, relacionados = rd.setdefault("ids", {}), rd.setdefault("relacionados", {})
    sin_nov, consultado, sin_ficha = (rd.setdefault(k, {}) for k in ("sin_novedades", "consultado", "sin_ficha"))
    dias_rel = int(vec.get("refrescar_dias", 30))
    presupuesto = int(cfg["presupuesto_peticiones"]) if cfg.get("presupuesto_peticiones") else None      # N9.103-1.5: peticiones por carga (None = sin tope)
    frac_artistas = float(cfg.get("presupuesto_fraccion_artistas", 0.75))      # el resto es para los discos de los vecinos
    cuenta = {"presupuesto": 0, "otro": 0}
    candado, cortes = threading.Lock(), []

    def quedan(fraccion: float = 1.0) -> bool:
        return presupuesto is None or res.paginas < presupuesto * fraccion

    def reciente(f: str | None, dias: int) -> bool:
        try:
            return bool(f) and (hoy - dt.date.fromisoformat(f)).days < dias
        except ValueError:
            return False

    def toca(clave_c: str, aid) -> bool:
        """¿Ya le toca? Un artista sin nada en la ventana espera `sin_novedades_dias`; los demás, `dias_entre_consultas`."""
        return not reciente(sin_nov.get(str(aid)), int(cfg.get("sin_novedades_dias", 14))) \
            and not reciente(consultado.get(clave_c), int(cfg.get("dias_entre_consultas", 0)))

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
            d = json.loads(r.texto)
        except ValueError:
            return None
        if isinstance(d, dict) and d.get("error"):      # contesta 200 también al decir «demasiado deprisa» (4): antes se leía como «este artista no tiene discos»
            if (d["error"] or {}).get("code") == 4:
                cortes.append(ConnectionError("Deezer: demasiadas peticiones"))
            return None
        return d

    def fichas(aid) -> list | None:
        d = json_dz(url_discos_artista(aid))
        return None if d is None else d.get("data") or []

    def discos_de(aid, nombre, filas: list | None) -> list[Item]:
        """Los álbumes de la ventana; recuerda si el artista no tiene ninguno (no se vuelve a preguntar en `sin_novedades_dias`)."""
        out, suyos = [], titulos.get(normalizar(nombre)) or {}
        enteros = {normalizar(a.get("title")) for a in filas or []}
        for a in filas or []:
            if a.get("record_type") != "album" or not a.get("release_date"):
                continue
            base = titulo_base(a.get("title"))
            if suyos.get(base, 9999) < anio or (base != normalizar(a.get("title")) and (base in suyos or base in enteros)):
                continue                         # un disco viejo vuelto a subir con fecha de hoy, u otra mezcla («… (2025 Mix)») de uno que ya está
            try:
                f = dt.date.fromisoformat(a["release_date"])
            except ValueError:
                continue
            if lo <= f <= hi:
                out.append(Item(fuente=cfg["id"], artista=como_se_llama(a.get("title"), f, nombre, firmas), titulo=a.get("title") or "", fecha=f,
                                fecha_tipo="lanzamiento", url=a.get("link"), portada=a.get("cover_medium")))
        if out:
            sin_nov.pop(str(aid), None)
        elif filas is not None:
            sin_nov[str(aid)] = hoy.isoformat()
        return out

    def es_el_nuestro(k, filas) -> bool:
        """Con sus discos conocidos delante: ¿coincide alguno? Sin discos conocidos, o si Deezer no enseña ninguno, no se puede decir que no."""
        return not titulos.get(k) or not filas or mismo_artista({titulo_base(a.get("title")) for a in filas}, set(titulos[k]))

    def buscar(k, nombre) -> list | None:
        """Busca su ficha y la apunta en `ids`. Con varios del mismo nombre elige el que tiene un disco de los nuestros; si no, no se adivina."""
        d = json_dz(url_buscar_artista(nombre))
        if d is None:
            return None
        cands, filas = [a["id"] for a in d.get("data", []) if normalizar(a.get("name")) == k], None
        elegido = cands[0] if len(cands) == 1 else None
        if len(cands) > 1 and titulos.get(k):
            for c in cands[:int(cfg.get("homonimos_max", 3))]:
                filas = fichas(c)
                if filas and es_el_nuestro(k, filas):
                    elegido = c
                    break
        ids_dz[k] = elegido
        if elegido:
            sin_ficha.pop(k, None)
        else:
            sin_ficha[k] = hoy.isoformat()
        return filas if elegido else None

    def artista(k) -> list[Item]:
        nombre = nombres[k]
        if not quedan(frac_artistas):
            with candado:
                cuenta["presupuesto"] += 1
            return []
        consultado[k] = hoy.isoformat()
        filas = None
        if not ids_dz.get(k) and not reciente(sin_ficha.get(k), int(cfg.get("sin_ficha_dias", 90))):
            filas = buscar(k, nombre)
        aid = ids_dz.get(k)
        if not aid:
            return []
        filas = fichas(aid) if filas is None else filas
        if not es_el_nuestro(k, filas):             # se llama igual, pero ninguno de sus discos es de los que conocemos
            with candado:
                cuenta["otro"] += 1
            return []
        e = relacionados.get(str(aid))
        if vec.get("activo") and (not e or (hoy - dt.date.fromisoformat(e["fecha"])).days > dias_rel):
            d = json_dz(f"https://api.deezer.com/artist/{aid}/related?limit=20")
            if d is not None:
                relacionados[str(aid)] = {"fecha": hoy.isoformat(), "lista": [[a["id"], a["name"]] for a in d.get("data", []) if a.get("id")]}
        return discos_de(aid, nombre, filas)

    def vecino(vid) -> list[Item]:
        if not quedan():
            with candado:
                cuenta["presupuesto"] += 1
            return []
        consultado[f"v{vid}"] = hoy.isoformat()
        return discos_de(vid, nombre_vecino[vid], fichas(vid))

    # primero los que hace más que no se miran (o nunca); el tope de artistas se aplica después de ordenar, no antes
    cola = sorted((k for k in nombres if toca(k, ids_dz.get(k))), key=lambda k: (consultado.get(k, ""), k))[:int(cfg.get("max_artistas", 1000))]
    elegidos, nombre_vecino = [], {}
    # N9.401: varios a la vez; el ritmo lo pone la capa de red (peticiones.intervalos.api.deezer.com), igual con uno que con cuatro
    ex = ThreadPoolExecutor(int(cfg.get("hilos", 4)))
    try:
        for discos in ex.map(artista, cola):
            res.items += discos
        if vec.get("activo"):
            vecinos: dict = {}
            for k in nombres:                    # con todo lo guardado, no solo con los artistas mirados en esta carga
                for vid, vnombre in (relacionados.get(str(ids_dz.get(k))) or {}).get("lista", []):
                    if normalizar(vnombre) not in nombres_norm:
                        vecinos[vid] = vecinos.get(vid, 0) + 1
                        nombre_vecino[vid] = vnombre
            minimo = int(vec.get("min_coincidencias", 2))
            elegidos = sorted((v for v, n in vecinos.items() if n >= minimo and toca(f"v{v}", v)),
                              key=lambda v: (consultado.get(f"v{v}", ""), -vecinos[v], v))[:int(vec.get("max", 3000))]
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
    vistos = sum(k in consultado for k in nombres)
    res.detalle = (f"{vistos} de {len(nombres)} artistas mirados en esta vuelta y {len(elegidos)} relacionados (vecinos); {res.paginas} peticiones"
                   + (f" de {presupuesto}" if presupuesto else "") + f"; omitidos: {len(nombres) - len(cola)} sin novedades o mirados hace poco, "
                   f"{cuenta['presupuesto']} por presupuesto, {cuenta['otro']} con el nombre de otro")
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
    vistos, sin_leer = set(), 0
    fin = lo + dt.timedelta(days=dias - 1)
    while True:
        fin = min(fin, hi)
        url = f"{LB_FRESCOS}?release_date={fin.isoformat()}&days={dias}&past=true&future={'true' if fin >= hoy else 'false'}&sort=release_date"
        # las respuestas de 90 días pesan decenas de MB: con `guardar_en_cache: false` no se meten en la caché HTTP (N9.315)
        lanzamientos = None
        try:
            r = nav.get(url, acepta="application/json", **({} if cfg.get("guardar_en_cache", True) else {"guardar": False, "usar_cache": False}))
            if r.estado == 200:
                lanzamientos = (json.loads(r.texto).get("payload") or {}).get("releases", [])
        except (ConnectionError, ValueError):       # `nav` ya lo ha pedido otra vez: este tramo queda sin leer y se avisa; los demás valen
            sin_leer += 1
        res.paginas += 1
        if lanzamientos:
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
    if sin_leer and not res.items:
        raise ConnectionError("ListenBrainz no dio datos ni al repetir la petición")
    if sin_leer:
        res.aviso = f"{sin_leer} tramos de fechas sin leer: ListenBrainz no dio datos ni al repetir la petición"
    return res
