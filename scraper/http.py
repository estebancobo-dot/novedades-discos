"""Peticiones web educadas: ritmo por web, caché en disco, robots.txt y
detección de verificaciones anti-bots (que nunca se intentan saltar)."""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import os
import re
import random
import sqlite3
import threading
import time
import urllib.robotparser
from dataclasses import dataclass
from urllib.parse import urlparse

import requests

from .ficheros import escribir
from . import almacen as _almacen
from . import cache_almacen as _ca


def guardar_json(ruta: str, datos, **kw) -> None:
    """Escritura atómica: si el proceso se corta a medias, el archivo anterior queda intacto."""
    with escribir(ruta) as f:
        json.dump(datos, f, **kw)


def guardar_lineas(ruta: str, filas: list, default=None) -> None:
    """N9.487: una lista JSON con un registro por línea, sin sangrías: discos.json pasa de 68 a 54 MB (GitHub no admite más de 100) y en
    git se sigue viendo qué disco cambió. Atómica, como `guardar_json`."""
    with escribir(ruta) as f:
        f.write("[")
        for i, x in enumerate(filas):
            f.write((",\n" if i else "\n") + json.dumps(x, ensure_ascii=False, separators=(",", ":"), default=default))
        f.write("\n]\n")


def fusionar_grupos_comodin(texto: str) -> tuple[str, int, bool]:
    """F1-04 (RFC 9309 §2.2.1): los grupos `User-agent: *` repetidos son uno solo, y a igual camino gana `Allow`.
    `urllib.robotparser` solo mira el primer grupo `*`: con dos grupos contradictorios (Heavy Harmonies, 7-dic: uno con
    `Allow: /` de Cloudflare y otro antiguo con `Disallow: /`) daba «permitido» en local y «no permite» en la Action.
    Devuelve (texto con un solo grupo `*`, nº de grupos `*` que había, ¿hay contradicción?). Hay contradicción cuando el mismo
    camino no vacío figura a la vez como Allow y Disallow en esos grupos; las reglas vacías (`Disallow:` = permitir todo) no cuentan."""
    otros: list[str] = []
    reglas: list[tuple[str, str]] = []        # (allow|disallow|otra, línea)
    grupo: list[str] = []
    agentes: list[str] = []
    n_comodin = 0

    def cerrar():
        nonlocal n_comodin
        if not grupo and not agentes:
            return
        if "*" in agentes:
            n_comodin += 1
            for l in grupo:
                k = l.split(":", 1)[0].strip().lower()
                reglas.append((k, l.strip()))
        else:
            otros.extend(f"User-agent: {a}" for a in agentes)
            otros.extend(grupo)
            otros.append("")
    en_reglas = False
    for linea in texto.splitlines():
        l = linea.split("#", 1)[0].strip()
        if not l or ":" not in l:
            continue
        k = l.split(":", 1)[0].strip().lower()
        if k == "user-agent":
            if en_reglas:
                cerrar()
                grupo, agentes, en_reglas = [], [], False
            agentes.append(l.split(":", 1)[1].strip())
        elif k in ("allow", "disallow", "crawl-delay", "content-signal"):
            grupo.append(l)
            en_reglas = True
    cerrar()
    permite = {l.split(":", 1)[1].strip() for k, l in reglas if k == "allow" and l.split(":", 1)[1].strip()}
    veta = {l.split(":", 1)[1].strip() for k, l in reglas if k == "disallow" and l.split(":", 1)[1].strip()}
    contradiccion = n_comodin > 1 and bool(permite & veta)
    if n_comodin <= 1:
        return texto, n_comodin, False         # un solo grupo `*`: se deja tal cual (lo que ya hacía el lector estándar)
    # RFC 9309: gana la regla de camino más largo (más específica) y, a igual longitud, `Allow`; el lector estándar usa la primera que casa
    def clave(x):
        k, l = x
        return (-len(l.split(":", 1)[1].strip()), {"allow": 0, "disallow": 1}.get(k, 2))
    fusion = ["User-agent: *"] + [l for k, l in sorted(reglas, key=clave)]
    return "\n".join(fusion + [""] + otros), n_comodin, contradiccion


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


