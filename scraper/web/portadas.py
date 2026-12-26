"""Portadas: hosts permitidos, copias propias, abreviaturas (caa:/dz:), srcset y registro compacto del índice."""
from __future__ import annotations

import hashlib
import json
import os
import re
from ..config import cargar_yaml
from ..portadas import fuente_pequena, ruta_propia, ruta_variante, se_puede_copiar
from ..portadas_anio import LISTAS, RX_CAA as _RX_RG
from . import comun


# N9.119: lados de las variantes de las copias propias (data/config.yaml → portadas.propias_variantes: [pequeña, grande]). Deben coincidir con COPIA_PEQUENA/COPIA_GRANDE de site/js/01-base.js.
LADO_PEQUENO, LADO_GRANDE, LADO_BASE = 200, 1000, 400
_RX_PROPIA = re.compile(r"^img/p/([0-9a-f]{16})\.webp$")


# N9.503: portadas en AVIF en el repositorio de su año («portadas-2025»…). En el índice, «pa:<año>/<id>». Debe coincidir con PORTADAS_ANIO de site/js/01-base.js
_RX_ANIO = re.compile(r"^(https://.+/portadas-)(\d{4})/p/[0-9a-f]{2}/([0-9a-f-]{36})-400\.avif$")
_LISTAS: dict = {}


def base_anio() -> str:
    return (cargar_yaml("data/config.yaml").get("portadas_anio") or {}).get("base") or ""


def _anio_de(rg: str) -> tuple[str, str] | None:
    """(repositorio, color medio) de la portada si ya está copiada; None si no. La lista la baja la fase `portadas` (scraper/portadas_anio.py)."""
    p = comun.ruta(LISTAS)
    clave = (p, os.path.getmtime(p) if os.path.exists(p) else 0)
    if _LISTAS.get("clave") != clave:
        datos = json.load(open(p, encoding="utf-8")) if clave[1] else {}
        _LISTAS.update(clave=clave, base=base_anio(), ids={rg: (repo, c) for repo, x in datos.items() for rg, c in x.items()})
    return _LISTAS["ids"].get(rg)


def url_anio(repo: str, rg: str, lado: int = 400) -> str:
    _anio_de(rg)                                    # deja la base leída una sola vez: leer la configuración por cada portada costaba minutos (22-dic)
    return f"{_LISTAS['base']}{repo}/p/{rg[:2]}/{rg}-{lado}.avif"


def _no_copiar() -> list[str]:
    if "no_copiar" not in _LISTAS:                  # una sola lectura de la configuración, como la base
        _LISTAS["no_copiar"] = (cargar_yaml("data/config.yaml").get("portadas") or {}).get("no_copiar") or []
    return _LISTAS["no_copiar"]


def es_nuestra(url: str | None) -> bool:
    return bool(url) and (url.startswith("img/") or bool(_RX_ANIO.match(url)))


def hosts_imagen() -> list[str]:
    """N9.102-4.2 (W2): hosts de los que se aceptan portadas (data/presupuesto_rendimiento.yaml → imagen_hosts). Una entrada con «.» delante vale para todo el dominio.
    Sin fichero o sin la clave no se cierra nada (carpetas de prueba)."""
    try:
        return [str(h).lower() for h in (cargar_yaml("data/presupuesto_rendimiento.yaml") or {}).get("imagen_hosts") or []]
    except OSError:
        return []


def portada_permitida(url: str | None, hosts: list[str] | None = None) -> str | None:
    """La dirección si se puede enseñar tal cual: una copia propia (img/…), una abreviada (dz:, caa:) o de un host de la lista cerrada; si no, None."""
    if not url:
        return None
    hosts = hosts_imagen() if hosts is None else hosts
    if not hosts or not re.match(r"https?://", url):
        return url
    h = (re.match(r"https?://([^/:?#]+)", url) or [None, ""])[1].lower()
    return url if any(h.endswith(x) if x.startswith(".") else h == x for x in hosts) else None


