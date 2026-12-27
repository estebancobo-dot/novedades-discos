"""Peticiones web educadas. N9.659: lo que ya existe hecho sale de librerías (medido con 1.567 páginas reales: los mismos 28.263 registros):
requests-cache guarda las páginas, su caducidad y el «¿ha cambiado?» (ETag, 304); pyrate-limiter lleva el ritmo de cada web, y Protego lee robots.txt.
Es propio lo que piden nuestras reglas: parar en una web que bloquea o pide verificación (nunca se salta), dar por caída la que falla seguido o
manda a otro dominio, no leer con un robots.txt contradictorio o que no responde, y contar lo que cuesta cada web."""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import os
import random
import threading
import time
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import requests
import requests_cache
from protego import Protego
from pyrate_limiter import Limiter, Rate
from requests.adapters import HTTPAdapter
from requests_cache.backends.sqlite import SQLiteDict

from .cache_almacen import ruta_mb
from .ficheros import escribir


def guardar_json(ruta: str, datos, **kw) -> None:
    """Escritura atómica: si el proceso se corta a medias, el archivo anterior queda intacto."""
    with escribir(ruta) as f:
        f.write(json.dumps(datos, **kw))


def guardar_lineas(ruta: str, filas: list, default=None) -> None:
    """N9.487: una lista JSON con un registro por línea, sin sangrías: discos.json pasa de 68 a 54 MB (GitHub no admite más de 100) y en
    git se sigue viendo qué disco cambió. Atómica, como `guardar_json`."""
    with escribir(ruta) as f:
        f.write("[")
        for i, x in enumerate(filas):
            f.write((",\n" if i else "\n") + json.dumps(x, ensure_ascii=False, separators=(",", ":"), default=default))
        f.write("\n]\n")


def grupos_comodin(texto: str) -> tuple[int, bool]:
    """(nº de grupos `User-agent: *`, ¿se contradicen?). Se contradicen si el mismo camino figura como Allow en uno y como Disallow en otro (Heavy
    Harmonies, 7-dic: `Allow: /` de Cloudflare y `Disallow: /` del dueño). El estándar daría paso; aquí, por prudencia, no se lee. Lo demás es de Protego."""
    n, agentes, en_reglas, caminos = 0, [], False, {"allow": set(), "disallow": set()}
    for linea in texto.splitlines():
        k, _, v = (x.strip() for x in linea.split("#", 1)[0].partition(":"))
        k = k.lower()
        if k == "user-agent":
            agentes = [v] if en_reglas else [*agentes, v]
            en_reglas = False
        elif k in caminos or k == "crawl-delay":
            n += not en_reglas and "*" in agentes
            en_reglas = True
            if "*" in agentes and v and k in caminos:
                caminos[k].add(v)
    return n, n > 1 and bool(caminos["allow"] & caminos["disallow"])


class Bloqueado(Exception):
    """La web ha respondido con una verificación anti-bots o un bloqueo."""


class Caida(ConnectionError):
    """F3-02: la web ya no es la que era (dominio suspendido o redirigido a otro dominio). Es un error, no datos."""


class EstadoHTTP(ConnectionError):
    """`flujo` recibió otra respuesta que no es 200; `estado` dice cuál (404 = no existe)."""
    def __init__(self, host: str, estado: int):
        super().__init__(f"{host}: HTTP {estado}")
        self.estado = estado


class Prohibido(Exception):
    """robots.txt no permite leer esa dirección."""


@dataclass
class Respuesta:
    url: str
    estado: int
    texto: str
    desde_cache: bool = False
    revalidada: bool = False      # E1: la caché había caducado y la web contestó 304 (sin descargar el cuerpo)


def _sin_www(host: str) -> str:
    """Una web se cuenta siempre sin «www.»: en las peticiones, en las métricas y en las claves de data/config.yaml."""
    return host.removeprefix("www.")


