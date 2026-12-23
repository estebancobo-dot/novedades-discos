"""Copias de portadas dentro de la propia web:  python -m scraper.portadas

Las de Cover Art Archive no se copian aquí: viven en un repositorio por año (scraper/portadas_anio.py, N9.503) y esta fase solo baja sus listas. Las de Deezer solo
se enlazan (sus condiciones prohíben guardarlas). Quedan las de revistas y Bandcamp: dos copias webp en site/img/p, <hash>.webp (tarjeta) y <hash>-200.webp
(miniatura). Lo que un sitio no tiene se apunta en data/portadas_propias_sin.json y no se pide más hasta pasados `reintento_dias`."""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import os
import re
import urllib.parse

from .config import cargar_config, ruta
from .ficheros import escribir
from .http import Bloqueado, EstadoHTTP, Prohibido
from .punto_control import registrar_guardado

CARPETA = "site/img/p"
CARPETA_EXT = "site/img/ext"          # copias jpg de antes del 22-dic: si están, la nueva sale de ellas sin pedir nada
SIN = "data/portadas_propias_sin.json"


def guardar_atomico(destino: str, datos: bytes) -> None:
    with escribir(destino, "wb") as f:
        f.write(datos)


def fuente_pequena(portada: str | None, deezer: dict | None) -> str | None:
    """La dirección remota de la portada pequeña que enseñaría la web sin copia propia (la que da nombre a la copia). Debe coincidir con _portadas() de scraper/web."""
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
    """N9.119: ruta de la variante de `lado` px de una copia propia: img/p/<hash>.webp → img/p/<hash>-<lado>.webp."""
    return f"{ruta_base[:-5]}-{int(lado)}.webp" if ruta_base and ruta_base.endswith(".webp") else None


def es_base(nombre: str) -> bool:
    """El nombre (sin extensión) de una copia base: el hash a secas, sin sufijo «-<lado>» de variante."""
    return "-" not in nombre


def url_de_descarga(fuente: str) -> str:
    """De dónde bajar la imagen: Bandcamp tiene una mayor (_16 = 700 px); reducir desde ahí sale más nítido."""
    return re.sub(r"^(https://f\d\.bcbits\.com/img/[a-z]?\d+)_\d+\.", r"\1_16.", fuente)


def a_webp(datos: bytes, lado: int, max_bytes: int, calidades=(78, 68, 58, 48, 40)) -> bytes:
    """Imagen reducida a `lado` px como máximo y guardada como webp de como mucho `max_bytes`: baja la calidad y, si aún pesa, el lado (un 15 % cada vez).
    ValueError si no se abre o si ni con el lado mínimo cabe (la portada se queda sin copia: la web usa la de siempre)."""
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(datos)).convert("RGB")
    except (OSError, SyntaxError, Image.DecompressionBombError) as e:      # el error de Pillow es un OSError: sin esto parecería un fallo de red (N9.502)
        raise ValueError(f"no se abre: {e}") from e
    while lado >= 120:
        base = im.copy()
        base.thumbnail((lado, lado))
        for q in calidades:
            out = io.BytesIO()
            base.save(out, "WEBP", quality=q, method=6)
            if out.tell() <= max_bytes:
                return out.getvalue()
        lado = int(lado * 0.85)
    raise ValueError(f"no cabe en {max_bytes} bytes")


def pendientes(discos: list[dict], existentes: set[str], sin: dict, hoy: dt.date, reintento_dias: int, no_copiar=()) -> list[tuple[str, str]]:
    """(dirección de la fuente, nombre) de las portadas que aún no tienen copia, las de los discos más recientes primero."""
    cola: dict[str, str] = {}
    for d in sorted(discos, key=lambda x: str(x.get("fecha") or ""), reverse=True):
        f = fuente_pequena(d.get("portada"), d.get("deezer"))
        host = urllib.parse.urlparse(f or "").netloc
        if not f or any(host == h or host.endswith("." + h) for h in no_copiar):
            continue
        n = nombre_propia(f)
        if n not in existentes and not (sin.get(n) and (hoy - dt.date.fromisoformat(sin[n])).days < reintento_dias):
            cola.setdefault(n, f)
    return [(f, n) for n, f in cola.items()]


