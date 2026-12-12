"""Peticiones web educadas: ritmo por web, caché en disco, robots.txt y
detección de verificaciones anti-bots (que nunca se intentan saltar)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import random
import threading
import time
import urllib.robotparser
from dataclasses import dataclass
from urllib.parse import urlparse

import requests


def guardar_json(ruta: str, datos, **kw) -> None:
    """Escritura atómica: si el proceso se corta a medias, el archivo anterior queda intacto."""
    tmp = f"{ruta}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(datos, f, **kw)
        os.replace(tmp, ruta)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


class Bloqueado(Exception):
    """La web ha respondido con una verificación anti-bots o un bloqueo."""


class Prohibido(Exception):
    """robots.txt no permite leer esa dirección."""


@dataclass
class Respuesta:
    url: str
    estado: int
    texto: str
    desde_cache: bool = False


class Navegador:
    def __init__(self, config: dict, raiz: str):
        p = config["peticiones"]
        self.ua = config["identificacion"]["user_agent"]
        self.ua_mb = config["identificacion"]["user_agent_musicbrainz"]
        self.intervalo_def = float(p["intervalo_por_defecto"])
        self.intervalos = {k: float(v) for k, v in (p.get("intervalos") or {}).items()}
        self.timeout = p.get("timeout", 30)
        self.robots = p.get("respetar_robots_txt", True)
        self.apis = list(p.get("apis_documentadas") or [])
        self.cache_seg = float(p.get("cache_horas", 20)) * 3600
        self.reintentos_503 = int(p.get("reintentos_503", 5))
        self.reintentos_429 = int(p.get("reintentos_429", 2))
        self.reintentos_5xx = int(p.get("reintentos_5xx", 3))      # 500/502/503/504 en cualquier web (MusicBrainz usa reintentos_503)
        # N9.84/A21: reintentos y esperas de red (data/config.yaml → peticiones)
        self.reintentos_red = int(p.get("reintentos_red", 2))
        self.espera_red = float(p.get("espera_red_seg", 5))
        self.espera_503 = float(p.get("espera_503_seg", 3))
        self.espera_429 = float(p.get("espera_429_seg", 20))
        self.retry_after_max = float(p.get("retry_after_max_seg", 120))
        b = config["bloqueo"]
        self.bloq_estados = set(b.get("estados", []))
        self.bloq_textos = [t.lower() for t in b.get("textos", [])]
        self.bloq_cabeceras = {k.lower(): v.lower() for k, v in (b.get("cabeceras") or {}).items()}
        self.dir_cache = os.path.join(raiz, config["rutas"]["cache_http"])
        os.makedirs(self.dir_cache, exist_ok=True)
        self.ultimo: dict[str, float] = {}
        self._candados: dict[str, threading.Lock] = {}
        self._candado_global = threading.Lock()
        self.hosts_bloqueados: dict[str, str] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.sesion = requests.Session()
        self.peticiones = 0

    # ------------------------------------------------------------------ util
    def _host(self, url: str) -> str:
        h = urlparse(url).hostname or ""
        return h[4:] if h.startswith("www.") else h

    def _intervalo(self, host: str) -> float:
        """Intervalo de la web; si varias claves valen (labs.api.x.org y api.x.org), gana la más específica."""
        mejor = None
        for k, v in self.intervalos.items():
            if (host == k or host.endswith("." + k)) and (mejor is None or len(k) > len(mejor)):
                mejor = k
        return self.intervalos[mejor] if mejor else self.intervalo_def

    def _esperar(self, host: str) -> None:
        """Respeta el intervalo entre el inicio de dos peticiones a la misma web,
        también si varias consultas van en paralelo (un candado por web)."""
        with self._candado_global:
            candado = self._candados.setdefault(host, threading.Lock())
        with candado:
            falta = self._intervalo(host) - (time.time() - self.ultimo.get(host, 0))
            if falta > 0:
                time.sleep(falta)
            self.ultimo[host] = time.time()

    @staticmethod
    def _segundos_retry_after(valor: str | None) -> float:
        try:
            return max(0.0, float(valor)) if valor else 0.0
        except ValueError:
            return 0.0          # fecha HTTP u otro formato: se usa la espera por defecto

    def _ruta_cache(self, url: str) -> str:
        return os.path.join(self.dir_cache, hashlib.sha1(url.encode()).hexdigest() + ".json")

    @staticmethod
    def _ahora() -> dt.datetime:
        return dt.datetime.now(dt.timezone.utc)

    def _vigente(self, d: dict) -> bool:
        """N9.84/A2: la edad de una página sale de la fecha escrita DENTRO del registro, no del `mtime` del fichero
        (un `git checkout` o una restauración de caché ponen «ahora» a todos los ficheros). Sin fecha → caducada."""
        try:
            f = dt.datetime.fromisoformat(d["fecha"])
        except (KeyError, ValueError, TypeError):
            return False
        if f.tzinfo is None:
            f = f.replace(tzinfo=dt.timezone.utc)
        return (self._ahora() - f).total_seconds() < self.cache_seg

    def _ua(self, url: str) -> str:
        """MusicBrainz, ListenBrainz y los volcados de MetaBrainz piden identificarse con el agente del proyecto."""
        return self.ua_mb if any(h in url for h in ("musicbrainz.org", "listenbrainz.org", "metabrainz.org")) else self.ua

    def _retroceso(self, base: float, intento: int, retry_after: float = 0.0) -> float:
        """Espera exponencial con algo de azar (evita que varios hilos reintenten a la vez); respeta `Retry-After`."""
        if retry_after:
            return min(retry_after, self.retry_after_max)
        return min(base * (2 ** (intento - 1)) * (1 + random.random() * 0.25), self.retry_after_max)

    def _limite_servidor(self, cabeceras) -> None:
        """ListenBrainz y otros avisan en cabeceras cuando se acaba el cupo: se espera a que se renueve."""
        try:
            if str(cabeceras.get("X-RateLimit-Remaining", "1")) == "0":
                time.sleep(min(float(cabeceras.get("X-RateLimit-Reset-In", 0)), self.retry_after_max))
        except (ValueError, TypeError, AttributeError):
            pass

    # ---------------------------------------------------------------- robots
    def _permitido(self, url: str) -> bool:
        if not self.robots or any(url.startswith(a) for a in self.apis):
            return True
        u = urlparse(url)
        base = f"{u.scheme}://{u.netloc}"
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                self._esperar(self._host(url))
                r = self.sesion.get(base + "/robots.txt", headers={"User-Agent": self._ua(url)}, timeout=self.timeout)
                if r.status_code == 200 and "<html" not in r.text[:500].lower():
                    rp.parse(r.text.splitlines())
                    self._robots[base] = rp
                else:
                    self._robots[base] = None
            except requests.RequestException:
                self._robots[base] = None
        rp = self._robots[base]
        return True if rp is None else rp.can_fetch(self._ua(url), url)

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

    def _pedir(self, metodo: str, url: str, host: str, acepta: str | None = None, cuerpo=None, flujo: bool = False):
        """Una petición con ritmo por web, reintentos con retroceso (red, 5xx, 429) y sin saltarse bloqueos."""
        cab = {"User-Agent": self._ua(url), "Accept-Language": "en-US,en;q=0.8"}
        if acepta:
            cab["Accept"] = acepta
        if cuerpo is not None:
            cab["Content-Type"] = "application/json"
        intento = 0
        while True:
            self._esperar(host)
            self.peticiones += 1
            try:
                if metodo == "POST":
                    r = self.sesion.post(url, data=json.dumps(cuerpo).encode(), headers=cab, timeout=self.timeout)
                elif flujo:
                    r = self.sesion.get(url, headers=cab, timeout=self.timeout, stream=True)
                else:
                    r = self.sesion.get(url, headers=cab, timeout=self.timeout)
            except requests.RequestException as e:
                if intento < self.reintentos_red:
                    intento += 1
                    time.sleep(self._retroceso(self.espera_red, intento))
                    continue
                raise ConnectionError(f"{host}: {type(e).__name__}") from e
            if r.status_code in (500, 502, 503, 504):
                tope = self.reintentos_503 if "musicbrainz.org" in host else self.reintentos_5xx
                if intento < tope:
                    intento += 1
                    time.sleep(self._retroceso(self.espera_503, intento, self._segundos_retry_after(r.headers.get("Retry-After"))))
                    continue
            # 429 = "vas demasiado rápido": se espera lo que pida la web y se reintenta (dos veces).
            # Si sigue, se trata como bloqueo y se deja la web.
            if r.status_code == 429 and intento < self.reintentos_429:
                intento += 1
                time.sleep(min(self._segundos_retry_after(r.headers.get("Retry-After")), self.retry_after_max) or self.espera_429 * intento)
                continue
            self._limite_servidor(r.headers)
            return r

    def post_json(self, url: str, cuerpo, acepta: str | None = "application/json") -> Respuesta:
        """POST con cuerpo JSON (ListenBrainz): mismo ritmo, robots y detección de bloqueo que `get`; sin caché."""
        host = self._host(url)
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        if not self._permitido(url):
            raise Prohibido(f"robots.txt de {host} no permite {url}")
        r = self._pedir("POST", url, host, acepta, cuerpo=cuerpo)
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
        r = self._pedir("GET", url, host, flujo=True)
        motivo = self.es_bloqueo(r.status_code, "", r.headers)
        if motivo:
            r.close()
            self.hosts_bloqueados[host] = f"{host}: {motivo}"
            raise Bloqueado(self.hosts_bloqueados[host])
        if r.status_code != 200:
            r.close()
            raise ConnectionError(f"{host}: HTTP {r.status_code}")
        return r

    def get(self, url: str, usar_cache: bool = True, acepta: str | None = None) -> Respuesta:
        host = self._host(url)
        if host in self.hosts_bloqueados:
            raise Bloqueado(self.hosts_bloqueados[host])
        ruta = self._ruta_cache(url)
        if usar_cache and os.path.exists(ruta):
            try:
                with open(ruta, encoding="utf-8") as f:
                    d = json.load(f)
            except (ValueError, OSError):
                d = None                       # copia dañada: se vuelve a pedir
            if d is not None and self._vigente(d):
                # una página de verificación guardada antes de conocer la señal nunca se reutiliza
                if not self.es_bloqueo(d["estado"], d["texto"], {}):
                    return Respuesta(d["url"], d["estado"], d["texto"], True)
                os.remove(ruta)
            # caducada o dañada: se vuelve a pedir y se sobrescribe (no se borra: otros módulos leen la copia sin mirar su edad)
        if not self._permitido(url):
            raise Prohibido(f"robots.txt de {host} no permite {url}")
        r = self._pedir("GET", url, host, acepta)
        r.encoding = r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else (r.apparent_encoding or "utf-8")
        texto = r.text
        motivo = self.es_bloqueo(r.status_code, texto, r.headers)
        if motivo and r.status_code != 404:
            self.hosts_bloqueados[host] = f"{host}: {motivo}"
            raise Bloqueado(self.hosts_bloqueados[host])
        resp = Respuesta(r.url, r.status_code, texto)
        if r.status_code == 200:
            guardar_json(ruta, {"url": r.url, "estado": r.status_code, "fecha": self._ahora().isoformat(timespec="seconds"), "texto": texto})
        return resp
