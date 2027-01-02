"""La portada de un disco que no está ni en Deezer ni en Cover Art Archive: la de su reseña y, si no, la de su página de Bandcamp."""
from __future__ import annotations

import datetime as dt

from . import fotos
from .util import normalizar


VERSION_PORTADA_PAGINA = 4     # súbela al mejorar lectores.portada_de_pagina: lo recordado como «sin portada» y las fotos elegidas se vuelven a mirar (Empath, N9.576)


def portada_de_bandcamp(d: dict, bc, candado) -> str | None:
    """N9.596: sin foto en ningún otro sitio, la de su página de Bandcamp, si MusicBrainz enlaza esa página (63 de los 721 sin portada, 23-dic). De una en una:
    el ritmo permitido es una página cada 4 s."""
    url = (d.get("enlaces") or {}).get("bandcamp") or ""
    if "/album/" not in url:
        return None
    with candado:
        return (bc.disco(d.get("titulo"), url, None) or {}).get("portada")


def _paginas(d: dict, roles: dict) -> list[tuple[str, str]]:
    """Las páginas de reseña de un disco: (dirección, con qué nombre se recuerda que no traía portada)."""
    return [(r["url"], f"sinp{VERSION_PORTADA_PAGINA}:{normalizar(d.get('titulo'))}|{r['url']}") for r in (d.get("resenas") or []) + (d.get("fuentes") or [])
            if r.get("url") and roles.get((r.get("fuente") or r.get("id") or "").split(":")[0]) == "resena"]


def revisar_la_de_resena(d: dict, nav, roles: dict, vistas: dict, dias: int = 180) -> None:
    """27-dic: la foto elegida se guarda con el disco, y con una regla mejor nadie la volvía a mirar (99 discos con el cartel del número de DPRP). Una vez por
    versión de la regla: si la página da otra, se cambia; si ya no da ninguna, se quita; si no contesta, se queda la que hay y se mira en la próxima carga."""
    elegida = next(iter(fotos.de_disco(d)), {})
    k = lambda: f"rev{VERSION_PORTADA_PAGINA}:{d.get('portada')}|{normalizar(d.get('titulo'))}"
    if elegida.get("via") != "resena" or (antes := k()) in vistas:
        return
    paginas = _paginas(d, roles)
    if buena := portada_de_resena(d, nav, roles, vistas, dias):
        fotos.quitar(d, elegida["url"], "su página da ahora otra")
        fotos.anadir(d, buena[0], via="resena", pagina=buena[1])
        antes = k()
    elif paginas and all(q in vistas for _, q in paginas):
        fotos.quitar(d, elegida["url"], "su página ya no la da")
    else:
        return
    vistas[antes] = dt.date.today().isoformat()


def portada_de_resena(d: dict, nav, roles: dict, vistas: dict | None = None, dias: int = 180) -> tuple[str, str] | None:
    """(foto, página). J1 (4-dic): sin portada en Deezer ni Cover Art Archive, la imagen principal de la página de su reseña
    (solo si el archivo lleva el título del disco o "cover"; lectores.portada_de_pagina).
    N9.551: `vistas` recuerda las páginas leídas sin portada, para no pedirlas otra vez en `dias`."""
    from .lectores import portada_de_pagina
    vistas = {} if vistas is None else vistas
    caduca = (dt.date.today() - dt.timedelta(days=dias)).isoformat()
    for url, k in _paginas(d, roles):
        if (vistas.get(k) or "") > caduca:
            continue
        try:
            pag = nav.get(url)
        except Exception:
            continue
        if pag.estado == 200:
            img = portada_de_pagina(pag.texto, d.get("titulo"))
            if img:
                return img, url
        if pag.estado in (200, 404, 410):
            vistas[k] = dt.date.today().isoformat()
    return None