REINTENTAR = (429, 500, 502, 503, 504)


def _segundos(valor: str | None) -> float:
    try:
        return max(0.0, float(valor)) if valor else 0.0
    except ValueError:
        try:                # la otra forma que admite HTTP: la hora a la que se puede volver
            return max(0.0, parsedate_to_datetime(valor).timestamp() - time.time())
        except (ValueError, TypeError):
            return 0.0      # otro formato: se usa la espera por defecto


def _texto(r) -> str:
    if not r.encoding or r.encoding.lower() == "iso-8859-1":      # la web no dijo cuál: `requests` supone latin-1 y salen letras raras
        r.encoding = r.apparent_encoding or "utf-8"
    return r.text


def clave(request, **_) -> str:
    """Con qué se busca una página guardada: solo su dirección (las cabeceras, como la clave de Discogs, no cuentan)."""
    return hashlib.sha1(request.url.encode()).hexdigest()


class _Tabla(SQLiteDict):
    """N9.666: requests-cache lee sin turno con una sola conexión para todos los hilos, y con varios a la vez decía «no está» de páginas guardadas
    (medido: 4 de cada 100 con 8 hilos sin parar, 40 si era la misma página): se volvían a pedir a la web. Aquí cada consulta espera su turno."""

    def __getitem__(self, key):
        with self._lock, self.connection() as con:
            fila = con.execute(f"SELECT value FROM {self.table_name} WHERE key = ?", (key,)).fetchone()
        if not fila:
            raise KeyError(key)
        return self.deserialize(key, fila[0])


class _Adaptador(HTTPAdapter):
    """Por aquí sale cada petición (también cada salto de una redirección y cada reintento): espera su turno, se mide y se reintenta."""
    def __init__(self, nav: Navegador):
        self.nav = nav
        super().__init__()

    def enviar(self, request, **kw):
        return super().send(request, **kw)

    def send(self, request, **kw):
        nav, host, intento, esperado = self.nav, self.nav._host(request.url), 0, 0.0
        if request.method == "GET":
            if request.url in nav.bajadas:                    # N9.679: la misma dirección, dos veces de la red en una fase: gasto seguro
                nav._contar(host, "repetidas")
            nav.bajadas.add(request.url)
        while True:
            nav._esperar(host)
            nav.peticiones += 1
            nav._contar(host, "red")
            t0, r, error, pide = time.time(), None, None, 0.0
            try:
                r = self.enviar(request, **kw)
                if not kw.get("stream"):
                    r.content                             # se lee aquí: una conexión cortada a mitad de página también se reintenta
            except requests.RequestException as e:
                error = e
            intento += 1
            motivo = None if error or kw.get("stream") else nav._sin_datos(request, r)
            if error or motivo:                           # un «200» en blanco, o con otra cosa cuando se piden datos, es un tropiezo del sitio: se pide otra vez
                nav._contar(host, "intentos_sin_respuesta" if error else "intentos_sin_datos")
                if motivo:
                    print(f"  {host}: {motivo} (intento {intento})", flush=True)
                quedan, seg = nav.p["reintentos_red"], nav._retroceso(nav.p["espera_red_seg"], intento)
            else:
                r.headers.pop("Vary", None)               # una sola copia por dirección, pida quien la pida
                nav._medir(host, r.status_code, (time.time() - t0) * 1000)
                if r.status_code not in REINTENTAR:
                    nav.fallos_seguidos[host] = 0
                    return r
                # MusicBrainz dice en X-RateLimit-Zone quién se pasó: «global» = está saturado él; otro valor = nosotros (N9.316)
                zona = r.headers.get("X-RateLimit-Zone")
                nav._contar(host, f"intentos_{r.status_code}" + (f"_{zona}" if zona else ""))
                pide = min(_segundos(r.headers.get("Retry-After")), nav.p["retry_after_max_seg"])
                if r.status_code == 429:                  # «vas demasiado rápido»: si sigue, `get` lo trata como bloqueo
                    quedan, seg = nav.p["reintentos_429"], pide or nav.p["espera_429_seg"] * intento
                else:                                     # MusicBrainz, saturado, aguanta más reintentos que el resto
                    quedan = nav.p["reintentos_503" if "musicbrainz.org" in host else "reintentos_5xx"]
                    seg = max(pide, nav._retroceso(nav.p["espera_503_seg"], intento))
            if intento > quedan or esperado + seg > max(nav.p["espera_total_max_seg"], pide):      # si la web dice cuánto (hasta `retry_after_max_seg`), se le hace caso
                if error or motivo or r.status_code != 429:
                    nav._fallo(host)
                if error or motivo and (not r.content.strip() or nav._error_pasajero(r)):
                    raise ConnectionError(f"{host}: {motivo or type(error).__name__}") from error
                return r
            if r is not None:
                r.close()
            esperado += seg
            nav._descansar(host, seg, todos=not (error or motivo))


