"""Oyentes en ListenBrainz y seguidores y foto en Deezer de cada artista, y popularidad de cada disco (N9.559)."""
from __future__ import annotations

import datetime as dt
import json
import re
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from .config import ruta
from .artistas_estado import Plazo, agotado
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from . import wikidata_artistas as W
from .punto_control import registrar_guardado     # N9.301: si paran la fase a mitad (SIGTERM), se guarda lo que hay en memoria
from .artistas_ficha import _cache_http, _json_lb, _leer_json, caducado, fecha_repartida, principal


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


def _fama_lb(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock, plazo: Plazo | None = None) -> str | None:
    """ListenBrainz: oyentes de cada artista, en lotes (sin clave). Devuelve el motivo si la web bloquea."""
    mbids = sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    hoy = dt.date.today()
    fama.setdefault("lb_fecha", {})
    dias_lb = int(cfg.get("refrescar_lb_dias", 14))               # T-A5: pedir solo nuevos o con dato de más de N días
    mbids_pedir = [m for m in mbids if caducado(fama["lb_fecha"].get(m), dias_lb, m, hoy, dias_lb)]
    lote = int(cfg.get("lote", 100))
    url = cfg.get("url_listenbrainz", "https://api.listenbrainz.org/1/popularity/artist")
    hechos = 0
    for j in range(0, len(mbids_pedir), lote):
        if agotado(plazo):
            print("  fama: se acabó el presupuesto de minutos; lo que falta sigue en la próxima ejecución")
            break
        try:
            datos = _json_lb(nav, url, {"artist_mbids": mbids_pedir[j:j + lote]})
        except (Bloqueado, Prohibido) as e:      # regla del usuario: parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            return str(e)
        except ConnectionError as e:             # no es imprescindible: se avisa y se sigue
            print(f"  fama: lote {j // lote + 1} de ListenBrainz sin respuesta ({e})")
            continue
        hechos += len(mbids_pedir[j:j + lote])
        with candado:
            for x in datos:
                if x.get("artist_mbid"):
                    fama["lb"][x["artist_mbid"]] = x.get("total_user_count") or 0
                    fama["lb_fecha"][x["artist_mbid"]] = hoy.isoformat()
    if plazo:
        plazo.pendientes = len(mbids_pedir) - hechos
    print(f"fama: {sum(1 for m in mbids if fama['lb'].get(m))} artistas con oyentes en ListenBrainz (de {len(mbids)}; {len(mbids_pedir)} pedidos)")
    return None


def enlazar_deezer(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock) -> list[int]:
    """Los artistas sin enlace con Deezer (sus discos no están allí: conciertos, reediciones) salían sin foto ni seguidores: 1.883 el 22-dic,
    Queen y Metallica entre ellos. Su número se pide a Wikidata, en lotes, y se guarda en `fama["dz_mb"]` {mbid: {id?, f}}. Devuelve los números."""
    hoy, dias, lote = dt.date.today(), int(cfg.get("refrescar_enlace_dias", 180)), int(cfg.get("lote_enlace", 400))
    con, todos_ = set(), []
    for d in discos:
        m = principal(d)
        if m:
            todos_.append(m)
            if fama["dz_disco"].get(str((d.get("deezer") or {}).get("id"))):
                con.add(m)
    enlaces = fama.setdefault("dz_mb", {})
    sin = [m for m in dict.fromkeys(todos_) if m not in con]
    pedir = [m for m in sin if caducado((enlaces.get(m) or {}).get("f"), dias, m, hoy, 60)]
    for j in range(0, len(pedir), lote):
        try:
            r = W.deezer_por_mbid(nav, pedir[j:j + lote])
        except (Bloqueado, Prohibido) as e:              # regla del usuario: parar y avisar; Deezer sigue con lo que ya sabe
            print(f"  ⚠ Wikidata bloquea: {e}. Se para y se avisa.")
            break
        except ConnectionError as e:
            print(f"  fama Deezer: Wikidata sin respuesta ({e}); se pide en la próxima ejecución")
            break
        if r is None:
            print(f"  fama Deezer: falló la consulta a Wikidata de {len(pedir[j:j + lote])} artistas; se repite en la próxima ejecución")
            continue
        with candado:
            for m in pedir[j:j + lote]:
                enlaces[m] = {"f": hoy.isoformat(), **({"id": r[m]} if m in r else {})}
    ids = [enlaces[m]["id"] for m in sin if (enlaces.get(m) or {}).get("id")]
    if sin:
        print(f"fama: {len(ids)} de {len(sin)} artistas sin disco en Deezer, enlazados por Wikidata")
    return ids


