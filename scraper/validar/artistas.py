"""Fichas de artista: origen, discografía, popularidad y calidad."""
from __future__ import annotations

import os

from ..config import ruta
from .comun import R, _leer, _publicados, _yaml, comprobacion


def _artistas_publicados(c):
    """(MBID del artista principal de cada disco publicado, datos de data/artistas.json)."""
    discos = c.discos["discos"] if isinstance(c.discos, dict) else c.discos
    mbids = [(d.get("mbid_artistas") or [None])[0] for d in discos]
    return [m for m in mbids if m], _leer(c.config["rutas"].get("artistas", "data/artistas.json"), {}) or {}


@comprobacion
def origen_artistas(c):
    """J4: de los discos cuyo artista está en MusicBrainz, cuántos tienen su país de origen (scraper/artistas.py)."""
    mbids, arts = _artistas_publicados(c)
    if not arts:
        return R("sin_datos", detalle="aún no se ha ejecutado la fase artistas")
    con = sum(1 for m in mbids if ((arts.get(m) or {}).get("origen") or {}).get("pais"))
    pct = round(100 * con / len(mbids), 1) if mbids else 0
    minimo = float((c.config.get("validacion") or {}).get("origen_min_pct", 80))
    return R("ok" if pct >= minimo else "fallo", pct, f"% de discos (con artista en MusicBrainz) con el país del artista (mínimo {minimo:g} %)")


@comprobacion
def discografia_artistas(c):
    """J6: artistas publicados (con identificador de MusicBrainz) que tienen su discografía."""
    mbids, arts = _artistas_publicados(c)
    if not arts:
        return R("sin_datos", detalle="aún no se ha ejecutado la fase artistas")
    unicos = set(mbids)
    con = sum(1 for m in unicos if "fecha_discografia" in (arts.get(m) or {}))
    pct = round(100 * con / len(unicos), 1) if unicos else 0
    minimo = float((c.config.get("validacion") or {}).get("discografia_min_pct", 80))
    return R("ok" if pct >= minimo else "fallo", pct, f"% de artistas con su discografía consultada en MusicBrainz (mínimo {minimo:g} %)")


@comprobacion
def fama_cobertura(c):
    """R42: cada disco publicado tiene alguna medida de lo conocido que es (seguidores del artista en Deezer, oyentes
    en ListenBrainz o reseñas) para ponerlo en su sitio; sin ninguna, quedaría al final aunque fuera famoso."""
    from ..web import senales_fama
    fama_art = _leer(c.rutas.get("fama_artistas", "data/fama_artistas.json"), None)
    if not fama_art:
        return R("sin_datos", detalle="aún no hay data/fama_artistas.json (fase artistas)")
    pop = _leer(c.rutas.get("popularidad", "data/popularidad.json"), {})
    pub = _publicados(c)
    sin = [d for d in pub if not any(v for k, v in senales_fama(d, fama_art, pop).items() if k != "wikipedia")]
    pct = round(100 * (len(pub) - len(sin)) / len(pub), 1) if pub else None
    if pct is None:
        return R("sin_datos")
    minimo = float(c.umb.get("fama_min_pct", 95))
    return R("ok" if pct >= minimo else "fallo", pct, f"{len(pub) - len(sin)} de {len(pub)} discos con alguna medida de fama (mínimo {minimo} %)",
             [f"{d['artista']} – {d['titulo']}" for d in sin])


