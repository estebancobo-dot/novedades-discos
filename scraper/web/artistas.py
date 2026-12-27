"""Ficheros (data/artistas) y páginas estáticas (a/<clave>.html) de cada artista."""
from __future__ import annotations

import json
import os
from collections import Counter
from urllib.parse import quote
from xml.sax.saxutils import escape
from ..artistas_deezer import Enlaces, quien_es, quitar_siluetas
from ..config import cargar_config
from ..ficheros import escribir
from . import comun
from .comun import CAMPOS_ARTISTA_OPCIONALES, _carpeta_nueva, clave_archivo
from .feeds import escribir_sitemap
from .portadas import expandir_portada


def _en_deezer(enlaces: Enlaces, quien: str, nombre: str) -> dict:
    """{dz: {id, fans, foto?}} o nada. `foto` "" = Deezer no tiene; sin `foto` = aún no se le ha preguntado."""
    aid = enlaces.de(quien, nombre)
    ficha = enlaces.ficha(aid)
    return {"dz": {"id": aid, "fans": ficha.get("fans") or 0, **({"foto": ficha["foto"]} if "foto" in ficha else {})}} if aid else {}


def _paginas_artista(base: str, discos: list[dict], salida: list[dict], artistas: dict, parecidos: dict | None = None, fama_art: dict | None = None,
                     indice: list[dict] | None = None, artistas_discos: dict | None = None, confianza_min: float = 0.7) -> None:
    """D1–D3 (W7): site/data/artistas/<clave>.json con el origen y la discografía de cada artista. Varios artistas
    con el mismo nombre (homónimos) van por separado, cada uno con sus discos (por su identificador de MusicBrainz).
    N9.95 (B2): con `indice` (los registros ligeros que lleva `data/anio/AAAA.json`), cada fichero lleva además `d`: los discos de Cara A de ese
    nombre, en el mismo formato. Así `?artista=` se abre con este solo fichero (sin `inicio.json` ni los años enteros de discos). También se
    escribe para los artistas sin ficha de MusicBrainz (`artistas: []`, con su `dz` fuera): para la web tienen discos aunque no tengan origen ni discografía.
    N9.103-5.6: con `artistas_discos` (data/artistas_discos.json: mbid → discos con `colab`, método y confianza; solo si existe), los discos de una
    colaboración («A & B») también salen en la página de cada integrante con ficha, si la identificación tiene confianza ≥ `confianza_min`.
    N9.95 (B1): además, una página estática `a/<clave>.html` por artista (título, `og:*` y `canonical`; ver `_paginas_artista_html`)."""
    parecidos = parecidos or {}
    fama_art = fama_art or {}
    carpeta = _carpeta_nueva(base, "data/artistas")
    nuestros = {d.get("mbid"): d["id"] for d in discos if d.get("mbid")}
    publicados = {d["id"] for d in salida}
    grupos: dict[str, dict] = {}
    for d in discos:
        m = (d.get("mbid_artistas") or [None])[0]
        k = clave_archivo(d["artista"])
        if not m or not k or d["id"] not in publicados:
            continue
        # N9.478: el artista está identificado aunque `artistas` aún no haya traído su ficha: sale con su identificador (enlace, foto, seguidores) y
        # `pendiente`; antes la web decía de él «no está identificado en MusicBrainz», y era falso (1.761 artistas el 21-dic, Dolly Parton entre ellos)
        falta = m not in artistas
        if falta and indice is None:
            continue
        dato = artistas.get(m) or {}
        g = grupos.setdefault(k, {"nombre": d["artista"], "artistas": {}})
        a = g["artistas"].setdefault(m, {"mbid": m, **({"pendiente": True} if falta else {}), **(dato.get("origen") or {}),
                                         **{c: dato[c] for c in CAMPOS_ARTISTA_OPCIONALES if dato.get(c) not in (None, "", [], {})},
                                         **({"lb": fama_art["lb"][m]} if (fama_art.get("lb") or {}).get(m) else {}), "discos": [],
                                         "discografia": [{**x, **({"id": nuestros[x["rg"]]} if x.get("rg") in nuestros else {})}
                                                         for x in dato.get("discografia") or []]})
        a["discos"].append(d["id"])
        if d.get("enlace_artista_bandcamp") and not a.get("bandcamp"):
            a["bandcamp"] = d["enlace_artista_bandcamp"]
    # N9.35 y N9.684: su número, seguidores y foto en Deezer; si allí no hay foto, el nombre de la que tenga en Wikimedia Commons (fama_artistas.json, sin peticiones)
    quitar_siluetas(fama_art, int(((cargar_config().get("artistas") or {}).get("fama") or {}).get("silueta_repetida", 3)))      # las que quedan de cargas anteriores
    enlaces = Enlaces(discos, fama_art, {m: a.get("nombre") for m, a in artistas.items()})
    for g in grupos.values():
        for m, a in g["artistas"].items():
            a.update(_en_deezer(enlaces, m, g["nombre"]))
            libre = ((fama_art.get("dz_mb") or {}).get(m) or {}).get("img")
            if libre and not (a.get("dz") or {}).get("foto"):
                a["commons"] = libre
    # N9.658: quien firma con dos nombres (Sturgill Simpson y Johnny Blue Skies) es siempre el que tiene más discos, no el que el fichero nombrase el último
    clave_de: dict[str, str] = {}
    for k in sorted(grupos):
        for m, a in grupos[k]["artistas"].items():
            if m not in clave_de or len(a["discos"]) > len(grupos[clave_de[m]]["artistas"][m]["discos"]):
                clave_de[m] = k
    por_clave: dict[str, list[dict]] = {}
    for x in indice or []:
        k = clave_archivo(x["artista"])
        if k:
            por_clave.setdefault(k, []).append(x)
    if artistas_discos:
        por_id = {x["id"]: x for x in indice or []}
        for m, filas in artistas_discos.items():
            k = clave_de.get(m)
            if not k:
                continue
            for f in filas:
                x = por_id.get(f.get("d"))
                if x and f.get("colab") and float(f.get("confianza") or 0) >= confianza_min and all(y["id"] != x["id"] for y in por_clave.setdefault(k, [])):
                    por_clave[k].append(x)
    # N9.642: el nombre que se enseña es el que más veces está escrito («Pink Floyd», no el «(Pink Floyd)» de un solo disco)
    for k, g in grupos.items():
        escritos = Counter(x["artista"] for x in por_clave.get(k) or [] if clave_archivo(x["artista"]) == k)
        if escritos:
            g["nombre"] = min(escritos, key=lambda n: (-escritos[n], n.startswith("("), n))
    for k, xs in por_clave.items():                 # artistas sin ficha de MusicBrainz: solo con sus discos
        if k not in grupos:
            grupos[k] = {"nombre": xs[0]["artista"], "artistas": {}, **_en_deezer(enlaces, quien_es({"artista": xs[0]["artista"]}), xs[0]["artista"])}
    for k, g in grupos.items():
        # N9.31: solo los parecidos que también están en la web (así cada uno se puede abrir)
        par = []
        for m in g["artistas"]:
            for x in (parecidos.get(m) or {}).get("p", []):
                kk = clave_de.get(x["m"])
                if kk and kk != k and all(y["k"] != kk for y in par):
                    dz = max((a["dz"] for a in grupos[kk]["artistas"].values() if a.get("dz")), key=lambda z: z.get("fans") or 0, default=None)
                    par.append({"k": kk, "n": grupos[kk]["nombre"], **({"dz": dz["id"], **({"foto": dz["foto"]} if "foto" in dz else {})} if dz and dz.get("foto") != "" else {})})          # N9.556: con su foto, como AOTY
        with escribir(os.path.join(carpeta, f"{k}.json")) as f:
            f.write(json.dumps({"nombre": g["nombre"], "artistas": list(g["artistas"].values()), **({"dz": g["dz"]} if g.get("dz") else {}), **({"parecidos": par[:6]} if par else {}),
                       **({"d": sorted(por_clave[k], key=lambda x: (x["fecha"], x["id"]), reverse=True)} if k in por_clave else {})}, ensure_ascii=False, separators=(",", ":")))
    # Índice de artistas (site/data/artistas/indice.json): clave, nombre y número de discos de Cara A; lo usan el buscador y las páginas de artista
    with escribir(os.path.join(carpeta, "indice.json")) as f:
        f.write(json.dumps([{"k": k, "n": g["nombre"], "d": len(por_clave.get(k) or []) or len({i for a in g["artistas"].values() for i in a["discos"]})}
                   for k, g in sorted(grupos.items())], ensure_ascii=False, separators=(",", ":")))
    if indice is not None:
        _paginas_artista_html(base, grupos, por_clave)