def foto_deezer(info: dict) -> str:
    """El identificador de la foto en el servidor de imágenes de Deezer ('' = no tiene): la web la pide directamente (medido el 22-dic: 0,2 s en vez
    de 1 s pasando por api.deezer.com, que contesta con otra dirección). Es un enlace, no una copia: sus condiciones no dejan copiarla."""
    m = re.search(r"/artist/([0-9a-f]{32})/", info.get("picture_big") or "")
    return m[1] if m else ""


def _fama_dz(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock, p: str, plazo: Plazo | None = None) -> str | None:
    """Deezer: el número del artista sale de las canciones del disco (ya guardadas) y sus seguidores, de su ficha."""
    hoy = dt.date.today()
    refrescar, maximo = int(cfg.get("refrescar_dias", 90)), int(cfg.get("max_consultas_deezer", 4000))
    consultas, cortado = 0, False
    enlazados = enlazar_deezer(cfg, discos, nav, fama, candado) if cfg.get("enlazar_wikidata", True) else []
    for i, d in enumerate([*discos, *({"_dz": a} for a in dict.fromkeys(enlazados))]):
        if agotado(plazo):
            cortado = True
            print("  fama Deezer: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        alb = (d.get("deezer") or {}).get("id")
        if not alb and not d.get("_dz"):
            continue
        k = str(alb)
        if alb and k not in fama["dz_disco"]:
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
        aid = d.get("_dz") or fama["dz_disco"].get(k)
        if not aid:
            continue
        e = fama["dz"].get(str(aid)) or {}
        if e.get("fecha") and "foto" in e and (hoy - dt.date.fromisoformat(e["fecha"])).days <= refrescar:
            continue
        if consultas >= maximo:
            cortado = True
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
                fama["dz"][str(aid)] = {"fans": info["nb_fan"], "foto": foto_deezer(info), "fecha": hoy.isoformat()}
        if consultas % 200 == 0:
            _guardar_fama(p, fama, candado)
            print(f"  fama: {i}/{len(discos)} discos · {consultas} consultas a Deezer", flush=True)
    print(f"fama: {len(fama['dz'])} artistas con seguidores en Deezer · {consultas} consultas")
    if plazo:
        plazo.pendientes = 1 if cortado else 0
    return None


def fama_artistas(config: dict, discos: list[dict], nav: Navegador) -> dict:
    """Oyentes de cada artista en ListenBrainz y seguidores en Deezer → data/fama_artistas.json
    {lb: {mbid: oyentes}, dz: {id_deezer: {fans, foto, fecha}}, dz_disco: {id_album_deezer: id_artista_deezer}}.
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


def _escuchas_de_canciones(pop_cfg: dict, R: dict, rgs: list[str], nav: Navegador, pop: dict, est: dict, plazo: Plazo | None) -> str | None:
    """N9.672: las escuchas de cada canción («la más escuchada» de la ficha y el orden del buscador), que antes eran el puesto de Deezer. Lo que no dé
    tiempo sigue otro día. Devuelve el motivo si la web bloquea."""
    from . import popularidad as P
    from .detalles_mb import Detalles
    copia = Detalles.abrir(ruta(R["indice_detalles_mb"]) if R.get("indice_detalles_mb") else None)
    if not copia:
        print("  escuchas por canción: sin la copia de MusicBrainz no se sabe qué canciones preguntar; se dejan las que había")
        return None
    url, con, discos = pop_cfg.get("url_canciones", "https://api.listenbrainz.org/1/popularity/recording"), 0, 0
    for lote in P.lotes_de_canciones(pop, est, rgs, copia.grabaciones, int(pop_cfg.get("lote_canciones", 1000))):
        if agotado(plazo):
            print("  escuchas por canción: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        try:
            datos = _json_lb(nav, url, {"recording_mbids": list(dict.fromkeys(i for ids in lote.values() for i in ids if i))})
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            return str(e)
        except ConnectionError as e:
            print(f"  escuchas por canción: un lote sin respuesta ({e})")
            continue
        con += P.registrar_canciones(pop, est, lote, datos)
        discos += len(lote)
    print(f"  escuchas por canción: {con} discos con dato de {discos} preguntados")
    return None


def _popularidad(cfg: dict, R: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None) -> str | None:
    """Popularidad (ListenBrainz): oyentes y escuchas de cada disco, en lotes. Devuelve el motivo si la web bloquea."""
    pop_cfg = cfg.get("popularidad") or {}
    if not pop_cfg.get("activo", True):
        return None
    from . import popularidad as P
    p_pop = ruta(R.get("popularidad", "data/popularidad.json"))
    p_est = ruta(R.get("popularidad_estado", "data/popularidad_estado.json"))
    pop, est = _leer_json(p_pop, {}), _leer_json(p_est, {})
    registrar_guardado(p_est, est)
    registrar_guardado(p_pop, pop)
    hoy = dt.date.today()
    rgs = [d["mbid"] for d in discos if d.get("mbid")]
    # N9.103-5.11: los que ya traían oyentes antes de existir el estado se anotan hoy repartidos (no se vuelven a pedir todos a la vez)
    for m in pop:
        est.setdefault(m, {"f": fecha_repartida(m, int(pop_cfg.get("refrescar_dias", 30)), hoy), "r": P.DATO})
    pend = [m for m in dict.fromkeys(rgs) if P.toca_preguntar(est, m, hoy, int(pop_cfg.get("refrescar_dias", 30)),
                                                              int(pop_cfg.get("sin_dato_dias", 90)), int(pop_cfg.get("reparto_caducidad_dias", 30)))]
    lote = int(pop_cfg.get("lote", 100))
    url = pop_cfg.get("url", "https://api.listenbrainz.org/1/popularity/release-group")
    ok, bloq, preguntados = 0, None, 0
    for j in range(0, len(pend), lote):
        if agotado(plazo):
            print("  popularidad: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        try:
            datos = _json_lb(nav, url, {"release_group_mbids": pend[j:j + lote]})
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            bloq = str(e)
            break
        except ConnectionError as e:             # no es imprescindible: se avisa y se sigue con el resto
            print(f"  popularidad: lote {j // lote + 1} sin respuesta ({e})")
            continue
        ok += P.registrar_lote(pop, est, pend[j:j + lote], datos, hoy)[0]
        preguntados += len(pend[j:j + lote])
        cada = int(pop_cfg.get("guardar_cada_lotes", 10))
        if cada and (j // lote + 1) % cada == 0:        # N9.301: el punto de control periódico sube lo que haya en disco
            guardar_json(p_est, est, ensure_ascii=False, indent=0, sort_keys=True)
            guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    guardar_json(p_est, est, ensure_ascii=False, indent=0, sort_keys=True)
    guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    if not bloq and preguntados == len(pend):
        bloq = _escuchas_de_canciones(pop_cfg, R, rgs, nav, pop, est, plazo)
        guardar_json(p_est, est, ensure_ascii=False, indent=0, sort_keys=True)
        guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:
        plazo.pendientes = len(pend) - preguntados
    print(f"popularidad: {len(pop)} discos con oyentes en ListenBrainz (de {len(rgs)} con identificador; {len(pend)} preguntados ahora, {ok} con dato)")
    return bloq
