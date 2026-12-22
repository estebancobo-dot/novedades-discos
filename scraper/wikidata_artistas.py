"""N9.103-5.8: Wikidata como segunda fuente de campos de artista (inicio, fin, país, miembros, imagen) y acuerdo con MusicBrainz.

Qué hace (todo sin red salvo `traer`, que usa la capa común `Navegador`: ritmo por web de `data/config.yaml`
→ `peticiones.intervalos.wikidata.org` = 2 s, o sea ≤ 1 petición/s, robots y parada si bloquea):
- `campos(entidad, paises)`: lee la entidad oficial `Special:EntityData/Q….json` y devuelve {inicio, fin, pais, miembros, imagen}.
  Persona (P31 = Q5): nacimiento/muerte (P569/P570), como hace MusicBrainz en `life-span`. Resto: P571/P576 y, si faltan,
  P2031/P2032 (periodo de actividad). País: P495 (origen) → P17 → P27, siempre a código ISO 3166-1 alfa-2 (P297 del país).
  Se ignoran las declaraciones «deprecated»; entre las demás gana la de rango «preferred».
- `fusionar(origen_mb, wd)`: MusicBrainz manda; Wikidata solo RELLENA lo que MusicBrainz no tiene y anota la procedencia
  en `origen["fuente"]` ({campo: "wikidata"}). Nunca se inventa ni se pisa un valor de MusicBrainz.
- `acuerdo(pares)`: tabla de acuerdo por campo (país, inicio, fin) y cuántos artistas sin país ganarían uno.

El enlace a Wikidata (Q…) ya viene en la ficha de MusicBrainz (`origen["wikidata"]`): no se busca por nombre."""
from __future__ import annotations

import json
import re
import urllib.parse
from collections import Counter

URL_ENTIDAD = "https://www.wikidata.org/wiki/Special:EntityData/{q}.json"
URL_IMAGEN = "https://commons.wikimedia.org/wiki/Special:FilePath/{f}"
_Q = re.compile(r"^Q\d+$")


def _declaraciones(ent: dict, prop: str) -> list[dict]:
    """Declaraciones válidas de una propiedad: sin las «deprecated»; si hay «preferred», solo esas."""
    v = [s for s in (ent.get("claims") or {}).get(prop, []) if s.get("rank") != "deprecated"]
    pref = [s for s in v if s.get("rank") == "preferred"]
    return pref or v


def _valor(s: dict):
    snak = s.get("mainsnak") or {}
    return (snak.get("datavalue") or {}).get("value") if snak.get("snaktype") == "value" else None


def _id(s: dict) -> str | None:
    v = _valor(s)
    return v.get("id") if isinstance(v, dict) else None


def _anio(v) -> str | None:
    """«+1981-10-28T00:00:00Z» → «1981» (solo si la precisión llega al año: ≥ 9; una década o un siglo no son un año)."""
    if not isinstance(v, dict) or int(v.get("precision") or 0) < 9:
        return None
    m = re.match(r"^([+-])(\d{4,})-", v.get("time") or "")
    return m.group(2).zfill(4) if m and m.group(1) == "+" else None


def _fecha(ent: dict, props: tuple[str, ...]) -> str | None:
    for p in props:
        for s in _declaraciones(ent, p):
            a = _anio(_valor(s))
            if a:
                return a
    return None


def es_persona(ent: dict) -> bool:
    return any(_id(s) == "Q5" for s in (ent.get("claims") or {}).get("P31", []))


def pais_iso(ent_pais: dict | None) -> str | None:
    """Código ISO 3166-1 alfa-2 de la entidad de un país (propiedad P297)."""
    for s in _declaraciones(ent_pais or {}, "P297"):
        v = _valor(s)
        if isinstance(v, str) and len(v) == 2 and v.isalpha():
            return v.upper()
    return None


def paises_candidatos(ent: dict) -> list[str]:
    """Q de países en orden de preferencia (P495 → P17 → P27): hay que traer cada uno para saber su ISO."""
    out: list[str] = []
    for p in ("P495", "P17", "P27"):
        out += [q for q in (_id(s) for s in _declaraciones(ent, p)) if q and _Q.match(q) and q not in out]
    return out


def miembros(ent: dict, maximo: int = 30) -> list[dict]:
    """[{q, d, h}]: Q del miembro y año de entrada (P580) / salida (P582). Sin nombres: Wikidata aquí solo aporta el enlace."""
    res = []
    for s in _declaraciones(ent, "P527"):
        q = _id(s)
        if not q:
            continue
        ql = s.get("qualifiers") or {}
        d = next((a for a in (_anio(_valor({"mainsnak": x})) for x in ql.get("P580", [])) if a), None)
        h = next((a for a in (_anio(_valor({"mainsnak": x})) for x in ql.get("P582", [])) if a), None)
        res.append({k: v for k, v in {"q": q, "d": d, "h": h}.items() if v})
    return sorted(res, key=lambda x: (bool(x.get("h")), x.get("d") or "9999", x["q"]))[:maximo]


