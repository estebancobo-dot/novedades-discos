"""Artistas parecidos: los de ListenBrainz y, si no los hay, los que comparten géneros (N9.559)."""
from __future__ import annotations

import datetime as dt
from collections import Counter
from .config import ruta
from .artistas_estado import Plazo, agotado
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .punto_control import registrar_guardado     # N9.301: si paran la fase a mitad (SIGTERM), se guarda lo que hay en memoria
from .artistas_ficha import _json_lb, _leer_json, caducado


def parecidos_locales(cache: dict, mbids: list[str], datos: dict, maximo: int = 12, minimo_generos: int = 1) -> int:
    """N9.314, plan B sin red: a los artistas a los que ListenBrainz ya contestó SIN parecidos (`p` vacío) les pone los de nuestra caché
    que comparten miembros / grupos (pesan 10) o géneros de la taxonomía (pesan 1); hace falta algún lazo o `minimo_generos` géneros.
    Marca `o: "local"` para que se vea de dónde salen y no se confundan con los de ListenBrainz. Devuelve cuántos artistas rellena."""
    nuestros = set(mbids)
    lazos, generos = {}, {}
    for m in nuestros:
        o = (cache.get(m) or {}).get("origen") or {}
        lazos[m] = {x.get("m") for k in ("miembros", "miembro_de") for x in o.get(k) or [] if x.get("m")}
        generos[m] = set(o.get("genero") or [])
    por_lazo: dict[str, list[str]] = {}
    por_genero: dict[str, list[str]] = {}
    for m in sorted(nuestros):
        for z in lazos[m]:
            por_lazo.setdefault(z, []).append(m)
        for g in generos[m]:
            por_genero.setdefault(g, []).append(m)
    n = 0
    for m in sorted(nuestros):
        e = datos.get(m)
        if not e or e.get("p") or not e.get("f"):          # solo los que ListenBrainz ya contestó y dejó vacíos
            continue
        puntos: Counter = Counter()
        gen_com: Counter = Counter()
        for z in lazos[m]:
            for x in por_lazo.get(z, ()):
                if x != m:
                    puntos[x] += 10
        for g in generos[m]:
            for x in por_genero.get(g, ()):
                if x != m:
                    puntos[x] += 1
                    gen_com[x] += 1
        buenos = [x for x in puntos if puntos[x] >= 10 or gen_com[x] >= minimo_generos]
        elegidos = sorted(buenos, key=lambda x: (-puntos[x], x))[:maximo]
        lista = [{"m": x, "n": (cache.get(x) or {}).get("nombre")} for x in elegidos if (cache.get(x) or {}).get("nombre")]
        if lista:
            e["p"], e["o"] = lista, "local"
            n += 1
    return n


def parecidos_artistas(config: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None) -> dict:
    """N9.31: artistas parecidos de cada artista (ListenBrainz «similar-artists», API gratuita sin clave) →
    data/parecidos_artistas.json {mbid: {"f": fecha, "p": [{"m": mbid, "n": nombre}]}}. Cada ejecución consulta como mucho
    `maximo` artistas (los sin dato o con el dato más viejo) y para ante un 429; la siguiente sigue por donde se quedó."""
    cfg = (config.get("artistas") or {}).get("parecidos") or {}
    p = ruta(config["rutas"].get("parecidos_artistas", "data/parecidos_artistas.json"))
    datos = _leer_json(p, {})
    registrar_guardado(p, datos)
    if not cfg.get("activo", True):
        return datos
    hoy = dt.date.today()
    vence, reparto = int(cfg.get("refrescar_dias", 90)), int(cfg.get("reparto_caducidad_dias", 60))
    mbids = sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    pendientes = sorted((m for m in mbids if m not in datos or caducado(datos[m].get("f"), vence, m, hoy, reparto)), key=lambda m: datos.get(m, {}).get("f", ""))
    url = cfg.get("url", "https://labs.api.listenbrainz.org/similar-artists/json")
    hechos = 0
    cada = int(cfg.get("guardar_cada", 200))
    a_pedir = pendientes[:int(cfg.get("maximo", 600))]
    respondidos = 0
    for m in a_pedir:
        if agotado(plazo):           # N9.314: carril propio con presupuesto; lo que falta sigue mañana (el dato lleva fecha por artista)
            print("  parecidos: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        try:
            r = _json_lb(nav, f"{url}?artist_mbids={m}&algorithm={cfg['algoritmo']}")
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  parecidos: ListenBrainz bloquea ({e}). Se para.")
            break
        except ConnectionError as e:
            print(f"  parecidos: sin respuesta ({e})")
            continue
        respondidos += 1
        datos[m] = {"f": hoy.isoformat(), "p": [{"m": x["artist_mbid"], "n": x["name"]} for x in (r or [])[:int(cfg.get("guardar", 12))]
                                                 if x.get("artist_mbid") and x.get("name")]}
        hechos += 1
        if cada and hechos % cada == 0:                  # N9.301: el bucle dura ~50 min; el punto de control periódico sube lo que haya en disco
            guardar_json(p, datos, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:
        plazo.pendientes = len(pendientes) - respondidos
    loc = cfg.get("local") or (config.get("artistas") or {}).get("parecidos_local") or {}
    if loc.get("activo", True):             # plan B local: solo para los vacíos; sin red
        cache_art = _leer_json(ruta(config["rutas"].get("cache_artistas", "data/cache/artistas.json")), {})
        n_loc = parecidos_locales(cache_art, mbids, datos, int(loc.get("maximo", 12)), int(loc.get("minimo_generos", 1)))
        if n_loc:
            print(f"parecidos: {n_loc} artistas sin parecidos en ListenBrainz los reciben de la caché local (géneros / miembros)")
    guardar_json(p, datos, ensure_ascii=False, indent=0, sort_keys=True)
    print(f"parecidos: {hechos} artistas consultados ahora · {sum(1 for v in datos.values() if v.get('p'))} con parecidos de {len(mbids)}")
    return datos
