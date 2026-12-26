"""TheAudioDB: género del artista, si nada de lo anterior lo resolvió."""
from __future__ import annotations

import datetime as dt
import urllib.parse

from ..util import normalizar, similitud
from .comun import Servicio


class TheAudioDB(Servicio):
    def tadb_fecha(self, artista: str) -> str:
        """E2: cuándo se preguntó por última vez por el artista ('' = nunca; una entrada antigua, sin fecha, = '0')."""
        e = self.cache.get(f"tadb:{normalizar(artista)}")
        return "" if e is None else (e.get("f", "0") if isinstance(e, dict) else "0")

    def theaudiodb(self, artista: str, mbid: str | None = None) -> list[str]:
        """Género y estilo del ARTISTA (clave pública de prueba, sin registro). N0.19: 14 de 40 discos sin etiquetas.
        La caché guarda {v: [...], f: fecha} (lee también la lista antigua) y la respuesta se repite pasados `refrescar_dias`."""
        k = f"tadb:{normalizar(artista)}"
        cfg = self.cfg.get("theaudiodb", {})
        e = self.cache.get(k)
        if e is not None:
            f = self.tadb_fecha(artista)
            try:
                vigente = f not in ("", "0") and (dt.date.today() - dt.date.fromisoformat(f)).days < int(cfg.get("refrescar_dias", 180))
            except ValueError:             # fecha rota: se trata como antigua, no tumba la fase
                vigente = False
            if vigente:                    # N9.307: lo antiguo sin fecha («0») YA NO se acepta para siempre: se vuelve a pedir y se fecha (con el tope por carga)
                return e.get("v", []) if isinstance(e, dict) else e
        if self.consultas["theaudiodb"] >= int(cfg.get("max_por_carga", 1200)):
            return (e.get("v", []) if isinstance(e, dict) else e) if e is not None else []      # 1200 × 2,2 s ≈ 45 min por carga
        d = self._json("theaudiodb", cfg["url"].format(artista=urllib.parse.quote(artista)))
        if d is None:
            return (e.get("v", []) if isinstance(e, dict) else e) if e is not None else []     # falló la petición: se conserva lo que había
        # con dos artistas del mismo nombre, el nuestro: la ficha dice su número de MusicBrainz
        a = next((x for x in (d or {}).get("artists") or [] if not mbid or (x.get("strMusicBrainzID") or mbid) == mbid), None)
        res = []
        if a and similitud(a.get("strArtist"), artista) >= self.parecido:
            res = list(dict.fromkeys(x for x in (a.get("strGenre"), a.get("strStyle")) if x))
        self.cache[k] = {"v": res, "f": dt.date.today().isoformat()}
        return res
