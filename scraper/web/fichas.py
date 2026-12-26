"""Fichas por disco (data/d/<id>.json) y páginas para compartir (d/<id>.html)."""
from __future__ import annotations

import datetime as dt
import json
import heapq
import os
from xml.sax.saxutils import escape
from ..ficheros import escribir
from . import comun
from .artistas import _CLAVES_ARTISTAS
from .buscar import norma
from .comun import _absoluta, _carpeta_nueva, clave_archivo
from .feeds import escribir_sitemap


def _fichas_por_disco(base: str, salida: list[dict], indice: list[dict], fichas: dict, n_parecidos: int = 6, n_mismo: int = 20, solo_ids: set | None = None) -> int:
    """N9.102-4.5: `site/data/d/<id>.json`, lo único que pide la web al abrir una ficha (antes: un trozo de mes de ~7 KB, y para «Parecidos» y «Más de este
    artista» los años enteros de discos, 2,3 MB cada uno). Lleva `r` (el registro ligero del disco, por si se abre desde un enlace sin el índice cargado),
    `f` (su detalle: reseñas, canciones, enlaces…), `p` (los parecidos: otro artista con algún subgénero en común, por nº de subgéneros en común, o de géneros grandes si no tiene, y cercanía
    de fecha) y `m` (más discos del mismo artista, el más reciente primero), los dos en el formato del índice, con sus portadas. Debe dar lo mismo que
    htmlRelacionados() de site/app.js. N9.327: con `solo_ids` solo se escriben esos discos (los demás se calculan igual, por si son parecidos de otros); None = todos."""
    carpeta = _carpeta_nueva(base, "data/d")
    reg = {x["id"]: x for x in indice}
    claves = [norma(d["artista"]) for d in salida]
    dias = [dt.date.fromisoformat(d["fecha"]).toordinal() for d in salida]
    por_sub: dict[str, list[int]] = {}
    por_familia: dict[str, list[int]] = {}
    por_artista: dict[str, list[int]] = {}
    for i, d in enumerate(salida):
        for sg in set(d.get("subgeneros") or []):
            por_sub.setdefault(sg, []).append(i)
        for fam in set(d.get("familias") or []):
            por_familia.setdefault(fam, []).append(i)
        por_artista.setdefault(claves[i], []).append(i)
    for i, d in enumerate(salida):
        if solo_ids is not None and d["id"] not in solo_ids:
            continue
        cuenta: dict[int, int] = {}
        comunes = [por_sub[s] for s in set(d.get("subgeneros") or [])] or [por_familia[x] for x in set(d.get("familias") or [])]      # sin subgénero, los de su género grande
        for grupo in comunes:
            for j in grupo:
                cuenta[j] = cuenta.get(j, 0) + 1
        cands = ((-n, abs(dias[j] - dias[i]), j) for j, n in cuenta.items() if claves[j] != claves[i])
        par = [salida[j]["id"] for _, _, j in heapq.nsmallest(n_parecidos, cands)]
        mismos = sorted((j for j in por_artista[claves[i]] if j != i), key=lambda j: (salida[j]["fecha"], j), reverse=True)[:n_mismo]
        x = {"r": reg[d["id"]], "f": fichas.get(d["id"]) or {}}
        if par:
            x["p"] = [reg[k] for k in par]
        if mismos:
            x["m"] = [reg[salida[j]["id"]] for j in mismos]
        with escribir(os.path.join(carpeta, f'{d["id"]}.json')) as f:
            json.dump(x, f, ensure_ascii=False, separators=(",", ":"))
    return len(salida) if solo_ids is None else sum(1 for d in salida if d["id"] in solo_ids)


def _paginas_disco(base: str, discos: list[dict], idioma: str) -> int:
    """Una página por disco (site/d/<id>.html) para compartirla: lleva el título, la nota y la portada para
    la vista previa de WhatsApp, Telegram o las redes, y abre la ficha del disco en la web. N9.103-6.7: con contenido propio (h1, artista, fecha, sello,
    nota y una frase del resumen), `canonical` (con URL_WEB) y entrada en el sitemap; sin `meta refresh` (quien rastrea la página ve su contenido; el
    navegador pasa a la ficha con JavaScript, y sin él queda el enlace)."""
    carpeta = _carpeta_nueva(base, "d")
    for d in discos:
        nombre = f"{d['artista']} – {d['titulo']}"
        partes = [f"{d['nota']}/10 ({d['n_notas']})" if d.get("nota") is not None else "",
                  d["fecha"], d.get("sello") or ""]
        desc = " · ".join(p for p in partes if p)
        img = _absoluta(d.get("portada_grande") or d.get("portada"))
        destino = f"../#disco={d['id']}"
        k_art = clave_archivo(d["artista"])
        frase = next(iter(d.get("dicen") or []), "")
        cuerpo = (f'<p>{escape(d["artista"])} · {escape(desc)}</p>' + (f'<p>{escape(frase)}</p>' if frase else "")
                  + (f'<p><a href="../a/{k_art}.html">{escape(d["artista"])}</a></p>' if k_art else ""))
        meta = ['<meta property="og:type" content="music.album">',
                f'<meta property="og:title" content="{escape(nombre, {chr(34): "&quot;"})}">',
                f'<meta property="og:description" content="{escape(desc, {chr(34): "&quot;"})}">',
                f'<meta name="description" content="{escape(nombre + " · " + desc, {chr(34): "&quot;"})}">',
                '<meta property="og:site_name" content="Cara A">']
        if img:
            meta += [f'<meta property="og:image" content="{escape(img, {chr(34): "&quot;"})}">',
                     '<meta name="twitter:card" content="summary_large_image">']
        if comun.URL_WEB:
            meta.append(f'<link rel="canonical" href="{escape(comun.URL_WEB)}d/{d["id"]}.html">')
            meta.append(f'<meta property="og:url" content="{escape(comun.URL_WEB)}d/{d["id"]}.html">')
        html_d = (f'<!doctype html><html lang="{idioma}"><head><meta charset="utf-8">'
                  f'<meta name="viewport" content="width=device-width, initial-scale=1">'
                  f'<title>{escape(nombre)} · Cara A</title>{"".join(meta)}'
                  f'<script>location.replace("../" + location.search + "#disco={d["id"]}")</script>'
                  f'</head><body><h1>{escape(d["titulo"])}</h1>{cuerpo}'
                  f'<p><a href="{destino}">{escape(nombre)} · Cara A</a></p></body></html>')
        with escribir(os.path.join(carpeta, f"{d['id']}.html")) as f:
            f.write(html_d)
    escribir_sitemap(base, _CLAVES_ARTISTAS, [d["id"] for d in discos])
    return len(discos)
