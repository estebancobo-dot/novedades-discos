"""Deezer: el disco exacto si MusicBrainz trae su enlace; si no, por nombre. API pública, sin clave."""
from __future__ import annotations

import datetime as dt
import re
import urllib.parse

from ..util import normalizar, similitud
from .comun import Servicio


RX_COLAB = re.compile(r"\s+(?:&|and|vs\.?|feat\.?|ft\.?|with|x|\+|/|special guests?:?)\s+|\s*,\s+", re.I)
RX_EDICION = re.compile(r"\s*[\(\[][^)\]]*(deluxe|edition|remaster|version|expanded|anniversary|bonus)[^)\]]*[\)\]]", re.I)


def artista_principal(a: str) -> str:
    """«Julien Baker & TORRES» → «Julien Baker» (Deezer lista al primero)."""
    return RX_COLAB.split(a)[0].strip() or a


def titulo_base(t: str) -> str:
    """Quita «(Deluxe Edition)», «[Remastered]»…; NO quita «Live»: un directo es otro disco."""
    return RX_EDICION.sub("", t).strip() or t


VERSION_BUSCAR_DEEZER = 2      # súbela al mejorar la comparación de títulos: los discos sin portada que «no estaban en Deezer» se buscan una vez más


def mismo_titulo_escrito(a: str | None, b: str | None, artista: str | None = None) -> bool:
    """El mismo título escrito de otra forma, sin contar espacios («A T M O S P H E R I C S»), el artículo inicial («The Statesboro Revue») ni el nombre del
    artista delante («Sammy Hagar & The Best of All Worlds Band – The Residency»). No vale lo que cambia palabras o números («Vol. 1» y «Vol. 2»)."""
    def pelado(t):
        t = t or ""
        t = normalizar(t.replace(" ", "") if re.fullmatch(r"(\S )+\S", t) else t)      # letras sueltas
        if art := normalizar(artista):
            t = re.sub(rf"^{re.escape(art)}s? (?=.)", "", t)
        return re.sub(r"^(and |the )+", "", t).replace(" ", "")
    x, y = pelado(a), pelado(b)
    return len(x) >= 4 and x == y


def es_adelanto(dz: dict | None) -> bool:
    """¿La ficha de Deezer es la de un sencillo? Con el mismo nombre que un álbum, es su adelanto (N9.603)."""
    return bool(dz) and dz.get("tipo") == "single" and int(dz.get("pistas") or 1) <= 3


def poner_deezer(d: dict, dz: dict) -> None:
    """La ficha de Deezer en el disco. Si antes tenía la de otro disco (emparejado por nombre), sus canciones, su portada y su enlace se van con ella."""
    viejo = d.get("deezer") or {}
    if viejo.get("id") and viejo["id"] != dz["id"]:
        d["canciones"] = []
        if d.get("portada") and d["portada"] == viejo.get("portada"):
            d["portada"] = None
        if (d.get("enlaces") or {}).get("deezer") == viejo.get("url"):
            d["enlaces"]["deezer"] = dz.get("url")
    d["deezer"] = dz


def completar_con_deezer(d: dict, ex: "Deezer", cfg: dict) -> bool:
    """R26: sello y fecha exacta desde la ficha del disco en Deezer, solo si lo encontrado es el disco completo (no el
    sencillo de adelanto) y, para la fecha, solo si cae cerca de la aproximada (la de la reseña). → True si cambió."""
    dz = d.get("deezer") or {}
    if dz.get("tipo") != "album" or (d.get("sello") and d.get("fecha_exacta", True)):
        return False
    det = ex.deezer_disco(dz.get("id"))
    if det.get("tipo") != "album":
        return False
    cambio = False
    if not d.get("sello") and det.get("sello"):
        d["sello"], d["sello_origen"] = det["sello"], "deezer"
        cambio = True
    if not d.get("fecha_exacta", True) and det.get("fecha"):
        try:
            dias = abs((dt.date.fromisoformat(det["fecha"]) - dt.date.fromisoformat(d["fecha"])).days)
        except ValueError:
            dias = None
        if dias is not None and (dias <= int(cfg.get("dias_fecha_cercana", 60)) or d.get("fecha_origen") == "lista"):      # de una lista solo se sabía el año
            d["fecha"], d["fecha_exacta"], d["fecha_origen"] = det["fecha"], True, "deezer"
            cambio = True
    return cambio


