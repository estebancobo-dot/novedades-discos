"""Etiquetas extra para clasificar:  python -m scraper.enriquecer

Solo para los discos que, con lo ya recogido, no tienen ningún subgénero
(o solo subgéneros frontera). Consulta, por este orden y según data/config.yaml:
  - Wikidata: géneros del artista (P136). API pública, sin clave.
  - Discogs: estilos del disco. API pública; sin clave solo por identificador
    (el enlace sale de MusicBrainz); con DISCOGS_TOKEN también busca.
  - Deezer: el disco exacto si MusicBrainz trae su enlace; si no, por nombre. TheAudioDB: género del artista, si nada de lo anterior lo resolvió.
El resultado se guarda en cada candidato (etiquetas_extra) y en una caché."""
from __future__ import annotations

import datetime as dt
import json
from concurrent.futures import ThreadPoolExecutor
import os
import re
import threading
import time
import urllib.parse
from collections import Counter

from .bandcamp import Bandcamp
from .clasificar import Taxonomia, cargar_mapeo, clasificar_disco
from . import datos_io
from . import cache_almacen
from .cache_almacen import registro_guardado as _registro_guardado
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .resenas import fusionar_resenas, leer_agregador
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .musicbrainz import artistas_conocidos
from .punto_control import registrar, volcar_unidades
from .util import normalizar, similitud


RX_COLAB = re.compile(r"\s+(?:&|and|vs\.?|feat\.?|ft\.?|with|x|\+|/|special guests?:?)\s+|\s*,\s+", re.I)
RX_EDICION = re.compile(r"\s*[\(\[][^)\]]*(deluxe|edition|remaster|version|expanded|anniversary|bonus)[^)\]]*[\)\]]", re.I)


def artista_principal(a: str) -> str:
    """«Julien Baker & TORRES» → «Julien Baker» (Deezer lista al primero)."""
    return RX_COLAB.split(a)[0].strip() or a


def titulo_base(t: str) -> str:
    """Quita «(Deluxe Edition)», «[Remastered]»…; NO quita «Live»: un directo es otro disco."""
    return RX_EDICION.sub("", t).strip() or t