def _paginas_artista_html(base: str, grupos: dict, por_clave: dict, maximo_lista: int = 40, idioma: str | None = None) -> int:
    """N9.95 (B1): una página estática por artista, `site/a/<clave>.html`, como las de disco (`d/<id>.html`) pero indexable: lleva título, `og:*`,
    `canonical` (con URL_WEB) y la lista de sus discos en el propio HTML; el navegador pasa a `?artista=<nombre>` con JavaScript (sin `meta refresh`,
    para que quien rastrea la página vea su contenido). Devuelve cuántas escribió."""
    carpeta = _carpeta_nueva(base, "a")
    q = {chr(34): "&quot;"}
    n = 0
    claves: list[str] = []
    for k, g in grupos.items():
        xs = sorted(por_clave.get(k) or [], key=lambda x: (x["fecha"], x["id"]), reverse=True)
        if not xs:
            continue
        nombre = g["nombre"]
        desc = f"{nombre}: {len(xs)} disco{'s' if len(xs) != 1 else ''} en Cara A. " + " · ".join(f"{x['titulo']} ({x['fecha'][:4]})" for x in xs[:5])
        img = next((expandir_portada(x.get("portada_grande") or x.get("portada")) for x in xs if x.get("portada") or x.get("portada_grande")), None)
        meta = ['<meta property="og:type" content="music.musician">',
                f'<meta property="og:title" content="{escape(nombre, q)} · Cara A">',
                f'<meta property="og:description" content="{escape(desc, q)}">',
                f'<meta name="description" content="{escape(desc, q)}">',
                '<meta property="og:site_name" content="Cara A">']
        img = comun._absoluta(img)                         # copia propia (img/caa/…): og:image necesita la dirección completa
        if img and img.startswith("http"):
            meta += [f'<meta property="og:image" content="{escape(img, q)}">', '<meta name="twitter:card" content="summary">']
        if comun.URL_WEB:
            meta += [f'<link rel="canonical" href="{escape(comun.URL_WEB)}a/{k}.html">', f'<meta property="og:url" content="{escape(comun.URL_WEB)}a/{k}.html">']
        destino = "../?artista=" + quote(nombre, safe="")
        lista = "".join(f'<li><a href="../d/{x["id"]}.html">{escape(x["titulo"])}</a> ({x["fecha"][:4]})</li>' for x in xs[:maximo_lista])
        html_a = (f'<!doctype html><html lang="{idioma or "es"}"><head><meta charset="utf-8">'
                  f'<meta name="viewport" content="width=device-width, initial-scale=1">'
                  f'<title>{escape(nombre)} · Cara A</title>{"".join(meta)}'
                  f'<script>var p=new URLSearchParams(location.search);p.set("artista",{json.dumps(nombre, ensure_ascii=False).replace("<", chr(92) + "u003c")});location.replace("../?"+p)</script>'
                  f'</head><body><h1>{escape(nombre)}</h1><p>{escape(desc)}</p><ul>{lista}</ul>'
                  f'<p><a href="{destino}">{escape(nombre)} · Cara A</a></p></body></html>')
        with escribir(os.path.join(carpeta, f"{k}.html")) as f:
            f.write(html_a)
        claves.append(k)
        n += 1
    _CLAVES_ARTISTAS[:] = claves
    escribir_sitemap(base, claves)
    return n


_CLAVES_ARTISTAS: list[str] = []          # las páginas a/<clave>.html de la última generación: _paginas_disco las repite al escribir el sitemap con las de disco