class Deezer(Servicio):
    def _toca_reintentar_deezer(self, previo: dict, fecha: str | None, dias: int) -> bool:
        """N9.103-2.11: un «no está en Deezer» se reintenta cada `reintentar_dias`, pero con fecha de lanzamiento solo mientras
        estemos entre fecha−antes y fecha+despues (data/config.yaml → deezer.ventana_reintento): un disco que no apareció en 3 semanas
        no va a aparecer, y reintentarlo cada semana eran ~5.800 llamadas por carga. Sin fecha, como antes."""
        _no = previo.get("_no", "")
        if _no and _no > (dt.date.today() - dt.timedelta(days=dias)).isoformat():
            return False                                   # preguntado hace menos de `reintentar_dias`
        v = (self.cfg.get("deezer") or {}).get("ventana_reintento")
        if not v or not fecha or not _no:
            return True                                    # sin ventana configurada, sin fecha, o entrada antigua sin fecha: como antes
        try:
            f = dt.date.fromisoformat(fecha[:10])
        except ValueError:
            return True
        hoy = dt.date.today()
        return f - dt.timedelta(days=int(v.get("antes_dias", 7))) <= hoy <= f + dt.timedelta(days=int(v.get("despues_dias", 14)))

    def deezer(self, artista: str, titulo: str, fecha: str | None = None, sin_portada: bool = False) -> dict:
        """Disco en Deezer (API pública, sin clave): enlace, tipo (album/ep/single),
        fecha, pistas y portada. Sirve también para el reproductor de 30 s."""
        k = f"dz:{normalizar(artista)}|{normalizar(titulo)}"
        previo = self.cache.get(k)
        dias = int((self.cfg.get("deezer") or {}).get("reintentar_dias", 7))
        adelanto = es_adelanto(previo)              # N9.603: el sencillo de adelanto con el nombre del álbum no vale para siempre: el álbum aparece cuando sale
        if previo and not previo.get("_no") and not (adelanto and self._toca_reintentar_deezer({"_no": previo.get("visto") or "2000-01-01"}, fecha, dias)):
            return previo
        # "no está en Deezer" caduca: un disco anunciado aparece en Deezer el día que sale (antes se guardaba
        # para siempre y 438 discos ya publicados se quedaban sin portada; 29-nov-2026)
        # y si se buscó antes de que saliera el disco, se vuelve a buscar en cuanto sale (4-dic: 228 sin portada)
        hoy_iso = dt.date.today().isoformat()
        buscado_antes = bool(previo and fecha and previo.get("_no", "") < fecha <= hoy_iso)
        otra_vez = sin_portada and bool(previo) and int(previo.get("v") or 1) < VERSION_BUSCAR_DEEZER      # N9.596: una vez más con la comparación nueva, solo los que no tienen foto
        if previo is not None and not adelanto and not buscado_antes and not otra_vez and not self._toca_reintentar_deezer(previo, fecha, dias):
            return {}
        mejor, puntos = None, 0.0
        # primero la búsqueda exacta (artista y disco); si no da nada, la libre (Deezer es estricto con los signos)
        for q in (f'artist:"{artista}" album:"{titulo}"', f"{artista} {titulo}"):
            d = self._json("deezer", f"https://api.deezer.com/search/album?limit=10&q={urllib.parse.quote(q)}")
            if d is None:
                return previo if adelanto else {}
            for a in d.get("data", []):
                st, sa = similitud(a.get("title"), titulo), similitud((a.get("artist") or {}).get("name"), artista)
                p = st + sa + 0.001 * {"album": 2, "ep": 1}.get(a.get("record_type"), 0)      # con el mismo nombre, el álbum antes que su sencillo
                if sa >= self.parecido and st < self.parecido and mismo_titulo_escrito(a.get("title"), titulo, artista):
                    st, p = self.parecido, self.parecido + sa
                if min(st, sa) >= self.parecido and p > puntos:
                    mejor, puntos = a, p
            if mejor:
                break
        if not mejor:                      # N0.19: colaboraciones y «(Deluxe Edition)»: 15 de 60 de los que fallaban se rescatan
            art2, tit2 = artista_principal(artista), titulo_base(titulo)
            if (art2, tit2) != (artista, titulo):
                d = self._json("deezer", f'https://api.deezer.com/search/album?limit=10&q={urllib.parse.quote(f"artist:{chr(34)}{art2}{chr(34)} album:{chr(34)}{tit2}{chr(34)}")}')
                for a in (d or {}).get("data", []):
                    st, sa = similitud(a.get("title"), tit2), similitud((a.get("artist") or {}).get("name"), art2)
                    if min(st, sa) >= self.parecido and st + sa > puntos:
                        mejor, puntos = a, st + sa
        res = {"_no": dt.date.today().isoformat(), "v": VERSION_BUSCAR_DEEZER}
        if mejor:
            res = self._ficha_deezer(mejor)
        elif adelanto:
            res = dict(previo)
        if es_adelanto(res):
            res["visto"] = dt.date.today().isoformat()
        self.cache[k] = res
        return {} if res.get("_no") else res

    def deezer_exacto(self, enlace: str | None, artista: str, titulo: str) -> dict:
        """N9.103-2.9: el disco del enlace que da MusicBrainz, sin buscar por texto (que confundía «Odyssey of Noise Vol. IV» y «Vol. V»). Si lo
        encontrado antes por nombre ya es ese mismo disco, no se pide nada. {} = sin enlace o Deezer ya no lo tiene: se busca por nombre."""
        m = re.search(r"deezer\.com/(?:[a-z-]+/)?album/(\d+)", enlace or "")
        if not m:
            return {}
        k = f"dzi:{m.group(1)}"
        for previo in (self.cache.get(k), self.cache.get(f"dz:{normalizar(artista)}|{normalizar(titulo)}")):
            if previo and str(previo.get("id")) == m.group(1):
                return previo
        if self.cache.get(k):                       # «no está» de otra carga
            if not self._toca_reintentar_deezer(self.cache[k], None, int((self.cfg.get("deezer") or {}).get("reintentar_dias", 7))):
                return {}
        d = self._json("deezer", f"https://api.deezer.com/album/{m.group(1)}")
        if d is None:
            return {}
        self.cache[k] = self._ficha_deezer(d) if d.get("id") else {"_no": dt.date.today().isoformat()}
        return self.cache[k] if d.get("id") else {}

    @staticmethod
    def _ficha_deezer(a: dict) -> dict:
        return {"id": a["id"], "url": a.get("link"), "tipo": a.get("record_type"), "pistas": a.get("nb_tracks"), "portada": a.get("cover_medium"),
                "portada_grande": a.get("cover_xl") or a.get("cover_big")}

    def canciones_deezer(self, album_id) -> list[dict]:
        """Lista de canciones del disco en Deezer (API pública, sin clave): [{"t": título, "s": segundos, "i": id de
        la canción en Deezer (para su enlace, deezer.com/track/<i>), "r": «rank» de Deezer (popularidad de la canción,
        N9.29; None si no lo trae)}]. Las guardadas sin "i" (antes del 29-nov) se
        completan con la respuesta ya guardada de Deezer, sin volver a pedirla si está."""
        if not album_id:
            return []
        k = f"dzc:{album_id}"
        if k in self.cache and all("i" in c and "r" in c for c in self.cache[k]):
            return self.cache[k]
        url = f"https://api.deezer.com/album/{album_id}/tracks?limit=100"
        d = self._guardada(url) or self._json("deezer", url)
        if d is None:
            return self.cache.get(k, [])
        res = [{"t": x.get("title_short") or x.get("title"), "s": x.get("duration"), "i": x.get("id"), "r": x.get("rank")}
               for x in sorted(d.get("data", []), key=lambda x: (x.get("disk_number") or 1, x.get("track_position") or 0))
               if x.get("title")]
        self.cache[k] = res
        return res

    def deezer_disco(self, album_id) -> dict:
        """Ficha del disco en Deezer (API pública, sin clave): sello, fecha de salida y tipo (album, single, ep)."""
        if not album_id:
            return {}
        k = f"dza:{album_id}"
        if k in self.cache and "generos" in self.cache[k]:
            return self.cache[k]
        d = self._json("deezer", f"https://api.deezer.com/album/{album_id}")
        if d is None or d.get("error"):
            return self.cache.get(k, {})
        generos = [g["name"] for g in (d.get("genres") or {}).get("data", []) if g.get("name")]     # N0.19: 39 de 40 sin etiquetas los tenían
        res = {x: v for x, v in {"sello": (d.get("label") or "").strip() or None, "fecha": d.get("release_date"),
                                  "tipo": d.get("record_type")}.items() if v}
        res["generos"] = generos
        self.cache[k] = res
        return res