class Extras:
    def __init__(self, nav: Navegador, cfg: dict, ruta_cache: str):
        self.nav, self.cfg, self.ruta = nav, cfg, ruta_cache
        self.cache = json.load(open(ruta_cache, encoding="utf-8")) if os.path.exists(ruta_cache) else {}
        self.parecido = float(cfg.get("similitud_minima", 0.86))      # nombre y título que devuelve una búsqueda por texto: lo que se tienen que parecer
        self.guardado = time.monotonic()
        self.bloqueos: dict[str, str] = {}
        self.consultas = Counter()   # peticiones que llegaron a la capa HTTP (con caché incluida): las usan los topes
        self.reales = Counter()      # las que salieron a la red (R10/E1: contadores honestos, por servicio)
        self.de_cache = Counter()    # las contestadas con la caché HTTP
        self.consultas_omitidas = Counter()   # E2: preguntas que no hizo falta hacer (ya resuelto con otras fuentes)
        self.fallos = Counter()      # E6: sin respuesta útil (estado ≠ 200, corte de red o JSON roto), por servicio
        self.vacias = Counter()      # E6: respondió 200 con un JSON vacío ({} o []): señal de formato cambiado o servicio caído
        self.estado_ultimo = threading.local()   # E7: estado HTTP de la última petición de ESTE hilo (404 ≠ error)

    def guardar_a_ratos(self) -> bool:
        """N9.103-2.15: escribir el fichero entero cuesta 1,4 s (25 MB) y se hacía cada 100 discos: unos 4 min por carga completa. Ahora, como mucho una
        vez cada `guardar_cada_seg`; al parar o al terminar se guarda siempre."""
        if time.monotonic() - self.guardado < float(self.cfg.get("guardar_cada_seg", 60)):
            return False
        self.guardar()
        return True

    def guardar(self):
        self.guardado = time.monotonic()
        for _ in range(5):          # otro hilo puede estar añadiendo una entrada justo ahora
            try:
                guardar_json(self.ruta, dict(self.cache), ensure_ascii=False, indent=0, sort_keys=True)
                return
            except RuntimeError:
                continue

    def _contar(self, servicio: str, r) -> None:
        self.consultas[servicio] += 1
        if not hasattr(self, "reales"):
            self.reales, self.de_cache = Counter(), Counter()
        (self.de_cache if getattr(r, "desde_cache", False) else self.reales)[servicio] += 1

    def _json(self, servicio: str, url: str, cab: dict | None = None):
        self.estado_ultimo.v = None
        if servicio in self.bloqueos:
            return None
        try:
            r = self.nav.get(url, acepta="application/json")
        except Bloqueado as e:
            self.bloqueos[servicio] = str(e)
            return None
        except (Prohibido, ConnectionError):
            self.fallos[servicio] += 1
            return None
        self._contar(servicio, r)
        self.estado_ultimo.v = r.estado
        if r.estado != 200:
            self.fallos[servicio] += 1
            return None
        try:
            d = json.loads(r.texto)
        except ValueError:
            self.fallos[servicio] += 1
            return None
        if not d:
            self.vacias[servicio] += 1
        return d

    def avisos(self) -> list[str]:
        """E6: servicios que contestaron sin nada útil en más de `aviso_vacio_pct` % de sus llamadas (con un mínimo de llamadas):
        suele ser un formato cambiado o un servicio caído; se anota en estado_fuentes.json y se imprime."""
        pct, minimo = float(self.cfg.get("aviso_vacio_pct", 80)), int(self.cfg.get("aviso_vacio_min_llamadas", 30))
        out = []
        for sv, n in sorted(self.consultas.items()):
            malas = self.fallos[sv] + self.vacias[sv]
            if n >= minimo and malas * 100 / max(n, 1) > pct:
                out.append(f"{sv}: {malas} de {n} respuestas sin datos ({round(malas * 100 / n)} %)")
        return out

    # E7: «no existe» (404) también se recuerda, con caducidad, para no repetir la pregunta cada día
    def _no_existe(self, clave: str) -> bool:
        f = self.cache.get(f"no404:{clave}")
        dias = int((self.cfg.get("discogs") or {}).get("reintento_404_dias", 60))
        try:
            return bool(f) and (dt.date.today() - dt.date.fromisoformat(f)).days < dias
        except ValueError:
            return False

    def _recordar_404(self, clave: str) -> None:
        if getattr(self.estado_ultimo, "v", None) == 404:
            self.cache[f"no404:{clave}"] = dt.date.today().isoformat()

    # ------------------------------------------------------------ Wikidata
    # E3: `wbgetentities` con hasta `lote` ids por llamada (antes: 1 ficha + hasta 12 etiquetas = 13 llamadas por artista).
    def _lote_wd(self) -> int:
        return max(1, min(50, int((self.cfg.get("wikidata") or {}).get("lote", 50))))

    def _wd_api(self, ids: list[str], props: str) -> dict | None:
        d = self._json("wikidata", f"https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props={props}"
                                   + ("&languages=en" if props == "labels" else "") + f"&ids={'|'.join(ids)}")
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
        faltan = [q for q in dict.fromkeys(ids) if f"wdl:{q}" not in self.cache]
        for j in range(0, len(faltan), self._lote_wd()):
            lote = faltan[j:j + self._lote_wd()]
            ents = self._wd_api(lote, "labels")
            if ents is None:
                continue
            for q in lote:
                self.cache[f"wdl:{q}"] = ((ents.get(q) or {}).get("labels", {}).get("en") or {}).get("value")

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
        self.cache[k] = [n for n in (self.cache.get(f"wdl:{g}") for g in ids) if n]
        return self.cache[k]

    # -------------------------------------------------------------- Discogs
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
        mejor = max(d.get("releases", []), key=lambda r: similitud(r.get("title"), titulo), default=None)
        res = []
        if mejor and similitud(mejor.get("title"), titulo) >= self.parecido:
            tipo = "master" if mejor.get("type") == "master" else "release"
            res = self._discogs_estilos(tipo, str(mejor["id"]))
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

    # ---------------------------------------------------------------- Deezer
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

    def _guardada(self, url: str) -> dict | None:
        """La respuesta de una petición anterior guardada en data/cache/http (sin mirar su edad)."""
        r = _registro_guardado(self.nav, url)
        try:
            return json.loads(r["texto"]) if r and r.get("estado") == 200 else None
        except (ValueError, KeyError, TypeError):
            return None

    # ----------------------------------------------------------------- Tidal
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

    # ----------------------------------------------------------- TheAudioDB
    def tadb_fecha(self, artista: str) -> str:
        """E2: cuándo se preguntó por última vez por el artista ('' = nunca; una entrada antigua, sin fecha, = '0')."""
        e = self.cache.get(f"tadb:{normalizar(artista)}")
        return "" if e is None else (e.get("f", "0") if isinstance(e, dict) else "0")

    def theaudiodb(self, artista: str) -> list[str]:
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
        a = next(iter((d or {}).get("artists") or []), None)
        res = []
        if a and similitud(a.get("strArtist"), artista) >= self.parecido:
            res = list(dict.fromkeys(x for x in (a.get("strGenre"), a.get("strStyle")) if x))
        self.cache[k] = {"v": res, "f": dt.date.today().isoformat()}
        return res


