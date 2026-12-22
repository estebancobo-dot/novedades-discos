"""Wikidata por SPARQL, en lotes (una consulta por cientos de artistas): el título de su artículo en la Wikipedia inglesa (biografías) y su número de Deezer.

El país y el año de inicio salen de MusicBrainz: medido el 22-dic, Wikidata solo daría país a 45 de los 1.663 artistas que no lo tienen (N9.509)."""
from __future__ import annotations

import json
import re
import urllib.parse

_Q = re.compile(r"^Q\d+$")


URL_SPARQL = "https://query.wikidata.org/sparql"
_CONSULTA = """SELECT ?q (MIN(?titulo) AS ?enwiki) WHERE {
  VALUES ?q { %s }
  OPTIONAL { ?art schema:about ?q ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?titulo }
} GROUP BY ?q"""


def consulta_lote(qs: list[str]) -> str:
    return _CONSULTA % " ".join("wd:" + q for q in qs if _Q.match(q or ""))


def traer_lote(nav, qs: list[str], url: str = URL_SPARQL) -> dict[str, dict] | None:
    """Una consulta SPARQL (POST) para todos los `qs` → {Q: fila} con los valores en texto. Por la capa común: ritmo de
    `peticiones.intervalos.query.wikidata.org`, robots y parada ante un bloqueo (`Bloqueado`/`Prohibido` suben: hay que parar y avisar).
    None si la consulta falla (tiempo agotado, 5xx, respuesta rara): quien llama puede bajar el tamaño del lote o usar la API por entidad."""
    qs = [q for q in dict.fromkeys(qs) if _Q.match(q or "")]
    if not qs:
        return {}
    cuerpo = ("query=" + urllib.parse.quote(consulta_lote(qs), safe="")).encode()
    r = nav.post_json(url, cuerpo, acepta="application/sparql-results+json", tipo="application/x-www-form-urlencoded")
    if r.estado != 200:
        return None
    try:
        filas = ((json.loads(r.texto) or {}).get("results") or {}).get("bindings") or []
    except ValueError:
        return None
    out: dict[str, dict] = {}
    for f in filas:
        q = ((f.get("q") or {}).get("value") or "").rsplit("/", 1)[-1]
        if _Q.match(q):
            out[q] = {k: v.get("value") for k, v in f.items() if k != "q" and isinstance(v, dict) and v.get("value") not in (None, "")}
    return out


_MBID = re.compile(r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")


def deezer_por_mbid(nav, mbids: list[str], url: str = URL_SPARQL) -> dict[str, int] | None:
    """El número de Deezer (P2722) de cada artista por su identificador de MusicBrainz (P434): {mbid: id}, solo los que Wikidata tiene.
    No se busca por nombre: así no se cuela otro que se llame igual. Si hay varios números, el menor. None si la consulta falla."""
    ms = [m for m in dict.fromkeys(mbids) if _MBID.match(m or "")]
    if not ms:
        return {}
    consulta = "SELECT ?m (MIN(xsd:integer(?z)) AS ?dz) WHERE { VALUES ?m { %s } ?q wdt:P434 ?m ; wdt:P2722 ?z } GROUP BY ?m" % " ".join(f'"{m}"' for m in ms)
    r = nav.post_json(url, ("query=" + urllib.parse.quote(consulta, safe="")).encode(), acepta="application/sparql-results+json",
                      tipo="application/x-www-form-urlencoded")
    if r.estado != 200:
        return None
    try:
        filas = ((json.loads(r.texto) or {}).get("results") or {}).get("bindings") or []
        return {f["m"]["value"]: int(f["dz"]["value"]) for f in filas if f.get("dz")}
    except (ValueError, KeyError):
        return None


def articulos_por_mbid(nav, desde: str, url: str = URL_SPARQL) -> dict[str, str] | None:
    """El artículo de la Wikipedia inglesa de cada disco publicado desde `desde`, por su identificador de MusicBrainz (P436): {mbid: título}. Una sola consulta
    (22-dic: 1.282 discos en 3 s). Se quitan los enlaces que van a la canción del mismo nombre. None si la consulta falla."""
    consulta = (f'SELECT ?m ?t WHERE {{ ?q wdt:P577 ?f . FILTER(?f >= "{desde}T00:00:00Z"^^xsd:dateTime) ?q wdt:P436 ?m . '
                '?a schema:about ?q ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t }')
    r = nav.post_json(url, ("query=" + urllib.parse.quote(consulta, safe="")).encode(), acepta="application/sparql-results+json",
                      tipo="application/x-www-form-urlencoded")
    if r.estado != 200:
        return None
    try:
        filas = json.loads(r.texto)["results"]["bindings"]
        return {f["m"]["value"]: f["t"]["value"] for f in filas if not re.search(r"\b(song|single)\)$", f["t"]["value"])}
    except (ValueError, KeyError, TypeError):
        return None