@comprobacion
def calidad_artistas(c):
    """N9.103-5.2 / 5.5 / 5.7 / 5.14 / N9.92: calidad de los datos de artista, por campo. Falla si (a) faltan parecidos_artistas, el índice
    de artistas o las biografías tras la carga; (b) un campo (ficha, discografía, biografía) supera su caducidad en más del
    `artistas_caducado_max_pct` % (10); (c) hay artistas con exactamente 100 filas de discografía sin marca `truncada`. Avisa si una sola
    semana concentra más del `artistas_semana_max_pct` % (15) de las próximas caducidades, o si los discos sin artista pasan de
    `artistas_sin_mbid_max_pct` % (18, N9.92)."""
    from .. import artistas_ficha
    r = c.rutas
    cache = _leer(r.get("cache_artistas", "data/cache/artistas.json"), None)
    if cache is None:
        return R("sin_datos", detalle="aún no hay data/cache/artistas.json (fase artistas)")
    cfg = (c.config.get("artistas") or {})
    fallos, avisos, valor = [], [], {}
    for clave, defecto in (("parecidos_artistas", "data/parecidos_artistas.json"), ("indice_artistas", "data/artistas_indice.json"),
                           ("cache_bio_artistas", "data/cache/bio_artistas.json")):
        if not os.path.exists(ruta(r.get(clave, defecto))):
            fallos.append(f"falta {r.get(clave, defecto)} (la carga de artistas debe producirlo)")
    maxc, maxs = float(c.umb.get("artistas_caducado_max_pct", 10)), float(c.umb.get("artistas_semana_max_pct", 15))
    bios = _leer(r.get("cache_bio_artistas", "data/cache/bio_artistas.json"), {}) or {}
    parec = _leer(r.get("parecidos_artistas", "data/parecidos_artistas.json"), {}) or {}
    campos = {   # campo: ({clave: fecha}, días de vida, reparto)
        "ficha": ({m: e.get("fecha_ficha") for m, e in cache.items() if e.get("origen") is not None},
                  int(cfg.get("refrescar_ficha_dias", 180)), int(cfg.get("reparto_ficha_dias", 90))),
        "discografia": ({m: e.get("fecha_discografia") for m, e in cache.items() if e.get("discografia") is not None},
                        int(cfg.get("refrescar_discografia_dias", 60)), int(cfg.get("reparto_caducidad_dias", 60))),
        "biografia": ({q: e.get("f") for q, e in bios.items() if e.get("t")},
                      int((cfg.get("biografia") or {}).get("refrescar_dias", 180)), int((cfg.get("biografia") or {}).get("reparto_caducidad_dias", 60))),
        "parecidos": ({m: e.get("f") for m, e in parec.items()}, int((cfg.get("parecidos") or {}).get("refrescar_dias", 90)), int((cfg.get("parecidos") or {}).get("reparto_caducidad_dias", 60))),
    }
    for nombre, (fechas, dias, reparto) in campos.items():
        con_fecha = {k: f for k, f in fechas.items() if f}
        if not con_fecha:
            continue
        _, vencidas, _ = artistas_ficha.caducidades_por_semana(con_fecha, dias, reparto, c.hoy)
        pct = round(100 * vencidas / len(con_fecha), 1)
        valor[nombre] = {"con_fecha": len(con_fecha), "sin_fecha": len(fechas) - len(con_fecha), "caducados_pct": pct}
        if pct > maxc:
            fallos.append(f"{nombre}: {pct} % caducado (máximo {maxc:g} %)")
        semana = artistas_ficha.max_pct_semana(con_fecha, dias, reparto, c.hoy)
        valor[nombre]["max_semana_pct"] = semana
        if len(con_fecha) >= 100 and semana > maxs:
            avisos.append(f"{nombre}: {semana} % de las caducidades en una semana (máximo {maxs:g} %)")
    cortadas = [m for m, e in cache.items() if len(e.get("discografia") or []) == 100 and not e.get("truncada") and (e.get("rg_leidos") or 0) < (e.get("rg_total") or 101)]      # leídas todas (The Monkees, 119 de 119), 100 es casualidad
    if cortadas:
        fallos.append(f"{len(cortadas)} artistas con exactamente 100 filas de discografía sin marca truncada")
    sin_total = sum(1 for e in cache.values() if e.get("fecha_discografia") and "rg_total" not in e)
    valor["discografias_sin_total"] = sin_total          # N9.539: leídas con una sola página, sin saber cuántos discos hay
    if sin_total > len(cache) * float(c.umb.get("discografias_sin_total_max_pct", 5)) / 100:
        avisos.append(f"{sin_total} discografías leídas con una sola página: no consta si están enteras (N9.538)")
    discos = c.discos["discos"] if isinstance(c.discos, dict) else c.discos
    if discos:
        sin = sum(1 for d in discos if not (d.get("mbid_artistas") or []))
        pct_sin = round(100 * sin / len(discos), 1)
        valor["discos_sin_artista_pct"] = pct_sin
        tope = float(c.umb.get("artistas_sin_mbid_max_pct", 18))
        if pct_sin > tope:
            avisos.append(f"{pct_sin} % de los discos sin artista identificado (máximo {tope:g} %)")
    estado = "fallo" if fallos else ("aviso" if avisos else "ok")
    return R(estado, valor, "calidad por campo de los datos de artista (ficha, discografía, biografía, parecidos)", fallos + avisos)


