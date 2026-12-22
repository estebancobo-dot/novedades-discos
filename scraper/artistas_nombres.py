"""Artistas que llegan sin identificador de MusicBrainz: se buscan por su nombre y, si hay varios, decide su discografía (N9.559)."""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.parse
from collections import Counter
from .config import ruta
from .artistas_estado import Plazo, agotado
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .punto_control import registrar_guardado     # N9.301: si paran la fase a mitad (SIGTERM), se guarda lo que hay en memoria
from .artistas_ficha import _clave_nombre, _leer_json, caducado, principal

API_MB = "https://musicbrainz.org/ws/2/"


# ---------------------------------------------------------------- N9.103-5.10: artistas sin MBID, por búsqueda con umbral
def elegir_por_busqueda(resultados: list[dict], nombre: str, umbral_nombre: float = 0.92, score_min: int = 95, margen: int = 10) -> dict | None:
    """Elige el artista de una búsqueda de MusicBrainz o ninguno (nunca se adivina). Vale un resultado si su nombre se parece al
    buscado (≥ `umbral_nombre`) y MusicBrainz le da ≥ `score_min`. Con dos candidatos válidos distintos (homónimos) solo si el mejor
    saca `margen` puntos al segundo; si no, es ambiguo y no se elige. → {m, nombre, score, confianza} o None."""
    from .util import similitud
    validos = []
    for a in resultados or []:
        sim = similitud(a.get("name"), nombre)
        try:
            score = int(a.get("score") or 0)
        except (TypeError, ValueError):
            score = 0
        if a.get("id") and sim >= umbral_nombre and score >= score_min:
            validos.append((score, sim, a))
    if not validos:
        return None
    validos.sort(key=lambda x: (-x[0], -x[1]))
    mejor = validos[0]
    if len(validos) > 1 and mejor[0] - validos[1][0] < margen:
        return None                                      # homónimos: no se mezcla
    return {"m": mejor[2]["id"], "nombre": mejor[2].get("name"), "score": mejor[0], "confianza": round(mejor[0] / 100 * mejor[1], 3)}


def nombres_sin_mbid(discos: list[dict]) -> Counter:
    """Nombre (tal como sale en el disco) → nº de discos, solo de discos SIN ningún artista identificado."""
    return Counter(d["artista"] for d in discos if d.get("artista") and not (d.get("mbid_artistas") or []))


def aplicar_resueltos(discos: list[dict], busqueda: dict) -> int:
    """Pone `mbid_artistas` en los discos sin él cuyo nombre se resolvió por búsqueda (en memoria; no toca discos.json). → nº de discos."""
    n = 0
    for d in discos:
        if d.get("mbid_artistas") or not d.get("artista"):
            continue
        r = busqueda.get(_clave_nombre(d["artista"]))
        if r and r.get("m"):
            d["mbid_artistas"] = [r["m"]]
            n += 1
    return n


