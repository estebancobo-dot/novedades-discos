"""Biografía de cada artista: de su número de Wikidata a la entrada de Wikipedia en inglés, por lotes y con la API oficial (N9.559)."""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.parse
from .config import ruta
from .artistas_estado import Plazo, agotado
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from . import wikidata_artistas as W
from .punto_control import registrar_guardado     # N9.301: si paran la fase a mitad (SIGTERM), se guarda lo que hay en memoria
from .artistas_ficha import _leer_json, _recortar, caducado


def textos_wikipedia(nav: Navegador, titulos: list[str], cfg: dict, plazo: Plazo | None = None) -> dict[str, dict]:
    """{título: {t: principio del artículo, u: su dirección}} de la Wikipedia en inglés, por la API oficial (`extracts`, 20 títulos por llamada). Un artículo que no
    está o sin texto → {}. Los que no dio tiempo a pedir no salen."""
    api, lote_wp, maximo, res = cfg.get("api_wikipedia", "https://en.wikipedia.org/w/api.php"), min(20, int(cfg.get("lote_wikipedia", 20))), int(cfg.get("caracteres", 600)), {}
    for j in range(0, len(titulos), lote_wp):
        if agotado(plazo):
            break
        lote = titulos[j:j + lote_wp]
        url = (f"{api}?action=query&prop=extracts&exintro=1&explaintext=1&exlimit=max&redirects=1&format=json&formatversion=2"
               f"&maxlag=5&titles={'|'.join(urllib.parse.quote(t) for t in lote)}")
        pag = nav.get(url, usar_cache=True, acepta="application/json")
        consulta = (json.loads(pag.texto) if pag.estado == 200 else {}).get("query") or {}
        redir = {x["from"]: x["to"] for x in (consulta.get("normalized") or []) + (consulta.get("redirects") or []) if x.get("from")}
        paginas = {x.get("title"): x for x in consulta.get("pages") or []}
        for t in lote:
            destino = t
            for _ in range(3):
                destino = redir.get(destino, destino)
            pg = paginas.get(destino) or {}
            texto = _recortar(pg.get("extract") or "", maximo) if not pg.get("missing") else ""
            res[t] = {"t": texto, "u": "https://en.wikipedia.org/wiki/" + urllib.parse.quote((pg.get("title") or t).replace(" ", "_"))} if texto else {}
    return res


