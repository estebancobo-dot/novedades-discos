"""Discos nuevos sacados de los titulares de las revistas (N9.657d): los que reseñan y nadie nos había traído. Sin una sola petición: los titulares ya los guarda
scraper/busqueda_inversa.py en la fase `titulares`, justo antes, y se buscan en el índice semanal de MusicBrainz (scraper/volcado_mb.py), que dice si es un álbum, de quién y de cuándo.
Solo vale el titular que es artista y disco enteros y nada más (`palabras_de_resena`), en una sección de críticas y de un único disco. Lo que sale pasa por las mismas
reglas de idioma, género y tipo que cualquier otra fuente."""
from __future__ import annotations

import datetime as dt
import json
import os
from collections import Counter

from . import candidatos_io
from .busqueda_inversa import casar_indice, revistas
from .config import ruta
from .lectores import Item, ResultadoFuente
from .radar import _filas_del_indice, _indice_para_radar
from .util import normalizar
from .volcado_mb import nombre_credito


def leer_titulares(nav, cfg, hoy, desde=None, config=None) -> ResultadoFuente:
    """Mira siempre todos los años de la web (`ventana.anios_completos`), no solo las últimas semanas: no cuesta peticiones. `dias_atras` lo acorta (prueba de humo)."""
    res, bi = ResultadoFuente(cfg["id"]), config["busqueda_inversa"]
    sobran = set(bi["palabras_de_resena"])
    clave = lambda t: " ".join(sorted(w for w in normalizar(t).split() if w not in sobran))       # sin orden: «Unatoned by Machine Head»; el orden lo mira casar_indice
    anios = [int(a) for a in config["ventana"].get("anios_completos") or []]
    lo = hoy - dt.timedelta(days=int(cfg["dias_atras"])) if cfg.get("dias_atras") else dt.date(min(anios, default=hoy.year), 1, 1)
    por_revista = {}
    for f in revistas(bi):
        p = os.path.join(ruta(bi["carpeta"]), f"{f['id']}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as h:
                por_revista[f["id"]] = (f, [x for x in json.load(h).get("posts") or [] if x.get("titular")])
    res.leidas = sum(len(posts) for _, posts in por_revista.values())
    if not res.leidas:
        res.detalle = "sin titulares guardados todavía: los baja la fase titulares"
        return res
    ind, _ = _indice_para_radar({"desde_indice": True}, config, lo)
    if ind is None:
        raise ConnectionError("falta el índice de MusicBrainz (volcados.yml): sin él no se sabe qué titulares son discos")
    buscadas, albumes = {clave(x["titular"]) for _, posts in por_revista.values() for x in posts}, {}
    for r in _filas_del_indice(ind, lo, hoy + dt.timedelta(days=int(cfg.get("dias_adelante", 180))), {"Album"}):
        k = clave(f"{nombre_credito(r)} {r.get('title') or ''}")
        if k in buscadas and not r.get("secondary-types"):
            albumes.setdefault(k, []).append(r)
    # los que ya trae otra fuente no ganan nada: aquí solo los que faltan (y los que en su día trajo esta, para que no desaparezcan en una carga desde cero)
    ya = {d.get("mbid") for d in candidatos_io.leer(ruta(config["rutas"]["discos"]), []) if {x["id"] for x in d.get("fuentes") or []} - {cfg["id"]}}
    unicos = [{"id": r["id"], "artista": nombre_credito(r), "titulo": r["title"], "fecha": r["first-release-date"], "fecha_exacta": len(r["first-release-date"]) == 10,
               "generos": [*(r.get("genres") or []), *(r.get("tags") or [])]}
              for k, filas in albumes.items() if len({normalizar(nombre_credito(r)) + str([(c.get("artist") or {}).get("id") for c in r["artist-credit"]]) for r in filas}) == 1
              for r in filas[:1] if r["id"] not in ya]
    hallados: dict[str, list[str]] = {}
    for i, (f, posts) in por_revista.items():
        por_direccion = bool(f.get("mapa") or f.get("lista"))
        for d in casar_indice(posts, unicos, bi.get("no_es_resena"), f.get("es_resena_blanca", bi.get("es_resena_blanca")), int(bi["coincide_titulo_min_letras"]),
                              int(bi["coincide_fecha_tolerancia_dias"]), {} if por_direccion else {**(bi.get("secciones") or {}), **(f.get("secciones") or {})}, sobran):
            hallados.setdefault(d, []).append(i)
    for d in unicos:
        if d["id"] in hallados:
            res.items.append(Item(fuente=cfg["id"], artista=d["artista"], titulo=d["titulo"], fecha=dt.date.fromisoformat(d["fecha"]) if d["fecha_exacta"] else None,
                                  tipo="Album", url=f"https://musicbrainz.org/release-group/{d['id']}", genero=", ".join(dict.fromkeys(d["generos"])) or None, mbid=d["id"]))
    por = Counter(i for ids in hallados.values() for i in ids).most_common(6)
    res.detalle = f"{res.leidas} titulares de {len(por_revista)} revistas; {len(res.items)} discos que nadie más trae: " + ", ".join(f"{i} {n}" for i, n in por)
    return res
