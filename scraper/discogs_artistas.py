"""Texto de presentación de los artistas sin Wikipedia, del volcado mensual de Discogs (N9.412; datos CC0, https://data.discogs.com).

Lo llama `scraper.volcado_mb` al hacer el índice de artistas (volcados.yml, una vez por volcado). El enlace es exacto: MusicBrainz dice qué número de
Discogs tiene cada artista. El fichero (~500 MB) se lee al vuelo, sin guardarlo, y solo queda el texto de los nuestros. Ajustes: data/volcados.yaml → discogs."""
from __future__ import annotations

import datetime as dt
import gzip
import html
import json
import re
from collections.abc import Iterator

import py3langid

from .artistas_ficha import _recortar as recortar
from .ficheros import escribir

RX_NUMERO = re.compile(r"discogs\.com/(?:[a-z]{2}/)?artist/(\d+)")
RX_LISTAS = re.compile(r"(?im)^[ \t]*(?:\[[bui]\])*[ \t]*(?:[\w&' -]{0,30}\b)?(?:members?|line-?ups?|personnel|musicians|styles?|genres?|websites?|years active|"
                       r"discography|contacts?|links?|labels?|real name|management|booking)\b[^\n.]{0,30}(?::|\[/[bu]\]|$)")
RX_REFERENCIA = re.compile(r"\[[almrg]\d+\]|\[|\]|https?://|www\.")


def limpiar(perfil: str, minimo: int = 80) -> str:
    """El texto corrido, sin marcas de Discogs ni listas de miembros. Una frase con una referencia sin nombre («[a4607188]») se quita entera.
    Vacío si queda corto o no está en inglés (la web enseña las biografías en inglés)."""
    t = html.unescape(perfil or "").replace("\r", "")
    corte = RX_LISTAS.search(t)
    t = t[:corte.start()] if corte else t
    t = re.sub(r"(?is)\[url=[^\]]*\](.*?)\[/url\]", r"\1", t)
    t = re.sub(r"(?i)\[/?[bui]\]", "", t)
    t = re.sub(r"(?i)\[[al]=([^\]]+?)(?: \(\d+\))?\]", r"\1", t)
    frases = re.split(r"(?<=[.!?])\s+(?=[\"'“‘(]?[A-Z0-9])|\n+", t)
    t = " ".join(f.strip() for f in frases if f.strip() and not RX_REFERENCIA.search(f))
    return t if len(t) >= minimo and re.search(r"[.!?]", t) and py3langid.classify(t)[0] == "en" else ""


def perfiles(trozos: Iterator[bytes], numeros: set[str]) -> Iterator[tuple[str, str]]:
    """(número, texto en bruto) de los artistas pedidos. Lee por trozos: el fichero entero son varios GB."""
    resto = b""
    for trozo in trozos:
        *bloques, resto = (resto + trozo).split(b"</artist>")
        for b in bloques:
            m = re.search(rb"<id>(\d+)</id>", b)
            p = re.search(rb"(?s)<profile>(.*?)</profile>", b) if m and m[1].decode() in numeros else None
            if p:
                yield m[1].decode(), p[1].decode("utf-8", "replace")


def ultimo(nav, base: str, hoy: dt.date | None = None) -> str | None:
    """Dirección del último `discogs_AAAAMMDD_artists.xml.gz` (en enero puede ser todavía el del año anterior)."""
    anio = (hoy or dt.date.today()).year
    for a in (anio, anio - 1):
        n = re.findall(rf"discogs_{a}\d{{4}}_artists\.xml\.gz", nav.get(f"{base}?prefix=data/{a}/", usar_cache=False, guardar=False).texto)
        if n:
            return f"{base}?download=data%2F{a}%2F{max(n)}"
    return None


def completar(nav, cfg: dict, indice: str) -> int:
    """Añade al índice de artistas una fila `perfiles` por artista con texto. Devuelve cuántos."""
    numeros: dict[str, str] = {}
    with gzip.open(indice, "rt", encoding="utf-8") as f:
        lineas = f.readlines()
    for l in lineas:
        d = json.loads(l) if '"discogs"' in l else {}
        for r in d.get("relations") or []:
            m = RX_NUMERO.search((r.get("url") or {}).get("resource") or "") if r.get("type") == "discogs" else None
            if m and d.get("t") == "artistas":
                numeros.setdefault(m[1], d["id"])
    url = ultimo(nav, cfg["base"]) if numeros else None
    if not url:
        return 0
    r = nav.flujo(url)
    try:
        with gzip.GzipFile(fileobj=r.raw) as gz:
            textos = [(n, t) for n, p in perfiles(iter(lambda: gz.read(1 << 22), b""), set(numeros)) if (t := limpiar(p, int(cfg["minimo_letras"])))]
    finally:
        r.close()
    filas = [json.dumps({"t": "perfiles", "id": numeros[n], "texto": recortar(t, int(cfg["letras"])), "url": f"https://www.discogs.com/artist/{n}"}, ensure_ascii=False) + "\n" for n, t in textos]
    with escribir(indice, "wb") as f:                         # la última línea es el cierre: sin ella el índice se da por cortado
        f.write(gzip.compress("".join([*lineas[:-1], *filas, lineas[-1]]).encode(), 6))
    return len(filas)


def main() -> int:
    """¿Contesta hoy la web de descargas de Discogs? Dice cuál es el último fichero o qué ha respondido (N9.660; para la revisión de data/apagado.yaml)."""
    from .config import RAIZ, cargar_config, cargar_yaml
    from .http import Bloqueado, Navegador, Prohibido
    try:
        print(f"Discogs contesta. Último fichero: {ultimo(Navegador(cargar_config(), RAIZ), cargar_yaml('data/volcados.yaml')['discogs']['base'])}")
    except (Bloqueado, Prohibido, ConnectionError) as e:
        print(f"!! Discogs: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
