"""Piezas comunes de la web: URL_WEB, claves de archivo, carpetas generadas de forma atómica, avisos de entradas y ficha (trozos)."""
from __future__ import annotations

import json
import os
import sys
import shutil
import unicodedata
import re

from ..config import ruta

URL_WEB = os.environ.get("URL_WEB", "")


TROZOS_FICHA = 32      # N3.2: los detalles de cada mes se reparten en 32 archivos pequeños (site/data/fichas/AAAA-MM-NN.json): abrir un disco baja ~10 KB, no 0,3 MB


def trozo_ficha(id_: str) -> int:
    """FNV-1a de 32 bits sobre las unidades UTF-16 del id; debe coincidir con trozoFicha() de site/app.js."""
    h = 0x811C9DC5
    datos = id_.encode("utf-16-le")
    for i in range(0, len(datos), 2):
        h ^= datos[i] | (datos[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h % TROZOS_FICHA


# Campos que solo usa la ficha: van en site/data/fichas/AAAA-MM-NN.json, no en el índice.
CAMPOS_FICHA = ("confianza", "confianza_n", "portada_grande", "pistas", "idioma", "deezer_id", "dicen", "resenas", "fuentes", "enlaces", "etiquetas",
                "canciones", "oyentes", "puesto_anio", "creditos", "portada_alt")          # N9.103-6.5: el respaldo de la portada ya no va en el índice (−8 %): la web lo pide solo si la portada falla


# Datos opcionales del artista que añade otro agente (artistas.py): si están se llevan al fichero del artista, si no no pasa nada
CAMPOS_ARTISTA_OPCIONALES = ("fin", "genero", "miembros", "colaboraciones", "bio")


# D.3.4: con `_ATOMICO` (lo activa main) cada carpeta generada se escribe en site/.nuevo/ y se cambia por la anterior al terminar todo:
# si la generación se corta a mitad, fichas/, anio/, artistas/, a/ y d/ anteriores siguen intactos.
_ATOMICO = False


_PENDIENTES: list[tuple[str, str]] = []


def _carpeta_nueva(base: str, rel: str) -> str:
    destino = os.path.join(base, rel)
    if _ATOMICO:
        tmp = os.path.join(base, ".nuevo", rel.replace("/", "__"))
        if os.path.isdir(tmp):
            shutil.rmtree(tmp)
        os.makedirs(tmp)
        _PENDIENTES.append((tmp, destino))
        return tmp
    if os.path.isdir(destino):
        shutil.rmtree(destino)
    os.makedirs(destino)
    return destino


def _intercambiar_carpetas(base: str) -> None:
    for tmp, destino in _PENDIENTES:
        if os.path.isdir(destino):
            shutil.rmtree(destino)
        os.replace(tmp, destino)
    _PENDIENTES.clear()
    shutil.rmtree(os.path.join(base, ".nuevo"), ignore_errors=True)


def clave_archivo(nombre: str | None) -> str:
    """Nombre del archivo de un artista (site/data/artistas/<clave>.json). Debe coincidir con claveArtista() de
    site/app.js: sin acentos, en minúsculas y con guiones."""
    s = unicodedata.normalize("NFD", nombre or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    k = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return k or clave_respaldo(nombre)


def clave_respaldo(nombre: str | None) -> str:
    """Clave de los nombres sin letras latinas (japonés, cirílico, árabe…: antes quedaban en «» y sin página). «u-» y dos
    sumas (FNV-1a y djb2, 32 bits) del nombre en NFC y minúsculas, sobre sus unidades UTF-16: debe coincidir con claveRespaldo() de site/app.js."""
    t = unicodedata.normalize("NFC", nombre or "").strip().lower()
    if not t:
        return ""
    import struct
    u = struct.unpack(f"<{len(t.encode('utf-16-le')) // 2}H", t.encode("utf-16-le"))
    a, b = 0x811C9DC5, 5381
    for c in u:
        a = ((a ^ c) * 0x01000193) & 0xFFFFFFFF
        b = (b * 33 + c) & 0xFFFFFFFF
    return f"u-{a:08x}{b:08x}"


def marcar_modo(base: str, modo: str, **extra) -> None:
    """site/data/generado.json: qué se generó la última vez («completa» o «previa»). La validación en vivo lo lee para comprobar solo lo que ese
    modo genera (la previa no escribe las páginas de disco: no tiene sentido decir que «faltan»)."""
    os.makedirs(os.path.join(base, "data"), exist_ok=True)
    with open(os.path.join(base, "data/generado.json"), "w", encoding="utf-8") as f:
        json.dump({"modo": modo, **extra}, f, ensure_ascii=False)


def exigir_entradas(rutas: list[str], permitir: bool) -> None:
    """D.3.6: avisos en lugar de silencio. Sin artistas.json, popularidad.json o fama_artistas.json la web saldría sin origen, sin oyentes y sin
    fama (y se publicaría igual): falla con un mensaje claro. `--permitir-ausentes` (pruebas con datos mínimos) lo deja en aviso."""
    faltan = [r for r in rutas if not os.path.exists(r)]
    if not faltan:
        return
    msg = "Faltan datos de entrada de la web: " + ", ".join(os.path.relpath(r, ruta("")) for r in faltan)
    if permitir:
        print("AVISO: " + msg, file=sys.stderr)
        return
    raise SystemExit(msg + " (¿falta superponer la rama datos? python -m scraper.ramas superponer)")


def _norm_artista(x: str | None) -> str:
    """Igual que norm() de site/app.js: sin acentos y en minúsculas."""
    return "".join(c for c in unicodedata.normalize("NFD", x or "") if not unicodedata.combining(c)).lower()


def _absoluta(u: str | None) -> str | None:
    """N9.103-6.1: og:image y las imágenes del RSS necesitan la dirección completa: una copia propia (img/…) lleva delante la de la web; sin ella (carpeta de prueba) no se usa."""
    if not u:
        return None
    if m := re.search(r"/([0-9a-f-]{36})-\d+\.avif$", u):       # N9.503: WhatsApp y los lectores de RSS no abren AVIF: el jpg del original
        return f"https://coverartarchive.org/release-group/{m[1]}/front-500"
    if re.match(r"https?://", u):
        return u
    return URL_WEB + u if URL_WEB else None
