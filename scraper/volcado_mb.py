"""Índice local de MusicBrainz (N9.85, N9.81-H): lo construye `volcados.yml` cada semana con `descargar`, y lo usan `recoger`
y los radares para no preguntar por la API lo que ya viene en el volcado.

El volcado (`data.metabrainz.org/pub/musicbrainz/data/json-dumps/<fecha>/release-group.tar.xz`, ~1 GB) es de descarga libre y trae una línea
JSON por release-group. Se lee en streaming, sin guardar el descomprimido, y se indexa por (título, artista) normalizados; quien decide
si la pareja vale es `MusicBrainz._elegir`, igual que con la API. Los artistas van aparte: scraper/volcado_artistas.py."""
from __future__ import annotations

import gzip
import json
import lzma
import datetime as dt
import os
import sys
from collections import defaultdict
from collections.abc import Iterator

from .util import normalizar


BASE = "https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/"


def lineas_flujo(f, trozo: int = 1 << 20, exigir_fin: bool = False) -> Iterator[dict]:
    """Release-groups de un `release-group.tar.xz` leído de cualquier objeto con `.read(n)` (un fichero o la respuesta de `Navegador.flujo().raw`).
    La última línea cortada de un trozo inicial se ignora; con `exigir_fin` un flujo que acaba antes del final del xz es un error (descarga cortada)."""
    dec = lzma.LZMADecompressor()
    resto = b""
    fin = False
    while True:
        datos = f.read(trozo)
        if not datos:
            break
        try:
            bloque = dec.decompress(datos)
        except lzma.LZMAError:
            if exigir_fin:
                raise
            break
        resto += bloque
        *completas, resto = resto.split(b"\n")
        for linea in completas:
            i = linea.find(b"{")           # la primera línea lleva la cabecera del tar delante
            if i >= 0:
                try:
                    yield json.loads(linea[i:])
                except ValueError:
                    continue
        if dec.eof:
            fin = True
            break
    if exigir_fin and not fin:
        raise ConnectionError("el volcado se cortó antes de terminar (flujo xz incompleto)")


def lineas_volcado(ruta: str, trozo: int = 1 << 20) -> Iterator[dict]:
    """Release-groups de un `release-group.tar.xz` (o de un trozo inicial de él: la última línea cortada se ignora)."""
    with open(ruta, "rb") as f:
        yield from lineas_flujo(f, trozo)


def nombre_credito(rg: dict) -> str:
    return "".join((a.get("name") or "") + (a.get("joinphrase") or "") for a in rg.get("artist-credit", []))


FORMATO_INDICE = 2      # N9.310: 2 = con etiquetas (`tags`), géneros (`genres`) y país/géneros del artista en el crédito


def _nombres(lista) -> list[str]:
    """['rock', {'name': 'rock', 'count': 3}] → ['rock']: solo los nombres (las cuentas no se usan y el índice pesaría el doble)."""
    return [x["name"] if isinstance(x, dict) else x for x in (lista or []) if (x.get("name") if isinstance(x, dict) else x)]


def _credito_corto(rg: dict) -> list[dict]:
    """El crédito sin lo que no se usa (alias, fechas del artista…): nombre, unión e id (lo que leen `_elegir` y `buscar_local`) y,
    si el volcado los trae (N9.310), el país y los géneros del artista."""
    res = []
    for a in rg.get("artist-credit", []):
        art = a.get("artist") or {}
        corto = {"id": art.get("id")}
        if art.get("country"):
            corto["country"] = art["country"]
        if _nombres(art.get("genres")):
            corto["genres"] = _nombres(art.get("genres"))
        res.append({"name": a.get("name"), "joinphrase": a.get("joinphrase"), "artist": corto})
    return res


def _fila(rg: dict) -> dict:
    """La fila reducida de un release-group (la misma en `indexar`, `escribir_reducido` y `Indice.cargar`)."""
    fila = {"id": rg["id"], "title": rg.get("title"), "artist-credit": _credito_corto(rg), "primary-type": rg.get("primary-type"),
            "secondary-types": rg.get("secondary-types", []), "first-release-date": rg.get("first-release-date")}
    if _nombres(rg.get("tags")):
        fila["tags"] = _nombres(rg.get("tags"))          # N9.310: lo que usa el radar (`etiquetas_disco`) sin llamar a la API
    if _nombres(rg.get("genres")):
        fila["genres"] = _nombres(rg.get("genres"))
    return fila


def indexar(rgs) -> dict[tuple[str, str], list[dict]]:
    """{(título normalizado, artista normalizado): [release-group…]} con solo lo que usa `MusicBrainz`."""
    idx: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rgs:
        idx[(normalizar(r.get("title")), normalizar(nombre_credito(r)))].append(_fila(r))
    return idx


# ---------------------------------------------------------------- descarga en streaming y construcción del índice (workflow volcados.yml)
def _cfg() -> dict:
    from .config import cargar_config
    c = cargar_config()
    return {"volcados": c.get("volcados") or {}, "ruta": (c.get("rutas") or {}).get("indice_volcado_mb", "data/cache/volcado_mb.jsonl.gz"), "config": c}


def pasa_filtro(rg: dict, desde_anio: int, tipos: set[str]) -> bool:
    """Álbumes/EP de `desde_anio` en adelante (o sin fecha: puede ser un disco anunciado). Singles, directos aparte, etc. fuera por tipo."""
    if tipos and (rg.get("primary-type") or "") not in tipos:
        return False
    f = (rg.get("first-release-date") or "")[:4]
    return not f.isdigit() or int(f) >= desde_anio


