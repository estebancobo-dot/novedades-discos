"""Tidal: solo se mira si el enlace que da MusicBrainz sigue vivo."""
from __future__ import annotations

import datetime as dt

from ..http import Bloqueado, Prohibido
from .comun import Servicio


class Tidal(Servicio):
    def tidal_vivo(self, url: str) -> bool:
        """¿Existe el disco en Tidal? Una página «Not Found» (404) responde sin sesión. N0.17: 3 de 60 enlaces de MusicBrainz estaban muertos.
        Si no se puede comprobar (límite por carga o error de red) se deja el enlace."""
        k = f"tidal:{url}"
        previo = self.cache.get(k)
        if previo and previo.get("hasta", "") >= dt.date.today().isoformat():
            return previo["vivo"]
        if self.consultas["tidal"] >= int(self.cfg.get("tidal", {}).get("max_por_carga", 1500)) or "tidal" in self.bloqueos:
            return True
        try:
            r = self.nav.get(url, acepta="text/html")
        except Bloqueado as e:
            self.bloqueos["tidal"] = str(e)
            return True
        except (Prohibido, ConnectionError):
            return True
        self._contar("tidal", r)
        if r.estado not in (200, 404):
            return True
        vivo = r.estado == 200
        cad = self.cfg.get("tidal") or {}
        dias = int(cad.get("dias_vivo", 60) if vivo else cad.get("dias_muerto", 14))
        self.cache[k] = {"vivo": vivo, "hasta": (dt.date.today() + dt.timedelta(days=dias)).isoformat()}
        return vivo
