"""Discogs: estilos del disco. API pública; sin clave solo por identificador (el enlace sale de MusicBrainz); con DISCOGS_TOKEN también busca."""
from __future__ import annotations

import os
import re

from ..util import mismos_numeros, normalizar, similitud
from .comun import Servicio


class Discogs(Servicio):
    def discogs(self, url_disco: str | None, url_artista: str | None, titulo: str) -> list[str]:
        if url_disco:
            m = re.search(r"discogs\.com/(?:[^/]+/)?(release|master)/(\d+)", url_disco)
            if m:
                return self._discogs_estilos(m.group(1), m.group(2))
        m = re.search(r"discogs\.com/(?:[^/]+/)?artist/(\d+)", url_artista or "")
        if not m:
            return []
        k = f"dga:{m.group(1)}|{normalizar(titulo)}"
        if k in self.cache:
            return self.cache[k]
        if self._no_existe(k):
            return []
        d = self._json("discogs", f"https://api.discogs.com/artists/{m.group(1)}/releases"
                                  "?sort=year&sort_order=desc&per_page=40")
        if d is None:
            self._recordar_404(k)
            return []
        mejor = max((r for r in d.get("releases", []) if mismos_numeros(r.get("title"), titulo)), key=lambda r: similitud(r.get("title"), titulo), default=None)
        res = []
        if mejor and similitud(mejor.get("title"), titulo) >= self.parecido:
            tipo = "master" if mejor.get("type") == "master" else "release"
            res = self._discogs_estilos(tipo, str(mejor["id"]))
            if f"dg:{tipo}:{mejor['id']}" not in self.cache:          # la ficha no contestó: no es «sin estilos»
                return []
        self.cache[k] = res
        return res

    def _discogs_estilos(self, tipo: str, ident: str) -> list[str]:
        k = f"dg:{tipo}:{ident}"
        if k not in self.cache:
            if self._no_existe(k):
                return []
            d = self._json("discogs", f"https://api.discogs.com/{tipo}s/{ident}")
            if d is None:
                self._recordar_404(k)
                return []
            self.cache[k] = list(dict.fromkeys((d.get("styles") or []) + (d.get("genres") or [])))
        return self.cache[k]


def aplicar_intervalo_con_clave(nav, cfg: dict) -> float | None:
    """N9.307: con DISCOGS_TOKEN el límite publicado de Discogs es de 60 peticiones/min (25 sin él; docs/fuentes-y-generos.md),
    así que el intervalo baja al de `discogs.intervalo_con_token` (1,1 s ≈ 54/min). Sin token o sin ese ajuste no cambia nada."""
    d = cfg.get("discogs") or {}
    iv = d.get("intervalo_con_token")
    token = os.environ.get(d.get("variable_token", "DISCOGS_TOKEN"), "")
    if token:                    # en la cabecera, nunca en la dirección: la dirección se guarda con la página (22-dic: así llegó la clave al historial de git)
        nav.cabeceras_host["api.discogs.com"] = {"Authorization": f"Discogs token={token}"}
    if iv and token:
        nav.intervalos["api.discogs.com"] = float(iv)
        return float(iv)
    return None
