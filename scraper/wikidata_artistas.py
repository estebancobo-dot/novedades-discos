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


def _filas(nav, consulta: str, url: str) -> list[dict] | None:
    """Las filas de una consulta como {variable: valor}, o None si falla."""
    r = nav.post_json(url, ("query=" + urllib.parse.quote(consulta, safe="")).encode(), acepta="application/sparql-results+json",
                      tipo="application/x-www-form-urlencoded")
    if r.estado != 200:
        return None
    try:
        return [{k: v["value"] for k, v in f.items()} for f in json.loads(r.texto)["results"]["bindings"]]
    except (ValueError, KeyError, TypeError):
        return None


_ES_CANCION = re.compile(r"\b(song|single)\)$")


def articulos_por_mbid(nav, desde: str, url: str = URL_SPARQL) -> dict[str, str] | None:
    """El artículo de la Wikipedia inglesa de cada disco publicado desde `desde`, por su identificador de MusicBrainz (P436): {mbid: título}. Una sola consulta
    (22-dic: 1.282 discos en 3 s). Se quitan los enlaces que van a la canción del mismo nombre. None si la consulta falla."""
    filas = _filas(nav, f'SELECT ?m ?t WHERE {{ ?q wdt:P577 ?f . FILTER(?f >= "{desde}T00:00:00Z"^^xsd:dateTime) ?q wdt:P436 ?m . '
                   '?a schema:about ?q ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t }', url)
    return None if filas is None else {f["m"]: f["t"] for f in filas if not _ES_CANCION.search(f["t"])}


def articulos_por_titulo(nav, desde: str, clave, url: str = URL_SPARQL) -> dict[str, str] | None:
    """N9.673: lo mismo por artista y título ({clave(artista, título): artículo}): de 2.895 discos y canciones con artículo, 1.644 no llevan el identificador. Si una clave
    vale para dos artículos no se usa ninguno. Puede colarse una canción que se llama como el disco: lo ve `criticas_wikipedia.criticas` al leer el artículo."""
    filas = _filas(nav, f'SELECT ?t ?al ?ql WHERE {{ ?q wdt:P577 ?f . FILTER(?f >= "{desde}T00:00:00Z"^^xsd:dateTime) ?q wdt:P175 ?a . ?article schema:about ?q ; '
                   'schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t . ?a rdfs:label ?al . FILTER(LANG(?al)="en") ?q rdfs:label ?ql . FILTER(LANG(?ql)="en") }', url)
    if filas is None:
        return None
    por: dict[str, set] = {}
    for f in filas:
        if not _ES_CANCION.search(f["t"]):
            por.setdefault(clave(f["al"], f["ql"]), set()).add(f["t"])
    return {k: v.pop() for k, v in por.items() if len(v) == 1}