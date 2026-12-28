"""Enriquecimiento con páginas de disco de Bandcamp (1 petición cada 4 s).

La búsqueda de Bandcamp está prohibida a robots en su robots.txt, así que solo
se abren páginas cuyo enlace ya conocemos (MusicBrainz o la propia fuente):
  - enlace directo al disco (…bandcamp.com/album/…), o
  - página del artista: se abre /music y se busca el disco por título.
De la página se leen los datos estructurados (JSON-LD): pistas, etiquetas,
portada y fecha."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from urllib.parse import urljoin, urlparse

from .http import Bloqueado, Navegador, guardar_json, Prohibido
from .util import mismos_numeros, similitud


class Bandcamp:
    def __init__(self, nav: Navegador, ruta_cache: str, maximo: int = 500, umbral: float = 0.86, reintento_error_dias: int = 30):
        self.nav, self.ruta, self.maximo, self.umbral = nav, ruta_cache, maximo, umbral
        self.reintento_error_dias = reintento_error_dias     # un error pasajero (timeout, 5xx) se vuelve a probar pasado este tiempo
        self.abiertas = 0          # solo las páginas que salieron a la red: las que contesta la caché HTTP no gastan el tope
        self.transitorio = False   # la última lectura falló por algo pasajero (no es «la página no existe»)
        self.falta = False         # la última contestó 404 o 410
        self.bloqueado = None
        self.cache = {}
        if os.path.exists(ruta_cache):
            with open(ruta_cache, encoding="utf-8") as f:
                self.cache = json.load(f)

    def guardar(self):
        guardar_json(self.ruta, dict(self.cache), ensure_ascii=False, indent=0, sort_keys=True)

    def _get(self, url):
        if self.bloqueado or self.abiertas >= self.maximo:
            return None
        self.transitorio = self.falta = False
        try:
            r = self.nav.get(url)
            if not getattr(r, "desde_cache", False):
                self.abiertas += 1
            if r.estado != 200:
                self.falta = r.estado in (404, 410)      # la página no existe (definitivo); otro estado: pasajero
                self.transitorio = not self.falta
                return None
            return r
        except Bloqueado as e:
            self.bloqueado = str(e)
            self.abiertas += 1
        except ConnectionError:
            self.abiertas += 1
            self.transitorio = True
        except Prohibido:
            pass
        return None

    def _caducado(self, entrada) -> bool:
        """Una marca de error pasajero ({"_no": fecha}) vale solo `reintento_error_dias`; lo demás no caduca."""
        if not (isinstance(entrada, dict) and "_no" in entrada):
            return False
        try:
            return (dt.date.today() - dt.date.fromisoformat(entrada["_no"])).days >= self.reintento_error_dias
        except (ValueError, TypeError):
            return True

    def disco(self, titulo: str, url_disco: str | None, url_artista: str | None) -> dict | None:
        k = url_disco or f"{url_artista}|{titulo}"
        # Hasta el 28-dic una página de disco sin datos se apuntaba vacía, sin decir por qué: 310, y 242 discos enlazaban a una; se leen una vez más
        if k in self.cache and not self._caducado(self.cache[k]) and not (url_disco and not self.cache[k]):
            return self.cache[k] if self.cache[k].get("url") else None
        self.transitorio = False
        if not url_disco and url_artista:
            url_disco = self._buscar_en_artista(url_artista, titulo)
            if url_disco is None and (self.bloqueado or self.abiertas >= self.maximo):
                return None
        if url_disco is None and self.transitorio:      # la página /music del artista falló por algo pasajero
            res = {"_no": dt.date.today().isoformat()}
        else:
            res = self._leer_disco(url_disco) if url_disco else {}
        if res is None:
            return None
        self.cache[k] = res
        return res if res.get("url") else None

    def vive(self, titulo: str, url: str) -> bool:
        """False si la página de ese disco contestó que ya no está: su enlace no se ofrece (como el de Tidal, `tidal_vivo`). No abre páginas nuevas: mira las ya leídas."""
        if url in self.cache:
            self.disco(titulo, url, None)
        return "_no_existe" not in (self.cache.get(url) or {})

    def _buscar_en_artista(self, url_artista: str, titulo: str) -> str | None:
        u = urlparse(url_artista)
        if "bandcamp.com" not in (u.hostname or ""):
            return None
        base = f"{u.scheme}://{u.hostname}"
        r = self._get(base + "/music")
        if not r:
            return None
        mejor, puntos = None, 0.0
        for href, texto in re.findall(r'<a href="(/album/[^"?#]+)"[^>]*>(.*?)</a>', r.texto, re.S):
            nombre = re.sub(r"<[^>]+>", " ", texto)
            nombre = re.sub(r"\s+", " ", nombre).strip()
            en_direccion = href.split("/")[-1].replace("-", " ")
            s = max(similitud(n, titulo) if mismos_numeros(n, titulo) else 0.0 for n in (nombre, en_direccion))
            if s > puntos:
                mejor, puntos = urljoin(base, href), s
        if mejor and puntos >= self.umbral:
            return mejor
        self.cache[f"{url_artista}|{titulo}"] = {}
        return ""

    def _leer_disco(self, url: str) -> dict | None:
        r = self._get(url)
        if not r:
            if self.transitorio:      # error pasajero: se apunta con fecha para reintentarlo más adelante, no «para siempre»
                return {"_no": dt.date.today().isoformat()}
            if self.falta:
                return {"_no_existe": dt.date.today().isoformat()}
            return None if (self.bloqueado or self.abiertas >= self.maximo) else {"_sin_datos": dt.date.today().isoformat()}
        m = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', r.texto, re.S)
        if not m:
            return {"_sin_datos": dt.date.today().isoformat()}
        try:
            d = json.loads(m.group(1))
        except ValueError:
            return {"_sin_datos": dt.date.today().isoformat()}
        etiquetas = d.get("keywords") or []
        if isinstance(etiquetas, str):
            etiquetas = [e.strip() for e in etiquetas.split(",")]
        imagen = d.get("image")
        if isinstance(imagen, list):
            imagen = imagen[0] if imagen else None
        pistas = d.get("numTracks")
        if not pistas and isinstance(d.get("track"), dict):
            pistas = d["track"].get("numberOfItems")
        return {
            "url": r.url,
            "titulo": d.get("name"),
            "artista": (d.get("byArtist") or {}).get("name") if isinstance(d.get("byArtist"), dict) else None,
            "fecha": (d.get("datePublished") or "")[:30] or None,
            "pistas": pistas,
            "etiquetas": [e for e in etiquetas if e],
            "portada": imagen,
            "sello": (d.get("publisher") or {}).get("name") if isinstance(d.get("publisher"), dict) else None,
        }
