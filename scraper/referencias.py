"""¿Perdemos discos? python -m scraper.referencias

Lee las listas de novedades de referencias independientes (config → validacion.referencias; hoy
Metacritic), y para cada disco mira si está en la web, si lo vimos y lo descartamos (y por qué) o si no
lo vimos nunca. De los no vistos pregunta a MusicBrainz su género: si es de nuestras familias, es un disco
**perdido**; si no, está bien fuera. Escribe data/referencias.json, que lee scraper/validar/."""
from __future__ import annotations

import datetime as dt
import json
import urllib.parse
import re
from collections import Counter

from . import candidatos_io
from .clasificar import Taxonomia, cargar_mapeo
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .consolidar import motivo_no_nuevo
from .musicbrainz import MusicBrainz
from .util import clave_nombre, normalizar, similitud


def buscar_artista(mb: MusicBrainz, nombre: str, umbral: float = 0.9) -> str | None:
    """MBID del artista por su nombre (cuando el título del disco no basta para encontrarlo)."""
    k = f"artnom:{clave(nombre)}"
    if k in mb.cache:
        return mb.cache[k] or None
    d = mb._json("artist/?fmt=json&limit=5&query=" + urllib.parse.quote(f'artist:"{nombre}"'))
    if d is None:
        return None
    mejor = next((a["id"] for a in d.get("artists", []) if similitud(clave(a.get("name")), clave(nombre)) >= umbral), "")
    mb.cache[k] = mejor
    return mejor or None


def clave(texto: str) -> str:
    """Igual para "THE ROLLING STONES" y "the-rolling-stones", "o\\i" y "oi", "Echo & the Bunnymen" y
    "echo-the-bunnymen" (la misma regla que la consolidación: util.clave_nombre)."""
    return clave_nombre(texto)


def urls_base(ref: dict, hoy: dt.date | None = None) -> list[str]:
    """Direcciones de la lista: con `{anio}` en la url, la del año actual y, hasta el mes `meses_anio_anterior`
    (p. ej. 6 = hasta junio), también la del año anterior (el 3 de enero «el año actual» aún casi no tiene discos)."""
    hoy = hoy or dt.date.today()
    if "{anio}" not in ref["url"]:
        return [ref["url"]]
    anios = [hoy.year]
    if hoy.month <= int(ref.get("meses_anio_anterior", 0)):
        anios.append(hoy.year - 1)
    return [ref["url"].format(anio=a) for a in anios]


def leer_listenbrainz(nav: Navegador, ref: dict, hoy: dt.date | None = None) -> tuple[list[dict], str]:
    """Segunda referencia independiente (D.4.2): ListenBrainz «fresh releases» (API pública), álbumes de los últimos
    `dias` días con alguna etiqueta. Es otro censo distinto de Metacritic: si uno falla el otro sigue avisando."""
    from .radar import LB_FRESCOS
    hoy = hoy or dt.date.today()
    url = f"{LB_FRESCOS}?release_date={hoy.isoformat()}&days={int(ref.get('dias', 28))}&past=true&future=false&sort=release_date"
    try:
        r = nav.get(url, acepta="application/json")
    except ConnectionError as e:                 # lo que da `nav` al agotar sus reintentos; antes se esperaba el error de requests y un corte tumbaba la fase
        return [], f"error de red: {e}"
    except Bloqueado as e:
        return [], f"bloqueada: {e}"
    except Prohibido as e:
        return [], f"robots.txt no lo permite: {e}"
    if r.estado != 200:
        return [], f"HTTP {r.estado}"
    try:
        lanzamientos = (json.loads(r.texto).get("payload") or {}).get("releases", [])
    except ValueError:                           # contesta 200 con algo que no son datos (24-dic): se dice qué, y las demás referencias siguen
        return [], f"error: 200 sin datos ({r.texto[:80]!r})"
    vistos, items = set(), []
    for x in lanzamientos:
        if (x.get("release_group_primary_type") or "").lower() != "album" or not x.get("release_tags"):
            continue
        a, t = x.get("artist_credit_name") or "", x.get("release_name") or ""
        k = (clave(a), clave(t))
        if a and t and k not in vistos and clave(a) != clave("various artists"):
            vistos.add(k)
            items.append({"artista": a, "titulo": t, "clave": list(k), "url": url})
    minimo = int(ref.get("minimo_items", 0))
    if len(items) < minimo:
        return items, f"aviso: solo {len(items)} discos (mínimo {minimo}); ¿cambió el formato?"
    return items, "ok"


