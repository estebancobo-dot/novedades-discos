"""Fama de 0 a 100 de cada disco y puntos de la tarjeta (1 a 5)."""
from __future__ import annotations




def artista_deezer_de(d: dict, fama_art: dict) -> int | None:
    """El número de Deezer del artista de un disco: por el propio disco o, si no está en Deezer, por Wikidata (`dz_mb`)."""
    return (fama_art.get("dz_disco") or {}).get(str((d.get("deezer") or {}).get("id"))) \
        or ((fama_art.get("dz_mb") or {}).get((d.get("mbid_artistas") or [None])[0]) or {}).get("id")


def quitar_homonimos_deezer(discos: list[dict], fama_art: dict, fans_min: int) -> list[str]:
    """Un grupo desconocido que se llama como uno famoso (hay otro «The Beatles») salía con la foto y los seguidores del famoso, porque Deezer
    solo mira el nombre. Si MusicBrainz sabe quién es, ListenBrainz ya contestó que no lo escucha nadie y Deezer le da `fans_min` seguidores o más,
    no es el mismo: se quita su enlace con Deezer. Devuelve los nombres (22-dic: 2 de 1.030 artistas con más de 20.000)."""
    dz_disco, dz, lb, vistos = (fama_art.get(k) or {} for k in ("dz_disco", "dz", "lb", "lb_fecha"))
    fuera = set()
    for d in discos:
        m, k = (d.get("mbid_artistas") or [None])[0], str((d.get("deezer") or {}).get("id"))
        if m in vistos and not lb.get(m) and ((dz.get(str(dz_disco.get(k))) or {}).get("fans") or 0) >= fans_min:
            del dz_disco[k]
            fuera.add(d.get("artista") or "")
    return sorted(fuera)


def con_escuchas(canciones: list[dict] | None, pop: dict | None, minimo: int) -> list[dict] | None:
    """N9.672: a cada canción, sus escuchas en ListenBrainz (`r`): con ellas la ficha marca «la más escuchada» y el buscador las ordena. Si el disco
    suma menos de `minimo`, no dicen nada (cuatro escuchas de una persona) y no se ponen."""
    escuchas = (pop or {}).get("c") or []
    if not canciones or len(escuchas) != len(canciones) or sum(escuchas) < minimo:
        return canciones or None
    return [{**c, **({"r": r} if r else {})} for c, r in zip(canciones, escuchas)]


def senales_fama(d: dict, fama_art: dict, popularidad: dict) -> dict:
    """Lo que dice lo conocido que es un disco (4-dic): seguidores del artista en Deezer, oyentes del artista y del
    disco en ListenBrainz, reseñas de prensa, listas de fin de año y si tiene artículo en Wikipedia."""
    mb = (d.get("mbid_artistas") or [None])[0]
    dz = artista_deezer_de(d, fama_art)
    return {"fans": ((fama_art.get("dz") or {}).get(str(dz)) or {}).get("fans") or 0,
            "oyentes_artista": (fama_art.get("lb") or {}).get(mb) or 0,
            "oyentes_disco": (popularidad.get(d.get("mbid")) or {}).get("oyentes") or 0,
            "resenas": len(d.get("resenas", [])),
            "listas": len(d.get("listas_anuales") or []),
            "wikipedia": 1 if d.get("wikipedia") else 0}


def compartir_fama_artista(senales: dict, artistas: dict) -> None:
    """Lo conocido que es un artista vale para todos sus discos: si uno no se encontró en Deezer ni en MusicBrainz
    (p. ej. Miranda Lambert – Songline, aún sin ficha), toma los seguidores y oyentes de otro disco del mismo artista."""
    from ..util import clave_nombre
    mejor = {}
    for i, v in senales.items():
        k = clave_nombre(artistas.get(i) or "")
        m = mejor.setdefault(k, {"fans": 0, "oyentes_artista": 0})
        m["fans"], m["oyentes_artista"] = max(m["fans"], v["fans"]), max(m["oyentes_artista"], v["oyentes_artista"])
    for i, v in senales.items():
        m = mejor.get(clave_nombre(artistas.get(i) or ""))
        if m:
            v["fans"], v["oyentes_artista"] = max(v["fans"], m["fans"]), max(v["oyentes_artista"], m["oyentes_artista"])


PESOS_FAMA = {"artista": 3, "disco": 1, "resenas": 2, "listas": 1, "wikipedia": 1}


def fama(senales: dict, pesos: dict | None = None) -> dict:
    """Fama de 0 a 100 de cada disco: cada señal se pasa a su posición entre todos los discos (0 = el que menos,
    1 = el que más; sin dato = 0) y se suman con los pesos de data/config.yaml (web.fama.pesos). Del artista cuenta
    la mejor de sus dos medidas (Deezer o ListenBrainz): cada una tiene un público distinto (el country comercial
    está en Deezer y casi nada en ListenBrainz)."""
    import bisect
    pesos = {**PESOS_FAMA, **(pesos or {})}
    claves = ["fans", "oyentes_artista", "oyentes_disco", "resenas", "listas", "wikipedia"]
    ordenados = {k: sorted(v[k] for v in senales.values()) for k in claves}
    n = len(senales) or 1

    def pos(k, v):
        return bisect.bisect_left(ordenados[k], v) / n if v else 0.0

    total = sum(pesos.values()) or 1
    res = {}
    for i, v in senales.items():
        p = {"artista": max(pos("fans", v["fans"]), pos("oyentes_artista", v["oyentes_artista"])),
             "disco": pos("oyentes_disco", v["oyentes_disco"]), "resenas": pos("resenas", v["resenas"]),
             "listas": pos("listas", v["listas"]), "wikipedia": float(v["wikipedia"])}
        res[i] = round(100 * sum(pesos[k] * p[k] for k in pesos if k in p) / total)
    return res


def cortes_fama(famas: dict, niveles: dict) -> list[int]:
    """La fama mínima de cada nivel de puntos, del 2 al 5 (la web calcula los puntos con ellos: así el índice no
    lleva los dos números)."""
    return [min((famas[k] for k, n in niveles.items() if n >= nivel), default=101) for nivel in (2, 3, 4, 5)]


def interes(famas: dict) -> dict:
    """Los puntos de la tarjeta (1 a 5): la fama del disco por quintiles (el 20 % más conocido tiene 5)."""
    import bisect
    orden = sorted(famas.values())
    n = len(orden) or 1
    return {k: min(5, 1 + int(5 * bisect.bisect_left(orden, v) / n)) for k, v in famas.items()}
