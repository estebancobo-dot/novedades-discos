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
import time
import urllib.error
import urllib.parse
import urllib.request

from .config import cargar_config, ruta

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
    cola = pendientes_ext(discos, existentes, sin, hoy, int(pc.get("reintento_dias", 60)))[: int(pc.get("max_ext_por_ejecucion", 400))]
    print(f"Portadas de revistas: {len(existentes)} copiadas, {len(cola)} por copiar")
    ua = (cfg.get("peticiones") or {}).get("user_agent") or "music-release-tracker/0.1 ( generic research client )"
    bajadas = 0
    parados: set[str] = set()                                 # sitios que han bloqueado: no se les pide más en esta ejecución
    for u in cola:
        host = urllib.parse.urlparse(u).netloc
        if host in parados:
            continue
        n = nombre_ext(u)
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=30)
            datos = reducir(r.read(8_000_000))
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


def main() -> int:
    cfg = cargar_config()
    pc = cfg.get("portadas") or {}
    hoy = dt.date.today()
    discos = json.load(open(ruta(cfg["rutas"]["discos"]), encoding="utf-8"))
    os.makedirs(ruta(CARPETA), exist_ok=True)
    tope_kb = int(pc.get("max_kb_caa", 0) or 0)
    if tope_kb:
        antes, despues, n = reducir_existentes(ruta(CARPETA), tope_kb * 1000)
        print(f"Portadas CAA: {antes / 1e6:.1f} MB → {despues / 1e6:.1f} MB ({n} recomprimidas por pasar de {tope_kb} KB)")
    existentes = {f[:-4] for f in os.listdir(ruta(CARPETA)) if f.endswith(".jpg") and "@" not in f}
    p_sin = ruta("data/portadas_sin.json")
    sin = json.load(open(p_sin, encoding="utf-8")) if os.path.exists(p_sin) else {}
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