class Navegador:
    def __init__(self, config: dict, raiz: str):
        self.p, self.bloqueo, self.identificacion = dict(config["peticiones"]), config["bloqueo"], config["identificacion"]
        self.intervalos = {_sin_www(k): float(v) for k, v in (self.p.get("intervalos") or {}).items()}
        self.robots = self.p["respetar_robots_txt"]
        self.apis = tuple(self.p.get("apis_documentadas") or ())
        self.cabeceras_host: dict[str, dict[str, str]] = {}      # claves de acceso: van en la cabecera y no se guardan con la página
        self.caducidad = config["caducidad"]["http"]             # la única regla de cuánto vale una página guardada
        self.contadores: dict[str, dict[str, int]] = {}          # por web: red, cache, 304, 404_cache, errores
        self.latencias_ms: dict[str, collections.deque] = {}     # N9.313: ms de las últimas 2000 peticiones reales de cada web
        self.peticiones = 0
        self.bajadas: set[str] = set()                           # direcciones pedidas a la red (para contar las repetidas)
        self.fallos_seguidos: dict[str, int] = {}
        self.hosts_caidos: dict[str, str] = {}
        self.hosts_bloqueados: dict[str, str] = {}
        self.crawl_delay: dict[str, float] = {}                  # segundos que pide robots.txt (F2-01)
        self.robots_info: dict[str, dict] = {}                   # F1-47: por web, lo que dijo su robots.txt
        self._robots: dict[str, Protego | bool | str] = {}       # por web: sus reglas, True = todo, False = nada, texto = no se sabe por qué
        self._descanso: dict[str, float] = {}
        self._limites: dict[str, tuple[float, Limiter]] = {}
        self._candado = threading.RLock()
        self._candados_robots: dict[str, threading.Lock] = collections.defaultdict(threading.Lock)
        carpeta = os.path.join(raiz, config["rutas"]["cache_http"])
        os.makedirs(carpeta, exist_ok=True)
        self.almacen_ruta_mb = ruta_mb(config, raiz)            # la caché de MusicBrainz (musicbrainz.py)
        self.adaptador = _Adaptador(self)
        self.directa = requests.Session()                        # sin guardar: robots.txt, POST, descargas grandes
        self.guardada = requests_cache.CachedSession(os.path.join(carpeta, "paginas.sqlite"), backend="sqlite", wal=True, allowable_codes=(200, 404),
                                                     key_fn=clave, filter_fn=self._se_guarda)
        for tabla in (self.guardada.cache.responses, self.guardada.cache.redirects):
            tabla.__class__ = _Tabla
        for s in (self.directa, self.guardada):
            for esquema in ("https", "http"):
                s.mount(esquema + "://", self.adaptador)

    # ------------------------------------------------------------- ritmo y cuentas
    @staticmethod
    def _host(url: str) -> str:
        return _sin_www(urlparse(url).hostname or "")

    @staticmethod
    def _de_host(tabla: dict, host: str, defecto):
        """El valor de una web; si varias claves valen (labs.api.x.org y api.x.org), gana la más específica."""
        k = max((k for k in tabla if host == k or host.endswith("." + k)), key=len, default=None)
        return defecto if k is None else tabla[k]

    def _intervalo(self, host: str) -> float:
        return max(float(self._de_host(self.intervalos, host, self.p["intervalo_por_defecto"])), self.crawl_delay.get(host, 0.0))

    def _esperar(self, host: str) -> None:
        """Una petición cada `intervalo` segundos por web, sin ráfagas y con cualquier número de hilos; ninguna web espera por otra."""
        if host in self.hosts_caidos:
            raise Caida(self.hosts_caidos[host])
        falta = self._descanso.get(host, 0) - time.time()
        if falta > 0:
            time.sleep(falta)
        ms = round(self._intervalo(host) * 1000)
        if ms <= 0:
            return
        with self._candado:
            if self._limites.get(host, (None,))[0] != ms:
                self._limites[host] = (ms, Limiter(Rate(1, ms), buffer_ms=1))
            limite = self._limites[host][1]
        limite.try_acquire(host)

    def _descansar(self, host: str, seg: float, todos: bool) -> None:
        """N9.316: tras un 503 o un 429 la web descansa para todos los hilos, no solo para el que lo recibió; un corte de red, solo para el suyo."""
        if todos:
            self._descanso[host] = max(self._descanso.get(host, 0), time.time() + seg)
        else:
            time.sleep(seg)

    def _retroceso(self, base: float, intento: int) -> float:
        """E5: base × 2^(intento-1), con un añadido aleatorio (que no reintenten todos los hilos a la vez) y tope."""
        return min(self.p["espera_max_seg"], base * 2 ** (intento - 1) * (1 + random.random() * self.p["retroceso_aleatorio"]))

    def _contar(self, host: str, clave: str, n: int = 1) -> None:
        with self._candado:
            c = self.contadores.setdefault(host, {"red": 0, "cache": 0, "304": 0, "404_cache": 0, "errores": 0})
            c[clave] = c.get(clave, 0) + n

    def _medir(self, host: str, estado: int, ms: float) -> None:
        """N9.103-1.1/2.1: lo que costó cada petición real y qué contestó (hallados = 200, no_hallados = 404)."""
        self._contar(host, "ms", int(ms))
        self._contar(host, "hallados" if estado == 200 else "no_hallados" if estado == 404 else "304" if estado == 304
                     else "4xx" if 400 <= estado < 500 else "5xx" if estado >= 500 else "otros")
        with self._candado:
            self.latencias_ms.setdefault(host, collections.deque(maxlen=2000)).append(int(ms))

    def _fallo(self, host: str) -> None:
        """A18: tras N fallos seguidos de un servidor (red o 5xx sin remedio) se salta el resto de sus páginas en esta ejecución."""
        self._contar(host, "errores")
        tope = self._de_host(self.p.get("cortacircuitos_por_host") or {}, host, self.p["cortacircuitos_fallos"])
        with self._candado:
            n = self.fallos_seguidos[host] = self.fallos_seguidos.get(host, 0) + 1
            if 0 < tope <= n and host not in self.hosts_caidos:
                self.hosts_caidos[host] = f"{host}: {n} fallos seguidos; se salta el resto en esta ejecución"
                print(f"!! cortacircuitos: {self.hosts_caidos[host]}", flush=True)

    # ------------------------------------------------------------- robots.txt
    def _ua(self, url: str) -> str:
        """MusicBrainz, ListenBrainz y los volcados de MetaBrainz piden identificarse con el agente del proyecto."""
        mb = any(h in url for h in ("musicbrainz.org", "listenbrainz.org", "metabrainz.org"))
        return self.identificacion["user_agent_musicbrainz" if mb else "user_agent"]

    def _permitido(self, url: str) -> bool:
        if not self.robots or url.startswith(self.apis or ("\0",)):
            return True
        u, host = urlparse(url), self._host(url)
        base = f"{u.scheme}://{u.netloc}"
        with self._candado:
            candado = self._candados_robots[base]
        with candado:
            if base not in self._robots:
                self._robots[base] = self._leer_robots(base, host)
        reglas = self._robots[base]
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        if isinstance(reglas, str):
            raise Caida(f"{host}: {reglas}")
        return reglas if isinstance(reglas, bool) else reglas.can_fetch(url, self.identificacion["token_robots"])

    def _leer_robots(self, base: str, host: str) -> Protego | bool | str:
        info = self.robots_info[host] = {"url": base + "/robots.txt", "fecha": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                         "estado": None, "hash": None, "grupos_comodin": 0, "contradiccion": False, "crawl_delay": None}
        try:
            r = self.directa.get(info["url"], headers={"User-Agent": self._ua(base)}, timeout=self.p["timeout"])
        except ConnectionError as e:              # sin saber qué permite no se lee (N9.81-B-R9); se prueba otra vez en la próxima carga
            return f"robots.txt no se pudo bajar ({e}): no se puede saber qué permite"
        info["estado"] = r.status_code
        if r.status_code in self.p["robots_estados_no_leer"]:       # RFC 9309: robots.txt caído = no se lee esa web
            return f"robots.txt responde HTTP {r.status_code} (no se puede saber qué permite)"
        if r.status_code in (self.p.get("robots_estados_bloqueo") or (403, 406)):      # F1-07: PopMatters responde 406 a los programas
            self.hosts_bloqueados[host] = f"{host}: robots.txt responde HTTP {r.status_code} a nuestro cliente (bloqueo)"
        texto = r.content.decode("utf-8-sig", "replace")            # siempre UTF-8 (RFC 9309); con la marca invisible del principio, su primera regla no se entendía
        if r.status_code != 200 or "<html" in texto[:500].lower():
            return True
        info["hash"] = hashlib.sha1(texto.encode("utf-8", "replace")).hexdigest()[:12]
        info["grupos_comodin"], info["contradiccion"] = grupos_comodin(texto)
        reglas = Protego.parse(texto)
        pide = reglas.crawl_delay(self.identificacion["token_robots"])
        if pide:
            info["crawl_delay"] = float(pide)
            self.crawl_delay[host] = min(float(pide), float(self.p["crawl_delay_maximo"]))
        return False if info["contradiccion"] else reglas            # F1-04: mientras se contradiga, no se lee

    # ------------------------------------------------------------- bloqueos y caídas
    def es_bloqueo(self, estado: int, texto: str, cabeceras: dict) -> str | None:
        cab = {k.lower(): str(v).lower() for k, v in cabeceras.items()}
        for k, v in (self.bloqueo.get("cabeceras") or {}).items():
            if str(v).lower() in cab.get(k.lower(), ""):
                return f"cabecera {k}: {v}"
        inicio = texto[:6000].lower()
        for t in self.bloqueo.get("textos") or []:
            if t.lower() in inicio:
                return f"página de verificación ({t.lower().strip('<>').replace('title>', '')})"
        return f"HTTP {estado}" if estado in (self.bloqueo.get("estados") or []) else None

    def _caida(self, r) -> str | None:
        """F3-02: motivo si la respuesta viene de un dominio suspendido o de una redirección a otro dominio."""
        if not r.history:
            return None                       # sin redirecciones no hay nada que sospechar
        pedida, final = r.history[0].url, r.url
        for t in self.p["caida_patrones_url"]:
            if t in final.lower():
                return f"dominio suspendido o aparcado ({t})"
        a, b = self._host(pedida), self._host(final)
        if (self.p["caida_redireccion_otro_dominio"] and not pedida.startswith(self.apis or ("\0",)) and b and a.split(".")[-2:] != b.split(".")[-2:]
                and not {a, b} & set(self.p.get("redireccion_otro_dominio_permitida") or [])):
            return f"redirigida a otro dominio ({b})"
        return None

    # ------------------------------------------------------------- páginas guardadas
    def _se_guarda(self, r) -> bool:
        """Una verificación, un dominio aparcado o un error no se guardan nunca; un 404, solo si la configuración lo pide."""
        if r.status_code == 404 and not self.caducidad.get("horas_404"):
            return False
        return not self._caida(r) and not self._error_pasajero(r) and not self.es_bloqueo(r.status_code, _texto(r), r.headers)

    def _sin_datos(self, peticion, r) -> str | None:
        """Por qué un «200» no sirve: viene en blanco o, si se pidieron datos (JSON), trae otra cosa. ListenBrainz lo hizo 9 veces del 8 al 24-dic y esos discos
        se perdían sin avisar. Una página de verificación no es un tropiezo: se deja pasar para que `_pedir` pare."""
        if r.status_code != 200:
            return None
        cuerpo = r.content.lstrip()
        if codigo := self._error_pasajero(r):
            return f"contesta 200 con un error pasajero ({codigo})"
        if not cuerpo:
            if peticion.url.endswith("/robots.txt"):              # vacío es una respuesta: se permite todo (RFC 9309; Echoes and Dust y The Sleeping Shaman)
                return None
            return "contesta 200 sin contenido"
        if "json" not in str(peticion.headers.get("Accept")) or cuerpo[:1] in b"{[" or self.es_bloqueo(200, _texto(r), r.headers):
            return None
        return f"contesta 200 sin datos ({cuerpo[:80]!r})"

    def _error_pasajero(self, r) -> str | None:
        """N9.671: Deezer dice «demasiado deprisa» con un 200 y {"error": {"code": 4}}. Se tomaba por «no lo tenemos» y se guardaba: discos sin enlace y
        listas de canciones vacías para siempre. Qué códigos son pasajeros, por servicio, en data/config.yaml."""
        if r.status_code != 200 or len(r.content) > 5000 or b'"error"' not in r.content:
            return None
        codigos = self._de_host(self.p.get("errores_pasajeros") or {}, self._host(r.url), None)
        try:
            codigo = str((json.loads(r.content).get("error") or {}).get("code")) if codigos else ""
        except (ValueError, AttributeError):
            return None
        return codigo if codigos and codigo in map(str, codigos) else None

    def _previa(self, url: str):
        previa = self.guardada.cache.get_response(self.guardada.cache.create_key(requests.Request("GET", url).prepare()))
        if previa is not None and self._error_pasajero(previa):
            del self.guardada.cache.responses[previa.cache_key]
            return None
        return previa

    def registro_guardado(self, url: str) -> dict | None:
        """Para otros módulos (artistas, etiquetas extra): la respuesta de una petición anterior, sin mirar su edad."""
        r = self._previa(url)
        return None if r is None else {"url": r.url, "estado": r.status_code, "texto": _texto(r), "fecha": r.created_at.replace(tzinfo=r.created_at.tzinfo or dt.timezone.utc).isoformat()}

    # ------------------------------------------------------------- pedir
    def _pedir(self, sesion, metodo: str, url: str, cab: dict, **kw):
        host = self._host(url)
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        cab = {"User-Agent": self._ua(url), "Accept-Language": "en-US,en;q=0.8", **self.cabeceras_host.get(host, {}), **{k: v for k, v in cab.items() if v}}
        try:
            r = sesion.request(metodo, url, headers=cab, timeout=self.p["timeout"], **kw)
        except requests.TooManyRedirects as e:
            raise ConnectionError(f"{host}: demasiadas redirecciones") from e
        motivo = self._caida(r)
        if motivo:
            self._contar(host, "errores")
            raise Caida(f"{host}: {motivo}")
        motivo = self.es_bloqueo(r.status_code, "" if kw.get("stream") else _texto(r), r.headers)
        if motivo and r.status_code != 404:
            r.close()
            self.hosts_bloqueados[host] = f"{host}: {motivo}"
            raise Bloqueado(self.hosts_bloqueados[host])
        if not getattr(r, "from_cache", False):
            if not kw.get("stream"):
                self._contar(host, "bytes", len(r.content))
            if str(r.headers.get("X-RateLimit-Remaining", "1")) == "0":       # ListenBrainz avisa cuando se acaba el cupo: se espera a que se renueve
                time.sleep(min(_segundos(r.headers.get("X-RateLimit-Reset-In")), self.p["retry_after_max_seg"]))
        return r

    def _exigir_permiso(self, url: str) -> None:
        if self._host(url) not in self.hosts_bloqueados and not self._permitido(url):
            raise Prohibido(f"robots.txt de {self._host(url)} no permite {url}")

    def get(self, url: str, usar_cache: bool = True, acepta: str | None = None, cache_horas: float | None = None, guardar: bool = True) -> Respuesta:
        host = self._host(url)
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        previa = self._previa(url) if guardar and usar_cache else None             # `is not None`: para requests, un 404 guardado es «falso»
        if previa is not None and self.es_bloqueo(200, _texto(previa), {}):          # una verificación guardada antes de conocer su señal no se reutiliza
            del self.guardada.cache.responses[previa.cache_key]
        elif previa is not None and not previa.is_expired:
            self._contar(host, "404_cache" if previa.status_code == 404 else "cache")
            return Respuesta(previa.url, previa.status_code, _texto(previa), True)
        self._exigir_permiso(url)
        if not guardar:                            # N9.315: respuestas enormes (ListenBrainz, 33,7 MB) no se guardan
            r = self._pedir(self.directa, "GET", url, {"Accept": acepta})
            return Respuesta(r.url, r.status_code, _texto(r))
        horas = max(float(cache_horas or 0), float(self.caducidad["horas"]))       # F3-05: páginas de un año cerrado, caché larga
        r = self._pedir(self.guardada, "GET", url, {"Accept": acepta}, expire_after=horas * 3600, force_refresh=not usar_cache)
        if r.status_code == 404 and (nueva := self._previa(url)) is not None:                  # un 404 tiene su propia caducidad
            nueva.expires = nueva.created_at + dt.timedelta(hours=float(self.caducidad["horas_404"]))
            self.guardada.cache.responses[nueva.cache_key] = nueva
        return Respuesta(r.url, r.status_code, _texto(r), r.from_cache, getattr(r, "revalidated", False))

    def post_json(self, url: str, cuerpo, acepta: str | None = "application/json", tipo: str = "application/json") -> Respuesta:
        """POST con cuerpo JSON (ListenBrainz): mismo ritmo, robots y detección de bloqueo que `get`; sin guardar.
        N9.314: con `cuerpo` en bytes se manda tal cual y con el `tipo` indicado (consulta SPARQL de Wikidata)."""
        self._exigir_permiso(url)
        datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode()
        r = self._pedir(self.directa, "POST", url, {"Content-Type": tipo, "Accept": acepta}, data=datos)
        return Respuesta(url, r.status_code, _texto(r))

    def flujo(self, url: str):
        """Descarga grande en streaming (volcados de MusicBrainz): devuelve la respuesta abierta (`.raw` para leer por trozos).
        Mismo ritmo, robots y señales de bloqueo (estado y cabeceras; no se lee el cuerpo). Quien la use debe cerrarla."""
        self._exigir_permiso(url)
        r = self._pedir(self.directa, "GET", url, {}, stream=True)
        if r.status_code != 200:
            r.close()
            raise EstadoHTTP(self._host(url), r.status_code)
        return r
