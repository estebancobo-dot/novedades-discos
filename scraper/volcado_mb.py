"""Prototipo (N9.85, A6/R5): índice local de los release-group del volcado JSON de MusicBrainz.

El volcado (`data.metabrainz.org/pub/musicbrainz/data/json-dumps/<fecha>/release-group.tar.xz`, ~1 GB) es de descarga
libre y trae una línea JSON por release-group. Aquí solo se lee (en streaming, sin guardar el descomprimido) y se indexa por
(título, artista) normalizados; el emparejado definitivo seguiría usando `MusicBrainz._elegir`. No se usa todavía en `recoger`:
la tarea precisa está en docs/arquitectura.md (N9.85). Se puede probar con un trozo: `curl -r 0-25000000 … -o parte.xz`."""
from __future__ import annotations

import json
import lzma
from collections import defaultdict
from collections.abc import Iterator

from .util import normalizar


def lineas_volcado(ruta: str, trozo: int = 1 << 20) -> Iterator[dict]:
    """Release-groups de un `release-group.tar.xz` (o de un trozo inicial de él: la última línea cortada se ignora)."""
    dec = lzma.LZMADecompressor()
    resto = b""
    with open(ruta, "rb") as f:
        while True:
            datos = f.read(trozo)
            if not datos:
                break
            try:
                bloque = dec.decompress(datos)
            except lzma.LZMAError:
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
                break


def nombre_credito(rg: dict) -> str:
    return "".join((a.get("name") or "") + (a.get("joinphrase") or "") for a in rg.get("artist-credit", []))


def indexar(rgs) -> dict[tuple[str, str], list[dict]]:
    """{(título normalizado, artista normalizado): [release-group…]} con solo lo que usa `MusicBrainz`."""
    idx: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rgs:
        idx[(normalizar(r.get("title")), normalizar(nombre_credito(r)))].append({
            "id": r["id"], "title": r.get("title"), "artist-credit": r.get("artist-credit", []),
            "primary-type": r.get("primary-type"), "secondary-types": r.get("secondary-types", []),
            "first-release-date": r.get("first-release-date")})
    return idx