def copiar(discos: list[dict], cfg: dict, nav, hoy: dt.date) -> int:
    """Copia lo que falte, de una en una y al ritmo de `nav` (robots.txt, espera por sitio, y ante un 403, 429 o 503 deja ese sitio). Reanudable."""
    pc, carpeta = cfg.get("portadas") or {}, ruta(CARPETA)
    os.makedirs(carpeta, exist_ok=True)
    sin = json.load(open(ruta(SIN), encoding="utf-8")) if os.path.exists(ruta(SIN)) else {}
    registrar_guardado(ruta(SIN), sin, indent=0, sort_keys=True)      # N9.536: si se para la fase, lo apuntado no se pierde
    existentes = {f[:-5] for f in os.listdir(carpeta) if f.endswith(".webp") and es_base(f[:-5])}
    cola = pendientes(discos, existentes, sin, hoy, int(pc.get("reintento_dias", 60)), pc.get("no_copiar") or [])
    print(f"Portadas de revistas y Bandcamp: {len(existentes)} copiadas, {len(cola)} por copiar", flush=True)
    hechas, parados = 0, set()
    for fuente, n in cola[: int(pc.get("max_por_ejecucion", 600))]:
        host, antigua = urllib.parse.urlparse(fuente).netloc, ruta(f"{CARPETA_EXT}/{hashlib.sha1(fuente.encode()).hexdigest()[:16]}.jpg")
        try:
            if os.path.exists(antigua):
                with open(antigua, "rb") as f:
                    datos = f.read()
            elif host in parados:
                continue
            else:
                r = nav.flujo(url_de_descarga(fuente))
                try:
                    datos = r.content
                finally:
                    r.close()
            base = a_webp(datos, int(pc.get("propia_lado", 400)), int(pc.get("propia_max_bytes", 24_000)))
            for lado in pc.get("propias_variantes") or []:          # N9.595: antes que la base, para que un corte no deje una portada sin su miniatura (la web la pedía y era un 404)
                guardar_atomico(os.path.join(carpeta, f"{n}-{lado}.webp"), miniatura(base, int(lado), pc))
            guardar_atomico(os.path.join(carpeta, f"{n}.webp"), base)
            hechas += 1
        except Prohibido:                                  # robots.txt lo veta
            sin[n] = hoy.isoformat()
        except Bloqueado as e:
            print(f"{e}: se para con ese sitio (se sigue en la próxima ejecución)")
            parados.add(host)
        except EstadoHTTP as e:
            if e.estado in (400, 404, 410):
                sin[n] = hoy.isoformat()
            elif e.estado == 503:
                parados.add(host)
        except ValueError:                                 # llegó, pero no es una imagen o no cabe
            sin[n] = hoy.isoformat()
        except OSError:                                    # fallo de red pasajero: en la próxima
            pass
    with escribir(ruta(SIN)) as f:
        json.dump(sin, f, indent=0, sort_keys=True)
    return hechas


def miniatura(base: bytes, lado: int, pc: dict) -> bytes:
    topes = {int(k): int(v) for k, v in (pc.get("propias_variante_max_bytes") or {}).items()}
    return a_webp(base, lado, topes.get(lado, 10_000))


def hacer_miniaturas(cfg: dict) -> int:
    """N9.119: la variante pequeña de las copias que no la tengan, para no servir 400 px a una miniatura de 56. Sale de la propia copia, sin red.
    También se llama al preparar la web (N9.595)."""
    pc, carpeta, hechas = cfg.get("portadas") or {}, ruta(CARPETA), 0
    ficheros = set(os.listdir(carpeta)) if os.path.isdir(carpeta) else set()
    for lado in pc.get("propias_variantes") or []:
        for f in sorted(f for f in ficheros if f.endswith(".webp") and es_base(f[:-5]) and f"{f[:-5]}-{lado}.webp" not in ficheros):
            try:
                with open(os.path.join(carpeta, f), "rb") as g:
                    guardar_atomico(os.path.join(carpeta, f"{f[:-5]}-{lado}.webp"), miniatura(g.read(), int(lado), pc))
                hechas += 1
            except ValueError as e:
                print(f"  {f}: sin miniatura ({e})")
    return hechas


def main() -> int:
    from .portadas_anio import RX_CAA, bajar_listas, navegador
    cfg = cargar_config()
    discos = json.load(open(ruta(cfg["rutas"]["discos"]), encoding="utf-8"))
    if not discos:                                     # N9.106-B4: sin discos no hay nada que decidir
        raise SystemExit("Portadas: data/discos.json no tiene ningún disco; no se toca ninguna imagen")
    nav = navegador(cfg)
    if (cfg.get("portadas_anio") or {}).get("repositorios"):
        print(f"Portadas en los repositorios de cada año: {bajar_listas(cfg, nav)}")
    discos = [d for d in discos if not RX_CAA.search(d.get("portada") or "")]
    print(f"Portadas copiadas ahora: {copiar(discos, cfg, nav, dt.date.today())}")
    print(f"Miniaturas hechas ahora: {hacer_miniaturas(cfg)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