def fusionar_etiquetas_extra(previas: list[dict] | None, nuevas: list[dict]) -> list[dict]:
    """N9.103-2.3: las etiquetas extra se ACUMULAN (no se rehacen de cero): lo ya guardado se conserva y se añade lo nuevo, sin repetir
    (misma etiqueta normalizada y mismo origen). Idempotente: aplicarla dos veces da lo mismo. Así un disco no pierde las de
    TheAudioDB cuando esa pasada llega a su tope de consultas."""
    salida, vistas = [], set()
    for e in list(previas or []) + list(nuevas or []):
        clave = (normalizar(e.get("etiqueta")), e.get("origen"))
        if clave in vistas:
            continue
        vistas.add(clave)
        salida.append(e)
    return salida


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


VERSION_PORTADA_PAGINA = 2     # súbela al mejorar lectores.portada_de_pagina: lo recordado como «sin portada» se vuelve a mirar (Empath, N9.576)


def portada_de_bandcamp(d: dict, bc, candado) -> str | None:
    """N9.596: sin foto en ningún otro sitio, la de su página de Bandcamp, si MusicBrainz enlaza esa página (63 de los 721 sin portada, 23-dic). De una en una:
    el ritmo permitido es una página cada 4 s."""
    url = (d.get("enlaces") or {}).get("bandcamp") or ""
    if "/album/" not in url:
        return None
    with candado:
        return (bc.disco(d.get("titulo"), url, None) or {}).get("portada")


def portada_de_resena(d: dict, nav, roles: dict, vistas: dict | None = None, dias: int = 180) -> str | None:
    """J1 (4-dic): sin portada en Deezer ni Cover Art Archive, la imagen principal de la página de su reseña
    (solo si el archivo lleva el título del disco o "cover"; lectores.portada_de_pagina).
    N9.551: `vistas` recuerda las páginas leídas sin portada, para no pedirlas otra vez en `dias`."""
    from .lectores import portada_de_pagina
    vistas = {} if vistas is None else vistas
    caduca = (dt.date.today() - dt.timedelta(days=dias)).isoformat()
    for r in (d.get("resenas") or []) + (d.get("fuentes") or []):
        url, fid = r.get("url"), (r.get("fuente") or r.get("id") or "")
        if not url or roles.get(fid.split(":")[0]) != "resena":
            continue
        k = f"sinp{VERSION_PORTADA_PAGINA}:{normalizar(d.get('titulo'))}|{url}"
        if (vistas.get(k) or "") > caduca:
            continue
        try:
            pag = nav.get(url)
        except Exception:
            continue
        if pag.estado == 200:
            img = portada_de_pagina(pag.texto, d.get("titulo"))
            if img:
                return img
        if pag.estado in (200, 404, 410):
            vistas[k] = dt.date.today().isoformat()
    return None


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