def escribir_reducido(rgs, ruta_salida: str, desde_anio: int = 0, tipos: set[str] | None = None) -> tuple[int, int]:
    """Escribe el índice reducido SIN guardarlo entero en memoria (el volcado completo tiene millones de filas): una línea por
    release-group que pasa el filtro (se lee con `Indice.cargar`). Atómico. Devuelve (leídos, guardados)."""
    os.makedirs(os.path.dirname(ruta_salida) or ".", exist_ok=True)
    tmp = ruta_salida + ".tmp"
    leidos = guardados = 0
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as f:
        for r in rgs:
            leidos += 1
            if not r.get("id") or not pasa_filtro(r, desde_anio, tipos or set()):
                continue
            f.write(json.dumps(_fila(r), ensure_ascii=False, separators=(",", ":")) + "\n")
            guardados += 1
    os.replace(tmp, ruta_salida)
    return leidos, guardados


def ultimo_volcado(nav) -> str:
    return nav.get(BASE + "LATEST", usar_cache=False).texto.strip()


def descargar(forzar: bool = False) -> int:
    """Baja el último `release-group.tar.xz`, construye el índice y deja `<índice>.meta.json` con el volcado usado.
    No sustituye un índice bueno por uno cortado: si la descarga se corta o salen menos filas que `volcados.minimo_guardados`, falla."""
    from .config import RAIZ, ruta
    from .http import Navegador, guardar_json
    c = _cfg()
    v = c["volcados"]
    destino = ruta(c["ruta"])
    nav = Navegador(c["config"], RAIZ)
    ultimo = ultimo_volcado(nav)
    meta_p = destino + ".meta.json"
    if not forzar and os.path.exists(destino) and os.path.exists(meta_p):
        try:
            if json.load(open(meta_p, encoding="utf-8")).get("volcado") == ultimo:
                print(f"El índice ya es del volcado {ultimo}: nada que hacer.", flush=True)
                return 0
        except (ValueError, OSError):
            pass
    desde_anio = int(v.get("desde_anio", 2023))
    tipos = set(v.get("tipos") or ["Album", "EP"])
    url = f"{BASE}{ultimo}/{v.get('fichero', 'release-group.tar.xz')}"
    print(f"Descargando {url} (streaming; índice: {desde_anio}+ · {sorted(tipos)})", flush=True)
    r = nav.flujo(url)
    try:
        leidos, guardados = escribir_reducido(lineas_flujo(r.raw, exigir_fin=True), destino + ".nuevo", desde_anio, tipos)
    finally:
        r.close()
    minimo = int(v.get("minimo_guardados", 100000))
    if guardados < minimo:
        os.remove(destino + ".nuevo")
        print(f"!! Solo {guardados} release-groups guardados (mínimo {minimo}): no se sustituye el índice.", flush=True)
        return 1
    os.replace(destino + ".nuevo", destino)
    guardar_json(meta_p, {"volcado": ultimo, "formato": FORMATO_INDICE, "fecha": dt.date.today().isoformat(), "leidos": leidos, "guardados": guardados,
                          "desde_anio": desde_anio, "tipos": sorted(tipos), "bytes": os.path.getsize(destino)}, ensure_ascii=False, indent=1)
    print(f"Índice listo: {guardados} de {leidos} release-groups ({os.path.getsize(destino) / 1e6:.0f} MB) · volcado {ultimo}", flush=True)
    return 0


def main(args: list[str]) -> int:
    """descargar [--forzar]   ·   ultimo"""
    if args and args[0] == "descargar":
        return descargar("--forzar" in args)
    if args and args[0] == "ultimo":
        from .config import RAIZ
        from .http import Navegador
        print(ultimo_volcado(Navegador(_cfg()["config"], RAIZ)))
        return 0
    print(main.__doc__)
    return 2



class Indice:
    """Índice local para `MusicBrainz.buscar` (N9.81-H): solo aciertos exactos por (título, artista) normalizados; la similitud la
    decide después `MusicBrainz._elegir`, igual que con la API."""

    def __init__(self, idx: dict[tuple[str, str], list[dict]] | None = None):
        self.idx = idx or {}
        self.formato = FORMATO_INDICE        # N9.310: 1 = índice antiguo (sin etiquetas); se fija al cargar
        self.version: str | None = None      # N9.102-P3: identifica el volcado (tamaño-fecha del fichero); «no encontrado» vale hasta que cambie

    def __len__(self) -> int:
        return sum(len(v) for v in self.idx.values())

    def por_id(self, gid: str) -> dict | None:
        """N9.311: el release-group por su id (el índice se recorre una vez para armar el diccionario)."""
        if not hasattr(self, "_ids"):
            self._ids = {r["id"]: r for v in self.idx.values() for r in v}
        return self._ids.get(gid)

    def candidatos(self, artista: str, titulo: str) -> list[dict]:
        return self.idx.get((normalizar(titulo), normalizar(artista)), [])

    @classmethod
    def cargar(cls, ruta: str) -> "Indice":
        """Lee el índice que construye `volcados.yml` (`escribir_reducido`: una línea JSON por release-group)."""
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            ind = cls(indexar(json.loads(linea) for linea in f if linea.strip()))
        # N9.310: el índice dice solo si es del formato con etiquetas (el antiguo no traía `tags` ni `genres` en ninguna fila)
        ind.formato = FORMATO_INDICE if any("tags" in r or "genres" in r for v in ind.idx.values() for r in v) else 1
        st = os.stat(ruta)
        ind.version = f"{st.st_size}-{int(st.st_mtime)}"
        return ind


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
