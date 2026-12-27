"""Datos de cada artista publicado (W7): origen (J4: ciudad y país), discografía (J6: álbumes, EP, directos…) de
MusicBrainz y popularidad de cada disco (J5) de ListenBrainz.

- Origen: la ficha del artista en MusicBrainz ("begin-area" y "area"/"country"). Se reutiliza la respuesta que ya
  guardó el enriquecimiento (data/cache/http, sin mirar su edad: el origen no cambia); si no está, se pide.
- Discografía: los "release-groups" del artista (MusicBrainz, 1 petición/s). Se guarda en data/cache/artistas.json
  y se vuelve a pedir pasados `refrescar_discografia_dias`. Como mucho `max_consultas` por ejecución (reanudable:
  la siguiente sigue por donde se quedó).
- Popularidad: oyentes y escuchas de cada disco (ListenBrainz, en lotes; sin clave).
- Fama del artista (4-dic, para poner primero los discos conocidos): oyentes del artista en ListenBrainz (en lotes)
  y seguidores en Deezer (1 consulta por artista; su número de Deezer sale de las canciones del disco ya guardadas).
  Se guarda en data/fama_artistas.json y se vuelve a pedir pasados `fama.refrescar_dias`.
  Solo esta parte:  python -m scraper.artistas --solo-fama

Salidas: data/artistas.json (por MBID), data/popularidad.json (por MBID del disco) y data/fama_artistas.json. La web las lee (scraper/web.py).
Todo configurable en data/config.yaml → artistas. Sin datos inventados: si no hay MBID o la fuente no lo sabe, no
se pone nada."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from . import candidatos_io
from .config import RAIZ, cargar_config, ruta
from .consolidar import quitar_artistas_especiales
from .artistas_estado import Estado, Plazo, agotado, huella
from .http import Bloqueado, Caida, Navegador, guardar_json
from .musicbrainz import url_ficha
from .artistas_deezer import numeros_de_musicbrainz
from .artistas_fama import _fama_dz, _fama_lb, _guardar_fama, _popularidad, fama_artistas
from .artistas_ficha import VERSION_FICHA, _cache_http, _clave_nombre, _leer_json, _taxonomia, caducado, discografia, discos_por_artista, fecha_repartida, necesita_repaginar, origen, principal, todos
from .artistas_nombres import aplicar_resueltos, conciliar_nombres, nombres_resueltos, nombres_sin_mbid, resolver_nombres
from .artistas_parecidos import parecidos_artistas
from .artistas_textos import biografias
from .punto_control import registrar, registrar_guardado, volcar_unidades     # N9.301: si paran la fase a mitad (SIGTERM), se guarda lo que hay en memoria

API_MB = "https://musicbrainz.org/ws/2/"


def _indice_volcado(cfg: dict, R: dict, hoy: dt.date):
    """N9.312: el índice del volcado de artistas (`volcado_artistas.IndiceArtistas`) si está activo, existe, entero y con menos de `max_dias`
    (data/volcados.yaml); si no, None y todo va por la API como siempre."""
    if not (cfg.get("volcado") or {}).get("activo", True) or not R.get("indice_volcado_artistas"):
        return None
    from .config import cargar_yaml
    from .volcado_artistas import IndiceArtistas
    p = ruta(R["indice_volcado_artistas"])
    if not os.path.exists(p):              # como el de discos (`recoger._indice_local`): sin él la carga pasa de minutos a horas, y no lo decía nadie
        print(f"::warning title=Falta el índice de artistas de MusicBrainz::No está {p}: cada artista se preguntará por la API y la carga tardará horas más. Lo construye el proceso «Volcados».", flush=True)
        return None
    ind = IndiceArtistas.cargar(p)
    try:
        maximo = int((cargar_yaml("data/volcados.yaml") or {}).get("max_dias", 14))
    except (OSError, ValueError):
        maximo = 14
    edad = ind.edad_dias(hoy) if ind else None
    if ind is None or edad is None or edad > maximo:
        print(f"artistas: índice del volcado {'viejo (' + str(edad) + ' días)' if ind else 'dañado o cortado'}: se usa la API")
        return None
    print(f"artistas: índice del volcado {ind.volcado}: {len(ind)} fichas (de {edad} días)")
    return ind


def _discografias(cfg: dict, R: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None) -> str | None:
    """Origen y discografía de cada artista (MusicBrainz, ≤ 1/s). Devuelve el motivo si la web bloquea."""
    hoy = dt.date.today()
    vol = _indice_volcado(cfg, R, hoy)          # N9.312: ficha y discografía del volcado; la API solo para los que no están
    tax = _taxonomia(R)
    p_cache = ruta(R.get("cache_artistas", "data/cache/artistas.json"))
    cache = _leer_json(p_cache, {})
    registrar_guardado(p_cache, cache)
    tipos = cfg.get("tipos_discografia") or ["Album", "EP"]
    refrescar = int(cfg.get("refrescar_discografia_dias", 60))
    maximo = int(cfg.get("max_consultas", 4000))

    maxart = int(cfg.get("max_artistas_disco", 4))                 # N9.103-5.6: todos los artistas del disco, no solo el primero
    mbids = Counter(m for d in discos for m in todos(d, maxart))
    print(f"artistas: {len(mbids)} con identificador de MusicBrainz (de {len(discos)} discos)")
    consultas, bloqueo = 0, None
    estado_ultimo: int | None = None        # N9.313: cómo contestó la última petición (404 = no existe; 5xx / sin respuesta = fallo temporal)
    caida = False                           # el cortacircuitos de la capa común dio MusicBrainz por caído en esta ejecución
    seguidos, max_seguidos = 0, int(cfg.get("fallos_seguidos_mb", 30))
    sin_hacer = temporales = 0              # artistas que quedaron con trabajo por hacer (plazo, tope, fallo temporal)

    def pedir(url: str) -> dict | None:
        nonlocal consultas, bloqueo, estado_ultimo, caida, seguidos
        estado_ultimo = None
        if bloqueo or caida or consultas >= maximo:
            return None
        try:
            r = nav.get(url, usar_cache=True, acepta="application/json")
        except Bloqueado as e:              # regla del usuario: parar y avisar, sin intentar saltárselo
            bloqueo = str(e)
            print(f"  ⚠ MusicBrainz bloquea: {e}. Se para y se avisa.")
            return None
        except Caida as e:
            caida = True
            print(f"  ⚠ MusicBrainz caído en esta ejecución ({e}): se deja el bucle sin marcar fallos")
            return None
        except ConnectionError:
            seguidos += 1
            return None
        estado_ultimo = r.estado
        if not getattr(r, "desde_cache", False):
            consultas += 1                  # solo cuentan las peticiones de verdad, no las respuestas de la caché
        seguidos = 0 if r.estado == 200 else seguidos + 1
        if r.estado != 200:
            return None
        try:
            return json.loads(r.texto)
        except ValueError:
            return None

    reparto = int(cfg.get("reparto_caducidad_dias", 60))            # T-A4 / N9.103-5.5: el reparto cubre la caducidad entera
    dias_ficha = int(cfg.get("refrescar_ficha_dias", 180))          # N9.103-5.5: la ficha (origen, miembros…) también caduca
    reparto_ficha = int(cfg.get("reparto_ficha_dias", 90))
    wd_tope = int(cfg.get("wd_max_por_ejecucion", 1000))            # T-A1: recarga escalonada (por versión o por caducidad)
    reintento_fallo = int(cfg.get("reintento_fallo_dias", 30))      # T-A3
    pagina = 100
    max_paginas = int(cfg.get("max_paginas_discografia", 5))        # T-A8
    wd_recargas = 0
    lb = _leer_json(ruta(R.get("fama_artistas", "data/fama_artistas.json")), {}).get("lb") or {}
    # N9.538: antes que nada los de la copia de MusicBrainz (no piden nada) y luego los más escuchados: The Strokes se quedaban sin hacer por empezar su
    # identificador por «f» y acabarse los minutos. A igualdad, por MBID: el orden no cambia entre ejecuciones (N9.313)
    orden = sorted(mbids, key=lambda x: (not (vol is not None and x in vol), -(lb.get(x) or 0), -mbids[x], x))
    for i, m in enumerate(orden):
        volcar_unidades(i, len(orden), "fichas_y_discografias")        # N9.317: progreso (se escribe como mucho cada 5 s)
        if bloqueo or caida or consultas >= maximo or agotado(plazo) or seguidos >= max_seguidos:
            sin_hacer = len(orden) - i
            if seguidos >= max_seguidos:
                print(f"  ⚠ {seguidos} fallos seguidos de MusicBrainz: se deja el bucle (sin marcar fallo; sigue en la próxima ejecución)")
            elif agotado(plazo):
                print("  fichas: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        e = cache.get(m) or {}
        if e.get("origen") is not None and not e.get("fecha_ficha"):
            e["fecha_ficha"] = fecha_repartida(m, dias_ficha, hoy)   # N9.103-5.5: ficha sin fecha → se reparte, no caduca toda junta
        falta_origen = "origen" not in e
        falta_wd = not falta_origen and (e.get("wd_visto") != VERSION_FICHA or caducado(e.get("fecha_ficha"), dias_ficha, m, hoy, reparto_ficha))
        info = vol.ficha(m) if vol else None                   # N9.538: lo que está en la copia de MusicBrainz no gasta el tope (no se pide nada)
        if falta_wd and not info and wd_recargas >= wd_tope:
            falta_wd = False
        fallo_reciente = e.get("fallo") and not caducado(e["fallo"], reintento_fallo, m, hoy)
        if (falta_origen or falta_wd) and not fallo_reciente:
            url = url_ficha(m)          # N9.103-5.3: la misma URL que usa recoger → su respuesta ya está en la caché
            if info:
                e["fuente_ficha"] = "volcado"
            else:
                wd_recargas += 1 if falta_wd else 0
                info = _cache_http(nav, url) or pedir(url)
                e.pop("fuente_ficha", None)
            if info:
                e["nombre"], e["origen"], e["wd_visto"] = info.get("name"), origen(info, tax, cfg), VERSION_FICHA
                e["fecha_ficha"] = hoy.isoformat()
                e.pop("fallo", None)
                cache[m] = e                                    # N9.659: ya, no al acabar con su discografía: un corte entre las dos perdía la ficha
            elif not bloqueo and consultas < maximo and estado_ultimo == 404:
                e["fallo"] = hoy.isoformat()                         # T-A3: no repetir cada día un 404 (N9.313: solo con 404; un 5xx o un corte se reintenta)
            else:
                temporales += 1
        gratis = vol and m in vol and e.get("copia_discografia") != vol.volcado      # N9.690: leer la copia no cuesta nada: con una nueva se relee. Hasta el 27-dic esperaba 60 días, y 1.073 artistas leídos a cero el 22 y el 23-dic (Beastie Boys) seguían así
        if gratis or caducado(e.get("fecha_discografia"), refrescar, m, hoy, reparto) or necesita_repaginar(e, pagina, max_paginas):
            grupos, total, off, completo = [], None, 0, True
            if vol and m in vol:                    # N9.312: el volcado trae TODOS sus release-groups (sin páginas ni tope)
                grupos = vol.grupos(m)
                total = len(grupos)
                e["fuente_discografia"], e["copia_discografia"] = "volcado", vol.volcado
            else:
                e.pop("fuente_discografia", None), e.pop("copia_discografia", None)
            for _ in range(0 if e.get("fuente_discografia") == "volcado" else max_paginas):
                sufijo = f"&offset={off}" if off else ""          # la primera página conserva su URL (caché ya hecha)
                d = pedir(f"{API_MB}release-group?artist={m}&limit={pagina}{sufijo}&fmt=json")
                if d is None:
                    completo = False
                    break
                grupos += d.get("release-groups") or []
                total = d.get("release-group-count") or len(grupos)
                off += pagina
                if off >= total:
                    break
            if completo and total is not None:
                e["discografia"] = discografia(grupos, tipos)
                e["fecha_discografia"] = hoy.isoformat()
                e["rg_total"], e["rg_leidos"] = total, len(grupos)   # N9.103-5.7: cuántos release-groups hay y cuántos se leyeron
                if total > len(grupos):
                    e["truncada"] = True
                else:
                    e.pop("truncada", None)                           # N9.103-5.7: ya completa → sin marca vieja
            else:
                temporales += 1
        if e:
            cache[m] = e
        if i % 100 == 0:
            guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
            lat = (getattr(nav, "latencias_ms", {}) or {}).get("musicbrainz.org")
            print(f"  {i}/{len(mbids)} · {consultas} consultas" + (f" · {sum(lat) // len(lat)} ms por petición" if lat else ""), flush=True)
    for m, perfil in (vol.perfiles if vol else {}).items():      # N9.412: texto de Discogs, para los que no tienen Wikipedia
        if m in cache:
            cache[m]["perfil"] = perfil
    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:                                        # N9.313: los artistas con ficha o discografía sin hacer (al volver a pasar, se retoman por su fecha)
        plazo.pendientes = sin_hacer + temporales
    con_origen = sum(1 for m in mbids if (cache.get(m) or {}).get("origen", {}).get("pais"))
    con_disco = sum(1 for m in mbids if (cache.get(m) or {}).get("discografia"))
    print(f"artistas: {sum(1 for m in mbids if m in cache)} guardados · con país {con_origen} · con discografía {con_disco} · {consultas} consultas"
          + (f" · BLOQUEO: {bloqueo}" if bloqueo else ""))
    return bloqueo


def bandcamp_de(discos: list[dict]) -> dict[str, str]:
    """mbid → enlace del artista en Bandcamp (el que ya guardó `recoger`; sin peticiones nuevas)."""
    res: dict[str, str] = {}
    for d in discos:
        if (m := principal(d)) and d.get("enlace_artista_bandcamp"):
            res.setdefault(m, d["enlace_artista_bandcamp"])
    return res


def indice_artistas(salida: dict, discos: list[dict]) -> dict:
    """artistas/indice.json (A–Z ligero para la web): {v: 1, a: [[nombre, nº de discos nuestros]]} ordenado sin acentos.
    Pensado para < 200 KB comprimido: solo nombre y cuenta."""
    from .util import normalizar
    cuenta: Counter = Counter(d["artista"] for d in discos if d.get("artista"))
    return {"v": 1, "a": [[n, c] for n, c in sorted(cuenta.items(), key=lambda x: (normalizar(x[0]), x[0]))]}


# N9.103-5.13: los ficheros que escribe la fase para la web, en un solo sitio (clave de `rutas` → ruta por defecto).
# Al llegar el almacén (5.4) cambiará solo `exportar_artistas`; los 7 JSON se borrarán cuando el coordinador lo confirme.
FICHEROS_EXPORTADOS = {"artistas": "data/artistas.json", "indice_artistas": "data/artistas_indice.json",
                       "artistas_discos": "data/artistas_discos.json"}
FICHEROS_FASE = {**FICHEROS_EXPORTADOS, "fama_artistas": "data/fama_artistas.json", "parecidos_artistas": "data/parecidos_artistas.json",
                 "popularidad": "data/popularidad.json", "popularidad_estado": "data/popularidad_estado.json",
                 "cache_bio_artistas": "data/cache/bio_artistas.json", "cache_artistas_busqueda": "data/cache/artistas_busqueda.json",
                 "cache_artistas": "data/cache/artistas.json"}
# N9.103-5.13: código que ya no usa ningún camino de producción (solo pruebas). NO se borra todavía: lo comprueba
# tests/test_artistas_exportar.py (si alguien lo vuelve a usar o lo borra, la prueba avisa y se actualiza esta lista).
def exportar_artistas(config: dict, discos: list[dict], fama: dict | None = None, escribir: bool = True) -> dict:
    """UNA función para sacar los artistas: {artistas, indice, artistas_discos} a partir de lo ya guardado (sin peticiones).
    - artistas: la ficha de cada artista con MBID + `lb` (oyentes), `bandcamp`, `alias`, `bio` y `bio_url` dentro de `origen`
      (así `web.py` los copia a site/data/artistas sin cambiar).
    - indice: A–Z ligero (nombre, nº de discos nuestros).
    - artistas_discos (N9.103-5.6): discos de cada artista (todas las posiciones; una colaboración une el disco con cada integrante),
      con método y confianza.
    Con `escribir=False` solo calcula (así el almacén, 5.4, podrá guardar lo mismo sin pasar por ficheros)."""
    R = config["rutas"]
    cache = _leer_json(ruta(R.get("cache_artistas", "data/cache/artistas.json")), {})
    fama = fama if fama is not None else _leer_json(ruta(R.get("fama_artistas", "data/fama_artistas.json")), {})
    bios = _leer_json(ruta(R.get("cache_bio_artistas", "data/cache/bio_artistas.json")), {})
    maxart = int((config.get("artistas") or {}).get("max_artistas_disco", 4))
    mbids = {m for d in discos for m in todos(d, maxart)}
    alias, bandcamp = conciliar_nombres(discos, cache), bandcamp_de(discos)
    salida = {}
    for m in sorted(mbids):
        if m not in cache:
            continue
        e = dict(cache[m])
        o = dict(e.get("origen") or {})
        bio = bios.get(o.get("wikidata") or "") or {}
        bio = bio if bio.get("t") else e.pop("perfil", None) or {}
        e.pop("perfil", None)
        extra = {"lb": (fama.get("lb") or {}).get(m), "bandcamp": bandcamp.get(m), "alias": alias.get(m),
                 "bio": bio.get("t"), "bio_url": bio.get("u") if bio.get("t") else None}
        e["origen"] = {**o, **{k: v for k, v in extra.items() if v}}
        salida[m] = e
    busq = _leer_json(ruta(R.get("cache_artistas_busqueda", "data/cache/artistas_busqueda.json")), {})
    res = {"artistas": salida, "indice": indice_artistas(salida, discos),
           "artistas_discos": discos_por_artista(discos, {k: v for k, v in busq.items() if v.get("m")}, maxart)}
    if escribir:
        for clave, dato, kw in (("artistas", res["artistas"], dict(ensure_ascii=False, indent=0, sort_keys=True)),
                                ("indice_artistas", res["indice"], dict(ensure_ascii=False, separators=(",", ":"))),
                                ("artistas_discos", res["artistas_discos"], dict(ensure_ascii=False, separators=(",", ":"), sort_keys=True))):
            p = ruta(R.get(clave, FICHEROS_EXPORTADOS[clave]))
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            guardar_json(p, dato, **kw)
    return res


def componer_salida(config: dict, discos: list[dict], fama: dict | None = None) -> dict:
    """data/artistas.json (lo que lee la web) y compañía: envoltorio de `exportar_artistas` que devuelve solo las fichas."""
    return exportar_artistas(config, discos, fama)["artistas"]


def main(argv: list[str] | None = None) -> int:
    argv = argv or []
    config = cargar_config()
    cfg = config.get("artistas") or {}
    if not cfg.get("activo", True):
        print("artistas: desactivado en data/config.yaml")
        return 0
    R = config["rutas"]
    discos = quitar_artistas_especiales(candidatos_io.leer(ruta(R["discos"]), []), config)
    nav = Navegador(config, RAIZ)
    resueltos, fichas, ajenos = nombres_resueltos(config)
    aplicar_resueltos(discos, resueltos, fichas, ajenos)     # N9.103-5.10: lo ya resuelto en cargas anteriores (sin peticiones)
    if "--solo-fama" in argv:
        fama_artistas(config, discos, nav)
        parecidos_artistas(config, discos, nav)          # T-A2: N9.31, antes nunca se llamaba desde la fase
        return 0
    # T-A10: un hilo por servidor (MusicBrainz / ListenBrainz / Deezer): el tiempo es el del más lento, no la suma.
    # Un bloqueo para solo al servidor que bloquea (cada uno lleva su propio ritmo y su propia parada).
    fama_cfg = cfg.get("fama") or {}
    fama_p = ruta(R.get("fama_artistas", "data/fama_artistas.json"))
    fama = _leer_json(fama_p, {})
    fama.setdefault("lb", {}), fama.setdefault("dz", {}), fama.setdefault("dz_disco", {})
    fama["dz_enlace"] = numeros_de_musicbrainz(config, discos)
    candado = threading.Lock()
    registrar_guardado(fama_p, fama, candado)          # N9.301: el `finally` de abajo NO corre con SIGTERM (os._exit): se vacía antes
    from .artistas_metricas import Medidor            # N9.103-5.12: segundos, peticiones, caché y errores de cada trabajo
    medidor = Medidor(nav)
    p_metricas = ruta(R.get("metricas_artistas", "data/metricas_artistas.json"))
    registrar(lambda: componer_salida(config, discos, fama))      # se ejecuta DESPUÉS de los guardados de arriba (artistas.json, índice…)
    registrar(lambda: medidor.guardar(p_metricas))
    W_LB, W_DZ, W_MB = ["api.listenbrainz.org", "labs.api.listenbrainz.org"], ["api.deezer.com"], ["musicbrainz.org"]
    W_WIKI = ["wikidata.org", "query.wikidata.org", "en.wikipedia.org"]
    # N9.313: cada subpaso con su estado (hecho hoy + misma huella → se salta) y su presupuesto de minutos (al agotarse guarda y sigue)
    estado = Estado(ruta(R.get("estado_artistas", "data/estado_artistas.json")))
    registrar_guardado(estado.ruta, lambda: estado.datos)
    sub_cfg = cfg.get("subpasos") or {}

    def subpaso(nombre: str, ids, webs: list[str], fn):
        sc = sub_cfg.get(nombre) or {}
        lista_ids = sorted(ids() if callable(ids) else ids)
        h = huella(lista_ids, {k: cfg.get(k) for k in sc.get("claves") or []})
        if estado.hecho_hoy(nombre, h):
            print(f"artistas: {nombre} ya está hecho hoy con los mismos datos: se salta")
            volcar_unidades(len(lista_ids), len(lista_ids), nombre, forzar=True)      # N9.317: lo saltado cuenta como hecho
            return None
        volcar_unidades(0, len(lista_ids), nombre, forzar=True)
        plazo = Plazo(sc.get("minutos"))
        with medidor.trabajo(nombre, webs):
            r = fn(plazo)
        if r:                                        # bloqueo: el subpaso no terminó
            plazo.pendientes = max(plazo.pendientes or 0, 1)
        estado.anotar(nombre, h, plazo, (medidor.trabajos.get(nombre) or {}).get("peticiones", 0))
        volcar_unidades(max(0, len(lista_ids) - int(plazo.pendientes or 0)), len(lista_ids), nombre, forzar=True)   # N9.317
        return r if isinstance(r, str) else None

    ids_rg = lambda: [d["mbid"] for d in discos if d.get("mbid")]
    ids_art1 = lambda: sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    maxart = int(cfg.get("max_artistas_disco", 4))

    def lb():
        bloq = subpaso("popularidad", ids_rg, W_LB, lambda pl: _popularidad(cfg, R, discos, nav, pl))
        if not bloq and fama_cfg.get("activo", True):
            bloq = subpaso("fama_listenbrainz", ids_art1, W_LB, lambda pl: _fama_lb(fama_cfg, discos, nav, fama, candado, pl))
        return bloq

    def pa():                                        # N9.314: parecidos en su carril (hilo) propio, con presupuesto y guardado incremental
        subpaso("parecidos", ids_art1, ["labs.api.listenbrainz.org"], lambda pl: parecidos_artistas(config, discos, nav, pl) and None)

    def dz():
        if not fama_cfg.get("activo", True):
            return None
        return subpaso("fama_deezer", lambda: [str((d.get("deezer") or {}).get("id") or principal(d)) for d in discos if (d.get("deezer") or {}).get("id") or principal(d)],
                       W_DZ, lambda pl: _fama_dz(fama_cfg, discos, nav, fama, candado, fama_p, pl,
                                                    _leer_json(ruta(R.get("cache_artistas", "data/cache/artistas.json")), {})))

    def mb():
        nombres = lambda: [_clave_nombre(n) for n in nombres_sin_mbid(discos)]
        res: dict = {}
        def nombres_fn(pl):
            nonlocal res
            res, b_ = resolver_nombres(config, discos, nav, pl, _indice_volcado(cfg, R, dt.date.today()))
            return b_
        b_res = subpaso("resolver_nombres", nombres, W_MB, nombres_fn)
        aplicar_resueltos(discos, res, fichas, ajenos)
        b = subpaso("fichas_y_discografias", lambda: list(Counter(m for d in discos for m in todos(d, maxart))), W_MB,
                    lambda pl: _discografias(cfg, R, discos, nav, pl)) or b_res
        # N9.40: biografías (Wikidata y Wikipedia, otros servidores): después de las fichas, con los Q ya conocidos
        cache_art = lambda: _leer_json(ruta(R.get("cache_artistas", "data/cache/artistas.json")), {})
        qs = lambda: [v["origen"]["wikidata"] for v in cache_art().values() if (v.get("origen") or {}).get("wikidata", "").startswith("Q")]
        b_wiki = subpaso("biografias", qs, W_WIKI, lambda pl: biografias(config, cache_art(), nav, pl))
        return b, b_wiki

    try:
        with ThreadPoolExecutor(4) as ex:
            f_mb, f_lb, f_dz, f_pa = ex.submit(mb), ex.submit(lb), ex.submit(dz), ex.submit(pa)
            (bloqueo, bloq_wiki), bloq_lb, bloq_dz, _ = f_mb.result(), f_lb.result(), f_dz.result(), f_pa.result()
    finally:
        if fama_cfg.get("activo", True):
            _guardar_fama(fama_p, fama, candado)
        componer_salida(config, discos, fama)        # lo guardado hasta aquí, aunque la fase termine con aviso
        medidor.guardar(p_metricas)
    if estado.pendientes():
        print("artistas: quedan pendientes (siguen en la próxima ejecución, la fase no se bloquea): "
              + ", ".join(f"{k} {v}" for k, v in sorted(estado.pendientes().items())))
    avisos = [f"{n}: {b}" for n, b in (("MusicBrainz", bloqueo), ("Wikidata/Wikipedia", bloq_wiki), ("ListenBrainz", bloq_lb), ("Deezer", bloq_dz)) if b]
    if avisos:
        print("artistas: FASE CON AVISO por bloqueo (T-A7) en " + " · ".join(avisos))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
