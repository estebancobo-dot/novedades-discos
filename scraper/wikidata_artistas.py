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
