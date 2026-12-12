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
import hashlib
import json
import os
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .config import RAIZ, cargar_config, ruta
from .http import Bloqueado, Navegador, Prohibido, guardar_json

API_MB = "https://musicbrainz.org/ws/2/"



def _json_lb(nav: Navegador, url: str, cuerpo=None):
    """N9.81-A8/T-A6: ListenBrainz por la capa común (`Navegador`): ritmo, robots, cabeceras de cupo y bloqueo.
    Devuelve el JSON; `Bloqueado`/`Prohibido` suben tal cual (hay que parar y avisar); cualquier otro fallo → ConnectionError."""
    r = nav.post_json(url, cuerpo) if cuerpo is not None else nav.get(url, usar_cache=False, acepta="application/json")
    if r.estado != 200:
        raise ConnectionError(f"HTTP {r.estado}")
    try:
        return json.loads(r.texto)
    except ValueError as e:
        raise ConnectionError("respuesta no es JSON") from e


def _leer_json(p: str, defecto):
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return defecto


def _cache_http(nav: Navegador, url: str) -> dict | None:
    """La respuesta guardada de una petición anterior (sin mirar su edad)."""
    p = nav._ruta_cache(url)
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            r = json.load(f)
        return json.loads(r["texto"]) if r.get("estado") == 200 else None
    except (ValueError, KeyError, TypeError):
        return None


def origen(info: dict) -> dict:
    """{ciudad, pais (código ISO), tipo, inicio} a partir de la ficha del artista de MusicBrainz."""
    area, inicio = info.get("area") or {}, info.get("begin-area") or {}
    codigos = area.get("iso-3166-1-codes") or []
    pais = info.get("country") or (codigos[0] if codigos else None)
    ciudad = inicio.get("name") if inicio.get("name") and inicio.get("name") != area.get("name") else None
    anio = ((info.get("life-span") or {}).get("begin") or "")[:4] or None
    wd = next((((r.get("url") or {}).get("resource") or "").rsplit("/", 1)[-1] for r in info.get("relations") or []
               if r.get("type") == "wikidata"), None)          # N9.40: enlace a Wikidata (para la biografía de Wikipedia, sin buscar por nombre)
    return {k: v for k, v in {"ciudad": ciudad, "pais": pais, "tipo": info.get("type"), "inicio": anio, "wikidata": wd}.items() if v}


def discografia(grupos: list[dict], tipos: list[str]) -> list[dict]:
    """Los discos del artista: tipo principal entre `tipos` (Album, EP…), con los secundarios (Live, Compilation…)."""
    res = []
    for g in grupos:
        if g.get("primary-type") not in tipos:
            continue
        res.append({k: v for k, v in {"t": g.get("title"), "a": (g.get("first-release-date") or "")[:4] or None,
                                      "tipo": g.get("primary-type"), "sec": g.get("secondary-types") or None,
                                      "rg": g.get("id")}.items() if v})
    return sorted(res, key=lambda x: (x.get("a") or "9999", x.get("t") or ""), reverse=True)


def desplazamiento(clave: str, dias: int) -> int:
    """T-A4: desplazamiento estable (0..dias-1) por clave, para que las caducidades no caigan todas la misma semana."""
    return int(hashlib.md5(clave.encode()).hexdigest(), 16) % max(1, dias)


def caducado(fecha: str | None, dias: int, clave: str, hoy: dt.date, reparto: int = 0) -> bool:
    """¿Hay que volver a pedir? Sin fecha, sí; si no, pasados `dias` + un desplazamiento estable de 0..reparto-1 días."""
    if not fecha:
        return True
    return (hoy - dt.date.fromisoformat(fecha)).days > dias + (desplazamiento(clave, reparto) if reparto else 0)


def principal(d: dict) -> str | None:
    ids = d.get("mbid_artistas") or []
    return ids[0] if ids else None


def artista_deezer(canciones: list[dict], artista: str) -> int | None:
    """El número de Deezer del artista del disco: el que más se repite en sus canciones, prefiriendo el que se
    llama como el artista del disco (en una canción con invitados, el primero puede ser otro)."""
    from .util import similitud
    ids = Counter()
    nombres = {}
    for c in canciones or []:
        a = c.get("artist") or {}
        if a.get("id"):
            ids[a["id"]] += 1
            nombres[a["id"]] = a.get("name") or ""
    if not ids:
        return None
    iguales = [i for i in ids if similitud(nombres[i], artista) >= 0.85]
    return max(iguales or ids, key=lambda i: ids[i])


def _guardar_fama(p: str, fama: dict, candado: threading.Lock) -> None:
    with candado:
        guardar_json(p, fama, ensure_ascii=False, indent=0, sort_keys=True)


