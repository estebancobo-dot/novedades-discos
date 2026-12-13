"""Prototipo (N9.85, A6/R5): índice local de los release-group del volcado JSON de MusicBrainz.

El volcado (`data.metabrainz.org/pub/musicbrainz/data/json-dumps/<fecha>/release-group.tar.xz`, ~1 GB) es de descarga
libre y trae una línea JSON por release-group. Aquí solo se lee (en streaming, sin guardar el descomprimido) y se indexa por
(título, artista) normalizados; el emparejado definitivo seguiría usando `MusicBrainz._elegir`. No se usa todavía en `recoger`:
la tarea precisa está en docs/arquitectura.md (N9.85). Se puede probar con un trozo: `curl -r 0-25000000 … -o parte.xz`."""
from __future__ import annotations

import gzip
import gzip
import json
import lzma
import os
import sys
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


# ---------------------------------------------------------------- índice reducido (A6/R5): guardar, cargar y emparejar
def guardar_indice(idx: dict, ruta: str) -> int:
    """Escribe el índice reducido como JSONL.gz (una línea por release-group; solo lo que usa `MusicBrainz._elegir`), de forma atómica."""
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    tmp = ruta + ".tmp"
    n = 0
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        for filas in idx.values():
            for r in filas:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
                n += 1
    os.replace(tmp, ruta)
    return n


def cargar_indice(ruta: str) -> dict[tuple[str, str], list[dict]]:
    with gzip.open(ruta, "rt", encoding="utf-8") as f:
        return indexar(json.loads(linea) for linea in f if linea.strip())


def buscar_local(idx: dict, artista: str, titulo: str, elegir) -> dict | None:
    """Empareja un (artista, título) con el índice local sin llamar a la API: candidatos con título y artista normalizados exactos y
    `elegir` (el `MusicBrainz._elegir` de siempre, para que la regla de decisión sea la misma). Devuelve el mismo diccionario que
    `MusicBrainz._buscar`, o None si no hay pareja exacta (entonces se llama a la API: el índice nunca da un «no encontrado»)."""
    grupos = idx.get((normalizar(titulo), normalizar(artista)), [])
    if not grupos:
        return None
    mejor, puntos = elegir(grupos, artista, titulo)
    if not mejor:
        return None
    return {"rg": mejor["id"], "titulo": mejor.get("title"), "artista": nombre_credito(mejor),
            "artistas_id": [a["artist"]["id"] for a in mejor.get("artist-credit", []) if a.get("artist")],
            "tipo": mejor.get("primary-type"), "tipos_secundarios": mejor.get("secondary-types", []),
            "primera_fecha": mejor.get("first-release-date"), "puntuacion": round(puntos, 3)}


def main(args: list[str]) -> int:
    """reducir <release-group.tar.xz> <indice.jsonl.gz>   ·   medir <indice.jsonl.gz> <data/cache/musicbrainz.json>
    (medir: de las parejas ya conocidas por la API, cuántas da el índice y con el mismo MBID; no llama a la red)."""
    if len(args) == 3 and args[0] == "reducir":
        print(f"{guardar_indice(indexar(lineas_volcado(args[1])), args[2])} release-groups guardados en {args[2]}")
        return 0
    if len(args) == 3 and args[0] == "medir":
        from .musicbrainz import MusicBrainz
        idx, cache = cargar_indice(args[1]), json.load(open(args[2], encoding="utf-8"))
        mb = MusicBrainz.__new__(MusicBrainz)
        mb.umbral = 0.86
        conocidos = [(k, v) for k, v in cache.items() if k.startswith("rg:") and v.get("rg")]
        iguales = sin_pareja = 0
        for k, v in conocidos:
            a, t = k[3:].split("|", 1)
            r = buscar_local(idx, a, t, mb._elegir)
            sin_pareja += r is None
            iguales += bool(r and r["rg"] == v["rg"])
        n = len(conocidos) or 1
        print(f"{len(conocidos)} conocidos · en local {n - sin_pareja} ({100 * (n - sin_pareja) / n:.1f} %) · mismo MBID {iguales} ({100 * iguales / max(n - sin_pareja, 1):.1f} % de los resueltos)")
        return 0
    print(main.__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))


class Indice:
    """Índice local para `MusicBrainz.buscar` (N9.81-H): solo aciertos exactos por (título, artista) normalizados; la similitud la
    decide después `MusicBrainz._elegir`, igual que con la API. Se guarda como JSON comprimido (una lista de release-group)."""

    def __init__(self, idx: dict[tuple[str, str], list[dict]] | None = None):
        self.idx = idx or {}

    def __len__(self) -> int:
        return sum(len(v) for v in self.idx.values())

    def candidatos(self, artista: str, titulo: str) -> list[dict]:
        return self.idx.get((normalizar(titulo), normalizar(artista)), [])

    def guardar(self, ruta: str) -> None:
        with gzip.open(ruta, "wt", encoding="utf-8") as f:
            json.dump([r for v in self.idx.values() for r in v], f, ensure_ascii=False)

    @classmethod
    def cargar(cls, ruta: str) -> "Indice":
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            return cls(indexar({"id": r["id"], "title": r.get("title"), "artist-credit": r.get("artist-credit", []),
                                "primary-type": r.get("primary-type"), "secondary-types": r.get("secondary-types", []),
                                "first-release-date": r.get("first-release-date")} for r in json.load(f)))


def construir(volcado: str, salida: str, desde_anio: int = 2025) -> int:
    """`python -m scraper.volcado_mb volcado.tar.xz indice.json.gz [año]`: indexa los release-group con primera fecha ≥ año."""
    rgs = (r for r in lineas_volcado(volcado) if (r.get("first-release-date") or "")[:4].isdigit()
           and int(r["first-release-date"][:4]) >= desde_anio)
    ind = Indice(indexar(rgs))
    ind.guardar(salida)
    return len(ind)


if __name__ == "__main__":
    import sys
    print(construir(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2025), "release-groups indexados")
