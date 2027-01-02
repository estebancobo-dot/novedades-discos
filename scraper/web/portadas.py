"""Portadas: hosts permitidos, copias propias, abreviaturas (caa:/dz:), srcset y registro compacto del índice."""
from __future__ import annotations

import re
import unicodedata

from .. import imagenes
from ..fotos import copias, para_ensenar
from ..imagenes import corta as compactar_portada, expandir as expandir_portada, juego as srcset_portada  # noqa: F401
from ..portadas_anio import original_edicion
from . import comun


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


def portadas(d: dict) -> dict[str, str | None]:
    """Las direcciones de la foto de un disco, todas de la misma (al entrar en la ficha se vería cambiar): la de la tarjeta, la de la ficha y, si no es la que la web sabe formar, la de
    1.200 px (N9.681); y la de respaldo por si la elegida, que está fuera, no carga. Cuál es la decide fotos.para_ensenar."""
    fotos = para_ensenar(d, copias(comun.ruta))
    f = fotos[0] if fotos else None
    if not f:
        return dict.fromkeys(("portada", "portada_grande", "portada_nitida", "portada_alt"))
    peq = lambda x: url_anio(x["copia"][0], x["id"]) if x["copia"] else x["url"]
    edicion = f["copia"] and f["copia"][2]
    return {"portada": peq(f), "portada_grande": imagenes.con_lado(peq(f), "grande"),
            "portada_nitida": original_edicion(edicion) if edicion else f["bajar"][0] if f["copia"] and f["origen"] == "bandcamp" else None,
            "portada_alt": next((peq(x) for x in fotos[1:]), None) if not f["copia"] else None}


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
    return copias(comun.ruta).ids.get(x["id"], ("", ""))[1] or None if x and x["origen"] == "propia" else None


def con_tono(discos: list[dict]) -> list[dict]:
    """Las mismas fichas del índice, con el color de su foto."""
    return [{**x, "tono": c} if (c := tono(x.get("portada"))) else x for x in discos]


# Anchos en pantalla de la portada de una tarjeta (la rejilla de styles.css: 2, 3 o 4 columnas y, desde 900 px, de
# unos 190 px). Debe coincidir con TAMANOS de site/app.js.
TAMANOS_TARJETA = "(min-width: 900px) 240px, (min-width: 820px) 23vw, (min-width: 560px) 31vw, 46vw"


TAMANOS_HEROE = "(min-width: 900px) 440px, 100vw"      # N9.629: el disco protagonista de la portada; igual que en 03-listado.js