def _fama_lb(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock) -> str | None:
    """ListenBrainz: oyentes de cada artista, en lotes (sin clave). Devuelve el motivo si la web bloquea."""
    mbids = sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    hoy = dt.date.today()
    fama.setdefault("lb_fecha", {})
    dias_lb = int(cfg.get("refrescar_lb_dias", 14))               # T-A5: pedir solo nuevos o con dato de más de N días
    mbids_pedir = [m for m in mbids if caducado(fama["lb_fecha"].get(m), dias_lb, m, hoy, dias_lb)]
    lote = int(cfg.get("lote", 100))
    url = cfg.get("url_listenbrainz", "https://api.listenbrainz.org/1/popularity/artist")
    for j in range(0, len(mbids_pedir), lote):
        try:
            datos = _json_lb(nav, url, {"artist_mbids": mbids_pedir[j:j + lote]})
        except (Bloqueado, Prohibido) as e:      # regla del usuario: parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            return str(e)
        except ConnectionError as e:             # no es imprescindible: se avisa y se sigue
            print(f"  fama: lote {j // lote + 1} de ListenBrainz sin respuesta ({e})")
            continue
        with candado:
            for x in datos:
                if x.get("artist_mbid"):
                    fama["lb"][x["artist_mbid"]] = x.get("total_user_count") or 0
                    fama["lb_fecha"][x["artist_mbid"]] = hoy.isoformat()
    print(f"fama: {sum(1 for m in mbids if fama['lb'].get(m))} artistas con oyentes en ListenBrainz (de {len(mbids)}; {len(mbids_pedir)} pedidos)")
    return None


def _fama_dz(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock, p: str) -> str | None:
    """Deezer: el número del artista sale de las canciones del disco (ya guardadas) y sus seguidores, de su ficha."""
    hoy = dt.date.today()
    refrescar, maximo = int(cfg.get("refrescar_dias", 90)), int(cfg.get("max_consultas_deezer", 4000))
    consultas = 0
    for i, d in enumerate(discos):
        alb = (d.get("deezer") or {}).get("id")
        if not alb:
            continue
        k = str(alb)
        if k not in fama["dz_disco"]:
            url = f"https://api.deezer.com/album/{alb}/tracks?limit=100"
            r = _cache_http(nav, url)
            if r is None and consultas < maximo:
                try:
                    pag = nav.get(url, usar_cache=True, acepta="application/json")
                    consultas += 1
                    r = json.loads(pag.texto) if pag.estado == 200 else None
                except (Bloqueado, Prohibido) as e:      # regla del usuario: parar y avisar
                    print(f"  ⚠ Deezer bloquea: {e}. Se para y se avisa.")
                    return str(e)
                except (ConnectionError, ValueError):
                    r = None
            aid = artista_deezer((r or {}).get("data") or [], d.get("artista") or "")
            if aid:
                with candado:
                    fama["dz_disco"][k] = aid
        aid = fama["dz_disco"].get(k)
        if not aid:
            continue
        e = fama["dz"].get(str(aid)) or {}
        if e.get("fecha") and (hoy - dt.date.fromisoformat(e["fecha"])).days <= refrescar:
            continue
        if consultas >= maximo:
            break
        try:
            pag = nav.get(f"https://api.deezer.com/artist/{aid}", usar_cache=True, acepta="application/json")
            consultas += 1
            info = json.loads(pag.texto) if pag.estado == 200 else {}
        except (Bloqueado, Prohibido) as e:
            print(f"  ⚠ Deezer bloquea: {e}. Se para y se avisa.")
            return str(e)
        except (ConnectionError, ValueError):
            continue
        if "nb_fan" in info:
            with candado:
                fama["dz"][str(aid)] = {"fans": info["nb_fan"], "fecha": hoy.isoformat()}
        if consultas % 200 == 0:
            _guardar_fama(p, fama, candado)
            print(f"  fama: {i}/{len(discos)} discos · {consultas} consultas a Deezer", flush=True)
    print(f"fama: {len(fama['dz'])} artistas con seguidores en Deezer · {consultas} consultas")
    return None


def fama_artistas(config: dict, discos: list[dict], nav: Navegador) -> dict:
    """Oyentes de cada artista en ListenBrainz y seguidores en Deezer → data/fama_artistas.json
    {lb: {mbid: oyentes}, dz: {id_deezer: {fans, fecha}}, dz_disco: {id_album_deezer: id_artista_deezer}}.
    T-A10: ListenBrainz y Deezer van a la vez (un hilo por servidor)."""
    cfg = (config.get("artistas") or {}).get("fama") or {}
    p = ruta(config["rutas"].get("fama_artistas", "data/fama_artistas.json"))
    fama = _leer_json(p, {})
    fama.setdefault("lb", {}), fama.setdefault("dz", {}), fama.setdefault("dz_disco", {})
    if not cfg.get("activo", True):
        return fama
    candado = threading.Lock()
    with ThreadPoolExecutor(2) as ex:
        f1 = ex.submit(_fama_lb, cfg, discos, nav, fama, candado)
        f2 = ex.submit(_fama_dz, cfg, discos, nav, fama, candado, p)
        f1.result(), f2.result()
    _guardar_fama(p, fama, candado)
    return fama