def campos(ent: dict, paises: dict[str, dict] | None = None) -> dict:
    """{inicio, fin, pais, miembros, imagen} de una entidad. `paises` = {Q: entidad del país} ya traídas (sin ellas, sin país)."""
    persona = es_persona(ent)
    inicio = _fecha(ent, ("P569",) if persona else ("P571", "P2031"))
    fin = _fecha(ent, ("P570",) if persona else ("P576", "P2032"))
    pais = next((c for c in (pais_iso((paises or {}).get(q)) for q in paises_candidatos(ent)) if c), None)
    img = next((v for v in (_valor(s) for s in _declaraciones(ent, "P18")) if isinstance(v, str)), None)
    out = {"inicio": inicio, "fin": fin, "pais": pais, "miembros": miembros(ent) or None, "imagen": img}
    return {k: v for k, v in out.items() if v}


def url_imagen(fichero: str) -> str:
    return URL_IMAGEN.format(f=fichero.replace(" ", "_"))


def fusionar(origen_mb: dict, wd: dict) -> dict:
    """MusicBrainz manda: Wikidata rellena solo los huecos y deja la procedencia en `fuente`. No cambia las entradas."""
    out = dict(origen_mb or {})
    fuente = dict(out.get("fuente") or {})
    for k in ("inicio", "fin", "pais"):
        if not out.get(k) and wd.get(k):
            out[k], fuente[k] = wd[k], "wikidata"
    if wd.get("imagen") and not out.get("imagen"):
        out["imagen"], fuente["imagen"] = wd["imagen"], "wikidata"
    if wd.get("miembros") and not out.get("miembros_wd"):
        out["miembros_wd"], fuente["miembros_wd"] = wd["miembros"], "wikidata"      # MusicBrainz guarda `miembros` con nombre; esto es aparte
    if fuente:
        out["fuente"] = fuente
    return out


def acuerdo(pares: list[tuple[dict, dict]]) -> dict:
    """pares = [(origen de MusicBrainz, campos de Wikidata)]. Por campo: comparables (los dos tienen valor), iguales y %,
    y `pais_nuevo`: artistas SIN país en MusicBrainz a los que Wikidata da uno (la cobertura que se gana)."""
    c: Counter = Counter()
    for mb, wd in pares:
        for k in ("pais", "inicio", "fin"):
            if mb.get(k) and wd.get(k):
                c[k + "_comparables"] += 1
                c[k + "_iguales"] += mb[k] == wd[k]
        if not mb.get("pais") and wd.get("pais"):
            c["pais_nuevo"] += 1
        if not mb.get("pais"):
            c["sin_pais_mb"] += 1
    res = {"artistas": len(pares), "pais_nuevo": c["pais_nuevo"], "sin_pais_mb": c["sin_pais_mb"]}
    for k in ("pais", "inicio", "fin"):
        n, i = c[k + "_comparables"], c[k + "_iguales"]
        res[k] = {"comparables": n, "iguales": i, "acuerdo": round(100 * i / n, 1) if n else None}
    return res


def traer(nav, q: str) -> dict | None:
    """Entidad de Wikidata por la capa común (ritmo, robots, caché; `Bloqueado`/`Prohibido` suben: hay que parar y avisar).
    None si no existe o no es JSON. Una sola petición por Q."""
    if not _Q.match(q or ""):
        return None
    r = nav.get(URL_ENTIDAD.format(q=q), acepta="application/json")
    if r.estado != 200:
        return None
    try:
        return ((json.loads(r.texto) or {}).get("entities") or {}).get(q)
    except ValueError:
        return None