def leer_referencia(nav: Navegador, ref: dict, hoy: dt.date | None = None) -> tuple[list[dict], str]:
    if ref.get("tipo") == "listenbrainz":
        return leer_listenbrainz(nav, ref, hoy)
    vistos, items = set(), []
    for base in urls_base(ref, hoy):
        for n in range(1, int(ref.get("paginas", 1)) + 1):
            url = base + (ref.get("pagina", "").format(n=n) if n > 1 else "")
            try:
                r = nav.get(url)
            except ConnectionError as e:
                return items, f"error de red en la página {n}: {e}"
            except Bloqueado as e:
                return items, f"bloqueada: {e}"
            except Prohibido as e:
                return items, f"robots.txt no lo permite: {e}"
            if r.estado != 200:
                return items, f"HTTP {r.estado} en la página {n}"
            for m in re.finditer(ref["enlace"], r.texto):
                k = (clave(m.group("artista")), clave(m.group("titulo")))
                if k not in vistos:
                    vistos.add(k)
                    items.append({"artista": m.group("artista").replace("-", " "), "titulo": m.group("titulo").replace("-", " "),
                                  "clave": list(k), "url": url})
    minimo = int(ref.get("minimo_items", 0))
    if len(items) < minimo:
        return items, f"aviso: solo {len(items)} discos (mínimo {minimo}); ¿cambió el formato de la página?"
    return items, "ok"


from .informe import exigir_discos


def main() -> int:
    config = cargar_config()
    refs = (config.get("validacion") or {}).get("referencias") or []
    nav = Navegador(config, RAIZ)
    tax = Taxonomia(cargar_yaml(config["rutas"]["taxonomia"]))
    mapeadas = {k for k, v in cargar_mapeo(ruta(config["rutas"]["mapeo_etiquetas"])).items() if v["subgenero"] not in ("pendiente", "", "ninguno")}
    mb = MusicBrainz(nav, ruta(config["rutas"]["cache_musicbrainz"]))

    def nuestra(e: str) -> bool:
        n = normalizar(e)
        return (n in tax.alias and not all(tax.sub[s]["frontera"] for s in tax.alias[n])) or n in tax.genericas or n in mapeadas

    def de_las_nuestras(generos: list[str]) -> bool:
        """Mira los géneros principales (los más votados), no cualquier etiqueta: el primero es nuestro,
        o lo son al menos la mitad de los cuatro primeros."""
        top = [g for g in dict.fromkeys(generos)][:n_generos]
        return bool(top) and (nuestra(top[0]) or sum(map(nuestra, top)) * 2 >= len(top))

    discos = candidatos_io.leer(ruta(config["rutas"]["discos"]))
    exigir_discos(discos, "referencias")
    descartados = json.load(open(ruta(config["rutas"]["descartados"]), encoding="utf-8"))
    en_web = {(clave(d["artista"]), clave(d["titulo"])): d["id"] for d in discos}
    descarte = {(clave(d["artista"]), clave(d["titulo"])): d["motivo"] for d in descartados}
    rx_reed = re.compile(config["reglas"]["reedicion"]) if config["reglas"].get("reedicion") else None
    cons = config.get("consolidacion") or {}
    rf = config.get("validacion") or {}
    rx_extra = re.compile(rf.get("rx_extra") or r"(?!x)x")        # reglas fijas en data/config.yaml (D.4.4)
    umbral_artista = float(rf.get("umbral_artista", 0.9))
    n_generos, n_etiquetas = int(rf.get("generos_considerados", 4)), int(rf.get("etiquetas_guardadas", 8))
    tope_mb = int(rf.get("max_consultas_mb", 0))          # 0 = todas; el modo humo lo limita (cada consulta a MusicBrainz cuesta ~3,6 s)
    hechas_mb = 0
    salida = {"fecha": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "referencias": {}}
    for ref in refs:
        items, estado = leer_referencia(nav, ref)
        for it in items:
            k = tuple(it["clave"])
            if k in en_web:
                it["resultado"] = "en_web"
            elif (rx_reed and rx_reed.search(it["titulo"])) or rx_extra.search(it["titulo"]) \
                    or motivo_no_nuevo({"artista": it["artista"], "titulo": it["titulo"]}, cons):
                it["resultado"] = "no_es_nuevo"           # reedición, caja, edición especial: fuera por norma
            elif k in descarte:
                it["resultado"], it["motivo"] = "descartado", descarte[k]
            elif tope_mb and hechas_mb >= tope_mb:
                it["resultado"] = "sin_comprobar"           # tope de consultas de esta ejecución: ni perdido ni bien fuera
            else:
                hechas_mb += 1
                rg = mb.buscar(it["artista"], it["titulo"], completar=False)
                ids = (rg or {}).get("artistas_id", [])[:2] or [x for x in [buscar_artista(mb, it["artista"], umbral_artista)] if x]
                etiquetas = [e for a in ids[:1] for e in (mb.artista(a).get("generos") or mb.artista(a).get("etiquetas") or [])]
                it["generos"] = etiquetas[:n_etiquetas]
                it["resultado"] = "perdido" if de_las_nuestras(etiquetas) else ("fuera_de_genero" if etiquetas else "sin_genero")
        mb.guardar()
        salida["referencias"][ref["id"]] = {"nombre": ref["nombre"], "estado": estado, "items": items,
                                            "resumen": dict(Counter(i["resultado"] for i in items))}
        print(f"{ref['nombre']}: {estado} · {len(items)} discos · {dict(Counter(i['resultado'] for i in items))}")
    guardar_json(ruta("data/referencias.json"), salida, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