@comprobacion
def discografias_vacias(c):
    """N9.690: si MusicBrainz tiene un disco del artista, su discografía no puede estar a cero (120 el 27-dic, Kesha entre ellos)."""
    cache = _leer(c.rutas.get("artistas", "data/artistas.json"), {})
    con_disco = {d["mbid_artistas"][0] for d in _publicados(c) if d.get("mbid") and d.get("mbid_artistas")}
    if not cache or not con_disco:
        return R("sin_datos", detalle="aún no se ha ejecutado la fase artistas")
    vacias = sorted(str(e.get("nombre")) for m in con_disco if (e := cache.get(m) or {}).get("fecha_discografia") and not e.get("rg_total"))
    pct, tope = round(100 * len(vacias) / len(con_disco), 2), float(c.umb.get("discografias_vacias_max_pct", 0.2))
    return R("ok" if pct <= tope else "fallo", pct, f"{len(vacias)} de {len(con_disco)} artistas con un disco en MusicBrainz tienen la discografía a cero (máximo {tope:g} %)", vacias)


@comprobacion
def aportacion_fuentes_artistas(c):
    """N9.103-5.12/J6: cada fuente de artistas (MusicBrainz, ListenBrainz, Deezer, Wikidata, TheAudioDB) enseña su aportación y su tasa de
    aciertos (`scraper/artistas_metricas.py`, también en `docs/estado.md`). Avisa (`aviso_aportacion`) si una no ha consultado nada, no
    acierta nunca o acierta menos de `artistas_fuente_tasa_min_pct` % (5), o dio más de la mitad de errores en la última carga."""
    from ..artistas_metricas import cargar_aportacion
    f = cargar_aportacion(_leer, c.rutas, float(c.umb.get("artistas_fuente_tasa_min_pct", 5)))
    if f is None:
        return R("sin_datos", detalle="aún no hay data/cache/artistas.json (fase artistas)")
    avisos = [f"{x['nombre']}: {x['aviso_aportacion']}" for x in f.values() if x["aviso_aportacion"]]
    valor = {k: {"consultas": x["consultas"], "aciertos": x["aciertos"], "tasa_pct": x["tasa_pct"]} for k, x in f.items()}
    return R("aviso" if avisos else "ok", valor, "aportación y acierto de cada fuente de artistas", avisos)


@comprobacion
def fichas_sellos(c):
    """N9.644: los sellos con más discos tienen algo que contar en su página (país, años, web, dueño, texto o logotipo) y ningún logotipo copiado falta del disco."""
    from ..sellos import claves_de
    from ..web.sellos import clave_sello, finales_de
    info = _leer(c.rutas.get("sellos_info", "data/sellos_info.json"), None)
    if not info:
        return R("sin_datos", detalle="aún no hay data/sellos_info.json (fase sellos)")
    cfg = _yaml("data/sellos.yaml", {})
    (suyos, _), fin = claves_de(c.discos, cfg), finales_de(cfg)
    grandes = sorted(suyos, key=lambda k: (-len(suyos[k]), k))[:int(c.umb.get("sellos_grandes", 300))]
    sin = [k for k in grandes if not any((info.get(clave_sello(k, fin)) or {}).get(x) for x in ("pais", "desde", "web", "dueno", "texto", "logo"))]
    faltan = [u for x in info.values() if (u := (x.get("logo") or {}).get("u", "")).startswith("img/") and not os.path.exists(ruta(os.path.join("site", u)))]
    pct, minimo = round(100 * (len(grandes) - len(sin)) / len(grandes), 1) if grandes else 0, float(c.umb.get("sellos_ficha_min_pct", 80))
    return R("fallo" if faltan or pct < minimo else "ok", pct, f"{len(grandes) - len(sin)} de los {len(grandes)} sellos con más discos con datos propios (mínimo {minimo:g} %); "
             f"{len(faltan)} logotipos apuntados sin su copia", faltan + sin)