# ---------------------------------------------------------------- N9.314: Wikidata por SPARQL, en lotes (1 consulta por cientos de artistas)
URL_SPARQL = "https://query.wikidata.org/sparql"
# Una fila por Q. `wdt:` ya es la declaración preferida (o las normales si no hay) y nunca una «deprecated»: la misma regla que `_declaraciones`.
# Lo que NO trae (frente a la entidad completa): miembros (P527 con fechas) y la precisión de las fechas (se toma el año tal cual).
# El campo que cambia entre artistas con varios valores (p. ej. dos países) es el MENOR por orden alfabético: es determinista, no «el primero».
_CONSULTA = """SELECT ?q (MAX(?es) AS ?persona) (MIN(YEAR(?d569)) AS ?p569) (MIN(YEAR(?d570)) AS ?p570) (MIN(YEAR(?d571)) AS ?p571)
 (MIN(YEAR(?d576)) AS ?p576) (MIN(YEAR(?d2031)) AS ?p2031) (MIN(YEAR(?d2032)) AS ?p2032)
 (MIN(?i495) AS ?pais495) (MIN(?i17) AS ?pais17) (MIN(?i27) AS ?pais27) (MIN(STR(?img)) AS ?imagen) (MIN(?titulo) AS ?enwiki)
WHERE {
  VALUES ?q { %s }
  OPTIONAL { ?q wdt:P31 wd:Q5 . BIND(1 AS ?es) }
  OPTIONAL { ?q wdt:P569 ?d569 } OPTIONAL { ?q wdt:P570 ?d570 } OPTIONAL { ?q wdt:P571 ?d571 }
  OPTIONAL { ?q wdt:P576 ?d576 } OPTIONAL { ?q wdt:P2031 ?d2031 } OPTIONAL { ?q wdt:P2032 ?d2032 }
  OPTIONAL { ?q wdt:P495/wdt:P297 ?i495 } OPTIONAL { ?q wdt:P17/wdt:P297 ?i17 } OPTIONAL { ?q wdt:P27/wdt:P297 ?i27 }
  OPTIONAL { ?q wdt:P18 ?img }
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


def _anio_sparql(v) -> str | None:
    try:
        n = int(float(v))
    except (TypeError, ValueError):
        return None
    return str(n).zfill(4) if n > 0 else None


def campos_sparql(fila: dict) -> dict:
    """Lo mismo que `campos()` pero de una fila de `traer_lote` (sin `miembros`): {inicio, fin, pais, imagen} + `enwiki` (título del artículo)."""
    persona = str(fila.get("persona") or "") in ("1", "true")
    ini = ("p569",) if persona else ("p571", "p2031")
    fin = ("p570",) if persona else ("p576", "p2032")
    pais = next((v.upper() for v in (fila.get(k) for k in ("pais495", "pais17", "pais27")) if v and len(v) == 2 and v.isalpha()), None)
    img = urllib.parse.unquote(fila["imagen"].rsplit("/", 1)[-1]) if fila.get("imagen") else None
    out = {"inicio": next((a for a in (_anio_sparql(fila.get(k)) for k in ini) if a), None),
           "fin": next((a for a in (_anio_sparql(fila.get(k)) for k in fin) if a), None),
           "pais": pais, "imagen": img, "enwiki": fila.get("enwiki")}
    return {k: v for k, v in out.items() if v}


def campos_de(nav, q: str, paises: dict[str, dict]) -> dict:
    """Trae la entidad y los países que le hagan falta (los países se guardan en `paises` y se piden una sola vez)."""
    ent = traer(nav, q)
    if not ent:
        return {}
    for qp in paises_candidatos(ent)[:3]:
        if qp not in paises:
            paises[qp] = traer(nav, qp) or {}
        if pais_iso(paises[qp]):
            break
    return campos(ent, paises)


def muestra(cache_artistas: dict, n: int = 300, n_sin_pais: int = 100) -> list[tuple[str, dict]]:
    """Muestra determinista (orden por hash del MBID) de artistas con enlace a Wikidata: `n` con país en MusicBrainz (para medir el
    acuerdo) y `n_sin_pais` sin país (para medir la cobertura que se gana)."""
    import hashlib
    cand = sorted((hashlib.md5(m.encode()).hexdigest(), m, v.get("origen") or {}) for m, v in cache_artistas.items()
                  if _Q.match((v.get("origen") or {}).get("wikidata") or ""))
    return [(m, o) for _, m, o in [c for c in cand if c[2].get("pais")][:n] + [c for c in cand if not c[2].get("pais")][:n_sin_pais]]


def medir(nav, cache_artistas: dict, n: int = 300, n_sin_pais: int = 100) -> dict:
    """Mide el acuerdo con MusicBrainz sobre la muestra. Es la medida de N9.103-5.8 (≥ 95 % de acuerdo de país en 300 artistas).
    Hace ~(n + n_sin_pais + países) peticiones a Wikidata: se lanza desde la Action, no desde una sesión. Si Wikidata bloquea
    (`Bloqueado`/`Prohibido`) se PARA y se devuelve lo medido con `parada`; nunca se reintenta saltándose el bloqueo."""
    from .http import Bloqueado, Prohibido
    paises: dict[str, dict] = {}
    pares, parada = [], None
    for m, o in muestra(cache_artistas, n, n_sin_pais):
        try:
            wd = campos_de(nav, o["wikidata"], paises)
        except (Bloqueado, Prohibido) as e:
            parada = str(e)
            break
        pares.append(({k: o.get(k) for k in ("pais", "inicio", "fin")}, wd))
    res = acuerdo(pares)
    return {**res, **({"parada": parada} if parada else {})}


def main(argv: list[str] | None = None) -> int:
    """python -m scraper.wikidata_artistas [--n 300] [--sin-pais 100]: escribe `rutas.wikidata_acuerdo` (data/wikidata_acuerdo.json)."""
    import sys
    from .config import RAIZ, cargar_config, ruta
    from .http import Navegador, guardar_json
    argv = argv if argv is not None else sys.argv[1:]
    n = int(argv[argv.index("--n") + 1]) if "--n" in argv else 300
    ns = int(argv[argv.index("--sin-pais") + 1]) if "--sin-pais" in argv else 100
    config = cargar_config()
    R = config["rutas"]
    cache = json.load(open(ruta(R.get("cache_artistas", "data/cache/artistas.json")), encoding="utf-8"))
    res = medir(Navegador(config, RAIZ), cache, n, ns)
    guardar_json(ruta(R.get("wikidata_acuerdo", "data/wikidata_acuerdo.json")), res, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))
    if res.get("parada"):
        print("  ⚠ Wikidata bloquea: se para y se avisa.")
        return 1
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
