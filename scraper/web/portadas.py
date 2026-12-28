"""Portadas: hosts permitidos, copias propias, abreviaturas (caa:/dz:), srcset y registro compacto del índice."""
from __future__ import annotations

import json
import os
import re
import unicodedata

from .. import imagenes
from ..imagenes import corta as compactar_portada, expandir as expandir_portada, juego as srcset_portada  # noqa: F401
from ..portadas_anio import LISTAS, origen, original_edicion
from . import comun

_LISTAS: dict = {}


def _anio_de(rg: str) -> tuple[str, str, str, str] | None:
    """(repositorio, color medio, edición digital de la que se copió o «», lado si es pequeña o «») de la portada si ya está copiada; None si no. La lista la baja la fase `portadas` (scraper/portadas_anio.py)."""
    p = comun.ruta(LISTAS)
    clave = (p, os.path.getmtime(p) if os.path.exists(p) else 0)
    if _LISTAS.get("clave") != clave:
        datos = json.load(open(p, encoding="utf-8")) if clave[1] else {}
        _LISTAS.update(clave=clave, ids={rg: (repo, *(c.split("|") + ["", ""])[:3]) for repo, x in datos.items() for rg, c in x.items()})
    return _LISTAS["ids"].get(rg)


def url_anio(repo: str, rg: str, lado: str = "base") -> str:
    return imagenes.con_lado(imagenes.url("propia", rg, repo=repo), lado)


def es_nuestra(url: str | None) -> bool:
    return (imagenes.de(url) or {}).get("origen") == "propia"


def es_ligera(url: str | None) -> bool:
    """Se sabe pedir al tamaño de una tarjeta (igual que `esLigera` de 00b-imagenes.js)."""
    return bool(imagenes.de(url)) or (url or "").startswith("img/")


def portada_permitida(url: str | None) -> str | None:
    """La dirección si se puede enseñar tal cual: de esta web o de un servidor de data/imagenes.yaml (N9.102-4.2); si no, None."""
    return url if url and (not re.match(r"https?://", url) or any(imagenes.es_de(url, o) for o in imagenes.tabla()["usos"]["portada"]["ensenar"])) else None


def _portadas(url: str | None, deezer: dict | None) -> tuple[str | None, str | None]:
    """(pequeña, grande): nuestra copia, si ya está hecha (scraper/portadas_anio.py); si no, la de su sitio."""
    if c := _copia(url, deezer):
        return url_anio(c[1][0], c[0]), url_anio(c[1][0], c[0], "grande")
    return _portadas_remotas(url, deezer)


def _copia(url: str | None, deezer: dict | None) -> tuple[str, tuple, list[str]] | None:
    """(identificador, _anio_de(), direcciones) de nuestra copia, si se enseña: siempre que exista, salvo la pequeña cuando Deezer la tiene nítida."""
    i = origen({"portada": url, "deezer": deezer})
    x = i and _anio_de(i[0])
    return (i[0], x, i[1]) if x and not (x[3] and (deezer or {}).get("portada")) else None


def portada_nitida(url: str | None, deezer: dict | None) -> str | None:
    """De dónde pide la ficha la de 1.200 px de una portada nuestra (N9.681), solo si no es la «del disco» de Cover Art Archive (esa dirección la sabe la web):
    la de la edición digital de la que se copió o la original de Bandcamp. Nunca otra foto que la copiada: al entrar se vería cambiar."""
    c = _copia(url, deezer)
    if not c:
        return None
    return original_edicion(c[1][2]) if c[1][2] else c[2][0] if imagenes.es_de(c[2][0], "bandcamp") else None


def _portadas_remotas(url: str | None, deezer: dict | None) -> tuple[str | None, str | None]:
    # Mientras no esté hecha nuestra copia (cada noche; un 0,1 % de los discos), Deezer si la tiene: la sirve en un paso; Cover Art Archive encadena redirecciones
    # (coverartarchive → archive.org → servidor), lo que retrasa la primera imagen (medido con Lighthouse), y las de revista no se piden fuera.
    if deezer and deezer.get("portada"):
        return deezer["portada"], deezer.get("portada_grande") or deezer["portada"]
    if not url:
        return None, None
    return imagenes.con_lado(url, "base"), imagenes.con_lado(url, "grande")


DEFECTOS_INDICE = {"fecha_exacta": True, "destacado": False, "tipo": "álbum", "listas": [], "nota": None,
                   "portada_alt": None, "cita": None, "sello": None, "pais": None, "n_resenas": 0, "n_notas": 0}


def compactar(d: dict) -> dict:
    """El disco en el índice de la web: portadas abreviadas y sin los valores por defecto (los pone la web)."""
    x = {k: v for k, v in d.items() if not (k in DEFECTOS_INDICE and v == DEFECTOS_INDICE[k])}
    for k in ("portada", "portada_alt"):
        if x.get(k):
            x[k] = compactar_portada(x[k])
    return x


def id_calculado(artista: str, titulo: str) -> str:
    """El mismo que `idDe` de site/js/06-busqueda-datos.js; tests/vectores_web.json comprueba que dan lo mismo. Es el del 98,5 % de los discos."""
    def clave(s: str) -> str:
        s = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", s or ""))
        s = re.sub("['`\u2019]", "", re.sub("[&+]", " and ", s.lower()))
        return re.sub("^(the|a|an) ", "", re.sub("[^a-z0-9]+", " ", s).strip()).strip()
    return f"{clave(artista)}-{clave(titulo)}".replace(" ", "-")


def sin_lo_que_se_calcula(d: dict) -> dict:
    """N9.668: un disco en los ficheros que se bajan por cientos (año, mes, buscador), sin lo que la web sabe calcular (`completar`, site/js/06-busqueda-datos.js)."""
    x = {k: v for k, v in d.items() if not (k == "id" and v == id_calculado(d["artista"], d["titulo"])) and not (k == "portada" and v is None)}
    if (x.get("portada") or "").startswith(f"pa:{d['fecha'][:4]}/"):
        x["portada"] = x["portada"][7:]
    return x


def tono(url: str | None) -> str | None:
    """N9.500: el color medio (rrggbb) de una copia nuestra: lo que se ve en su hueco mientras llega la foto. None si no es nuestra."""
    x = imagenes.de(expandir_portada(url))
    return (_anio_de(x["id"]) or ("", ""))[1] or None if x and x["origen"] == "propia" else None


def con_tono(discos: list[dict]) -> list[dict]:
    """Las mismas fichas del índice, con el color de su foto."""
    return [{**x, "tono": c} if (c := tono(x.get("portada"))) else x for x in discos]


# Anchos en pantalla de la portada de una tarjeta (la rejilla de styles.css: 2, 3 o 4 columnas y, desde 900 px, de
# unos 190 px). Debe coincidir con TAMANOS de site/app.js.
TAMANOS_TARJETA = "(min-width: 900px) 240px, (min-width: 820px) 23vw, (min-width: 560px) 31vw, 46vw"


TAMANOS_HEROE = "(min-width: 900px) 440px, (min-width: 760px) 45vw, 100vw"      # N9.629: el disco protagonista de la portada; igual que en 03-listado.js
