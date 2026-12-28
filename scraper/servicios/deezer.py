"""Deezer: el disco exacto si MusicBrainz trae su enlace; si no, por nombre. API pública, sin clave."""
from __future__ import annotations

import datetime as dt
import re
import urllib.parse

from .. import origenes
from ..consolidar import SOBRAN_EN_EL_NOMBRE
from ..util import mismos_numeros, normalizar, similitud
from .comun import Servicio


RX_COLAB = re.compile(r"\s+(?:&|and|vs\.?|feat\.?|ft\.?|with|x|\+|/|special guests?:?)\s+|\s*[,;]\s+|\s*[×|]\s*", re.I)
RX_EDICION = re.compile(r"\s*[\(\[][^)\]]*(deluxe|edition|remaster|version|expanded|anniversary|bonus)[^)\]]*[\)\]]", re.I)


def artista_principal(a: str) -> str:
    """«Julien Baker & TORRES» → «Julien Baker» (Deezer lista al primero)."""
    return RX_COLAB.split(a)[0].strip() or a


def titulo_base(t: str) -> str:
    """Quita «(Deluxe Edition)», «[Remastered]»…; NO quita «Live»: un directo es otro disco."""
    return RX_EDICION.sub("", t).strip() or t


VERSION_BUSCAR_DEEZER = 3      # súbela al mejorar la comparación de títulos: los discos sin portada que «no estaban en Deezer» se buscan una vez más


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


def _dentro(a: str | None, b: str | None) -> bool:
    x, y = (set(normalizar(t).split()) - SOBRAN_EN_EL_NOMBRE for t in (a, b))
    return bool(x and y and (x <= y or y <= x))


def puntos_ficha(a: dict, artista: str, titulo: str, pistas: int | None, umbral: float) -> float:
    """Cuánto se parece una ficha de Deezer al disco que se busca (0 = es otro). N9.672: medido con 6.426 discos y 11 búsquedas reales de volúmenes:
    con los números y las canciones acierta las 11; solo por letras, 3."""
    if not mismos_numeros(a.get("title"), titulo):
        return 0.0
    nombre, n = (a.get("artist") or {}).get("name"), a.get("nb_tracks")
    st, sa = similitud(a.get("title"), titulo), similitud(nombre, artista)
    if st < umbral and mismo_titulo_escrito(a.get("title"), titulo, artista):
        st = umbral
    if sa < umbral <= st and pistas and n and abs(pistas - n) <= 1 and _dentro(nombre, artista):      # «Suede» y «The London Suede»: mismo título y mismas canciones
        sa = umbral
    if min(st, sa) < umbral:
        return 0.0
    cerca = 0.15 * (1 - abs(pistas - n) / max(pistas, n)) if pistas and n else 0
    return st + sa + cerca + 0.001 * {"album": 2, "ep": 1}.get(a.get("record_type"), 0)      # con el mismo nombre, el álbum antes que su sencillo


def es_adelanto(dz: dict | None) -> bool:
    """¿La ficha de Deezer es la de un sencillo? Con el mismo nombre que un álbum, es su adelanto (N9.603)."""
    return bool(dz) and dz.get("tipo") == "single" and int(dz.get("pistas") or 1) <= 3


def quitar_deezer(d: dict) -> None:
    """La ficha era de otro disco (emparejado por nombre): se va con todo lo que trajo (canciones, portada, enlace, nº de canciones, sello y fecha)."""
    viejo = d.pop("deezer", None) or {}
    if d.get("canciones_origen") != "musicbrainz":
        d["canciones"] = []
    if d.get("portada") and d["portada"] == viejo.get("portada"):
        d["portada"] = None
    if (d.get("enlaces") or {}).get("deezer") == viejo.get("url"):
        d["enlaces"].pop("deezer")
    if d.get("pistas") and d["pistas"] == viejo.get("pistas") and d.get("pistas_origen") != "musicbrainz":
        origenes.poner(d, "pistas", None, None)
    if d.get("sello_origen") == "deezer":
        d["sello"] = d["sello_origen"] = None
    if d.get("fecha_origen") == "deezer":
        d["fecha_exacta"] = False


def sello_de_deezer(discos: list[dict], cache: dict) -> int:
    """N9.692: un sello que no se sabe de dónde salió es el de su ficha de Deezer si ya la leímos entera; si allí se escribe de otra forma, vale la de allí, que sí tiene
    dueño. Sin pedir nada. → cuántos."""
    n = 0
    for d in discos:
        suyo = (cache.get(f"dza:{(d.get('deezer') or {}).get('id')}") or {}).get("sello")
        if suyo and origenes.sin_dueno(d, "sello"):
            origenes.poner(d, "sello", suyo, "deezer")
            n += 1
    return n