def biografias(config: dict, cache_artistas: dict, nav: Navegador, plazo: Plazo | None = None) -> str | None:
    """N9.40/N9.100: biografía corta de cada artista con ficha de Wikidata → data/cache/bio_artistas.json
    {Qxxx: {t: texto, u: url de Wikipedia, f: fecha}} (u/t ausentes = no hay artículo; se reintenta a `reintento_dias`).
    Solo la API oficial por lotes (Wikidata `wbgetentities`, 50 ids; Wikipedia `extracts`, 20 títulos), sin leer HTML.
    Como mucho `maximo` artistas por ejecución (los más escuchados primero). Devuelve el motivo si la web bloquea."""
    cfg = (config.get("artistas") or {}).get("biografia") or {}
    if not cfg.get("activo", True):
        return None
    p = ruta(config["rutas"].get("cache_bio_artistas", "data/cache/bio_artistas.json"))
    cache = _leer_json(p, {})
    registrar_guardado(p, cache)
    hoy = dt.date.today()
    refrescar, reintento = int(cfg.get("refrescar_dias", 180)), int(cfg.get("reintento_dias", 30))
    reparto = int(cfg.get("reparto_caducidad_dias", 30))
    lb = _leer_json(ruta(config["rutas"].get("fama_artistas", "data/fama_artistas.json")), {}).get("lb") or {}
    fama: dict[str, int] = {}                           # N9.538: los más escuchados primero; por número de Wikidata, U2 y Madonna se quedaban siempre sin hacer
    for m, v in cache_artistas.items():
        if (q := (v.get("origen") or {}).get("wikidata") or "").startswith("Q"):
            fama[q] = max(fama.get(q, 0), lb.get(m) or 0)
    qs = sorted(fama, key=lambda q: (-fama[q], q))
    def toca(q):
        e = cache.get(q)
        return not e or caducado(e.get("f"), refrescar if e.get("t") else reintento, q, hoy, reparto)
    por_hacer = [q for q in qs if toca(q)]
    pendientes = por_hacer[:int(cfg.get("maximo", 2000))]
    if plazo:
        plazo.pendientes = 0
    if not pendientes:
        if plazo:
            plazo.pendientes = 0
        if not os.path.exists(p):                       # N9.103-5.2: el fichero existe tras la carga aunque no haya nada que pedir
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            guardar_json(p, cache, ensure_ascii=False, indent=0, sort_keys=True)
        return None
    api_wd, lote_wd, bloqueo = cfg.get("api_wikidata", "https://www.wikidata.org/w/api.php"), min(50, int(cfg.get("lote_wikidata", 50))), None
    titulos: dict[str, str] = {}
    sp = cfg.get("sparql") or {}                        # N9.314: títulos de Wikipedia por SPARQL en lotes (cientos de Q por consulta)
    lote_sp = max(int(sp.get("lote", 300)), 1) if sp.get("activo", False) else 0
    try:
        j = 0
        while j < len(pendientes):
            if agotado(plazo):
                print("  biografías: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
                break
            lote = pendientes[j:j + (lote_sp or lote_wd)]
            j += len(lote)
            filas = None
            if lote_sp:
                try:
                    filas = W.traer_lote(nav, lote, sp.get("url") or W.URL_SPARQL)
                except ConnectionError as e:
                    print(f"  biografías: SPARQL sin respuesta ({e}); se usa la API por lotes de {lote_wd}")
                if filas is None:
                    print(f"  biografías: la consulta SPARQL de {len(lote)} falló; se usa la API por lotes de {lote_wd}")
            if filas is not None:
                for q in lote:
                    t = (filas.get(q) or {}).get("enwiki")
                    if t:
                        titulos[q] = t
                    else:
                        cache[q] = {"f": hoy.isoformat()}             # sin artículo en inglés (o sin entidad): no se repite hasta `reintento_dias`
                continue
            for k in range(0, len(lote), lote_wd):
                sub = lote[k:k + lote_wd]
                pag = nav.get(f"{api_wd}?action=wbgetentities&ids={'|'.join(sub)}&props=sitelinks&sitefilter=enwiki&format=json&maxlag=5", usar_cache=True, acepta="application/json")
                ents = (json.loads(pag.texto) if pag.estado == 200 else {}).get("entities") or {}
                for q in sub:
                    t = ((ents.get(q) or {}).get("sitelinks") or {}).get("enwiki", {}).get("title")
                    if t:
                        titulos[q] = t
                    elif q in ents:
                        cache[q] = {"f": hoy.isoformat()}                 # sin artículo en inglés: no se repite hasta `reintento_dias`
        por_titulo: dict[str, list[str]] = {}
        for q, t in titulos.items():
            por_titulo.setdefault(t, []).append(q)
        nombres = sorted(por_titulo)
        for j in range(0, len(nombres), 20):                       # por tandas: si se corta a mitad, lo ya leído queda guardado
            for t, x in textos_wikipedia(nav, nombres[j:j + 20], cfg, plazo).items():
                for q in por_titulo[t]:
                    cache[q] = {**x, "f": hoy.isoformat()}
    except (Bloqueado, Prohibido) as e:      # parar y avisar
        print(f"  ⚠ Wikidata/Wikipedia bloquea: {e}. Se para y se avisa.")
        bloqueo = str(e)
    except (ConnectionError, ValueError) as e:
        print(f"  biografías: corte ({e}); lo hecho se guarda y la siguiente sigue")
    guardar_json(p, cache, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:
        plazo.pendientes = len(por_hacer) - sum(1 for q in pendientes if (cache.get(q) or {}).get("f") == hoy.isoformat())
    print(f"biografías: {sum(1 for e in cache.values() if e.get('t'))} con texto · {len(pendientes)} pedidas ahora")
    return bloqueo