class Navegador:
    def __init__(self, config: dict, raiz: str):
        p = config["peticiones"]
        self.ua = config["identificacion"]["user_agent"]
        self.ua_mb = config["identificacion"]["user_agent_musicbrainz"]
        self.intervalo_def = float(p["intervalo_por_defecto"])
        self.intervalos = {_sin_www(k): float(v) for k, v in (p.get("intervalos") or {}).items()}
        self.cabeceras_host: dict[str, dict[str, str]] = {}      # claves de acceso: van en la cabecera y no se guardan con la página
        self.timeout = p.get("timeout", 30)
        self.robots = p.get("respetar_robots_txt", True)
        self.apis = list(p.get("apis_documentadas") or [])
        # N9.102-P3: la caducidad de las páginas es la regla `caducidad.http` (una sola); `peticiones.cache_horas` solo si falta
        cad = _almacen.regla(config, "http")
        self.cache_seg = float(cad.get("horas", p.get("cache_horas", 20))) * 3600
        self.reintentos_503 = int(p.get("reintentos_503", 5))
        self.reintentos_429 = int(p.get("reintentos_429", 2))
        # N9.84/A21: reintentos y esperas de red (data/config.yaml → peticiones)
        self.reintentos_red = int(p.get("reintentos_red", 2))
        self.espera_red = float(p.get("espera_red_seg", 5))
        self.espera_503 = float(p.get("espera_503_seg", 3))
        self.espera_429 = float(p.get("espera_429_seg", 20))
        self.retry_after_max = float(p.get("retry_after_max_seg", 120))
        # E5: retroceso exponencial con aleatoriedad para 5xx y fallos de red
        self.reintentos_5xx = int(p.get("reintentos_5xx", 2))
        self.espera_max = float(p.get("espera_max_seg", 120))
        self.aleatoriedad = float(p.get("retroceso_aleatorio", 0.25))
        # F3-12/F3-44: los 404 también se recuerdan (0 = no); se miden en horas
        self.cache_404_seg = float(cad.get("horas_404", p.get("cache_404_horas", 0))) * 3600
        # F3-02: señales de dominio suspendido y redirecciones a otro dominio
        self.caida_patrones = [t.lower() for t in (p.get("caida_patrones_url") or ["suspendedpage.cgi", "/cgi-sys/"])]
        self.caida_otro_dominio = bool(p.get("caida_redireccion_otro_dominio", True))
        self.redireccion_permitida = set(p.get("redireccion_otro_dominio_permitida") or [])
        # N9.81-H/A18: tope del retroceso total por petición y cortacircuitos por servidor (0 = sin cortacircuitos)
        self.espera_total_max = float(p.get("espera_total_max_seg", 60))
        self.cortacircuitos = int(p.get("cortacircuitos_fallos", 5))
        self.cortacircuitos_host = {_sin_www(k): int(v) for k, v in (p.get("cortacircuitos_por_host") or {}).items()}
        self._fallos_seguidos: dict[str, int] = {}
        self.hosts_caidos: dict[str, str] = {}
        self.latencias_ms: dict[str, collections.deque] = {}      # N9.313: ms de las últimas 2000 peticiones reales de cada web
        self.contadores: dict[str, dict[str, int]] = {}      # por web: red, cache, 304, 404_cache, errores
        b = config["bloqueo"]
        self.bloq_estados = set(b.get("estados", []))
        self.bloq_textos = [t.lower() for t in b.get("textos", [])]
        self.bloq_cabeceras = {k.lower(): v.lower() for k, v in (b.get("cabeceras") or {}).items()}
        self.dir_cache = os.path.join(raiz, config["rutas"]["cache_http"])
        os.makedirs(self.dir_cache, exist_ok=True)
        # N9.102-P3: las páginas guardadas van a la tabla `cache` del almacén (None = interruptor apagado: un fichero por página)
        self.almacen_ruta_http = _ca.ruta_http(config, raiz)
        self.almacen_ruta_mb = _ca.ruta_mb(config, raiz)         # MusicBrainz la usa (ver musicbrainz.py)
        self.errores_almacen = 0
        self.ultimo: dict[str, float] = {}
        self._candados: dict[str, threading.Lock] = {}
        self._candado_global = threading.Lock()
        self.hosts_bloqueados: dict[str, str] = {}
        self.crawl_delay: dict[str, float] = {}   # segundos que pide robots.txt (F2-01)
        self.robots_info: dict[str, dict] = {}    # F1-47: por web, lo que dijo su robots.txt (estado, hash, grupos, contradicción, crawl-delay)
        self.robots_vetados: dict[str, str] = {}  # F1-04: webs cuyo robots.txt se contradice (no se leen)
        self.robots_bloqueo = set(p.get("robots_estados_bloqueo") or [403, 406])   # F1-07
        # N9.316: un robots.txt que responde 5xx = «no se lee» (RFC 9309); lista vacía = como antes (permitido)
        self.robots_no_leer = set(p.get("robots_estados_no_leer") if p.get("robots_estados_no_leer") is not None else [500, 502, 503, 504])
        # N9.316: el robotparser solo mira el trozo anterior a «/» del agente («mozilla»): se le da el nombre del producto
        self.token_robots = str(config["identificacion"].get("token_robots") or "")
        # N9.316: tras un 503/429 la web descansa para TODOS los hilos (no solo el que lo recibió)
        self.enfriamiento_global = bool(p.get("enfriamiento_global", True))
        self._enfriada_hasta: dict[str, float] = {}
        self.crawl_delay_maximo = float(p.get("crawl_delay_maximo", 30))
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.sesion = requests.Session()
        self.peticiones = 0

    # ------------------------------------------------------------------ util
    def _host(self, url: str) -> str:
        return _sin_www(urlparse(url).hostname or "")

    def _intervalo(self, host: str) -> float:
        """Intervalo de la web; si varias claves valen (labs.api.x.org y api.x.org), gana la más específica."""
        mejor = None
        for k in self.intervalos:
            if (host == k or host.endswith("." + k)) and (mejor is None or len(k) > len(mejor)):
                mejor = k
        base = self.intervalos[mejor] if mejor else self.intervalo_def
        return max(base, self.crawl_delay.get(host, 0.0))

    def _esperar(self, host: str) -> None:
        """Cubo de fichas por web (E4): una ficha cada `intervalo` segundos, sin ráfagas. Se reserva el siguiente hueco
        con el candado de esa web (muy breve) y se espera FUERA de él, de modo que las demás webs y los hilos de otras
        webs nunca esperan por una web lenta. Entre el inicio de dos peticiones a la misma web pasa siempre el intervalo."""
        with self._candado_global:
            candado = self._candados.setdefault(host, threading.Lock())
        with candado:
            ahora = time.time()
            inicio = max(ahora, self.ultimo.get(host, 0) + self._intervalo(host), self._enfriada_hasta.get(host, 0))
            self.ultimo[host] = inicio
        if inicio > ahora:
            time.sleep(inicio - ahora)

    def _enfriar(self, host: str, seg: float) -> None:
        """N9.316: la web pidió calma (503/429): ningún hilo le hace otra petición hasta pasados `seg` segundos."""
        if self.enfriamiento_global and seg > 0:
            with self._candado_global:
                self._enfriada_hasta[host] = max(self._enfriada_hasta.get(host, 0), time.time() + seg)

    def _contar(self, host: str, clave: str, n: int = 1) -> None:
        with self._candado_global:
            c = self.contadores.setdefault(host, {"red": 0, "cache": 0, "304": 0, "404_cache": 0, "errores": 0})
            c[clave] = c.get(clave, 0) + n

    def _medir(self, host: str, estado: int | None, ms: float, nbytes: int) -> None:
        """N9.103-1.1/2.1: por web, lo que costó una petición real: milisegundos, bytes y qué contestó
        (hallados = 200, no_hallados = 404, 4xx = otros fallos del cliente, 5xx = fallos del servidor)."""
        self._contar(host, "ms", int(ms))
        with self._candado_global:           # N9.313: las últimas latencias de cada web (para el percentil 90, no solo la media)
            self.latencias_ms.setdefault(host, collections.deque(maxlen=2000)).append(int(ms))
        self._contar(host, "bytes", int(nbytes))
        if estado is None:
            return
        self._contar(host, "hallados" if estado == 200 else "no_hallados" if estado == 404
                     else "4xx" if 400 <= estado < 500 else "5xx" if estado >= 500 else "otros")

    def _retroceso(self, base: float, intento: int) -> float:
        """E5: base × 2^(intento-1), con un añadido aleatorio de hasta `retroceso_aleatorio` (25 %) y tope `espera_max_seg`."""
        e = base * (2 ** (intento - 1))
        return min(self.espera_max, e * (1 + random.random() * self.aleatoriedad))

    @staticmethod
    def _segundos_retry_after(valor: str | None) -> float:
        try:
            return max(0.0, float(valor)) if valor else 0.0
        except ValueError:
            return 0.0          # fecha HTTP u otro formato: se usa la espera por defecto

    def _ruta_cache(self, url: str) -> str:
        """Fichero de la caché ANTIGUA (un fichero por página). Con el almacén activo solo se lee para importarlo una vez."""
        return os.path.join(self.dir_cache, hashlib.sha1(url.encode()).hexdigest() + ".json")

    # ---- caché de páginas: almacén SQLite (tabla `cache`, espacio `http`) o, apagado el interruptor, ficheros
    def _alm(self, crear: bool = False):
        if not self.almacen_ruta_http:
            return None
        try:
            return _almacen.compartido(self.almacen_ruta_http, crear=crear)
        except sqlite3.Error as e:
            self._fallo_almacen(e)
            return None

    def _fallo_almacen(self, e: Exception) -> None:
        self.errores_almacen += 1
        if self.errores_almacen == 1:
            print(f"(almacén de páginas con fallo: {type(e).__name__}: {e}; esa página se pedirá de nuevo)", flush=True)

    def _leer_guardada(self, url: str) -> dict | None:
        """El registro guardado de una página (sin mirar su edad) o None. Con el almacén: primero él; si no está, la copia antigua en
        fichero, que se importa en ese momento y desde entonces se ignora."""
        a = self._alm()
        if a is not None:
            try:
                d = a.cache_leer(_ca.NS_HTTP, _ca.clave_http(url))
            except sqlite3.Error as e:
                self._fallo_almacen(e)
                d = None
            if d is not None:
                return d
        ruta = self._ruta_cache(url)
        if not os.path.exists(ruta):
            return None
        try:
            with open(ruta, encoding="utf-8") as f:
                d = json.load(f)
        except (ValueError, OSError):
            return None                       # copia dañada: se vuelve a pedir
        if self.almacen_ruta_http and isinstance(d, dict):
            if "fecha" not in d:              # registro de antes de N9.84: la fecha del fichero, una sola vez
                try:
                    d["fecha"] = dt.datetime.fromtimestamp(os.path.getmtime(ruta), dt.timezone.utc).isoformat(timespec="seconds")
                except OSError:
                    pass
            self._guardar_registro(url, d)
        return d

    def registro_guardado(self, url: str) -> dict | None:
        """Para otros módulos (artistas, etiquetas extra): la respuesta de una petición anterior, sin mirar su edad."""
        d = self._leer_guardada(url)
        return d if isinstance(d, dict) else None

    def _guardar_registro(self, url: str, reg: dict) -> None:
        if not self.almacen_ruta_http:
            guardar_json(self._ruta_cache(url), reg)
            return
        a = self._alm(crear=True)
        if a is None:
            return
        try:
            a.cache_poner(_ca.NS_HTTP, _ca.clave_http(url), reg)
        except sqlite3.Error as e:
            self._fallo_almacen(e)

    def _borrar_registro(self, url: str) -> None:
        if not self.almacen_ruta_http:
            try:
                os.remove(self._ruta_cache(url))
            except OSError:
                pass
            return
        a = self._alm()
        if a is not None:
            try:
                a.cache_borrar(_ca.NS_HTTP, _ca.clave_http(url))
            except sqlite3.Error as e:
                self._fallo_almacen(e)

    @staticmethod
    def _ahora() -> dt.datetime:
        return dt.datetime.now(dt.timezone.utc)

    def _vigente(self, d: dict, ruta: str | None = None, horas: float | None = None) -> bool:
        """N9.84/A2: la edad de una página sale de la fecha escrita DENTRO del registro, no del `mtime` del fichero
        (un `git checkout` o una restauración de caché ponen «ahora» a todos los ficheros). Sin fecha → caducada."""
        try:
            f = dt.datetime.fromisoformat(d["fecha"])
        except (KeyError, ValueError, TypeError):
            # N9.81-H: un registro sin `fecha` (guardado antes de N9.84) no vale como «caducado» (caché fría de 127.000 páginas):
            # se usa la fecha del fichero esta vez; al volver a guardarse ya lleva la suya.
            if "fecha" in d or not ruta:
                return False
            try:
                f = dt.datetime.fromtimestamp(os.path.getmtime(ruta), dt.timezone.utc)
            except OSError:
                return False
        if f.tzinfo is None:
            f = f.replace(tzinfo=dt.timezone.utc)
        limite = self.cache_404_seg if d.get("estado") == 404 else self.cache_seg
        if horas and d.get("estado") == 200:
            limite = max(limite, float(horas) * 3600)      # F3-05: páginas de un año cerrado, caché larga
        return (self._ahora() - f).total_seconds() < limite

    def _ua(self, url: str) -> str:
        """MusicBrainz, ListenBrainz y los volcados de MetaBrainz piden identificarse con el agente del proyecto."""
        return self.ua_mb if any(h in url for h in ("musicbrainz.org", "listenbrainz.org", "metabrainz.org")) else self.ua

    def _agente_robots(self, url: str) -> str:
        """Lo que se da al robotparser: el nombre del producto (así aplica el grupo `User-agent: music-release-tracker-bot`)."""
        ua = self._ua(url)
        if self.token_robots:
            return self.token_robots
        m = re.search(r"([A-Za-z][\w.-]*bot)\b", ua)
        return m.group(1) if m else ua

    def _limite_servidor(self, cabeceras) -> None:
        """ListenBrainz y otros avisan en cabeceras cuando se acaba el cupo: se espera a que se renueve."""
        try:
            if str(cabeceras.get("X-RateLimit-Remaining", "1")) == "0":
                time.sleep(min(float(cabeceras.get("X-RateLimit-Reset-In", 0)), self.retry_after_max))
        except (ValueError, TypeError, AttributeError):
            pass

    # ---------------------------------------------------------------- robots
    def _pedir_robots(self, base: str, host: str, url: str):
        for intento in range(self.reintentos_red + 1):
            try:
                self._esperar(host)
                return self.sesion.get(base + "/robots.txt", headers={"User-Agent": self._ua(url)}, timeout=self.timeout)
            except requests.RequestException:
                if intento == self.reintentos_red:
                    raise
                time.sleep(self.espera_red)

    def _permitido(self, url: str) -> bool:
        if not self.robots or any(url.startswith(a) for a in self.apis):
            return True
        u = urlparse(url)
        base = f"{u.scheme}://{u.netloc}"
        host = self._host(url)
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            info = {"url": base + "/robots.txt", "fecha": self._ahora().isoformat(timespec="seconds"), "estado": None,
                    "hash": None, "grupos_comodin": 0, "contradiccion": False, "crawl_delay": None}
            try:
                r = self._pedir_robots(base, host, url)
                info["estado"] = r.status_code
                if r.status_code == 200 and "<html" not in r.text[:500].lower():
                    info["hash"] = hashlib.sha1(r.text.encode("utf-8", "replace")).hexdigest()[:12]
                    texto, info["grupos_comodin"], info["contradiccion"] = fusionar_grupos_comodin(r.text)   # F1-04: RFC 9309
                    rp.parse(texto.splitlines())
                    self._robots[base] = rp
                    cd = rp.crawl_delay(self._agente_robots(url))
                    if cd:
                        info["crawl_delay"] = float(cd)
                        self.crawl_delay[host] = min(float(cd), self.crawl_delay_maximo)
                    if info["contradiccion"]:      # F1-04: prudencia, mientras el robots.txt se contradiga no se lee
                        self._robots[base] = None
                        self.robots_vetados[base] = "robots.txt contradictorio (el mismo camino con Allow y Disallow)"
                elif r.status_code in self.robots_no_leer:      # N9.316: robots.txt caído = no se lee esa web esta ejecución
                    self._robots[base] = None
                    self.robots_vetados[base] = f"robots.txt responde HTTP {r.status_code} (no se puede saber qué permite)"
                elif r.status_code in self.robots_bloqueo:   # F1-07: PopMatters (ModSecurity) responde 406 a los clientes automáticos
                    self._robots[base] = None
                    self.hosts_bloqueados[host] = f"{host}: robots.txt responde HTTP {r.status_code} a nuestro cliente (bloqueo)"
                else:
                    self._robots[base] = None
            except requests.RequestException as e:      # sin saber qué permite no se lee (N9.81-B-R9); se prueba otra vez en la próxima carga
                self._robots[base] = None
                self.robots_vetados[base] = f"robots.txt no se pudo bajar ({type(e).__name__}): no se puede saber qué permite"
            self.robots_info[host] = info          # F1-47: el hash y el grupo aplicado, para ver cambios entre cargas
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        if base in self.robots_vetados:
            return False
        rp = self._robots[base]
        return True if rp is None else rp.can_fetch(self._agente_robots(url), url)

    # ------------------------------------------------------------- principal
    def es_bloqueo(self, estado: int, texto: str, cabeceras: dict) -> str | None:
        cab = {k.lower(): str(v).lower() for k, v in cabeceras.items()}
        for k, v in self.bloq_cabeceras.items():
            if v in cab.get(k, ""):
                return f"cabecera {k}: {v}"
        inicio = texto[:6000].lower()
        for t in self.bloq_textos:
            if t in inicio:
                return f"página de verificación ({t.strip('<>').replace('title>', '')})"
        if estado in self.bloq_estados:
            return f"HTTP {estado}"
        return None

    def _caida(self, url_pedida: str, r) -> str | None:
        """F3-02: motivo si la respuesta viene de un dominio suspendido o de una redirección a otro dominio."""
        final = (getattr(r, "url", None) or url_pedida)
        if not getattr(r, "history", None):
            return None                       # sin redirecciones no hay nada que sospechar
        bajo = final.lower()
        for t in self.caida_patrones:
            if t in bajo:
                return f"dominio suspendido o aparcado ({t})"
        if self.caida_otro_dominio and any(url_pedida.startswith(a) for a in self.apis):
            return None
        if self.caida_otro_dominio:
            a, b = self._host(url_pedida), self._host(final)
            reg = lambda h: ".".join(h.split(".")[-2:])
            if b and reg(a) != reg(b) and b not in self.redireccion_permitida and a not in self.redireccion_permitida:
                return f"redirigida a otro dominio ({b})"
        return None

    def _fallo(self, host: str) -> None:
        """A18: tras N fallos seguidos de un servidor (red o 5xx sin remedio) se salta el resto de sus URLs en esta ejecución."""
        tope = next((v for k, v in self.cortacircuitos_host.items() if host == k or host.endswith("." + k)), self.cortacircuitos)
        if tope <= 0:
            return
        with self._candado_global:
            n = self._fallos_seguidos[host] = self._fallos_seguidos.get(host, 0) + 1
            if n >= tope and host not in self.hosts_caidos:
                self.hosts_caidos[host] = f"{host}: {n} fallos seguidos; se salta el resto en esta ejecución"
                print(f"!! cortacircuitos: {self.hosts_caidos[host]}", flush=True)

    def _exito(self, host: str) -> None:
        if self._fallos_seguidos.get(host):
            with self._candado_global:
                self._fallos_seguidos[host] = 0

    def _pedir(self, metodo: str, url: str, host: str, cab: dict, cuerpo=None, flujo: bool = False):
        """Una petición con ritmo por web, reintentos con retroceso (red, 5xx, 429) y sin saltarse bloqueos (N9.81-A8).
        El retroceso total de una petición tiene tope (`espera_total_max_seg`) y un servidor que falla N veces seguidas se deja (A18)."""
        if host in self.hosts_caidos:
            raise Caida(self.hosts_caidos[host])
        intento = 0
        esperado = 0.0

        def dormir(seg: float, enfriar: bool = False) -> bool:
            nonlocal esperado
            if esperado + seg > self.espera_total_max:
                return False
            esperado += seg
            if enfriar and self.enfriamiento_global:
                self._enfriar(host, seg)        # N9.316: el descanso lo cumple `_esperar` en el siguiente intento, igual para todos los hilos
            else:
                time.sleep(seg)
            return True

        while True:
            self._esperar(host)
            self.peticiones += 1
            self._contar(host, "red")
            try:
                if metodo == "POST":
                    datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode()      # N9.314: bytes = cuerpo ya hecho (SPARQL)
                    r = self.sesion.post(url, data=datos, headers=cab, timeout=self.timeout)
                elif flujo:
                    r = self.sesion.get(url, headers=cab, timeout=self.timeout, stream=True)
                else:
                    r = self.sesion.get(url, headers=cab, timeout=self.timeout)
            except requests.RequestException as e:
                self._contar(host, "intentos_sin_respuesta")
                if intento < self.reintentos_red:
                    intento += 1
                    if dormir(self._retroceso(self.espera_red, intento)):
                        continue
                self._contar(host, "errores")
                self._fallo(host)
                raise ConnectionError(f"{host}: {type(e).__name__}") from e
            if r.status_code == 429 or r.status_code >= 500:
                # N9.316: qué contestó cada intento, también los que luego salen bien. MusicBrainz dice en X-RateLimit-Zone quién se pasó: «global» = está
                # saturado él (22-dic: 29 de 64 intentos a 1,1 s, todos «global»); otro valor = nosotros
                zona = r.headers.get("X-RateLimit-Zone")
                self._contar(host, f"intentos_{r.status_code}" + (f"_{zona}" if zona else ""))
            # 5xx: MusicBrainz (saturado) aguanta más reintentos; el resto, `reintentos_5xx`. Siempre con retroceso aleatorio.
            maximo_5xx = self.reintentos_503 if "musicbrainz.org" in host else self.reintentos_5xx
            if r.status_code in (500, 502, 503, 504):
                if intento < maximo_5xx:
                    intento += 1
                    # Retry-After también en 503; el descanso vale para todos los hilos (N9.316)
                    seg = max(self._retroceso(self.espera_503, intento), min(self._segundos_retry_after(r.headers.get("Retry-After")), self.retry_after_max))
                    if dormir(seg, enfriar=True):
                        continue
                self._fallo(host)
                self._limite_servidor(r.headers)
                return r
            # 429 = "vas demasiado rápido": se espera lo que pida la web y se reintenta (dos veces).
            # Si sigue, se trata como bloqueo y se deja la web.
            if r.status_code == 429 and intento < self.reintentos_429:
                intento += 1
                seg = min(self._segundos_retry_after(r.headers.get("Retry-After")), self.retry_after_max) or self.espera_429 * intento
                if dormir(seg, enfriar=True):
                    continue
            self._exito(host)
            self._limite_servidor(r.headers)
            return r

    def post_json(self, url: str, cuerpo, acepta: str | None = "application/json", tipo: str = "application/json") -> Respuesta:
        """POST con cuerpo JSON (ListenBrainz): mismo ritmo, robots y detección de bloqueo que `get`; sin caché.
        N9.314: con `cuerpo` en bytes se manda tal cual y con el `tipo` indicado (consulta SPARQL de Wikidata)."""
        host = self._host(url)
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        if not self._permitido(url):
            raise Prohibido(f"robots.txt de {host} no permite {url}")
        cab = {"User-Agent": self._ua(url), "Accept-Language": "en-US,en;q=0.8", "Content-Type": tipo}
        if acepta:
            cab["Accept"] = acepta
        r = self._pedir("POST", url, host, cab, cuerpo=cuerpo)
        motivo = self.es_bloqueo(r.status_code, r.text, r.headers)
        if motivo and r.status_code != 404:
            self.hosts_bloqueados[host] = f"{host}: {motivo}"
            raise Bloqueado(self.hosts_bloqueados[host])
        return Respuesta(url, r.status_code, r.text)

    def flujo(self, url: str):
        """Descarga grande en streaming (volcados de MusicBrainz): devuelve la respuesta abierta (`.raw` para leer por trozos).
        Mismo ritmo, robots y señales de bloqueo (estado y cabeceras; no se lee el cuerpo). Quien la use debe cerrarla."""
        host = self._host(url)
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        if not self._permitido(url):
            raise Prohibido(f"robots.txt de {host} no permite {url}")
        cab = {"User-Agent": self._ua(url), "Accept-Language": "en-US,en;q=0.8"}
        r = self._pedir("GET", url, host, cab, flujo=True)
        motivo = self.es_bloqueo(r.status_code, "", r.headers)
        if motivo:
            r.close()
            self.hosts_bloqueados[host] = f"{host}: {motivo}"
            raise Bloqueado(self.hosts_bloqueados[host])
        if r.status_code != 200:
            r.close()
            raise EstadoHTTP(host, r.status_code)
        return r

    def get(self, url: str, usar_cache: bool = True, acepta: str | None = None, cache_horas: float | None = None, guardar: bool = True) -> Respuesta:
        host = self._host(url)
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        ruta = self._ruta_cache(url)
        d = None
        if usar_cache:
            d = self._leer_guardada(url)
            if d is not None and self._vigente(d, ruta, cache_horas):
                # una página de verificación guardada antes de conocer la señal nunca se reutiliza
                if not self.es_bloqueo(d["estado"], d["texto"], {}):
                    self._contar(host, "404_cache" if d["estado"] == 404 else "cache")
                    return Respuesta(d["url"], d["estado"], d["texto"], True)
                self._borrar_registro(url)
                d = None
            # caducada o dañada: se vuelve a pedir y se sobrescribe (no se borra: otros módulos leen la copia sin mirar su edad)
        if not self._permitido(url):
            raise Prohibido(f"robots.txt de {host} no permite {url}")
        cab = {"User-Agent": self._ua(url), "Accept-Language": "en-US,en;q=0.8"}
        cab.update(self.cabeceras_host.get(host, {}))
        if acepta:
            cab["Accept"] = acepta
        # E1: con una copia caducada que trae validadores, se pregunta «¿ha cambiado?» y la web puede contestar 304 sin cuerpo
        if d is not None and d.get("estado") == 200 and not self.es_bloqueo(200, d.get("texto", ""), {}):
            if d.get("etag"):
                cab["If-None-Match"] = d["etag"]
            if d.get("last_modified"):
                cab["If-Modified-Since"] = d["last_modified"]
        condicional = "If-None-Match" in cab or "If-Modified-Since" in cab
        t_pet = time.time()
        r = self._pedir("GET", url, host, cab)
        ms_pet = (time.time() - t_pet) * 1000
        if r.status_code == 304 and d is not None and condicional:
            # sin cambios: se renueva la fecha interna y se sirve la copia
            d["fecha"] = self._ahora().isoformat(timespec="seconds")
            self._guardar_registro(url, d)
            self._contar(host, "304")
            self._medir(host, None, ms_pet, 0)
            return Respuesta(d["url"], d["estado"], d["texto"], True, True)
        motivo_caida = self._caida(url, r)
        if motivo_caida:
            self._contar(host, "errores")
            self._medir(host, getattr(r, "status_code", None), ms_pet, 0)
            raise Caida(f"{host}: {motivo_caida}")
        r.encoding = r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else (r.apparent_encoding or "utf-8")
        texto = r.text
        try:
            nb = len(r.content or b"")
        except Exception:                                   # noqa: BLE001 — una métrica nunca rompe una petición
            nb = len(texto.encode("utf-8", "ignore"))
        self._medir(host, r.status_code if isinstance(r.status_code, int) else None, ms_pet, nb)
        motivo = self.es_bloqueo(r.status_code, texto, r.headers)
        if motivo and r.status_code != 404:
            self.hosts_bloqueados[host] = f"{host}: {motivo}"
            raise Bloqueado(self.hosts_bloqueados[host])
        resp = Respuesta(r.url, r.status_code, texto)
        if r.status_code == 200 and guardar:       # N9.315: respuestas enormes (ListenBrainz, 33,7 MB) no van a la caché HTTP
            reg = {"url": r.url, "estado": r.status_code, "fecha": self._ahora().isoformat(timespec="seconds"), "texto": texto}
            cab_r = {str(k).lower(): v for k, v in (r.headers or {}).items()}
            if cab_r.get("etag"):
                reg["etag"] = cab_r["etag"]
            if cab_r.get("last-modified"):
                reg["last_modified"] = cab_r["last-modified"]
            self._guardar_registro(url, reg)
        elif r.status_code == 404 and self.cache_404_seg > 0 and guardar:
            self._guardar_registro(url, {"url": r.url, "estado": 404, "fecha": self._ahora().isoformat(timespec="seconds"), "texto": texto[:2000]})
        return resp