def _portadas(url: str | None, deezer: dict | None) -> tuple[str | None, str | None]:
    """(pequeña, grande). N9.104: si hay copia propia en webp (site/img/p/<hash>.webp, scraper/portadas.py) la pequeña es esa: sale de nuestro dominio."""
    if (m := _RX_RG.search(url or "")) and (x := _anio_de(m[1])):
        return url_anio(x[0], m[1]), url_anio(x[0], m[1], 800)
    peq, gra = _portadas_remotas(url, deezer)
    fuente = fuente_pequena(url, deezer)
    propia = ruta_propia(fuente) if se_puede_copiar(fuente, _no_copiar()) else None      # N9.503: las copias viejas de Deezer no se usan: su foto se enseña desde Deezer
    if propia and os.path.exists(comun.ruta("site/" + propia)):
        grande = ruta_variante(propia, LADO_GRANDE)             # N9.119: la variante grande propia (nítida en la ficha y de nuestro dominio) si ya está hecha
        return propia, grande if grande and os.path.exists(comun.ruta("site/" + grande)) else (gra or peq)
    return peq, gra


def _portadas_remotas(url: str | None, deezer: dict | None) -> tuple[str | None, str | None]:
    # Deezer primero si la tiene: su CDN la sirve en un paso; Cover Art Archive encadena redirecciones
    # (coverartarchive → archive.org → servidor), lo que retrasa la primera imagen (medido con Lighthouse).
    if deezer and deezer.get("portada"):
        return deezer["portada"], deezer.get("portada_grande") or deezer["portada"]
    if not url:
        return None, None
    if "coverartarchive.org" in url:
        m = re.search(r"release-group/([0-9a-f-]{36})/front-250$", url)
        if m and os.path.exists(comun.ruta(f"site/img/caa/{m.group(1)}.jpg")):       # copia propia (scraper/portadas.py)
            return f"img/caa/{m.group(1)}.jpg", url.replace("front-250", "front-500")
        return url, url.replace("front-250", "front-500")
    m = re.match(r"(https://f\d\.bcbits\.com/img/[a-z]?\d+)_\d+\.(jpg|png)", url)
    if m:  # Bandcamp: _2 = 350 px, _16 = 700 px
        return f"{m.group(1)}_2.{m.group(2)}", f"{m.group(1)}_16.{m.group(2)}"
    if url.startswith("http") and not re.match(r"https://(is\d-ssl\.mzstatic\.com|cdn-images\.dzcdn\.net)/", url):
        n = hashlib.sha1(url.encode()).hexdigest()[:16]                       # portada de revista copiada (scraper/portadas.py)
        if os.path.exists(comun.ruta(f"site/img/ext/{n}.jpg")):
            return f"img/ext/{n}.jpg", f"img/ext/{n}.jpg"
    return url, url


def expandir_portada(u: str | None) -> str | None:
    """Lo contrario de compactar_portada(): "dz:<id>" / "caa:<id>" → dirección completa. Debe coincidir con expandirPortada() de site/app.js.
    N9.94 (F1): discos.json lleva las portadas abreviadas y la previa de index.html las escribía tal cual (src="dz:…", que ningún navegador entiende)."""
    if not u:
        return u
    if u.startswith("pa:"):
        return url_anio(u[3:7], u[8:])
    if u.startswith("caa:"):
        return f"https://coverartarchive.org/release-group/{u[4:]}/front-250"
    if u.startswith("dz:"):
        return f"https://cdn-images.dzcdn.net/images/cover/{u[3:]}/250x250-000000-80-0-0.jpg"
    return u


# ------------------------------------------------------------------ índice ligero (U6)
_RX_CAA = re.compile(r"^https://coverartarchive\.org/release-group/([0-9a-f-]{36})/front-250$")


_RX_DZ = re.compile(r"^https://cdn-images\.dzcdn\.net/images/cover/([0-9a-f]{32})/250x250-000000-80-0-0\.jpg$")


DEFECTOS_INDICE = {"fecha_exacta": True, "destacado": False, "tipo": "álbum", "listas": [], "nota": None,
                   "portada_alt": None, "cita": None, "sello": None, "pais": None, "n_resenas": 0, "n_notas": 0}


