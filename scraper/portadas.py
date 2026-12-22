"""Copia a site/img/caa/ las portadas pequeñas de Cover Art Archive:  python -m scraper.portadas

Cover Art Archive encadena redirecciones (coverartarchive → archive.org → servidor) y cada portada tarda 1–2 s en llegar
(medido con Lighthouse y con el navegador). Con la miniatura (250 px) en la propia web, que sirve GitHub Pages, la
tarjeta aparece de golpe. Solo se copian las que la web usaría (sin portada de Deezer). Una ejecución baja como mucho
`portadas.max_por_ejecucion` y a un ritmo de una por `portadas.intervalo` segundos; el resto, en la siguiente. Las que
Cover Art Archive no tiene (404) se apuntan en data/portadas_sin.json y no se piden más hasta pasados `reintento_dias`."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
import threading
import urllib.robotparser
import concurrent.futures
import time
import urllib.error
import urllib.parse
import urllib.request

from .config import cargar_config, ruta
from .punto_control import registrar_guardado

RX_CAA = re.compile(r"https://coverartarchive\.org/release-group/([0-9a-f-]{36})/front-250$")
CARPETA = "site/img/caa"


def pendientes(discos: list[dict], existentes: set[str], sin: dict, hoy: dt.date, reintento_dias: int) -> list[str]:
    """Identificadores de MusicBrainz cuya portada pequeña conviene copiar y aún no está copiada."""
    ids = []
    for d in discos:
        if (d.get("deezer") or {}).get("portada"):
            continue                                  # la web usa la de Deezer (su CDN responde en un paso)
        m = RX_CAA.match(d.get("portada") or "")
        if not m or m.group(1) in existentes or m.group(1) in ids:
            continue
        ultimo = sin.get(m.group(1))
        if ultimo and (hoy - dt.date.fromisoformat(ultimo)).days < reintento_dias:
            continue
        ids.append(m.group(1))
    return ids


HOST_PROPIO = re.compile(r"^https://(coverartarchive\.org|cdn-images\.dzcdn\.net|f\d\.bcbits\.com|is\d-ssl\.mzstatic\.com)/")
CARPETA_EXT = "site/img/ext"


def nombre_ext(url: str) -> str:
    """Nombre estable del fichero de una portada de revista: hash de su dirección."""
    return hashlib.sha1(url.encode()).hexdigest()[:16]


def pendientes_ext(discos: list[dict], existentes: set[str], sin: dict, hoy: dt.date, reintento_dias: int) -> list[str]:
    """Direcciones de portadas de revistas (ni Deezer, ni CAA, ni Bandcamp) que aún no están copiadas."""
    urls = []
    for d in discos:
        u = d.get("portada") or ""
        if (d.get("deezer") or {}).get("portada") or not u.startswith("http") or HOST_PROPIO.match(u):
            continue
        n = nombre_ext(u)
        if n in existentes or u in urls:
            continue
        ultimo = sin.get(n)
        if ultimo and (hoy - dt.date.fromisoformat(ultimo)).days < reintento_dias:
            continue
        urls.append(u)
    return urls


def reducir(datos: bytes, lado: int = 500) -> bytes:
    """Imagen reducida a `lado` px como máximo y guardada como JPEG (las de revista llegan a 3000 px)."""
    from io import BytesIO
    from PIL import Image
    im = Image.open(BytesIO(datos)).convert("RGB")
    im.thumbnail((lado, lado))
    out = BytesIO()
    im.save(out, "JPEG", quality=82, optimize=True)
    return out.getvalue()


def preparar_caa(datos: bytes, max_bytes: int = 100_000, lado: int = 250) -> bytes:
    """Comprueba que la imagen se abre y, si pesa más de `max_bytes` (JPEG con mucho EXIF), la reduce y recomprime."""
    from io import BytesIO
    from PIL import Image
    Image.open(BytesIO(datos)).verify()                       # lanza si está corrupta
    if len(datos) <= max_bytes:
        return datos
    menor = reducir(datos, lado)
    return menor if len(menor) < len(datos) else datos


def preparar_retina(datos: bytes, max_bytes: int = 100_000, normal: int = 250, retina: int = 500) -> tuple[bytes, bytes]:
    """De una portada de 500 px saca la normal (250 px, para pantallas corrientes) y la retina (500 px, para las de alta
    densidad): no se recorta a 250 px si la pantalla lo necesita. Cada una se recomprime solo si pasa de `max_bytes`."""
    Image = _imagen()
    from io import BytesIO
    Image.open(BytesIO(datos)).verify()
    return reducir(datos, normal), preparar_caa(datos, max_bytes, retina)


def _imagen():
    from PIL import Image
    return Image


class Corrupta(Exception):
    """La imagen llegó entera pero no se puede abrir."""


def es_imagen_corrupta(e: Exception) -> bool:
    """Imagen que llegó entera pero no se puede abrir (distinto de un fallo de red, que sí se reintenta)."""
    from PIL import UnidentifiedImageError
    return isinstance(e, (UnidentifiedImageError, ValueError, SyntaxError, Corrupta)) or type(e).__name__ in ("DecompressionBombError", "DecompressionBombWarning")


def reducir_existentes(carpeta: str, max_bytes: int) -> tuple[int, int, int]:
    """D.2.3: recomprime las portadas ya copiadas que pesan más de `max_bytes` (las hubo de 2,7 MB). Devuelve (bytes antes, bytes después,
    cuántas se tocaron) de toda la carpeta, para medir el ahorro. Una imagen que no se abre se deja como está."""
    antes = despues = tocadas = 0
    if not os.path.isdir(carpeta):
        return 0, 0, 0
    for f in os.listdir(carpeta):
        if not f.endswith(".jpg"):
            continue
        p = os.path.join(carpeta, f)
        n = os.path.getsize(p)
        antes += n
        if n > max_bytes:
            try:
                datos = open(p, "rb").read()
                menor = reducir(datos, 500 if "@2x" in f else 250)
                if len(menor) < n:
                    guardar_atomico(p, menor)
                    n = len(menor)
                    tocadas += 1
            except Exception:
                pass
        despues += n
    return antes, despues, tocadas


def guardar_sin(ruta_sin: str, sin: dict) -> None:
    guardar_atomico(ruta_sin, json.dumps(dict(sorted(sin.items())), indent=0).encode())


def guardar_atomico(destino: str, datos: bytes) -> None:
    """Escribe en un fichero temporal y lo renombra: una muerte a mitad no deja una imagen truncada."""
    tmp = destino + ".tmp"
    with open(tmp, "wb") as f:
        f.write(datos)
    os.replace(tmp, destino)


def copiar_ext(discos, cfg, hoy) -> int:
    pc = cfg.get("portadas") or {}
    os.makedirs(ruta(CARPETA_EXT), exist_ok=True)
    existentes = {f[:-4] for f in os.listdir(ruta(CARPETA_EXT)) if f.endswith(".jpg")}
    p_sin = ruta("data/portadas_ext_sin.json")
    sin = json.load(open(p_sin, encoding="utf-8")) if os.path.exists(p_sin) else {}
    registrar_guardado(p_sin, sin, indent=0, sort_keys=True)      # N9.536
    cola = pendientes_ext(discos, existentes, sin, hoy, int(pc.get("reintento_dias", 60)))[: int(pc.get("max_ext_por_ejecucion", 400))]
    print(f"Portadas de revistas: {len(existentes)} copiadas, {len(cola)} por copiar")
    ua = (cfg.get("peticiones") or {}).get("user_agent") or "music-release-tracker/0.1 ( generic research client )"
    bajadas = 0
    parados: set[str] = set()                                 # sitios que han bloqueado: no se les pide más en esta ejecución
    robots = Robots(ua, bool(pc.get("propias_respetar_robots", True)))      # N9.502: las revistas también (solo lo miraban las copias propias)
    for u in cola:
        host = urllib.parse.urlparse(u).netloc
        if host in parados:
            continue
        n = nombre_ext(u)
        if not robots.permitido(u):
            continue
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=30)
            datos = r.read(8_000_000)
            try:
                datos = reducir(datos)
            except Exception as e:                            # N9.502: el error de Pillow es un OSError: se tomaba por fallo de red y se repetía en cada ejecución
                raise Corrupta(str(e)) from e
            guardar_atomico(ruta(f"{CARPETA_EXT}/{n}.jpg"), datos)
            bajadas += 1
            if bajadas % 50 == 0:
                guardar_sin(p_sin, sin)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 400):
                sin[n] = hoy.isoformat()
            elif e.code in (403, 429, 503):
                print(f"{host} responde {e.code}: se para con ese sitio (no se apunta; se sigue en la próxima ejecución)")
                parados.add(host)
        except (urllib.error.URLError, TimeoutError, OSError):
            pass                                              # fallo de red pasajero: no se bloquea la portada
        except Exception:
            sin[n] = hoy.isoformat()                          # imagen corrupta o ilegible
        time.sleep(float(pc.get("intervalo", 1.2)))
    guardar_sin(p_sin, sin)
    return bajadas


# ------------------------------------------------------------------ N9.104: portadas propias (webp pequeñas, desde nuestro dominio)
# Medido el 13-dic en la web publicada: las portadas de Deezer (CDN de terceros) tardan de mediana 688 ms (p90 1.426 ms) y las nuestras 252 ms.
# Cada disco de la ventana de inicio recibe una copia webp de ≈250 px y ≤12 KB en site/img/p/<hash>.webp; web.py la usa si existe.
CARPETA_PROPIA = "site/img/p"
RX_DZ_PEQ = re.compile(r"^https://cdn-images\.dzcdn\.net/images/cover/[0-9a-f]{32}/\d+x\d+-000000-80-0-0\.(jpg|webp)$")


def ventana_desde(hoy: dt.date, meses: int) -> str:
    """Fecha desde la que el índice de inicio lleva discos (la misma cuenta que scraper/web.py): un poco antes de los últimos `meses` meses."""
    m = hoy.month - meses - 1
    return (dt.date(hoy.year + m // 12, m % 12 + 1, 1) - dt.timedelta(days=7)).isoformat()


def fuente_pequena(portada: str | None, deezer: dict | None) -> str | None:
    """La dirección remota de la portada pequeña que enseñaría la web sin copia propia (la que da nombre a la copia). Debe coincidir con _portadas() de scraper/web.py."""
    if deezer and deezer.get("portada"):
        return deezer["portada"]
    if not portada or not portada.startswith("http"):
        return None
    m = re.match(r"(https://f\d\.bcbits\.com/img/[a-z]?\d+)_\d+\.(jpg|png)", portada)
    return f"{m.group(1)}_2.{m.group(2)}" if m else portada


def nombre_propia(fuente: str) -> str:
    # 14-dic: «v2» = copias de 400 px (las de 250 px se veían borrosas en móviles de alta densidad); al cambiar la etiqueta se rehacen todas
    return hashlib.sha1((fuente + "|v2").encode()).hexdigest()[:16]


def ruta_propia(fuente: str | None) -> str | None:
    """Ruta relativa de la copia propia de una portada (img/p/<hash>.webp), o None si no hay fuente."""
    return f"img/p/{nombre_propia(fuente)}.webp" if fuente else None


def ruta_variante(ruta_base: str | None, lado: int) -> str | None:
    """N9.119: ruta de la variante de `lado` px de una copia propia: img/p/<hash>.webp → img/p/<hash>-<lado>.webp. La copia de siempre (400 px) no cambia de nombre."""
    return f"{ruta_base[:-5]}-{int(lado)}.webp" if ruta_base and ruta_base.endswith(".webp") else None


def es_base(nombre: str) -> bool:
    """El nombre (sin extensión) de una copia base: el hash a secas, sin sufijo «-<lado>» de variante."""
    return "-" not in nombre


def url_de_descarga_grande(fuente: str, lado: int) -> str:
    """De dónde bajar la imagen para la variante grande (la ficha): el tamaño mayor que sirve cada host (Deezer 1000, Cover Art Archive 1200, Bandcamp _16 = 700, Apple 1000)."""
    if RX_DZ_PEQ.match(fuente):
        n = 1000 if lado > 500 else 500
        return re.sub(r"/\d+x\d+-000000-80-0-0\.(jpg|webp)$", f"/{n}x{n}-000000-80-0-0.jpg", fuente)
    if fuente.startswith("https://coverartarchive.org/") and fuente.endswith("front-250"):
        return fuente[:-3] + ("1200" if lado > 500 else "500")
    m = re.match(r"(https://f\d\.bcbits\.com/img/[a-z]?\d+)_\d+\.(jpg|png)$", fuente)
    if m and lado > 350:
        return f"{m.group(1)}_16.{m.group(2)}"
    if "mzstatic.com" in fuente and "/250x250bb" in fuente:
        return fuente.replace("/250x250bb", f"/{1000 if lado > 500 else 500}x{1000 if lado > 500 else 500}bb")
    return fuente


def url_de_descarga(fuente: str) -> str:
    """De dónde bajar la imagen para reducirla: una versión mayor que la que se guarda (reducir desde 500 px sale más nítido que ampliar o recomprimir 250)."""
    if RX_DZ_PEQ.match(fuente):
        return re.sub(r"/\d+x\d+-000000-80-0-0\.(jpg|webp)$", "/500x500-000000-80-0-0.jpg", fuente)
    if fuente.startswith("https://coverartarchive.org/") and fuente.endswith("front-250"):
        return fuente[:-3] + "500"
    return fuente


def a_webp(datos: bytes, lado: int = 250, max_bytes: int = 12_000, calidades=(78, 68, 58, 48, 40)) -> bytes:
    """Imagen reducida a `lado` px como máximo y guardada como webp de como mucho `max_bytes`: baja la calidad y, si aún pesa, el lado (un 15 % cada vez).
    Lanza si no se abre o si ni con el lado mínimo cabe (la portada se queda sin copia: la web usa la de siempre)."""
    from io import BytesIO
    from PIL import Image
    im = Image.open(BytesIO(datos))
    im.load()
    im = im.convert("RGB")
    while True:
        base = im.copy()
        base.thumbnail((lado, lado))
        for q in calidades:
            out = BytesIO()
            base.save(out, "WEBP", quality=q, method=6)
            if out.tell() <= max_bytes:
                return out.getvalue()
        lado = int(lado * 0.85)
        if lado < 120:
            raise Corrupta(f"no cabe en {max_bytes} bytes")


def _relevancia(d: dict) -> int:
    """Cuánto es probable que un disco antiguo se enseñe (Lo mejor, Mi música, parecidos, discografía de artista): reseñas, listas de fin de año y nota."""
    return len(d.get("resenas") or []) * 2 + len(d.get("listas_anuales") or []) * 3 + (2 if d.get("destacado") else 0)


def pendientes_propias(discos: list[dict], existentes: set[str], sin: dict, hoy: dt.date, reintento_dias: int, desde: str, limite: int | None = None,
                       fuera: bool = False, no_copiar=()) -> list[tuple[str, str]]:
    """(dirección de la fuente, nombre) de las portadas que aún no tienen copia propia; primero las de la ventana de inicio, de las más cercanas a hoy.
    N9.120: con `fuera`, si queda hueco en el tope, siguen los discos anteriores a la ventana que más se enseñan en Lo mejor, Mi música, parecidos y artista (con reseñas o en listas)."""
    cola, vistos = [], set()

    def probar(d) -> bool:
        f = fuente_pequena(d.get("portada"), d.get("deezer"))
        if not f:
            return False
        n = nombre_propia(f)
        if n in existentes or n in vistos or host_en(urllib.parse.urlparse(f).netloc, no_copiar):
            return False
        ultimo = sin.get(n)
        if ultimo and (hoy - dt.date.fromisoformat(ultimo)).days < reintento_dias:
            return False
        vistos.add(n)
        cola.append((f, n))
        return bool(limite) and len(cola) >= limite

    for d in sorted(discos, key=lambda x: abs((dt.date.fromisoformat(x["fecha"]) - hoy).days) if x.get("fecha") else 10**6):
        if not d.get("fecha") or d["fecha"] < desde:
            continue
        if probar(d):
            return cola
    if fuera:
        antiguos = [d for d in discos if d.get("fecha") and d["fecha"] < desde and _relevancia(d) > 0]
        for d in sorted(antiguos, key=lambda x: (-_relevancia(x), x["fecha"])):
            if probar(d):
                break
    return cola


def _copia_local_grande(fuente: str) -> str | None:
    """Si la fuente es de Cover Art Archive y su copia de 500 px (`<mbid>@2x.jpg`) ya está en site/img/caa, esa ruta; si no, None."""
    m = re.match(r"https://coverartarchive\.org/release(?:-group)?/([0-9a-f-]{36})/", fuente)
    if not m:
        return None
    ruta_local = os.path.join(ruta(CARPETA), f"{m.group(1)}@2x.jpg")
    return ruta_local if os.path.exists(ruta_local) else None


def host_en(host: str, lista) -> bool:
    """¿El sitio es uno de la lista (o un subdominio suyo)? p. ej. cdn-images.dzcdn.net en [dzcdn.net]."""
    return any(host == h or host.endswith("." + h) for h in (lista or []))


class Robots:
    """N9.308: lee el robots.txt de cada sitio (una vez por ejecución) y dice si se puede pedir una dirección.
    Reglas como RFC 9309: 4xx = sin restricciones, 5xx = no se pide (el sitio está mal), y si no se puede ni leer por la red se deja pasar
    (la petición de la imagen fallará igual). Seguro entre hilos."""

    def __init__(self, ua: str, activo: bool = True):
        self.ua, self.activo = ua, activo
        self._por_sitio: dict[str, urllib.robotparser.RobotFileParser | bool] = {}
        self._cerrojo = threading.Lock()

    def _leer(self, base: str):
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = urllib.request.urlopen(urllib.request.Request(base + "/robots.txt", headers={"User-Agent": self.ua}), timeout=15)
            rp.parse(r.read(500_000).decode("utf-8", "replace").splitlines())
            return rp
        except urllib.error.HTTPError as e:
            return e.code < 500
        except (urllib.error.URLError, TimeoutError, OSError):
            return True

    def permitido(self, url: str) -> bool:
        if not self.activo:
            return True
        u = urllib.parse.urlparse(url)
        base = f"{u.scheme}://{u.netloc}"
        with self._cerrojo:                      # un solo hilo lee el robots.txt de un sitio; los demás esperan su resultado
            if base not in self._por_sitio:
                self._por_sitio[base] = self._leer(base)
            rp = self._por_sitio[base]
        return rp if isinstance(rp, bool) else rp.can_fetch(self.ua, url)


class PausaHost:
    """N9.308: separa en el tiempo las peticiones a un mismo sitio aunque haya varios hilos (el sitio ve una cada `intervalo` segundos)."""

    def __init__(self, intervalo: float, reloj=time.monotonic):
        self.intervalo, self.reloj = intervalo, reloj
        self._ultimo: dict[str, float] = {}
        self._cerrojos: dict[str, threading.Lock] = {}
        self._general = threading.Lock()

    def esperar(self, host: str) -> None:
        with self._general:
            cerrojo = self._cerrojos.setdefault(host, threading.Lock())
        with cerrojo:
            falta = self._ultimo.get(host, float("-inf")) + self.intervalo - self.reloj()
            if falta > 0:
                time.sleep(falta)
            self._ultimo[host] = self.reloj()


def copiar_propias(discos, cfg, hoy, reloj=time.monotonic) -> int:
    """N9.104: baja y reduce a webp las portadas de la ventana de inicio. Tope de portadas y de segundos por ejecución (`portadas.propias_*`);
    lo que falte se hace en la siguiente. Si un sitio responde 403/429/503 se para con él (no se insiste)."""
    pc = cfg.get("portadas") or {}
    web = cfg.get("web") or {}
    carpeta = ruta(CARPETA_PROPIA)
    os.makedirs(carpeta, exist_ok=True)
    existentes = {f[:-5] for f in os.listdir(carpeta) if f.endswith(".webp") and es_base(f[:-5])}
    p_sin = ruta("data/portadas_propias_sin.json")
    sin = json.load(open(p_sin, encoding="utf-8")) if os.path.exists(p_sin) else {}
    registrar_guardado(p_sin, sin, indent=0, sort_keys=True)      # N9.536
    desde = ventana_desde(hoy, int(web.get("inicio_meses", 5)))
    cola = pendientes_propias(discos, existentes, sin, hoy, int(pc.get("reintento_dias", 60)), desde, int(pc.get("propias_max_por_ejecucion", 500)),
                             fuera=bool(pc.get("propias_fuera_ventana", False)), no_copiar=pc.get("no_copiar") or [])
    print(f"Portadas propias (webp ≤ {int(pc.get('propia_max_bytes', 12000))} bytes): {len(existentes)} hechas, {len(cola)} por hacer en esta ejecución")
    ua = (cfg.get("peticiones") or {}).get("user_agent") or "music-release-tracker/0.1 ( generic research client )"
    tope_seg = float(pc.get("propias_max_seg", 1500))
    hilos = max(1, int(pc.get("propias_hilos", 8)))
    robots = Robots(ua, bool(pc.get("propias_respetar_robots", True)))           # N9.308
    pausa = PausaHost(float(pc.get("propias_intervalo_host", 1.5)))
    cdn = pc.get("propias_hosts_cdn") or []
    inicio = reloj()
    hechas = 0
    parados: set[str] = set()
    cerrojo = threading.Lock()

    def una(fuente, n):
        """Baja y guarda una portada. Devuelve True si quedó hecha."""
        nonlocal hechas
        host = urllib.parse.urlparse(fuente).netloc
        if reloj() - inicio > tope_seg or host in parados:
            return False
        local = _copia_local_grande(fuente)
        if not local and not robots.permitido(url_de_descarga(fuente)):
            with cerrojo:
                sin[n] = hoy.isoformat()                 # robots.txt lo veta: no se pide ni se repite hasta pasado el plazo
            return False
        try:
            if local:
                with open(local, "rb") as fh:          # la de 500 px que ya se copió de Cover Art Archive: sin red y sin espera
                    datos = fh.read()
            else:
                if not host_en(host, cdn):
                    pausa.esperar(host)                  # N9.308: una revista no es una CDN: una petición cada `propias_intervalo_host` s
                r = urllib.request.urlopen(urllib.request.Request(url_de_descarga(fuente), headers={"User-Agent": ua}), timeout=30)
                datos = r.read(8_000_000)
            try:
                web_p = a_webp(datos, int(pc.get("propia_lado", 250)), int(pc.get("propia_max_bytes", 12_000)))
            except Exception as e:
                raise Corrupta(str(e)) from e
            guardar_atomico(os.path.join(carpeta, f"{n}.webp"), web_p)
            with cerrojo:
                hechas += 1
                if hechas % 50 == 0:
                    guardar_sin(p_sin, sin)
            ok = True
        except urllib.error.HTTPError as e:
            ok = False
            with cerrojo:
                if e.code in (404, 410, 400):
                    sin[n] = hoy.isoformat()
                elif e.code in (403, 429, 503):
                    print(f"{host} responde {e.code}: se para con ese sitio (se sigue en la próxima ejecución)")
                    parados.add(host)
        except (urllib.error.URLError, TimeoutError, OSError):
            ok = False
        except Exception as e:
            ok = False
            if es_imagen_corrupta(e):
                with cerrojo:
                    sin[n] = hoy.isoformat()
        if not local:
            time.sleep(float(pc.get("intervalo", 1.2)) if "coverartarchive" in host else float(pc.get("propias_intervalo", 0.3)))
        return ok

    # Cover Art Archive pide ir despacio (un hilo, `intervalo`); el resto de CDN (Deezer, nuestro propio dominio...) se baja en paralelo.
    # 19-dic: antes todo iba en serie y 500 portadas tardaban más de una hora en GitHub.
    lentas = [(f, n) for f, n in cola if "coverartarchive" in urllib.parse.urlparse(f).netloc]
    rapidas = [(f, n) for f, n in cola if "coverartarchive" not in urllib.parse.urlparse(f).netloc]
    with concurrent.futures.ThreadPoolExecutor(max_workers=hilos) as pool:
        futuros = [pool.submit(una, f, n) for f, n in rapidas]
        for f, n in lentas:
            una(f, n)
        concurrent.futures.wait(futuros)
    if reloj() - inicio > tope_seg:
        print(f"Tope de {tope_seg:.0f} s: el resto, en la siguiente ejecución")
    guardar_sin(p_sin, sin)
    copiar_variantes(discos, cfg, hoy, reloj)
    return hechas


def variantes_pendientes_locales(bases: set[str], ficheros: set[str], lado: int) -> list[str]:
    """Copias base (400 px) a las que aún les falta la variante pequeña de `lado` px (se saca de la propia copia, sin red)."""
    return sorted(n for n in bases if f"{n}-{lado}.webp" not in ficheros)


def copiar_variantes(discos, cfg, hoy, reloj=time.monotonic) -> int:
    """N9.119: variantes de cada copia propia, para no servir 400 px a una miniatura de 56 px ni estirar 400 px en la ficha.
    `portadas.propias_variantes` (p. ej. [200, 1000]) da los lados: los menores que `propia_lado` salen de la propia copia de 400 px (sin red);
    los mayores se bajan de la fuente en su tamaño mayor (Deezer 1000…) y no se hacen si la fuente no llega al 60 % del lado (no se amplía).
    Topes por ejecución: `variantes_max_por_ejecucion` y `variantes_max_seg`. Las copias de siempre y su nombre no se tocan; si una variante falta, la web usa la de 400 px."""
    pc = cfg.get("portadas") or {}
    lados = sorted({int(x) for x in (pc.get("propias_variantes") or [])})
    carpeta = ruta(CARPETA_PROPIA)
    if not lados or not os.path.isdir(carpeta):
        return 0
    base_lado = int(pc.get("propia_lado", 250))
    topes = {int(k): int(v) for k, v in (pc.get("propias_variante_max_bytes") or {}).items()}
    tope_n = int(pc.get("variantes_max_por_ejecucion", 400))
    tope_seg = float(pc.get("variantes_max_seg", 600))
    ficheros = set(os.listdir(carpeta))
    bases = {f[:-5] for f in ficheros if f.endswith(".webp") and es_base(f[:-5])}
    p_sin = ruta("data/portadas_propias_sin.json")
    sin = json.load(open(p_sin, encoding="utf-8")) if os.path.exists(p_sin) else {}
    registrar_guardado(p_sin, sin, indent=0, sort_keys=True)      # N9.536
    reintento = int(pc.get("reintento_dias", 60))
    inicio, hechas = reloj(), 0
    ua = (cfg.get("peticiones") or {}).get("user_agent") or "music-release-tracker/0.1 ( generic research client )"

    def tope_ok() -> bool:
        return hechas < tope_n and reloj() - inicio <= tope_seg

    for lado in [x for x in lados if x <= base_lado]:                        # pequeñas: de la copia propia, sin red
        for n in variantes_pendientes_locales(bases, ficheros, lado):
            if not tope_ok():
                break
            try:
                datos = open(os.path.join(carpeta, f"{n}.webp"), "rb").read()
                guardar_atomico(os.path.join(carpeta, f"{n}-{lado}.webp"), a_webp(datos, lado, topes.get(lado, 8_000)))
                hechas += 1
            except Exception:
                pass                                                         # la base no se abre: ya la repondrá copiar_propias
    grandes = [x for x in lados if x > base_lado]
    sin_hosts = pc.get("variantes_grandes_sin_hosts") or []
    if grandes:
        desde = ventana_desde(hoy, int((cfg.get("web") or {}).get("inicio_meses", 5)))
        cola = pendientes_propias(discos, set(), {}, hoy, reintento, desde, None, fuera=bool(pc.get("propias_fuera_ventana", False)))
        cola = [(f, n) for f, n in cola if n in bases                        # solo las que ya tienen copia base
                and not host_en(urllib.parse.urlparse(f).netloc, sin_hosts)]   # N9.308: nada de grandes de Deezer (la ficha ya se las pide)
        parados: set[str] = set()
        robots = Robots(ua, bool(pc.get("propias_respetar_robots", True)))      # N9.502
        for lado in grandes:
            for f, n in cola:
                if not tope_ok():
                    break
                clave = f"{n}-{lado}"
                if f"{clave}.webp" in ficheros:
                    continue
                ultimo = sin.get(clave)
                if ultimo and (hoy - dt.date.fromisoformat(ultimo)).days < reintento:
                    continue
                host = urllib.parse.urlparse(f).netloc
                if host in parados:
                    continue
                if not robots.permitido(url_de_descarga_grande(f, lado)):
                    continue
                try:
                    r = urllib.request.urlopen(urllib.request.Request(url_de_descarga_grande(f, lado), headers={"User-Agent": ua}), timeout=30)
                    datos = r.read(10_000_000)
                    from io import BytesIO
                    from PIL import Image
                    try:
                        mayor = max(Image.open(BytesIO(datos)).size)
                    except Exception as e:                   # N9.502: imagen ilegible, no fallo de red
                        raise Corrupta(str(e)) from e
                    if mayor < lado * 0.6:
                        sin[clave] = hoy.isoformat()                         # la fuente no da ese tamaño: no se amplía
                    else:
                        guardar_atomico(os.path.join(carpeta, f"{clave}.webp"), a_webp(datos, lado, topes.get(lado, 100_000)))
                        hechas += 1
                except urllib.error.HTTPError as e:
                    if e.code in (404, 410, 400):
                        sin[clave] = hoy.isoformat()
                    elif e.code in (403, 429, 503):
                        print(f"{host} responde {e.code}: se para con ese sitio (variantes; se sigue en la próxima ejecución)")
                        parados.add(host)
                except (urllib.error.URLError, TimeoutError, OSError):
                    pass
                except Exception as e:
                    if es_imagen_corrupta(e):
                        sin[clave] = hoy.isoformat()
                time.sleep(float(pc.get("intervalo", 1.2)) if "coverartarchive" in host else float(pc.get("propias_intervalo", 0.3)))
        guardar_sin(p_sin, sin)
    print(f"Variantes de portadas propias {lados}: {hechas} hechas ahora")
    return hechas


def calcular_seco(discos: list[dict], cfg: dict, hoy: dt.date) -> dict:
    """N9.308: cuántas portadas y bytes se copiarían, sin red y sin escribir nada (mira lo que ya hay en site/img y las colas de cada tipo).
    Devuelve {tipo: {pendientes, por_ejecucion, ejecuciones, bytes}, bytes_total, sitio_bytes}."""
    pc = cfg.get("portadas") or {}
    est = {"caa": 70_000, "ext": 45_000, "propia": 16_000, "variante_200": 6_100, "variante_1000": 60_000, **(pc.get("estimacion_bytes") or {})}
    reintento = int(pc.get("reintento_dias", 60))

    def listar(rel, filtro=lambda f: True):
        d = ruta(rel)
        return {f for f in os.listdir(d) if filtro(f)} if os.path.isdir(d) else set()

    def leer(rel):
        p = ruta(rel)
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}

    caa = pendientes(discos, {f[:-4] for f in listar(CARPETA, lambda f: f.endswith(".jpg") and "@" not in f)}, leer("data/portadas_sin.json"), hoy, reintento)
    ext = pendientes_ext(discos, {f[:-4] for f in listar(CARPETA_EXT, lambda f: f.endswith(".jpg"))}, leer("data/portadas_ext_sin.json"), hoy, reintento)
    ficheros_p = listar(CARPETA_PROPIA)
    bases = {f[:-5] for f in ficheros_p if f.endswith(".webp") and es_base(f[:-5])}
    desde = ventana_desde(hoy, int((cfg.get("web") or {}).get("inicio_meses", 5)))
    fuera = bool(pc.get("propias_fuera_ventana", False))
    propias = pendientes_propias(discos, bases, leer("data/portadas_propias_sin.json"), hoy, reintento, desde, None, fuera=fuera)
    lados = sorted({int(x) for x in (pc.get("propias_variantes") or [])})
    base_lado = int(pc.get("propia_lado", 250))
    sin_hosts = pc.get("variantes_grandes_sin_hosts") or []
    todas = bases | {n for _, n in propias}                                  # las bases que existirán al terminar
    variantes = {}
    for lado in lados:
        if lado <= base_lado:
            falta = sum(1 for n in todas if f"{n}-{lado}.webp" not in ficheros_p)
        else:
            cola = pendientes_propias(discos, set(), {}, hoy, reintento, desde, None, fuera=fuera)
            falta = sum(1 for f, n in cola if n in todas and f"{n}-{lado}.webp" not in ficheros_p and not host_en(urllib.parse.urlparse(f).netloc, sin_hosts))
        variantes[lado] = falta

    def fila(n, tam, clave_tope):
        por = min(n, int(pc.get(clave_tope, 10 ** 9)))
        return {"pendientes": n, "por_ejecucion": por, "ejecuciones": -(-n // por) if por else 0, "bytes": n * tam}

    r = {"caa": fila(len(caa), est["caa"], "max_por_ejecucion"), "ext": fila(len(ext), est["ext"], "max_ext_por_ejecucion"),
         "propias": fila(len(propias), est["propia"], "propias_max_por_ejecucion")}
    n_var = sum(variantes.values())
    r["variantes"] = {**fila(n_var, 0, "variantes_max_por_ejecucion"), "por_lado": variantes,
                      "bytes": sum(n * est.get(f"variante_{lado}", est["variante_200"]) for lado, n in variantes.items())}
    r["bytes_total"] = sum(r[k]["bytes"] for k in ("caa", "ext", "propias", "variantes"))
    sitio = 0
    for dirpath, _, fs in os.walk(ruta("site")):
        sitio += sum(os.path.getsize(os.path.join(dirpath, f)) for f in fs if os.path.exists(os.path.join(dirpath, f)))
    r["sitio_bytes"] = sitio
    return r


def imprimir_seco(r: dict, cfg: dict) -> None:
    mb = lambda b: f"{b / 1e6:,.1f} MB"
    print("Portadas por copiar (sin red, no se escribe nada):")
    for k, nombre in (("caa", "Cover Art Archive"), ("ext", "revistas"), ("propias", "copias propias (base)"), ("variantes", "variantes pequeñas")):
        x = r[k]
        print(f"  {nombre:<24} {x['pendientes']:>6} pendientes · {x['por_ejecucion']:>6} por ejecución · {x['ejecuciones']:>3} ejecución(es) · ≈ {mb(x['bytes'])}")
    lim = float(((cfg.get("validacion") or {}).get("tamano_sitio") or {}).get("limite_mib", 1024)) * 1024 * 1024
    total = r["sitio_bytes"] + r["bytes_total"]
    print(f"  Se añadirían ≈ {mb(r['bytes_total'])}; site/ hoy {mb(r['sitio_bytes'])} → ≈ {mb(total)} ({total / lim * 100:.0f} % del límite de {lim / 1024 / 1024:.0f} MiB de Pages)")


def main() -> int:
    cfg = cargar_config()
    if "--seco" in sys.argv[1:]:                      # N9.308: solo contar, sin red ni escritura
        imprimir_seco(calcular_seco(json.load(open(ruta(cfg["rutas"]["discos"]), encoding="utf-8")), cfg, dt.date.today()), cfg)
        return 0
    pc = cfg.get("portadas") or {}
    hoy = dt.date.today()
    discos = json.load(open(ruta(cfg["rutas"]["discos"]), encoding="utf-8"))
    if not discos:                                     # N9.106-B4: sin discos, todas las copias parecerían sobrar
        raise SystemExit("Portadas: data/discos.json no tiene ningún disco; no se toca ninguna imagen")
    from .portadas_anio import RX_CAA as RX_ANIO, bajar_listas, navegador      # N9.503: las que ya están en el repositorio de su año no se copian aquí
    if (cfg.get("portadas_anio") or {}).get("repositorios"):
        print(f"Portadas en los repositorios de cada año: {bajar_listas(cfg, navegador(cfg))}")
    listas = json.load(open(ruta("data/portadas_anio.json"), encoding="utf-8")) if os.path.exists(ruta("data/portadas_anio.json")) else {}
    en_anio = {rg for x in listas.values() for rg in x}
    discos = [d for d in discos if not ((m := RX_ANIO.search(d.get("portada") or "")) and m[1] in en_anio)]
    os.makedirs(ruta(CARPETA), exist_ok=True)
    tope_kb = int(pc.get("max_kb_caa", 0) or 0)
    if tope_kb:
        antes, despues, n = reducir_existentes(ruta(CARPETA), tope_kb * 1000)
        print(f"Portadas CAA: {antes / 1e6:.1f} MB → {despues / 1e6:.1f} MB ({n} recomprimidas por pasar de {tope_kb} KB)")
    existentes = {f[:-4] for f in os.listdir(ruta(CARPETA)) if f.endswith(".jpg") and "@" not in f}
    p_sin = ruta("data/portadas_sin.json")
    sin = json.load(open(p_sin, encoding="utf-8")) if os.path.exists(p_sin) else {}
    registrar_guardado(p_sin, sin, indent=0, sort_keys=True)      # N9.536
    cola = pendientes(discos, existentes, sin, hoy, int(pc.get("reintento_dias", 60)))[: int(pc.get("max_por_ejecucion", 600))]
    print(f"Portadas: {len(existentes)} copiadas, {len(cola)} por copiar en esta ejecución")
    ua = (cfg.get("peticiones") or {}).get("user_agent") or "music-release-tracker/0.1 ( generic research client )"
    bajadas = 0
    retina = bool(pc.get("retina", False))
    tope = int(pc.get("max_kb_caa", 0) or 0) * 1000 or int(pc.get("caa_max_bytes", 100_000))
    for mbid in cola:
        url = f"https://coverartarchive.org/release-group/{mbid}/front-{500 if retina else 250}"
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=30)
            datos = r.read()
            if r.headers.get_content_type() not in ("image/jpeg", "image/png") or len(datos) < 500:
                raise ValueError("no es una imagen")
            try:
                if retina:
                    normal, grande = preparar_retina(datos, tope)
                else:
                    normal, grande = preparar_caa(datos, tope), None
            except Exception as e:                            # truncada, formato raro…: es de la imagen, no de la red
                raise Corrupta(str(e)) from e
            if grande:
                guardar_atomico(ruta(f"{CARPETA}/{mbid}@2x.jpg"), grande)
            guardar_atomico(ruta(f"{CARPETA}/{mbid}.jpg"), normal)
            bajadas += 1
            if bajadas % 50 == 0:
                guardar_sin(p_sin, sin)
        except urllib.error.HTTPError as e:
            if e.code in (404, 400):
                sin[mbid] = hoy.isoformat()
            elif e.code in (403, 429, 503):
                print(f"Cover Art Archive responde {e.code}: se para (se sigue en la próxima ejecución)")
                break
        except (urllib.error.URLError, TimeoutError):
            pass                                              # fallo de red pasajero: se reintenta en la próxima
        except Exception as e:
            if es_imagen_corrupta(e):
                sin[mbid] = hoy.isoformat()                   # imagen que llegó pero no se abre: no se repide cada ejecución
        time.sleep(float(pc.get("intervalo", 1.2)))
    guardar_sin(p_sin, sin)
    print(f"Portadas copiadas ahora: {bajadas}")
    print(f"Portadas de revistas copiadas ahora: {copiar_ext(discos, cfg, hoy)}")
    print(f"Portadas propias (webp) hechas ahora: {copiar_propias(discos, cfg, hoy)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
