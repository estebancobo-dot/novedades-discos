"""Las reseñas de una revista por su mapa web (N9.661): el `sitemap.xml` que cada web publica para que los programas sepan qué páginas tiene. Lo lee la librería
ultimate-sitemap-parser; las peticiones las hace `scraper.http` (robots.txt, ritmo, páginas guardadas y parar ante un bloqueo). Da la misma lista de titulares que
scraper/busqueda_inversa.py saca de WordPress, con el nombre de la página como titular («behemoth-the-shit-ov-god»). Cada revista: `mapa` y `resena` en config.yaml."""
from __future__ import annotations

import logging
import re
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup
from usp.fetch_parse import SitemapFetcher
from usp.web_client.abstract_client import AbstractWebClient, LocalWebClientSuccessResponse, WebClientErrorResponse

from .http import Bloqueado, Prohibido
from .lectores import primera_frase
from .resenas import nota_de_pagina
from .util import normalizar

logging.getLogger("usp").setLevel(logging.CRITICAL)      # avisa de cada rareza del XML; aquí cuenta si hay páginas o no
_RX_DIA = re.compile(r"/(20\d\d)/(\d\d)/(\d\d)/")


class _SinRespuesta(WebClientErrorResponse):
    pass


class _Cliente(AbstractWebClient):
    """Lo que la librería pide, por el cliente de siempre. Ella calla los errores: aquí se guardan para darlos después."""
    def __init__(self, nav):
        self.nav, self.peticiones, self.error = nav, 0, None

    def set_max_response_data_length(self, max_response_data_length) -> None:
        pass

    def get(self, url: str):
        if isinstance(self.error, (Bloqueado, Prohibido)):         # una web que ha dicho que no: ni una petición más
            return _SinRespuesta(str(self.error), False)
        self.peticiones += 1
        try:
            r = self.nav.get(url)
        except (Bloqueado, Prohibido, ConnectionError) as e:
            self.error = e
        else:
            if r.estado == 200:
                return LocalWebClientSuccessResponse(url, r.texto)
            self.error = self.error or ConnectionError(f"{url}: http {r.estado}")
        return _SinRespuesta(str(self.error), False)


def _nombre(url: str, trozos: int = 1) -> str:
    return re.sub(r"[-_]+", " ", " ".join(unquote(urlsplit(url).path).strip("/").split("/")[-trozos:]))


def actualizar(nav, f: dict, indice: dict, desde: str) -> int:
    """Añade a `indice["posts"]` las páginas de reseña del mapa cambiadas desde `desde` (AAAA-MM-DD). `visto` es el último cambio de la página, no su fecha: esa solo
    se pone si la dice la dirección. Devuelve las peticiones hechas; si algo falla lanza el error, con lo leído ya puesto."""
    cliente, rx = _Cliente(nav), re.compile(f["resena"], re.I)
    posts = {p["url"]: p for p in indice.get("posts") or []}
    solo = (lambda url, nivel, padres: bool(re.search(f["solo_mapas"], url))) if f.get("solo_mapas") else None      # de un índice de mapas, cuáles abrir
    for url in f["mapa"]:
        for pagina in SitemapFetcher(url=url, recursion_level=0, web_client=cliente, recurse_callback=solo).sitemap().all_pages():
            visto = pagina.last_modified.date().isoformat() if pagina.last_modified else None
            if not rx.search(pagina.url) or (visto or desde) < desde:
                continue
            dia = _RX_DIA.search(pagina.url)
            posts.setdefault(pagina.url, {"url": pagina.url}).update(titular=_nombre(pagina.url), fecha="-".join(dia.groups()) if dia else None, visto=visto)
    indice["posts"] = list(posts.values())
    if cliente.error:
        raise cliente.error
    return cliente.peticiones


def leer_lista(nav, f: dict, indice: dict) -> int:
    """Para la que no tiene mapa: su lista de reseñas, página a página (`lista`, con {pagina}). La primera vez, `paginas`; después, hasta la primera que no traiga nada
    nuevo. El titular es el nombre de la página (con `trozos: 2`, los dos últimos tramos de la dirección) o, con `texto`, lo que esa regla saca del texto del enlace."""
    posts, rx, peticiones = {p["url"]: p for p in indice.get("posts") or []}, re.compile(f["resena"], re.I), 0
    try:
        for n in range(1, int(f.get("paginas", 1)) + 1):
            r = nav.get(f["lista"].format(pagina=n), usar_cache=False)
            peticiones += 1
            if r.estado != 200:
                raise ConnectionError(f"{f['lista'].format(pagina=n)}: http {r.estado}")
            antes = len(posts)
            for a in BeautifulSoup(r.texto, "lxml").find_all("a", href=True):
                url = urljoin(r.url, a["href"]).split("#")[0]
                if url in posts or not rx.search(url):
                    continue
                if f.get("texto"):
                    m = re.search(f["texto"], a.get_text(" ", strip=True))
                    titular = m.group(1) if m else None
                else:
                    titular = _nombre(url, int(f.get("trozos", 1)))
                if titular:
                    posts[url] = {"url": url, "titular": titular, "fecha": None}
            if len(posts) == antes and (indice.get("entera") or n == 1):
                break
        indice["entera"] = True
    finally:
        indice["posts"] = list(posts.values())
    if not posts:                          # cambió la página: que se vea, no «0 reseñas»
        raise ConnectionError(f"{f['lista'].format(pagina=1)}: ninguna reseña en la lista")
    return peticiones


def pedir_paginas(nav, posts: list[dict], maximo: int, discos: dict[str, dict], quitar: str | None = None, frase: bool = True, nota: bool = False) -> int:
    """Lo que aún falte de cada reseña hallada, de su página: la frase (el resumen que da para compartirla, og:description) y la nota. Una petición por reseña, `maximo` por
    carga; primero las de discos más nuevos. Lo que no trae queda vacío y no se vuelve a pedir."""
    campos = [c for c, si in (("frase", frase), ("nota", nota)) if si]
    faltan = sorted((p for p in posts if any(c not in p for c in campos)), key=lambda p: (discos.get(p["url"]) or {}).get("fecha") or "", reverse=True)[:maximo]
    for p in faltan:
        r = nav.get(p["url"], guardar=False)
        if r.estado != 200:
            p.update({c: "" for c in campos if c not in p})
            continue
        if nota and "nota" not in p:
            p["nota"] = nota_de_pagina(r.texto) or ""
        if not frase or "frase" in p:
            continue
        meta = BeautifulSoup(r.texto, "lxml").find("meta", attrs={"property": "og:description"})
        d = discos.get(p["url"]) or {}
        hallada = primera_frase(BeautifulSoup(meta.get("content") or "", "lxml").get_text(" "), quitar=quitar, artista=d.get("artista"), titulo=d.get("titulo")) if meta else None
        p["frase"] = "" if not hallada or normalizar(hallada) in p["titular"] else hallada
    return len(faltan)
