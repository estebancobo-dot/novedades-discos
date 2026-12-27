"""Enriquecimiento con MusicBrainz (API pública, 1 petición/s) y Cover Art Archive.

Se guarda un resumen de cada consulta para no repetirla en ejecuciones futuras (la Action semanal reutiliza esa caché).
N9.102-P3: la caché vive en la tabla `cache` del almacén SQLite (espacio `musicbrainz`; `guardar()` escribe solo lo que cambió, ya no
reescribe 26 MB). Con `almacen.activo: false` (o un `nav` sin almacén) sigue en data/cache/musicbrainz.json como antes. La primera vez,
el JSON antiguo se importa y deja de leerse. «No encontrado» no caduca por días si se buscó con el índice del volcado cargado:
vale hasta que cambie el volcado (`volcado` en la entrada)."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import threading
import time
import urllib.parse
from collections import Counter

from . import cache_almacen as _ca
from . import imagenes
from .http import Bloqueado, Navegador, guardar_json
from .util import dias_escalonados, mismos_numeros, normalizar, similitud

API = "https://musicbrainz.org/ws/2/"
# N9.103-5.3: UNA sola URL de ficha de artista para `recoger` (MusicBrainz.artista) y para la fase `artistas`: misma URL = misma
# entrada de la caché HTTP, así que la segunda no vuelve a pedir lo que la primera ya trajo (con las relaciones de artista).
INC_FICHA = "genres+tags+url-rels+artist-rels"


CAMPOS_DETALLE = ("release", "fecha_release", "pais", "idioma", "sellos", "pistas", "enlaces", "creditos", "portada", "copia")   # lo que añade `_releases`


def url_ficha(mbid: str) -> str:
    """URL completa de la ficha de un artista (la misma para recoger y artistas)."""
    return f"{API}artist/{mbid}?inc={INC_FICHA}&fmt=json"


def _esc(s: str) -> str:
    return re.sub(r'([+\-&|!(){}\[\]^"~*?:\\/])', r"\\\1", s)


def _mismo_apellido_e_inicial(a: str, b: str) -> bool:
    """"Mike Hurley" y "Michael Hurley", "Bob Dylan" y "Robert Dylan" no (distinta inicial)."""
    x, y = normalizar(a).split(), normalizar(b).split()
    return len(x) >= 2 and len(y) >= 2 and x[-1] == y[-1] and x[0][0] == y[0][0]


def _serializar(v) -> str:
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


_RX_RG = re.compile(r"release-group[/=]([0-9a-f]{8}-[0-9a-f-]{27})")


def alarma_repetidas(mb, minimo: int = 100, pct: float = 10) -> str | None:
    """N9.476: aviso si más del `pct` % de lo pedido a MusicBrainz ya estaba guardado (el 21-dic fueron 6.181 discos y nadie lo vio en 5 horas)."""
    n, rep = getattr(mb, "llamadas_reales", 0), getattr(mb, "repetidas", 0)
    if n < minimo or 100 * rep / n <= pct:
        return None
    return f"{rep} de {n} peticiones a MusicBrainz son de discos que ya estaban guardados completos: la memoria no se está usando; conviene parar la carga"


def _generos(ficha: dict) -> dict[str, list[str]]:
    return {"generos": [g["name"] for g in sorted(ficha.get("genres") or [], key=lambda g: -g.get("count", 0))],
            "etiquetas": [t["name"] for t in sorted(ficha.get("tags") or [], key=lambda t: -t.get("count", 0)) if t.get("count", 0) > 0][:15]}


class MusicBrainz:
    def __init__(self, nav: Navegador, ruta_cache: str, umbral: float = 0.86, dias_reintento: int = 10,
                 dispersion_dias: int = 0, factor_reintento_max: int = 1, local=None, max_llamadas: int = 0,
                 escalonar_volcado: bool = True, detalles=None, fichas=None):
        self.fichas = fichas                # N9.655: índice semanal de artistas (volcado_artistas.IndiceArtistas) o None: para refrescar géneros y etiquetas
        self.detalles = detalles            # N9.653: los detalles de la copia completa (detalles_mb.Detalles) o None: se miran ANTES de la API
        self.desde_detalles = 0
        self.escalonar_volcado = escalonar_volcado      # N9.316: False = un volcado nuevo invalida todos los «no encontrado» a la vez (como antes)
        self.dias_reintento = dias_reintento
        # N9.81-H: cada «no encontrado» seguido de otro duplica la espera (10-20 días, 20-40, 40-80…) hasta ×factor_reintento_max;
        # 1 = como antes. `intentos` es una clave nueva y opcional: las entradas guardadas sin ella cuentan como 1.
        self.factor_reintento_max = max(1, int(factor_reintento_max))
        self.local = local                  # índice local del volcado (volcado_mb.Indice) o None: se mira ANTES de la API
        self.desde_local = 0
        self.max_llamadas = max_llamadas    # modo humo: tope de llamadas reales por ejecución (0 = sin tope)
        self.seg_en_get = 0.0               # tiempo total dentro de nav.get (espera de intervalo + red + reintentos), sumado de todos los hilos
        self.dispersion_dias = dispersion_dias          # caducidad de «no encontrado» = dias_reintento + 0..dispersion (fija por disco)
        self.nav = nav
        self.ruta = ruta_cache
        self.umbral = umbral
        self.cache = {}
        self.consultas = 0          # peticiones que llegaron a la capa HTTP (con caché incluida)
        self.llamadas_reales = 0    # las que salieron a la red (R10: contadores honestos)
        self.desde_cache = 0        # las que se contestaron con la caché HTTP
        self._candado = threading.Lock()
        self.bloqueado = None
        # P3: versión del volcado cuyo índice está cargado (None = sin volcado: «no encontrado» caduca por días, como siempre)
        self.volcado_id = getattr(local, "version", None) if local else None
        self._alm_ruta = getattr(nav, "almacen_ruta_mb", None)
        self._almacen = None
        self._huellas: dict[str, int] = {}
        self.creditos_pendientes = 0      # N9.100: discos ya completados a los que aún se piden los créditos (lo fija enriquecer)
        self.reintentos_pendientes: int | None = None      # N9.675: cuántos «no encontrado» se vuelven a preguntar a la web (lo fija enriquecer)
        if self._alm_ruta:
            self._almacen = _ca.abrir_mb(self._alm_ruta, ruta_cache)
            self.cache = self._almacen.cache_todo(_ca.NS_MB)
            self._huellas = {k: hash(_serializar(v)) for k, v in self.cache.items()}
        elif os.path.exists(ruta_cache):
            with open(ruta_cache, encoding="utf-8") as f:
                self.cache = json.load(f)

        self._una_por_disco()
        # N9.475: qué discos ya tienen sus detalles, por id de release-group, estén guardados con la clave que estén (`rg:` nombre o `gid:` id)
        self._por_rg: dict[str, dict] = {v["rg"]: v for v in self.cache.values()
                                         if isinstance(v, dict) and v.get("rg") and "release" in v}
        self.reutilizados = 0
        # N9.476: lo que ya estaba completo (con créditos) al empezar. Si algo de esto se pide a la red, la caché no se está usando: `repetidas` lo cuenta
        self._completos = frozenset(r for r, v in self._por_rg.items() if "creditos" in v)
        self.repetidas = 0

    def _una_por_disco(self) -> int:
        """N9.675: el mismo disco guardado por su nombre y por su id tenía dos fichas (7.941 de 29.729, el 26-dic) y solo se ponía al día la que se pedía: el dato
        que salía (sello, pistas, idioma) dependía de por dónde se llegara. Todas sus claves dan la misma: los detalles de la copia más nueva y lo demás del
        volcado más nuevo. Devuelve cuántos discos se contradecían."""
        por_rg: dict[str, list[str]] = {}
        for k in sorted(self.cache):
            if isinstance(v := self.cache[k], dict) and v.get("rg"):
                por_rg.setdefault(v["rg"], []).append(k)
        n = 0
        for claves in por_rg.values():
            fichas = [self.cache[k] for k in claves]
            if len(fichas) == 1:
                continue
            fila = max(fichas, key=lambda v: int((v.get("volcado") or "0").rsplit("-", 1)[-1]))
            una = {c: x for c, x in fila.items() if c not in CAMPOS_DETALLE}
            for v in sorted(fichas, key=lambda v: ("release" in v, v.get("copia") or "", "creditos" in v)):      # manda la última; lo que no dice, de las otras
                una.update({c: v[c] for c in CAMPOS_DETALLE if c in v and (v[c] or c not in una)})
            n += any({**v, "puntuacion": 0} != {**una, "puntuacion": 0} for v in fichas)
            self.cache.update(dict.fromkeys(claves, una))
        return n

    def _guardado(self, rg: str | None) -> dict | None:
        """La entrada completa (con detalles) de ese release-group, o None. `getattr`: hay pruebas que crean el objeto sin `__init__`."""
        return (getattr(self, "_por_rg", None) or {}).get(rg)

    def guardar(self):
        if self._almacen is not None:
            return self._guardar_almacen()
        os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
        for _ in range(5):      # otro hilo puede estar completando una entrada justo ahora
            try:
                guardar_json(self.ruta, dict(self.cache), ensure_ascii=False, indent=0, sort_keys=True)
                return
            except RuntimeError:
                continue

    def _guardar_almacen(self) -> int:
        """Escribe en una transacción SOLO las entradas nuevas o cambiadas (completar() modifica entradas ya guardadas) y pasa el WAL al
        fichero principal. Un corte a mitad deja la caché como estaba en el último guardado. Devuelve cuántas escribió."""
        for _ in range(5):      # otro hilo puede estar completando una entrada justo ahora
            try:
                cambios, huellas = {}, {}
                for k, v in list(self.cache.items()):
                    h = hash(_serializar(v))
                    if self._huellas.get(k) != h:
                        cambios[k], huellas[k] = v, h
                break
            except RuntimeError:
                continue
        else:
            return 0
        if cambios:
            self._almacen.cache_poner_muchos(_ca.NS_MB, cambios)
            self._huellas.update(huellas)
        self._almacen.checkpoint("PASSIVE")
        return len(cambios)

    def _json(self, ruta: str, guardar: bool = False) -> dict | None:
        if self.bloqueado:
            return None
        if self.max_llamadas and self.llamadas_reales >= self.max_llamadas:
            return None                     # tope alcanzado (modo humo): como un fallo de red, no se guarda nada
        t0 = time.time()
        try:
            r = self.nav.get(API + ruta, usar_cache=True, acepta="application/json", guardar=guardar)      # N9.81-B-R11: lo que sirve ya va a la caché de MusicBrainz
        except Bloqueado as e:
            self.bloqueado = str(e)
            return None
        except ConnectionError:
            return None
        with self._candado:
            self.seg_en_get += time.time() - t0
            self.consultas += 1
            if r.desde_cache:
                self.desde_cache += 1
            else:
                self.llamadas_reales += 1
                m = _RX_RG.search(ruta)
                self.repetidas += 1 if m and m.group(1) in getattr(self, "_completos", ()) else 0
        if r.estado != 200:
            return None
        try:
            return json.loads(r.texto)
        except ValueError:
            return None

    # ------------------------------------------------------------ búsqueda
    def buscar(self, artista: str, titulo: str, intercambiable: bool = False, completar: bool = True) -> dict | None:
        """Busca el disco. Con completar=False no pide aún los detalles (sellos,
        pistas, idioma, enlaces): se piden luego con completar() si hacen falta."""
        k = f"rg:{normalizar(artista)}|{normalizar(titulo)}"
        res = self.cache.get(k)
        previos = 0
        if res is not None and "no_encontrado" in res:
            nuevo = self._buscar_local(artista, titulo) if self.volcado_id and res.get("volcado") != self.volcado_id else None
            if nuevo:                # N9.675: con una copia nueva se mira gratis, aunque aún no toque volver a preguntar
                res = self.cache[k] = {**nuevo, "volcado": self.volcado_id}
            elif not self._no_encontrado_vigente(res, k) and self._cabe_reintento():
                previos, res = int(res.get("intentos") or 1), None
        if res is None:
            res = self._buscar(artista, titulo)
            if res is None:          # error de red o bloqueo: no se guarda
                return None
            self.cache[k] = {**(res or {"no_encontrado": dt.date.today().isoformat(), "intentos": previos + 1}),
                             **({"volcado": self.volcado_id} if self.volcado_id else {})}
            res = self.cache[k]
        if "no_encontrado" in res:
            res = {}
        self._al_dia(res)
        if (res.get("tipo") or "").lower() == "single":          # N9.603: ¿está ya el álbum que se llama igual? Solo en el índice local, sin peticiones
            otro = self._buscar_local(artista, titulo)
            if otro and (otro.get("tipo") or "").lower() == "album":
                res = self.cache[k] = {**otro, **({"volcado": self.volcado_id} if self.volcado_id else {})}
        if not res and intercambiable:
            return self.buscar(titulo, artista, False, completar)
        if res and completar:
            self.completar(res)
        return res or None

    def por_gid(self, gid: str, completar: bool = True) -> dict | None:
        """N9.311: el disco por su id de release-group (un radar ya lo trae): primero el índice local, si no UNA consulta
        `release-group/<id>` (sin búsqueda por nombre). Devuelve lo mismo que `buscar`; None si no se pudo (entonces se busca por nombre)."""
        k = f"gid:{gid}"
        res = self.cache.get(k)
        if res is None:
            res = self._guardado(gid)         # N9.475: ya se leyó buscando por nombre: la misma entrada, sin pedirla ni guardarla dos veces
            if res is not None:
                with self._candado:
                    self.reutilizados += 1
        if res is None:
            fila = self.local.por_id(gid) if self.local and hasattr(self.local, "por_id") else None
            if fila:
                self.desde_local += 1
            else:
                fila = self._json(f"release-group/{gid}?fmt=json&inc=artist-credits")
            if not fila or not fila.get("id"):
                return None                   # 404 o error de red: no se guarda nada
            res = {**self._resultado(fila, 1.0), **({"volcado": self.volcado_id} if self.volcado_id else {})}
            self.cache[k] = res
        self._al_dia(res)
        if res and completar:
            self.completar(res)
        return res or None

    def _al_dia(self, res: dict) -> None:
        """N9.514: un disco encontrado se guardaba para siempre: si MusicBrainz cambiaba su fecha (un retraso, o «2026» → el día exacto) o su
        tipo, no se veía nunca. Con un volcado más nuevo que lo guardado se ponen al día desde el índice local, sin peticiones."""
        vid = getattr(self, "volcado_id", None)
        if not res.get("rg") or not vid or res.get("volcado") == vid or not hasattr(self.local, "por_id"):
            return
        fila = self.local.por_id(res["rg"]) or {}
        for campo, origen in (("primera_fecha", "first-release-date"), ("tipo", "primary-type"), ("tipos_secundarios", "secondary-types")):
            if fila.get(origen):
                res[campo] = fila[origen]
        res["volcado"] = vid

    def _cabe_reintento(self) -> bool:
        """N9.675: con la copia de MusicBrainz delante, volver a preguntar a su web por lo que ya no estaba no da casi nada (26-dic: 0 de 284, dos consultas
        lentas cada uno, y tres horas de carga): solo unos pocos por carga, por si allí se escribe de otra forma. None = sin tope."""
        with self._candado:
            if self.reintentos_pendientes is None:
                return True
            self.reintentos_pendientes -= 1 if (hay := self.reintentos_pendientes > 0) else 0
            return hay

    def _no_encontrado_vigente(self, res: dict, k: str) -> bool:
        """¿Sigue valiendo un «no encontrado»? Si se buscó con el índice de un volcado, vale hasta que cambie el volcado (no caduca por
        días); si no, la regla de siempre: días + dispersión fija por clave, × el nº de intentos hasta `factor_reintento_max`."""
        v = res.get("volcado")
        if v is not None and (self.volcado_id is None or v == self.volcado_id):
            return True
        # Volcado NUEVO (N9.316): antes todos los «no encontrado» del volcado anterior caducaban a la vez (≈8.000 búsquedas en una carga).
        # Ahora cada uno caduca por la regla de días (escalonada por clave), contando desde el día en que se buscó.
        if v is not None and not self.escalonar_volcado:
            return False
        dias = (dt.date.today() - dt.date.fromisoformat(res["no_encontrado"])).days
        factor = min(2 ** (int(res.get("intentos") or 1) - 1), self.factor_reintento_max)
        return dias < dias_escalonados(self.dias_reintento, self.dispersion_dias, k) * factor

    def completar(self, res: dict) -> dict:
        """Añade sellos, pistas, idioma, enlaces, créditos y portada (una consulta más). Un disco ya completado sin
        `creditos` (guardado antes de N9.100) los pide una vez, con tope `creditos_por_ejecucion` por carga."""
        if res.get("rg") and "release" not in res:
            previo = self._guardado(res["rg"])
            if previo is not None and previo is not res:      # N9.475: los detalles ya están bajo otra clave
                res.update({c: previo[c] for c in CAMPOS_DETALLE if c in previo})
                with self._candado:
                    self.reutilizados += 1
                return res
            extra = self._releases(res["rg"])
            if extra is not None:
                res.update(extra)
                if hasattr(self, "_por_rg"):
                    self._por_rg[res["rg"]] = res
        elif res.get("rg") and getattr(self, "detalles", None) and res.get("copia") != self.detalles.volcado and (nuevo := self._de_la_copia(res["rg"])):
            res.update({k: v for k, v in nuevo.items() if v or k not in res})      # N9.655: lo guardado se ponía una vez y no se refrescaba nunca
            res.pop("creditos_fallo", None)
        elif res.get("rg") and res.get("release") and "creditos" not in res \
                and res.get("creditos_fallo", "") <= (dt.date.today() - dt.timedelta(days=self.dias_reintento)).isoformat():
            with self._candado:
                hay = self.creditos_pendientes > 0
                self.creditos_pendientes -= 1 if hay else 0
            if hay:
                extra = self._releases(res["rg"])
                if extra is not None:
                    res["creditos"] = extra["creditos"]
                    res.pop("creditos_fallo", None)
                elif not self.bloqueado:             # N9.405: falló (disco borrado, red): no gasta sitio del tope en cada carga
                    res["creditos_fallo"] = dt.date.today().isoformat()
        return res

    def _elegir(self, grupos: list[dict], artista: str, titulo: str) -> tuple[dict | None, float]:
        mejor, puntos = None, 0.0
        for rg in grupos:
            nombre = "".join((a.get("name") or "") + (a.get("joinphrase") or "") for a in rg.get("artist-credit", []))
            st = similitud(rg.get("title"), titulo)
            sa = max(similitud(nombre, artista), *(similitud(a.get("name"), artista) for a in rg.get("artist-credit", [{}])))
            if normalizar(artista) and normalizar(artista) in normalizar(nombre):
                sa = max(sa, 0.95)
            # mismo título y mismo artista con el nombre de pila abreviado ("Mike"/"Michael Hurley")
            if st >= 0.97 and sa < self.umbral and _mismo_apellido_e_inicial(nombre, artista):
                sa = self.umbral
            p = st * 0.6 + sa * 0.4
            # Mismo nombre para el disco y su sencillo (la canción que da título): a igualdad, el disco.
            p += {"Album": 0.02, "EP": 0.01}.get(rg.get("primary-type") or "", 0.0)
            if st >= self.umbral and sa >= self.umbral and p > puntos and mismos_numeros(rg.get("title"), titulo):
                mejor, puntos = rg, p
        return mejor, puntos

    def _resultado(self, mejor: dict, puntos: float) -> dict:
        return {
            "rg": mejor["id"],
            "titulo": mejor.get("title"),
            "artista": "".join((a.get("name") or "") + (a.get("joinphrase") or "") for a in mejor.get("artist-credit", [])),
            "artistas_id": [a["artist"]["id"] for a in mejor.get("artist-credit", []) if a.get("artist")],
            "tipo": mejor.get("primary-type"),
            "tipos_secundarios": mejor.get("secondary-types", []),
            "primera_fecha": mejor.get("first-release-date"),
            "puntuacion": round(puntos, 3),
        }

    def _buscar_local(self, artista: str, titulo: str) -> dict | None:
        """Solo aciertos: si el índice del volcado tiene el disco y supera la misma similitud, no se llama a la API. Si no está,
        se sigue a la API (el índice puede ser parcial o antiguo, así que un fallo local nunca cuenta como «no encontrado»)."""
        if not self.local:
            return None
        mejor, puntos = self._elegir(self.local.candidatos(artista, titulo), artista, titulo)
        if not mejor:
            return None
        self.desde_local += 1
        return self._resultado(mejor, puntos)

    def _buscar(self, artista: str, titulo: str) -> dict | None:
        hallado = self._buscar_local(artista, titulo)
        if hallado:
            return hallado
        q = f'releasegroup:"{_esc(titulo)}" AND artist:"{_esc(artista)}"'
        d = self._json("release-group/?fmt=json&limit=8&query=" + urllib.parse.quote(q))
        if d is None:
            return None
        mejor, puntos = self._elegir(d.get("release-groups", []), artista, titulo)
        partes = normalizar(artista).split()
        if not mejor and len(partes) >= 2:
            # La búsqueda filtra por el nombre exacto del artista: "Michael Hurley" no devuelve los de
            # "Mike Hurley". Segunda búsqueda por título y apellido (solo para los que no se encuentran).
            q2 = f'releasegroup:"{_esc(titulo)}" AND artist:"{_esc(partes[-1])}"'
            d2 = self._json("release-group/?fmt=json&limit=8&query=" + urllib.parse.quote(q2))
            if d2:
                mejor, puntos = self._elegir(d2.get("release-groups", []), artista, titulo)
        if not mejor:
            return {}
        return self._resultado(mejor, puntos)

    def _de_la_copia(self, rg: str) -> dict | None:
        """N9.653: sello, canciones, idioma, enlaces y créditos sin preguntar; `copia` dice de qué volcado son."""
        copia = getattr(self, "detalles", None)
        d = copia.de(rg) if copia else None
        if d is None:
            return None
        with self._candado:
            self.desde_detalles += 1
        return {**d, "copia": copia.volcado}

    def _releases(self, rg: str) -> dict | None:
        local = self._de_la_copia(rg)
        if local is not None:
            return local
        d = self._json(f"release?release-group={rg}&inc=labels+media+url-rels+artist-rels&fmt=json&limit=50")
        if d is None:
            return None
        rels = d.get("releases", [])
        idiomas = Counter(r.get("text-representation", {}).get("language") for r in rels
                          if r.get("text-representation", {}).get("language"))
        oficiales = [r for r in rels if r.get("status") in (None, "Official")] or rels
        oficiales.sort(key=lambda r: (r.get("date") or "9999"))
        elegido = oficiales[0] if oficiales else {}
        sellos = [li["label"]["name"] for li in elegido.get("label-info", []) if li.get("label")]
        pistas = sum(m.get("track-count") or 0 for m in elegido.get("media", [])) or None
        enlaces = {}
        for r in rels:
            for u in r.get("relations", []):
                url = (u.get("url") or {}).get("resource")
                if url:
                    enlaces.setdefault(servicio_de(url), url)
        creditos = creditos_de(elegido.get("relations") or [])
        portada = any((r.get("cover-art-archive") or {}).get("front") for r in rels)
        return {
            "release": elegido.get("id"),
            "fecha_release": elegido.get("date"),
            "pais": elegido.get("country"),
            "idioma": idiomas.most_common(1)[0][0] if idiomas else None,
            "sellos": sellos,
            "pistas": pistas,
            "enlaces": enlaces,
            "creditos": creditos,       # N9.100: [] = consultado y sin créditos (no se vuelve a pedir)
            "portada": imagenes.url("cover_art_archive", rg) if portada else None,
        }

    # -------------------------------------------------------------- artista
    def artista(self, mbid: str) -> dict:
        k = f"art:{mbid}"
        if k in self.cache:
            res, fichas = self.cache[k], getattr(self, "fichas", None)
            # N9.655: se guardaba para siempre: un artista sin etiquetas el primer día se quedaba sin ellas aunque MusicBrainz ya las tuviera
            if fichas is not None and res.get("volcado") != fichas.volcado and (f := fichas.ficha(mbid)):
                res.update({**{c: v for c, v in _generos(f).items() if v}, "volcado": fichas.volcado})
            return res
        de_la_copia = self.fichas.ficha(mbid) if self.fichas is not None else None      # N9.675: trae a todos los que tienen un disco reciente; solo se pregunta por los creados después
        d = de_la_copia or self._json(url_ficha(mbid)[len(API):], guardar=True)      # N9.668: la fase `artistas` lee de aquí el origen y los miembros; sin guardarla, la pedía otra vez
        if d is None:
            return {}
        res = {
            "nombre": d.get("name"),
            "pais": d.get("country"),
            **_generos(d),
            "enlaces": {},
            **({"volcado": self.fichas.volcado} if de_la_copia else {}),
        }
        for u in d.get("relations", []):
            url = (u.get("url") or {}).get("resource")
            if url:
                res["enlaces"].setdefault(servicio_de(url), url)
        self.cache[k] = res
        return res


ROLES_CREDITOS = {"producer": "productor", "co-producer": "productor", "executive producer": "productor ejecutivo",
                  "engineer": "ingeniero", "recording": "grabación", "mix": "mezcla", "mastering": "masterización",
                  "performer": "intérprete", "vocal": "voz", "instrument": "instrumento", "arranger": "arreglos",
                  "composer": "compositor", "writer": "autor", "lyricist": "letrista", "conductor": "director",
                  "orchestrator": "orquestación", "remixer": "remezcla", "audio": "audio", "balance": "balance",
                  "sound": "sonido", "programming": "programación", "design/illustration": "ilustración",
                  "photography": "fotografía", "art direction": "dirección de arte", "artists and repertoire": "A&R"}


def creditos_de(relaciones: list[dict], maximo: int = 40) -> list[dict]:
    """Créditos del disco (productor, músicos…) de las relaciones de artista de su edición en MusicBrainz:
    [{r: rol, n: nombre, m: mbid, a: [instrumentos o detalles]}]. Sin relaciones, lista vacía (nunca se inventa)."""
    res, vistos = [], set()
    for r in relaciones:
        a, t = r.get("artist") or {}, r.get("type")
        if not a.get("id") or t not in ROLES_CREDITOS:
            continue
        attrs = [x for x in r.get("attributes") or [] if x]
        k = (t, a["id"], tuple(attrs))
        if k in vistos:
            continue
        vistos.add(k)
        res.append({kk: v for kk, v in {"r": t, "n": a.get("name"), "m": a["id"], "a": attrs}.items() if v})
    return res[:maximo]


RX_NO_ESCUCHA = re.compile(r"^(shop|store|artists)\.(spotify|apple)\.")      # la tienda de vinilos o la zona de artistas: no se escucha el disco


def enlaces_buenos(enlaces: dict | None) -> dict:
    """Sin vacíos ni los guardados antes del 26-dic como «spotify» que llevan a su tienda (la web los enseñaba como si fueran el disco)."""
    return {k: u for k, u in (enlaces or {}).items() if u and not RX_NO_ESCUCHA.match(urllib.parse.urlparse(str(u)).hostname or "")}


def servicio_de(url: str) -> str:
    h = urllib.parse.urlparse(url).hostname or ""
    if RX_NO_ESCUCHA.match(h):
        return h
    for nombre in ("bandcamp", "spotify", "apple", "deezer", "tidal", "qobuz", "youtube", "discogs",
                   "allmusic", "wikidata", "wikipedia", "soundcloud", "amazon", "facebook", "instagram"):
        if nombre in h:
            return nombre
    return h.replace("www.", "")


def artistas_conocidos(cache: dict) -> dict[str, list[str]]:
    """Nombre normalizado de artista → sus ids de MusicBrainz, sacados de los discos que SÍ se encontraron.
    Solo vale el nombre que apunta a un único artista (con homónimos distintos no se adivina)."""
    por_nombre: dict[str, set[tuple[str, ...]]] = {}
    for k, v in cache.items():
        if k.startswith("rg:") and v.get("rg") and v.get("artista") and v.get("artistas_id"):
            por_nombre.setdefault(normalizar(v["artista"]), set()).add(tuple(v["artistas_id"]))
    return {n: list(ids.pop()) for n, ids in por_nombre.items() if n and len(ids) == 1}