def parecidos_artistas(config: dict, discos: list[dict], nav: Navegador) -> dict:
    """N9.31: artistas parecidos de cada artista (ListenBrainz «similar-artists», API gratuita sin clave) →
    data/parecidos_artistas.json {mbid: {"f": fecha, "p": [{"m": mbid, "n": nombre}]}}. Cada ejecución consulta como mucho
    `maximo` artistas (los sin dato o con el dato más viejo) y para ante un 429; la siguiente sigue por donde se quedó."""
    cfg = (config.get("artistas") or {}).get("parecidos") or {}
    p = ruta(config["rutas"].get("parecidos_artistas", "data/parecidos_artistas.json"))
    datos = _leer_json(p, {})
    if not cfg.get("activo", True):
        return datos
    hoy = dt.date.today()
    limite = (hoy - dt.timedelta(days=int(cfg.get("refrescar_dias", 90)))).isoformat()
    mbids = sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    pendientes = sorted((m for m in mbids if m not in datos or datos[m].get("f", "") < limite), key=lambda m: datos.get(m, {}).get("f", ""))
    url = cfg.get("url", "https://labs.api.listenbrainz.org/similar-artists/json")
    hechos = 0
    for m in pendientes[:int(cfg.get("maximo", 600))]:
        try:
            r = _json_lb(nav, f"{url}?artist_mbids={m}&algorithm={cfg['algoritmo']}")
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  parecidos: ListenBrainz bloquea ({e}). Se para.")
            break
        except ConnectionError as e:
            print(f"  parecidos: sin respuesta ({e})")
            continue
        datos[m] = {"f": hoy.isoformat(), "p": [{"m": x["artist_mbid"], "n": x["name"]} for x in (r or [])[:int(cfg.get("guardar", 12))]
                                                 if x.get("artist_mbid") and x.get("name")]}
        hechos += 1
    guardar_json(p, datos, ensure_ascii=False, indent=0, sort_keys=True)
    print(f"parecidos: {hechos} artistas consultados ahora · {sum(1 for v in datos.values() if v.get('p'))} con parecidos de {len(mbids)}")
    return datos


def _discografias(cfg: dict, R: dict, discos: list[dict], nav: Navegador) -> str | None:
    """Origen y discografía de cada artista (MusicBrainz, ≤ 1/s). Devuelve el motivo si la web bloquea."""
    hoy = dt.date.today()
    p_cache = ruta(R.get("cache_artistas", "data/cache/artistas.json"))
    cache = _leer_json(p_cache, {})
    tipos = cfg.get("tipos_discografia") or ["Album", "EP"]
    refrescar = int(cfg.get("refrescar_discografia_dias", 60))
    maximo = int(cfg.get("max_consultas", 4000))

    mbids = Counter(m for d in discos if (m := principal(d)))
    print(f"artistas: {len(mbids)} con identificador de MusicBrainz (de {len(discos)} discos)")
    consultas, bloqueo = 0, None

    def pedir(url: str) -> dict | None:
        nonlocal consultas, bloqueo
        if bloqueo or consultas >= maximo:
            return None
        try:
            r = nav.get(url, usar_cache=True, acepta="application/json")
        except Bloqueado as e:              # regla del usuario: parar y avisar, sin intentar saltárselo
            bloqueo = str(e)
            print(f"  ⚠ MusicBrainz bloquea: {e}. Se para y se avisa.")
            return None
        except ConnectionError:
            return None
        consultas += 1
        if r.estado != 200:
            return None
        try:
            return json.loads(r.texto)
        except ValueError:
            return None

    reparto = int(cfg.get("reparto_caducidad_dias", 14))            # T-A4
    wd_tope = int(cfg.get("wd_max_por_ejecucion", 1000))            # T-A1: recarga escalonada por wd_visto
    reintento_fallo = int(cfg.get("reintento_fallo_dias", 30))      # T-A3
    pagina = 100
    max_paginas = int(cfg.get("max_paginas_discografia", 5))        # T-A8
    wd_recargas = 0
    for i, m in enumerate(sorted(mbids, key=lambda x: -mbids[x])):
        e = cache.get(m) or {}
        falta_origen = "origen" not in e
        falta_wd = not falta_origen and not e.get("wd_visto")
        if falta_wd and wd_recargas >= wd_tope:
            falta_wd = False
        fallo_reciente = e.get("fallo") and not caducado(e["fallo"], reintento_fallo, m, hoy)
        if (falta_origen or falta_wd) and not fallo_reciente:
            url = f"{API_MB}artist/{m}?inc=genres+tags+url-rels&fmt=json"
            if falta_wd:
                wd_recargas += 1
            info = _cache_http(nav, url) or pedir(url)
            if info:
                e["nombre"], e["origen"], e["wd_visto"] = info.get("name"), origen(info), True
                e.pop("fallo", None)
            elif not bloqueo and consultas < maximo:
                e["fallo"] = hoy.isoformat()                         # T-A3: no repetir cada día un 404
        if caducado(e.get("fecha_discografia"), refrescar, m, hoy, reparto):
            grupos, total, off, completo = [], None, 0, True
            for _ in range(max_paginas):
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
                if total > len(grupos):
                    e["truncada"] = True
        if e:
            cache[m] = e
        if i % 100 == 0:
            guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
            print(f"  {i}/{len(mbids)} · {consultas} consultas", flush=True)
        if bloqueo or consultas >= maximo:
            break
    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
    salida = {m: cache[m] for m in mbids if m in cache}
    guardar_json(ruta(R.get("artistas", "data/artistas.json")), salida, ensure_ascii=False, indent=0, sort_keys=True)
    con_origen = sum(1 for v in salida.values() if v.get("origen", {}).get("pais"))
    con_disco = sum(1 for v in salida.values() if v.get("discografia"))
    print(f"artistas: {len(salida)} guardados · con país {con_origen} · con discografía {con_disco} · {consultas} consultas"
          + (f" · BLOQUEO: {bloqueo}" if bloqueo else ""))
    return bloqueo


