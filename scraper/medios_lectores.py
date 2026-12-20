"""N9.103-3.9: lectores de medios grandes (Pitchfork, Consequence). Solo se leen las URL que robots.txt permite y el ritmo lo
pone `Navegador` (intervalo por web + Crawl-delay); aquí no hay esperas ni red propias: todo entra por `nav.get`.
Qué medios se leen y cómo: data/medios.yaml → lectores_pendientes. Las funciones `parsear_*` son puras (texto → datos) y se prueban con fixtures.
Salida de una ficha: {medio, nota («8/10» o letra), frase, url, fecha, autor, artista, album}, compatible con `resenas.fusionar_resenas`."""
from __future__ import annotations

import json
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from .http import Bloqueado, Prohibido
from .resenas import cargar_medios, nota_10


def _json_ld(html: str) -> list[dict]:
    out = []
    for s in BeautifulSoup(html, "lxml").select('script[type="application/ld+json"]'):
        try:
            v = json.loads(s.string or s.get_text())
        except ValueError:
            continue
        out.extend(x for x in (v if isinstance(v, list) else [v]) if isinstance(x, dict))
    return out


def _limpio(t) -> str:
    return re.sub(r"\s+", " ", str(t or "")).strip()


def _cortar(t: str, n: int) -> str:
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def url_permitida_medio(medio: str, url: str, cfg: dict | None = None) -> bool:
    """Veto propio, antes de robots.txt: nunca una URL con «?» ni de búsqueda/feed vetados en la tabla (`urls_vetadas`)."""
    cfg = cfg or (cargar_medios().get("lectores_pendientes") or {})
    u = urlparse(url)
    if u.query:
        return False
    return not any(re.search(p, u.path) for p in (cfg.get(medio) or {}).get("urls_vetadas") or [])


# ---------------------------------------------------------------- Pitchfork
def parsear_feed_pitchfork(xml: str) -> list[dict]:
    """Feed /feed/feed-album-reviews/rss → [{url, album, fecha, autor, frase}] (lo reciente; la nota está solo en la ficha)."""
    out = []
    for it in BeautifulSoup(xml, "xml").find_all("item"):
        url = _limpio(it.find("link").get_text()) if it.find("link") else ""
        if "/reviews/albums/" not in url:
            continue
        g = lambda n: _limpio(it.find(n).get_text()) if it.find(n) else ""
        out.append({"url": url, "album": g("title"), "fecha": g("pubDate"), "autor": g("dc:creator") or g("creator"),
                    "frase": g("description")})
    return out


def parsear_ficha_pitchfork(html: str, url: str | None = None, frase_max: int = 300) -> dict | None:
    """Ficha de una reseña → reseña o None si no hay nota (reseñas sin nota, p. ej. reediciones sin puntuar, no se inventan).
    La nota sale del estado incrustado (`musicRating.score`, 0-10); artista y álbum de «Artista: Álbum» en el JSON-LD."""
    ld = next((x for x in _json_ld(html) if x.get("@type") == "Review"), None)
    m = re.search(r'"musicRating"\s*:\s*\{[^{}]*?"score"\s*:\s*(\d+(?:\.\d+)?)', html)
    if not ld or not m:
        return None
    nota = float(m.group(1))
    if not 0 <= nota <= 10:
        return None
    nombre = _limpio((ld.get("itemReviewed") or {}).get("name"))
    artista, _, album = nombre.partition(": ")
    if not album:
        artista, album = "", nombre
    autor = ld.get("author")
    autor = (autor[0] if isinstance(autor, list) and autor else autor) or {}
    return {"medio": "Pitchfork", "nota": f"{nota:g}/10", "frase": _cortar(_limpio(ld.get("description")), frase_max),
            "url": url or ld.get("url"), "fecha": _limpio(ld.get("datePublished"))[:10] or None,
            "autor": _limpio(autor.get("name") if isinstance(autor, dict) else autor) or None, "artista": artista, "album": album}


# ---------------------------------------------------------------- Consequence
def parsear_sitemap(xml: str) -> list[str]:
    """Sitemap (índice o de páginas) → lista de <loc>. Sirve para cualquier medio."""
    return [_limpio(l.get_text()) for l in BeautifulSoup(xml, "xml").find_all("loc") if _limpio(l.get_text())]


def parsear_ficha_consequence(html: str, url: str | None = None, frase_max: int = 300) -> dict | None:
    """Reseña de Consequence → reseña o None. La nota es una letra (A+…F) en `reviewRating.ratingValue` del JSON-LD
    (schema.org Review); si no hay una letra que `nota_10` entienda, no hay reseña con nota (no se inventa)."""
    for ld in _json_ld(html):
        if ld.get("@type") != "Review":
            continue
        valor = _limpio((ld.get("reviewRating") or {}).get("ratingValue"))
        if nota_10(valor) is None:
            continue
        item = ld.get("itemReviewed") or {}
        autor = ld.get("author")
        autor = (autor[0] if isinstance(autor, list) and autor else autor) or {}
        nombre = _limpio(item.get("name"))
        artista = _limpio((item.get("byArtist") or {}).get("name")) if isinstance(item.get("byArtist"), dict) else ""
        return {"medio": "Consequence", "nota": valor.upper(), "frase": _cortar(_limpio(ld.get("description")), frase_max),
                "url": url or ld.get("url"), "fecha": _limpio(ld.get("datePublished"))[:10] or None,
                "autor": _limpio(autor.get("name") if isinstance(autor, dict) else autor) or None,
                "artista": artista, "album": nombre}
    return None


# ---------------------------------------------------------------- lectura con red (solo a través de Navegador)
PARSERS = {"pitchfork": parsear_ficha_pitchfork, "consequence": parsear_ficha_consequence}


def leer_ficha(nav, medio: str, url: str) -> dict | None:
    """Una ficha → reseña o None (decisión distinta de «leer», URL vetada, bloqueo, robots, error o sin nota). Nunca insiste."""
    cfg = cargar_medios().get("lectores_pendientes") or {}
    if (cfg.get(medio) or {}).get("decision") != "leer" or medio not in PARSERS or not url_permitida_medio(medio, url, cfg):
        return None
    try:
        r = nav.get(url)
    except (Bloqueado, Prohibido):
        return None
    if r.estado != 200:
        return None
    return PARSERS[medio](r.texto, url)


def leer_feed_pitchfork(nav, url: str = "https://pitchfork.com/feed/feed-album-reviews/rss") -> list[dict]:
    try:
        r = nav.get(url)
    except (Bloqueado, Prohibido):
        return []
    return parsear_feed_pitchfork(r.texto) if r.estado == 200 else []