def compactar_portada(url: str | None) -> str | None:
    """Portada abreviada en el índice: "caa:<id>" (Cover Art Archive) o "dz:<id>" (Deezer); la web la reconstruye.
    Debe coincidir con expandirPortada() de site/app.js."""
    if not url:
        return url
    if m := _RX_ANIO.match(url):
        return f"pa:{m[2]}/{m[3]}"
    m = _RX_CAA.match(url) or _RX_DZ.match(url)
    if not m:
        return url
    return ("caa:" if url.startswith("https://coverartarchive") else "dz:") + m.group(1)


def compactar(d: dict) -> dict:
    """El disco en el índice de la web: portadas abreviadas y sin los valores por defecto (los pone la web)."""
    x = {k: v for k, v in d.items() if not (k in DEFECTOS_INDICE and v == DEFECTOS_INDICE[k])}
    for k in ("portada", "portada_alt"):
        if x.get(k):
            x[k] = compactar_portada(x[k])
    return x


def tono(url: str | None) -> str | None:
    """N9.500: el color medio (rrggbb) de una copia propia: lo que se ve en su hueco mientras llega la foto. None si no es propia o no se puede leer."""
    if m := (_RX_ANIO.match(expandir_portada(url) or "") if url else None):
        return (_anio_de(m[3]) or ("", ""))[1] or None
    if not url or not url.startswith("img/"):
        return None
    from PIL import Image
    peq = ruta_variante(url, LADO_PEQUENO) if _RX_PROPIA.match(url) else None
    for r in (peq, url):
        f = comun.ruta("site/" + r) if r else ""
        if f and os.path.exists(f):
            try:
                with Image.open(f) as im:
                    return "%02x%02x%02x" % im.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
            except (OSError, ValueError):
                return None
    return None


def con_tono(discos: list[dict]) -> list[dict]:
    """Las mismas fichas del índice, con el color de su foto."""
    return [{**x, "tono": c} if (c := tono(x.get("portada"))) else x for x in discos]


# Anchos en pantalla de la portada de una tarjeta (la rejilla de styles.css: 2, 3 o 4 columnas y, desde 900 px, de
# unos 190 px). Debe coincidir con TAMANOS de site/app.js.
TAMANOS_TARJETA = "(min-width: 900px) 240px, (min-width: 820px) 23vw, (min-width: 560px) 31vw, 46vw"


TAMANOS_HEROE = "(min-width: 900px) 440px, (min-width: 760px) 45vw, 100vw"      # N9.629: el disco protagonista de la portada; igual que en 03-listado.js


def srcset_portada(url: str | None, grande: bool = False) -> str | None:
    """Las versiones de la portada con su ancho, para que el navegador elija la que necesita la pantalla (en móvil,
    una más ligera que la doble). Debe coincidir con srcsetPortada() de site/app.js."""
    if not url:
        return None
    m = _RX_PROPIA.match(url)
    if m:     # N9.119: copia propia: la pequeña (solo si ya existe en disco) y la de siempre (400 px)
        peq = ruta_variante(url, LADO_PEQUENO)
        return f"{peq} {LADO_PEQUENO}w, {url} {LADO_BASE}w" if os.path.exists(comun.ruta("site/" + peq)) else None
    if _RX_ANIO.match(url):
        return f"{url} 400w, {url.replace('-400.avif', '-800.avif')} 800w"
    if "coverartarchive.org" in url and url.endswith("front-250"):
        return f"{url} 250w, {url[:-3]}500 500w"
    if "dzcdn.net" in url and "/250x250-" in url:
        # N9.94 (F6): en webp (el mismo servidor la sirve cambiando la extensión): −41 a −46 % de bytes con la misma imagen
        return ", ".join(f"{url.replace('/250x250-', f'/{n}x{n}-').removesuffix('.jpg')}.webp {n}w" for n in (250, 350, 500, *((800,) if grande else ())))
    if "mzstatic.com" in url and "/250x250bb" in url:
        return ", ".join(f"{url.replace('/250x250bb', f'/{n}x{n}bb')} {n}w" for n in (250, 350, 500))
    m = re.search(r"(bcbits\.com/img/.*)_2\.(jpg|png)$", url)
    return f"{url} 350w, {url[: m.start()] + m.group(1)}_16.{m.group(2)} 700w" if m else None
