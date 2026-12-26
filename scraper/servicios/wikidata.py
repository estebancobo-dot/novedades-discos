"""Wikidata: géneros del artista (P136). API pública, sin clave."""
from __future__ import annotations

import re

from .comun import Servicio


class Wikidata(Servicio):
    # E3: `wbgetentities` con hasta `lote` ids por llamada (antes: 1 ficha + hasta 12 etiquetas = 13 llamadas por artista).
    def _lote_wd(self) -> int:
        return max(1, min(50, int((self.cfg.get("wikidata") or {}).get("lote", 50))))

    def _wd_api(self, ids: list[str], props: str) -> dict | None:
        d = self._json("wikidata", f"https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props={props}"
                                   + ("&languages=en|mul" if props == "labels" else "") + f"&ids={'|'.join(ids)}")
        return None if d is None else (d.get("entities") or {})

    def _generos_wd(self, qs: list[str]) -> None:
        """Guarda en la caché los ids de género (P136) de cada Q que aún no se conoce, en lotes."""
        faltan = [q for q in dict.fromkeys(qs) if f"wd:{q}" not in self.cache and f"wdp:{q}" not in self.cache]
        for j in range(0, len(faltan), self._lote_wd()):
            lote = faltan[j:j + self._lote_wd()]
            ents = self._wd_api(lote, "claims")
            if ents is None:
                continue
            for q in lote:
                if q in ents:
                    self.cache[f"wdp:{q}"] = [c["mainsnak"]["datavalue"]["value"]["id"] for c in (ents[q].get("claims") or {}).get("P136", [])
                                              if c.get("mainsnak", {}).get("datavalue")][:12]

    def _etiquetas_wd(self, ids: list[str]) -> None:
        faltan = [q for q in dict.fromkeys(ids) if not self.cache.get(f"wdl:{q}")]
        for j in range(0, len(faltan), self._lote_wd()):
            lote = faltan[j:j + self._lote_wd()]
            ents = self._wd_api(lote, "labels")
            if ents is None:
                continue
            for q in lote:
                nombres = (ents.get(q) or {}).get("labels") or {}
                if nombre := (nombres.get("en") or nombres.get("mul") or {}).get("value"):      # sin nombre no se apunta nada: se pide otra vez en otra carga
                    self.cache[f"wdl:{q}"] = nombre

    def precargar_wikidata(self, urls: list[str]) -> None:
        """Pide de golpe (lotes de 50) los géneros de muchos artistas: así `wikidata()` ya los encuentra en la caché."""
        qs = [m.group(1) for u in urls if (m := re.search(r"(Q\d+)", u or ""))]
        self._generos_wd(qs)
        self._etiquetas_wd([g for q in qs for g in self.cache.get(f"wdp:{q}", [])])

    def wikidata(self, url_wd: str) -> list[str]:
        m = re.search(r"(Q\d+)", url_wd or "")
        if not m:
            return []
        q = m.group(1)
        k = f"wd:{q}"
        if k in self.cache:
            return self.cache[k]
        self._generos_wd([q])
        ids = self.cache.get(f"wdp:{q}")
        if ids is None:                    # la petición falló: no se guarda nada y se reintenta en otra carga
            return []
        self._etiquetas_wd(ids)
        nombres = [n for n in (self.cache.get(f"wdl:{g}") for g in ids) if n]
        if len(nombres) == len(ids):       # si falta alguno, se vuelve a intentar en otra carga
            self.cache[k] = nombres
        return nombres