def completar_con_deezer(d: dict, ex: "Extras", cfg: dict) -> bool:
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
        if dias is not None and dias <= int(cfg.get("dias_fecha_cercana", 60)):
            d["fecha"], d["fecha_exacta"], d["fecha_origen"] = det["fecha"], True, "deezer"
            cambio = True
    return cambio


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


def procesar_seguro(procesar, errores: list):
    """N9.307: envuelve `procesar(disco)`: si falla (fecha rota, campo ausente…) el disco se aparta con su motivo y la fase sigue."""
    def f(d):
        try:
            return procesar(d)
        except Exception as e:      # noqa: BLE001 — cualquier fallo de UN disco no debe tirar la fase entera
            errores.append({"disco": f"{d.get('artista')} – {d.get('titulo')}", "motivo": f"{type(e).__name__}: {e}"[:200]})
            return 0, 0
    return f


def main():
    config = cargar_config()
    R = config["rutas"]
    cfg = config["enriquecimiento"].get("etiquetas_extra") or {}
    tax = Taxonomia(cargar_yaml(R["taxonomia"]))
    mapeo = cargar_mapeo(ruta(R["mapeo_etiquetas"]))
    nav = Navegador(config, RAIZ)
    ex = Extras(nav, cfg, ruta(R["cache_etiquetas_extra"]))
    registrar(ex.guardar)                         # N9.307: si la paran a mitad (SIGTERM) se vacía la caché (como hace recoger)
    aplicar_intervalo_con_clave(nav, cfg)
    mb = cache_almacen.musicbrainz(config)        # N9.102-P3: del almacén (o del JSON si está apagado)
    datos_io.preparar(config, "enriquecer")       # N9.102-P4: contrato (lee candidatos del almacén)
    candidatos = datos_io.leer(config, "candidato")
    artistas_de = {v["rg"]: v.get("artistas_id", []) for k, v in mb.items() if k.startswith("rg:") and v.get("rg")}
    por_nombre = artistas_conocidos(mb)         # artista ya identificado por otros discos suyos (Pretenders: «Outlaw» no sale, «Alone» sí)
    agregadores = [(a, re.compile(a["url"])) for a in config["enriquecimiento"].get("resenas_agregadores") or []]
    usar_deezer = cfg.get("deezer", {}).get("activo")
    usar_canciones = usar_deezer and cfg.get("deezer", {}).get("canciones", True)
    roles = {f["id"]: f.get("rol") for f in (cargar_yaml(R["fuentes"]).get("fuentes") or []) if f.get("id")}

    cfg_bc = config["enriquecimiento"].get("bandcamp") or {}
    bc = Bandcamp(nav, ruta(R["cache_bandcamp"]), int(cfg_bc.get("max_paginas_por_ejecucion", 500)), reintento_error_dias=int(cfg_bc.get("reintento_error_dias", 30))) \
        if cfg_bc.get("activo") else None
    if bc:
        registrar(bc.guardar)
    candado_bc = threading.Lock()

    def procesar(d) -> tuple[int, int]:
        """→ (1 si estaba sin subgénero, 1 si las etiquetas extra se lo dieron)."""
        if not d.get("mbid_artistas") and por_nombre.get(normalizar(d.get("artista"))):
            d["mbid_artistas"] = list(por_nombre[normalizar(d["artista"])])      # el disco no se encontró, el artista sí
        for ag, rx in agregadores:               # a todos: reseñas completas del agregador de crítica
            url = next((u for u in [r.get("url") for r in d.get("resenas", [])] + [f.get("url") for f in d.get("fuentes", [])]
                        if u and rx.search(u)), None)
            if url:
                lista = leer_agregador(nav, url, ag)
                if lista:
                    fusionar_resenas(d, lista, ag["id"])
        if usar_deezer:                          # a todos: enlace, tipo, reproductor y portada
            dz = ex.deezer_exacto((d.get("enlaces") or {}).get("deezer"), d["artista"], d["titulo"]) or ex.deezer(d["artista"], d["titulo"], d.get("fecha"), not d.get("portada"))
            if dz:
                poner_deezer(d, dz)
                d.setdefault("enlaces", {}).setdefault("deezer", dz.get("url"))
                if not d.get("portada") and dz.get("portada"):
                    d["portada"] = dz["portada"]
                if not d.get("pistas") and dz.get("pistas"):
                    d["pistas"] = dz["pistas"]
                if usar_canciones and (not d.get("canciones") or not all("i" in c and "r" in c for c in d["canciones"])):   # W6/J3 (+ enlace)
                    d["canciones"] = ex.canciones_deezer(dz.get("id"))
                completar_con_deezer(d, ex, cfg.get("deezer", {}))
        if not d.get("portada") and not (d.get("deezer") or {}).get("portada") and cfg.get("portada_de_resena", True):
            pr = portada_de_resena(d, nav, roles, ex.cache, int(cfg.get("portada_resena_dias", 180)))  # J1: la carátula de la página de su reseña; a todos, también a los que ya tienen género (N9.576)
            if pr:
                d["portada"], d["portada_origen"] = pr, "resena"
        if not d.get("portada") and not (d.get("deezer") or {}).get("portada") and bc:
            pb = portada_de_bandcamp(d, bc, candado_bc)
            if pb:
                d["portada"], d["portada_origen"] = pb, "bandcamp"
        r = clasificar_disco(d, tax, mapeo, Counter(), {})
        utiles = [s for s in r["subgeneros"] if not tax.sub[s]["frontera"]]
        if utiles and not cfg.get("todos"):
            return 0, 0
        ids = d.get("mbid_artistas") or artistas_de.get(d.get("mbid"), [])
        art = mb.get(f"art:{ids[0]}") if ids else None
        enl_art = (art or {}).get("enlaces", {}) if art else {}
        previas = d.get("etiquetas_extra") if cfg.get("acumular_etiquetas", True) else None
        extra = []
        if cfg.get("wikidata", {}).get("activo") and enl_art.get("wikidata"):
            extra += [{"etiqueta": e, "origen": "wikidata"} for e in ex.wikidata(enl_art["wikidata"])]
        if cfg.get("discogs", {}).get("activo"):
            extra += [{"etiqueta": e, "origen": "discogs"}
                      for e in ex.discogs(d.get("enlaces", {}).get("discogs"), enl_art.get("discogs"), d["titulo"])]
        u_tidal = (d.get("enlaces") or {}).get("tidal")
        if u_tidal and cfg.get("tidal", {}).get("comprobar", True) and not ex.tidal_vivo(u_tidal):
            d["enlaces"].pop("tidal", None)         # disco que Tidal ya no tiene: la web ofrece la búsqueda
        if cfg.get("deezer", {}).get("generos", True) and (d.get("deezer") or {}).get("id"):
            extra += [{"etiqueta": g, "origen": "deezer"} for g in ex.deezer_disco(d["deezer"]["id"]).get("generos", [])]
        if cfg.get("theaudiodb", {}).get("activo"):
            # E2: TheAudioDB solo si lo anterior (MusicBrainz, Wikidata, Discogs, Deezer…) no resolvió el subgénero
            d["etiquetas_extra"] = fusionar_etiquetas_extra(previas, extra)
            resuelto = bool(d["etiquetas_extra"]) and any(not tax.sub[s_]["frontera"] for s_ in clasificar_disco(d, tax, mapeo, Counter(), {})["subgeneros"])
            if resuelto and cfg["theaudiodb"].get("solo_si_sin_resolver", True):
                ex.consultas_omitidas["theaudiodb"] += 1
            else:
                extra += [{"etiqueta": e, "origen": "theaudiodb"} for e in ex.theaudiodb(d["artista"])]
        extra = fusionar_etiquetas_extra(previas, extra)
        d["etiquetas_extra"] = extra
        return 1, int(bool(extra and clasificar_disco(d, tax, mapeo, Counter(), {})["subgeneros"]))

    # Discos en paralelo: Deezer, Wikidata, Discogs y TheAudioDB son webs distintas y cada una
    # conserva su ritmo (candado por web), así que mientras una espera avanzan las otras.
    pendientes = resueltos = 0
    hilos = max(1, int(config["peticiones"].get("hilos_enriquecer", 1)))
    # E2: con tope por carga, los artistas sin consultar (o consultados hace más) van primero; la lista de candidatos no cambia de orden
    orden = sorted(range(len(candidatos)), key=lambda i: ex.tadb_fecha(candidatos[i].get("artista") or "")) \
        if cfg.get("theaudiodb", {}).get("activo") else range(len(candidatos))
    # E3: los géneros de Wikidata de los discos sin subgénero, de golpe y en lotes de 50 (después cada disco los encuentra en la caché)
    if cfg.get("wikidata", {}).get("activo"):
        ex.precargar_wikidata([((mb.get(f"art:{(d.get('mbid_artistas') or [None])[0]}") or {}).get("enlaces") or {}).get("wikidata")
                               for d in candidatos if not d.get("subgeneros") and d.get("mbid_artistas")])
    errores_disco: list[dict] = []
    seguro = procesar_seguro(procesar, errores_disco)
    lista = [candidatos[i] for i in orden]
    bloque = max(1, int(cfg.get("guardar_candidatos_cada", 2000)))     # N9.307: punto de control de candidatos
    n = 0
    with ThreadPoolExecutor(max_workers=hilos) as pool:
        for ini in range(0, len(lista), bloque):
            for p_, r_ in pool.map(seguro, lista[ini:ini + bloque]):    # por bloques: al escribir no hay hilos tocando los discos
                n += 1
                volcar_unidades(n, len(candidatos), forzar=n == len(candidatos))      # N9.317: ritmo para estimar el restante
                pendientes += p_
                resueltos += r_
                if n % 100 == 0:
                    ex.guardar_a_ratos()
                    print(f"  {n}/{len(candidatos)} · consultas {dict(ex.consultas)}", flush=True)
            if ini + bloque < len(lista):
                ex.guardar()
                datos_io.escribir(config, "candidato", candidatos)     # atómico; el almacén solo reescribe los meses que cambian
    ex.guardar()
    if bc:
        bc.guardar()
    datos_io.escribir(config, "candidato", candidatos)   # atómico (R2/E5); almacén: solo los meses que cambian
    datos_io.terminar(config, "enriquecer")
    estado_p = ruta(R["estado_fuentes"])
    estado = json.load(open(estado_p, encoding="utf-8")) if os.path.exists(estado_p) else {}
    estado["etiquetas_extra"] = {"discos_sin_subgenero": pendientes, "con_subgenero_tras_extra": resueltos,
                                 "consultas": dict(ex.consultas), "omitidas": dict(ex.consultas_omitidas), "llamadas_reales": dict(getattr(ex, "reales", {})),
                                 "desde_cache": dict(getattr(ex, "de_cache", {})), "bloqueos": ex.bloqueos,
                                 "avisos": ex.avisos(),
                                 "discos_con_error": len(errores_disco), "errores_disco": errores_disco[:50]}
    guardar_json(estado_p, estado, ensure_ascii=False, indent=1)
    for a in ex.avisos():
        print(f"  ⚠ aviso (formato cambiado o servicio caído): {a}")
    if errores_disco:
        print(f"  ⚠ {len(errores_disco)} discos apartados por error (primeros: {errores_disco[:3]})")
    print(f"Sin subgénero: {pendientes} · resueltos con etiquetas extra: {resueltos} · consultas {dict(ex.consultas)}")


if __name__ == "__main__":
    main()