def resolver_nombres(config: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None, ind=None) -> tuple[dict, str | None]:
    """Resuelve los nombres sin MBID → data/cache/artistas_busqueda.json. Primero con el índice del volcado (`ind`), sin preguntar: si un solo artista de todo
    MusicBrainz se llama así, es ese (22-dic: 2.338 de 2.343 aciertos con artistas conocidos, y las mismas 95 que dio la búsqueda); si no hay ninguno, no está.
    Los homónimos y los nombres que el índice no buscó van por búsqueda (artist/?query=, ≤ 1/s).
    {clave: {n, m|None, score, confianza, f}}. Solo `maximo` por ejecución (los de más discos primero); un «ninguno» se repite a
    los `reintento_dias`. Devuelve (los resueltos {clave: {m, confianza}}, motivo si la web bloquea)."""
    cfg = (config.get("artistas") or {}).get("resolver_nombres") or {}
    p = ruta(config["rutas"].get("cache_artistas_busqueda", "data/cache/artistas_busqueda.json"))
    cache = _leer_json(p, {})
    registrar_guardado(p, cache)
    bloqueo = None
    if cfg.get("activo", True):
        hoy = dt.date.today()
        reint, refresco = int(cfg.get("reintento_dias", 90)), int(cfg.get("refrescar_dias", 365))
        por_clave: dict[str, tuple[str, int]] = {}
        for nombre, n in nombres_sin_mbid(discos).items():
            k = _clave_nombre(nombre)
            if k and (k not in por_clave or n > por_clave[k][1]):
                por_clave[k] = (nombre, n)
        hechos, quedan, sin_preguntar = 0, 0, 0
        for k, (nombre, _) in sorted(por_clave.items(), key=lambda x: (-x[1][1], x[0])):
            e = cache.get(k)
            ids = ind.por_nombre(nombre) if ind else None
            if e and not caducado(e.get("f"), refresco if e.get("m") else reint, k, hoy, 30) and (e.get("m") or ids is None or len(ids) != 1):
                continue
            if ids is not None and len(ids) < 2:
                cache[k] = {"n": nombre, "f": hoy.isoformat(), **({"m": ids[0], "confianza": 0.95} if ids else {"m": None})}
                sin_preguntar += 1
                continue
            if hechos >= int(cfg.get("maximo", 300)) or agotado(plazo):
                quedan += 1                       # N9.313: con tope o sin minutos, los que faltan se cuentan y siguen en la próxima ejecución
                continue
            try:
                r = nav.get(f"{API_MB}artist/?fmt=json&limit=5&query=" + urllib.parse.quote(f'artist:"{nombre}"'), usar_cache=True, acepta="application/json")
            except (Bloqueado, Prohibido) as ex:          # regla del usuario: parar y avisar
                bloqueo = str(ex)
                print(f"  ⚠ MusicBrainz bloquea: {ex}. Se para y se avisa.")
                break
            except ConnectionError:
                continue
            hechos += 1
            if r.estado != 200:
                continue
            try:
                lista = json.loads(r.texto).get("artists") or []
            except ValueError:
                continue
            el = elegir_por_busqueda(lista, nombre, float(cfg.get("umbral_nombre", 0.92)), int(cfg.get("score_min", 95)), int(cfg.get("margen", 10)))
            cache[k] = {"n": nombre, "f": hoy.isoformat(), **({"m": el["m"], "score": el["score"], "confianza": el["confianza"]} if el else {"m": None})}
        if plazo:
            plazo.pendientes = quedan
        if hechos or sin_preguntar:
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            guardar_json(p, cache, ensure_ascii=False, indent=0, sort_keys=True)
        print(f"resolver nombres: {sin_preguntar} con el índice del volcado, {hechos} búsquedas · {sum(1 for v in cache.values() if v.get('m'))} nombres resueltos de {len(cache)} buscados")
    return {k: {"m": v["m"], "confianza": v.get("confianza") or 0.0} for k, v in cache.items() if v.get("m")}, bloqueo


# ---------------------------------------------------------------- nombres, índice y salida
def conciliar_nombres(discos: list[dict], cache: dict) -> dict[str, list[str]]:
    """«Pretenders» sin MBID aunque existe «The Pretenders»: mbid → nombres con que aparece en discos sin identificar.
    El nombre se compara sin «The», sin acentos, con «&» = «and» (`util.normalizar`). Con dos artistas posibles no se adivina."""
    from .util import normalizar
    por_nombre: dict[str, set[str]] = {}
    for d in discos:
        if (m := principal(d)) and d.get("artista"):
            por_nombre.setdefault(normalizar(d["artista"]), set()).add(m)
    for m, e in cache.items():
        if e.get("nombre"):
            por_nombre.setdefault(normalizar(e["nombre"]), set()).add(m)
    alias: dict[str, set[str]] = {}
    for d in discos:
        if principal(d) or not d.get("artista"):
            continue
        ms = por_nombre.get(normalizar(d["artista"])) or set()
        if len(ms) == 1:
            alias.setdefault(next(iter(ms)), set()).add(d["artista"])
    return {m: sorted(ns) for m, ns in alias.items()}
