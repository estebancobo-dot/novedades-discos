"""Datos de cada artista publicado (W7): origen (J4: ciudad y país), discografía (J6: álbumes, EP, directos…) de
MusicBrainz y popularidad de cada disco (J5) de ListenBrainz.

- Origen: la ficha del artista en MusicBrainz ("begin-area" y "area"/"country"). Se reutiliza la respuesta que ya
  guardó el enriquecimiento (data/cache/http, sin mirar su edad: el origen no cambia); si no está, se pide.
- Discografía: los "release-groups" del artista (MusicBrainz, 1 petición/s). Se guarda en data/cache/artistas.json
  y se vuelve a pedir pasados `refrescar_discografia_dias`. Como mucho `max_consultas` por ejecución (reanudable:
  la siguiente sigue por donde se quedó).
- Popularidad: oyentes y escuchas de cada disco (ListenBrainz, en lotes; sin clave).

Salidas: data/artistas.json (por MBID) y data/popularidad.json (por MBID del disco). La web las lee (scraper/web.py).
Todo configurable en data/config.yaml → artistas. Sin datos inventados: si no hay MBID o la fuente no lo sabe, no
se pone nada."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.request
from collections import Counter

from .config import RAIZ, cargar_config, ruta
from .http import Bloqueado, Navegador, guardar_json

API_MB = "https://musicbrainz.org/ws/2/"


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
    return {k: v for k, v in {"ciudad": ciudad, "pais": pais, "tipo": info.get("type"), "inicio": anio}.items() if v}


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


def principal(d: dict) -> str | None:
    ids = d.get("mbid_artistas") or []
    return ids[0] if ids else None


def main(argv: list[str] | None = None) -> int:
    config = cargar_config()
    cfg = config.get("artistas") or {}
    if not cfg.get("activo", True):
        print("artistas: desactivado en data/config.yaml")
        return 0
    R = config["rutas"]
    hoy = dt.date.today()
    discos = _leer_json(ruta(R["discos"]), [])
    discos = discos["discos"] if isinstance(discos, dict) else discos
    nav = Navegador(config, RAIZ)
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

    for i, m in enumerate(sorted(mbids, key=lambda x: -mbids[x])):
        e = cache.get(m) or {}
        if "origen" not in e:
            url = f"{API_MB}artist/{m}?inc=genres+tags+url-rels&fmt=json"
            info = _cache_http(nav, url) or pedir(url)
            if info:
                e["nombre"], e["origen"] = info.get("name"), origen(info)
        viejo = not e.get("fecha_discografia") or (hoy - dt.date.fromisoformat(e["fecha_discografia"])).days > refrescar
        if viejo:
            d = pedir(f"{API_MB}release-group?artist={m}&limit=100&fmt=json")
            if d is not None:
                e["discografia"] = discografia(d.get("release-groups") or [], tipos)
                e["fecha_discografia"] = hoy.isoformat()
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

    # ---- popularidad (ListenBrainz): oyentes y escuchas de cada disco
    pop_cfg = cfg.get("popularidad") or {}
    if pop_cfg.get("activo", True) and not bloqueo:
        p_pop = ruta(R.get("popularidad", "data/popularidad.json"))
        pop = _leer_json(p_pop, {})
        rgs = [d["mbid"] for d in discos if d.get("mbid")]
        lote, pausa = int(pop_cfg.get("lote", 100)), float(pop_cfg.get("pausa", 1.5))
        url = pop_cfg.get("url", "https://api.listenbrainz.org/1/popularity/release-group")
        ok = 0
        for j in range(0, len(rgs), lote):
            cuerpo = json.dumps({"release_group_mbids": rgs[j:j + lote]}).encode()
            req = urllib.request.Request(url, data=cuerpo, headers={"Content-Type": "application/json",
                                                                    "User-Agent": config["identificacion"]["user_agent_musicbrainz"]})
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    for x in json.load(r):
                        if x.get("total_user_count"):
                            pop[x["release_group_mbid"]] = {"oyentes": x["total_user_count"], "escuchas": x.get("total_listen_count") or 0}
                            ok += 1
                        else:
                            pop.pop(x["release_group_mbid"], None)
            except Exception as e:          # no es imprescindible: se avisa y se sigue con el resto
                print(f"  popularidad: lote {j // lote + 1} sin respuesta ({e})")
                if "429" in str(e):
                    time.sleep(10)
            time.sleep(pausa)
        guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
        print(f"popularidad: {ok} discos con oyentes en ListenBrainz (de {len(rgs)} con identificador)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