def _popularidad(cfg: dict, R: dict, discos: list[dict], nav: Navegador) -> str | None:
    """Popularidad (ListenBrainz): oyentes y escuchas de cada disco, en lotes. Devuelve el motivo si la web bloquea."""
    pop_cfg = cfg.get("popularidad") or {}
    if not pop_cfg.get("activo", True):
        return None
    p_pop = ruta(R.get("popularidad", "data/popularidad.json"))
    pop = _leer_json(p_pop, {})
    rgs = [d["mbid"] for d in discos if d.get("mbid")]
    lote = int(pop_cfg.get("lote", 100))
    url = pop_cfg.get("url", "https://api.listenbrainz.org/1/popularity/release-group")
    ok, bloq = 0, None
    for j in range(0, len(rgs), lote):
        try:
            datos = _json_lb(nav, url, {"release_group_mbids": rgs[j:j + lote]})
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            bloq = str(e)
            break
        except ConnectionError as e:             # no es imprescindible: se avisa y se sigue con el resto
            print(f"  popularidad: lote {j // lote + 1} sin respuesta ({e})")
            continue
        for x in datos:
            if x.get("total_user_count"):
                pop[x["release_group_mbid"]] = {"oyentes": x["total_user_count"], "escuchas": x.get("total_listen_count") or 0}
                ok += 1
            else:
                pop.pop(x["release_group_mbid"], None)
    guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    print(f"popularidad: {ok} discos con oyentes en ListenBrainz (de {len(rgs)} con identificador)")
    return bloq


def main(argv: list[str] | None = None) -> int:
    argv = argv or []
    config = cargar_config()
    cfg = config.get("artistas") or {}
    if not cfg.get("activo", True):
        print("artistas: desactivado en data/config.yaml")
        return 0
    R = config["rutas"]
    discos = _leer_json(ruta(R["discos"]), [])
    discos = discos["discos"] if isinstance(discos, dict) else discos
    nav = Navegador(config, RAIZ)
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
    candado = threading.Lock()

    def lb():
        bloq = _popularidad(cfg, R, discos, nav)
        if not bloq and fama_cfg.get("activo", True):
            bloq = _fama_lb(fama_cfg, discos, nav, fama, candado)
        if not bloq:
            parecidos_artistas(config, discos, nav)        # T-A2
        return bloq

    def dz():
        return _fama_dz(fama_cfg, discos, nav, fama, candado, fama_p) if fama_cfg.get("activo", True) else None

    with ThreadPoolExecutor(3) as ex:
        f_mb, f_lb, f_dz = ex.submit(_discografias, cfg, R, discos, nav), ex.submit(lb), ex.submit(dz)
        bloqueo, bloq_lb, bloq_dz = f_mb.result(), f_lb.result(), f_dz.result()
    if fama_cfg.get("activo", True):
        _guardar_fama(fama_p, fama, candado)
    avisos = [f"{n}: {b}" for n, b in (("MusicBrainz", bloqueo), ("ListenBrainz", bloq_lb), ("Deezer", bloq_dz)) if b]
    if avisos:
        print("artistas: FASE CON AVISO por bloqueo (T-A7) en " + " · ".join(avisos))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