def quitar_deezer_ajeno(discos: list[dict]) -> int:
    """N9.672: un álbum de Deezer no puede ser de dos discos nuestros (lo que es el mismo disco ya lo ha juntado consolidar.py). Es del que anunció la propia Deezer; el otro
    se unió por el parecido del nombre («Live: Waves From The Underground» llevaba la portada del de estudio). Si no se sabe de cuál es, no se toca."""
    de, quitados = {}, 0
    for d in discos:
        if n := (d.get("deezer") or {}).get("id"):
            de.setdefault(n, []).append((d, any(f.get("id") == "radar_deezer" for f in d.get("fuentes") or [])))
    for ds in de.values():
        if len(ds) > 1 and sum(suyo for _, suyo in ds) == 1:
            for d in (d for d, suyo in ds if not suyo):
                quitar_deezer(d)
                quitados += 1
    return quitados


def poner_deezer(d: dict, dz: dict) -> None:
    """La ficha de Deezer en el disco, sin nada de la anterior si era de otro."""
    viejo = d.get("deezer") or {}
    if viejo.get("id") and viejo["id"] != dz["id"]:
        tenia_enlace = (d.get("enlaces") or {}).get("deezer") == viejo.get("url")
        quitar_deezer(d)
        if tenia_enlace and dz.get("url"):
            d.setdefault("enlaces", {})["deezer"] = dz["url"]
    d["deezer"] = {k: v for k, v in dz.items() if k not in ("titulo", "pedido")}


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

    def deezer(self, artista: str, titulo: str, fecha: str | None = None, sin_portada: bool = False, pistas: int | None = None) -> dict:
        """Disco en Deezer (API pública, sin clave): enlace, tipo (album/ep/single),
        fecha, pistas y portada. Sirve también para el reproductor de 30 s."""
        k = self._clave(artista, titulo)
        previo = self.cache.get(k)
        dias = int((self.cfg.get("deezer") or {}).get("reintentar_dias", 7))
        adelanto = es_adelanto(previo)              # N9.603: el sencillo de adelanto con el nombre del álbum no vale para siempre: el álbum aparece cuando sale
        por_mirar = bool(previo) and not previo.get("_no") and self._por_mirar(previo, titulo, pistas)
        if previo and not previo.get("_no") and not por_mirar and not (adelanto and self._toca_reintentar_deezer({"_no": previo.get("visto") or "2000-01-01"}, fecha, dias)):
            return previo
        # "no está en Deezer" caduca: un disco anunciado aparece en Deezer el día que sale (antes se guardaba
        # para siempre y 438 discos ya publicados se quedaban sin portada; 29-nov-2026)
        # y si se buscó antes de que saliera el disco, se vuelve a buscar en cuanto sale (4-dic: 228 sin portada)
        hoy_iso = dt.date.today().isoformat()
        buscado_antes = bool(previo and fecha and previo.get("_no", "") < fecha <= hoy_iso)
        otra_vez = sin_portada and bool(previo) and int(previo.get("v") or 1) < VERSION_BUSCAR_DEEZER      # N9.596: una vez más con la comparación nueva, solo los que no tienen foto
        anunciado = sin_portada and (fecha or "") > hoy_iso      # sin foto y por salir: cada `reintentar_dias` hasta que salga, no solo la última semana (27-dic: 176 de 375 sin portada)
        if previo is not None and not adelanto and not por_mirar and not buscado_antes and not otra_vez and not self._toca_reintentar_deezer(previo, None if anunciado else fecha, dias):
            return {}
        mejor, puntos = None, 0.0
        # primero la búsqueda exacta (artista y disco); si no da nada, la libre (Deezer es estricto con los signos)
        for q in (f'artist:"{artista}" album:"{titulo}"', f"{artista} {titulo}"):
            d = self._json("deezer", f"https://api.deezer.com/search/album?limit=10&q={urllib.parse.quote(q)}")
            if d is None:
                return previo if adelanto or por_mirar else {}
            for a in d.get("data", []):
                if (p := puntos_ficha(a, artista, titulo, pistas, self.parecido)) > puntos:
                    mejor, puntos = a, p
            if mejor:
                break
        if not mejor:                      # N0.19: colaboraciones y «(Deluxe Edition)»: 15 de 60 de los que fallaban se rescatan
            art2, tit2 = artista_principal(artista), titulo_base(titulo)
            if (art2, tit2) != (artista, titulo):
                d = self._json("deezer", f'https://api.deezer.com/search/album?limit=10&q={urllib.parse.quote(f"artist:{chr(34)}{art2}{chr(34)} album:{chr(34)}{tit2}{chr(34)}")}')
                if d is None:                  # no contestó: no es un «no está»
                    return previo if adelanto or por_mirar else {}
                for a in d.get("data", []):
                    if (p := puntos_ficha(a, art2, tit2, pistas, self.parecido)) > puntos:
                        mejor, puntos = a, p
        res = {"_no": dt.date.today().isoformat(), "v": VERSION_BUSCAR_DEEZER}
        if mejor:
            res = self._ficha_deezer(mejor)
        elif por_mirar:
            res["fuera"] = previo["id"]                     # la guardada era de otro disco: `poner_de_deezer` se la quita
        elif adelanto:
            res = dict(previo)
        if es_adelanto(res):
            res["visto"] = dt.date.today().isoformat()
        self.cache[k] = res
        return {} if res.get("_no") else res

    @staticmethod
    def _clave(artista: str, titulo: str) -> str:
        """Sin letras latinas `normalizar` no deja nada, y todos esos discos compartían la misma casilla."""
        return "dz:" + "|".join(normalizar(x) or (x or "").casefold().strip() for x in (artista, titulo))

    @staticmethod
    def _por_mirar(previo: dict, titulo: str, pistas: int | None) -> bool:
        """N9.672: una ficha encontrada por nombre valía para siempre, también la de otro volumen. Las guardadas sin su título se buscan otra vez, una sola,
        si nuestro título lleva número o no tienen las mismas canciones (unas 700 de 8.056)."""
        if "titulo" in previo:
            return not mismos_numeros(previo["titulo"], titulo)
        return not mismos_numeros(titulo, "") or bool(pistas and previo.get("pistas") and pistas != previo["pistas"])

    def deezer_fuera(self, artista: str, titulo: str):
        """El número de la ficha que se le dio a este disco y era de otro."""
        return (self.cache.get(self._clave(artista, titulo)) or {}).get("fuera")

    def deezer_exacto(self, enlace: str | None, artista: str, titulo: str, pistas: int | None = None) -> dict:
        """N9.103-2.9: el disco del enlace que da MusicBrainz, sin buscar por texto (que confundía «Odyssey of Noise Vol. IV» y «Vol. V»). Si lo
        encontrado antes por nombre ya es ese mismo disco, no se pide nada. {} = sin enlace o Deezer ya no lo tiene: se busca por nombre.
        El enlace que puso nuestra propia búsqueda no es exacto: si su ficha está por mirar, se lee, y con otro número en el título no vale («Fiend I» llevaba la de «Fiend II»)."""
        m = re.search(r"deezer\.com/(?:[a-z-]+/)?album/(\d+)", enlace or "")
        if not m:
            return {}
        k, por_nombre = f"dzi:{m.group(1)}", self.cache.get(self._clave(artista, titulo)) or {}
        nuestro = str(por_nombre.get("id")) == m.group(1)
        if nuestro and not self._por_mirar(por_nombre, titulo, pistas):
            return por_nombre
        previo = self.cache.get(k) or {}
        if m.group(1) not in (str(previo.get("id")), previo.get("pedido")) or nuestro and "titulo" not in previo:
            if previo.get("_no") and not self._toca_reintentar_deezer(previo, None, int((self.cfg.get("deezer") or {}).get("reintentar_dias", 7))):
                return {}                               # «no está» de otra carga
            d = self._json("deezer", f"https://api.deezer.com/album/{m.group(1)}")
            if d is None:
                return {}
            # Deezer junta discos repetidos y contesta con otro número: si no se apunta el pedido, se vuelve a preguntar en cada carga (474 discos)
            previo = self.cache[k] = {**self._ficha_deezer(d), "pedido": m.group(1)} if d.get("id") else {"_no": dt.date.today().isoformat()}
        return {} if previo.get("_no") or nuestro and not mismos_numeros(previo.get("titulo"), titulo) else previo

    def con_su_foto(self, ficha: dict) -> dict:
        """Un disco anunciado está en Deezer antes que su portada, y la ficha guardada sin foto valía para siempre (27-dic: 33 discos, entre ellos lo nuevo de Simple Minds
        y Staind). Se vuelve a pedir cada `reintentar_dias` hasta que la tenga; la ficha es la de la caché: lo que se le pone, queda."""
        k, hoy = f"dzf:{ficha['id']}", dt.date.today()
        if ficha.get("portada") or (self.cache.get(k) or "") > (hoy - dt.timedelta(days=int((self.cfg.get("deezer") or {}).get("reintentar_dias", 7)))).isoformat():
            return ficha
        d = self._json("deezer", f"https://api.deezer.com/album/{ficha['id']}")
        if d is not None:
            self.cache[k] = hoy.isoformat()
            ficha.update({c: v for c, v in self._ficha_deezer({**d, "id": ficha["id"]}).items() if c.startswith("portada") and v})
        return ficha

    @staticmethod
    def _ficha_deezer(a: dict) -> dict:
        return {"id": a["id"], "titulo": a.get("title"), "url": a.get("link"), "tipo": a.get("record_type"), "pistas": a.get("nb_tracks"), "portada": a.get("cover_medium"),
                "portada_grande": a.get("cover_xl") or a.get("cover_big")}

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
