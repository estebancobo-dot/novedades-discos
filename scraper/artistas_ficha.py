"""Lectura de la ficha y de la discografía de un artista, y cuándo caduca lo guardado: funciones sin red, salvo las dos que leen una respuesta (N9.559)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from collections import Counter
from .http import Navegador



def _json_lb(nav: Navegador, url: str, cuerpo=None):
    """N9.81-A8/T-A6: ListenBrainz por la capa común (`Navegador`): ritmo, robots, cabeceras de cupo y bloqueo.
    Devuelve el JSON; `Bloqueado`/`Prohibido` suben tal cual (hay que parar y avisar); cualquier otro fallo → ConnectionError."""
    r = nav.post_json(url, cuerpo) if cuerpo is not None else nav.get(url, usar_cache=False, acepta="application/json")
    if r.estado != 200:
        raise ConnectionError(f"HTTP {r.estado}")
    try:
        return json.loads(r.texto)
    except ValueError as e:
        raise ConnectionError("respuesta no es JSON") from e


def _leer_json(p: str, defecto):
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return defecto


def _cache_http(nav: Navegador, url: str) -> dict | None:
    """La respuesta guardada de una petición anterior (sin mirar su edad)."""
    r = nav.registro_guardado(url)
    try:
        return json.loads(r["texto"]) if r and r.get("estado") == 200 else None
    except (ValueError, KeyError, TypeError):
        return None


VERSION_FICHA = 4          # 4: sin los años «????» (N9.692). 3: con `enlaces` (N9.686). N9.100: las fichas guardadas con otra versión se recargan, escalonadas (`wd_max_por_ejecucion`)


def _anio(x) -> str | None:
    return x[:4] if re.match(r"\d{4}", x or "") else None      # MusicBrainz escribe «????-03-01» si solo sabe el día y el mes


def generos_de(info: dict, tax, maximo: int = 3) -> list[str]:
    """`genero` del artista: los géneros de MusicBrainz (más votados primero) traducidos a la taxonomía cerrada
    (ids de data/taxonomia.yaml). Lo que no encaja se descarta: nunca se crea un subgénero."""
    if tax is None:
        return []
    from .mapear import resolver
    res: list[str] = []
    for g in sorted(info.get("genres") or [], key=lambda g: -(g.get("count") or 0)):
        for sid in resolver(g.get("name") or "", tax)["subgenero"].split("|"):
            if sid in tax.sub and sid not in res:
                res.append(sid)
    return res[:maximo]


def relaciones(info: dict, maxm: int = 30, maxc: int = 20) -> dict:
    """Miembros (si es un grupo), grupos a los que pertenece (si es una persona) y colaboraciones, de las relaciones
    de artista de MusicBrainz. Cada uno: {m: mbid, n: nombre, d: año de entrada, h: año de salida}."""
    miembros, grupos, colab = {}, {}, {}
    for r in info.get("relations") or []:
        a = r.get("artist") or {}
        if not a.get("id"):
            continue
        item = {k: v for k, v in {"m": a["id"], "n": a.get("name"), "d": _anio(r.get("begin")), "h": _anio(r.get("end"))}.items() if v}
        t = r.get("type")
        if t == "member of band":
            destino = miembros if r.get("direction") == "backward" else grupos
        elif t == "collaboration":
            destino = colab
        else:
            continue
        previo = destino.get(a["id"])
        if previo is None:
            destino[a["id"]] = item
        else:                                   # varias etapas: entra la más antigua; sigue si alguna sigue abierta
            d = min(filter(None, [previo.get("d"), item.get("d")]), default=None)
            h = None if not previo.get("h") or not item.get("h") else max(previo["h"], item["h"])
            destino[a["id"]] = {k: v for k, v in {"m": a["id"], "n": item.get("n"), "d": d, "h": h}.items() if v}
    orden = lambda xs, n: sorted(xs.values(), key=lambda x: (bool(x.get("h")), x.get("d") or "9999", x.get("n") or ""))[:n]   # actuales primero
    return {k: v for k, v in {"miembros": orden(miembros, maxm), "miembro_de": orden(grupos, maxm),
                              "colaboraciones": orden(colab, maxc)}.items() if v}


def enlaces_de(info: dict, cuales: list[str]) -> dict:
    """{servicio: dirección} de los enlaces del artista en MusicBrainz que están en `cuales` y en su orden: el primero de cada uno, sin los que MusicBrainz da por acabados."""
    from .musicbrainz import servicio_de
    res: dict[str, str] = {}
    for r in info.get("relations") or []:
        url = (r.get("url") or {}).get("resource") or ""
        if r.get("ended") or not url.startswith(("https://", "http://")):
            continue
        res.setdefault("web" if r.get("type") == "official homepage" else servicio_de(url), url)
    return {k: res[k] for k in cuales if k in res}


def origen(info: dict, tax=None, cfg: dict | None = None) -> dict:
    """{ciudad, pais (código ISO), tipo, inicio, fin, genero, miembros, miembro_de, colaboraciones, wikidata, enlaces} a partir de la
    ficha del artista de MusicBrainz. Lo que MusicBrainz no sabe no se pone (nunca se inventa)."""
    cfg = cfg or {}
    area, inicio = info.get("area") or {}, info.get("begin-area") or {}
    codigos = area.get("iso-3166-1-codes") or []
    pais = info.get("country") or (codigos[0] if codigos else None)
    ciudad = inicio.get("name") if inicio.get("name") and inicio.get("name") != area.get("name") else None
    vida = info.get("life-span") or {}
    anio, fin = _anio(vida.get("begin")), _anio(vida.get("end"))
    wd = next((((r.get("url") or {}).get("resource") or "").rsplit("/", 1)[-1] for r in info.get("relations") or []
               if r.get("type") == "wikidata"), None)          # N9.40: enlace a Wikidata (para la biografía de Wikipedia, sin buscar por nombre)
    base = {"ciudad": ciudad, "pais": pais, "tipo": info.get("type"), "inicio": anio, "fin": fin,
            "disuelto": True if vida.get("ended") and not fin else None, "wikidata": wd,
            "genero": generos_de(info, tax, int(cfg.get("genero_max", 3))), "enlaces": enlaces_de(info, cfg.get("enlaces") or [])}
    base.update(relaciones(info, int(cfg.get("max_miembros", 30)), int(cfg.get("max_colaboraciones", 20))))
    return {k: v for k, v in base.items() if v}


def discografia(grupos: list[dict], tipos: list[str]) -> list[dict]:
    """Los discos del artista: tipo principal entre `tipos` (Album, EP…), con los secundarios (Live, Compilation…)."""
    res = []
    for g in grupos:
        if g.get("primary-type") not in tipos:
            continue
        res.append({k: v for k, v in {"t": g.get("title"), "a": (g.get("first-release-date") or "")[:4] or None,
                                      "tipo": g.get("primary-type"), "sec": g.get("secondary-types") or None,
                                      "rg": g.get("id")}.items() if v})
    return sorted(res, key=lambda x: (x.get("a") or "9999", x.get("t") or ""), reverse=True)


def necesita_repaginar(e: dict, pagina: int = 100, max_paginas: int = 5) -> bool:
    """N9.103-5.7: ¿la discografía guardada quedó cortada? Sí si (a) se guardó antes de contar los release-groups (`rg_total`) y tiene
    justo `pagina` filas o más (el límite de una sola página: probablemente había más), o (b) está marcada `truncada` y ahora se
    permiten más páginas de las que se leyeron."""
    if not e.get("fecha_discografia"):
        return False                                  # sin discografía guardada: ya se pide por falta de fecha
    if "rg_total" not in e:
        return len(e.get("discografia") or []) >= pagina
    if e.get("truncada"):
        return (e.get("rg_leidos") or 0) < min(int(e["rg_total"]), pagina * max_paginas)
    return False


def desplazamiento(clave: str, dias: int) -> int:
    """T-A4: desplazamiento estable (0..dias-1) por clave, para que las caducidades no caigan todas la misma semana."""
    return int(hashlib.md5(clave.encode()).hexdigest(), 16) % max(1, dias)


def margen(clave: str, reparto: int) -> int:
    """Días de más (0..reparto-1) que se le dan a cada clave antes de caducar. No es el mismo número que usa `fecha_repartida`: restar uno y
    sumar el otro se anulaba, y las fichas repartidas en 180 días caducaban todas en dos fechas (22-dic: 32,7 % en una semana)."""
    return desplazamiento("vence:" + clave, reparto) if reparto else 0


def caducado(fecha: str | None, dias: int, clave: str, hoy: dt.date, reparto: int = 0) -> bool:
    """¿Hay que volver a pedir? Sin fecha, sí; si no, pasados `dias` + un desplazamiento estable de 0..reparto-1 días."""
    if not fecha:
        return True
    return (hoy - dt.date.fromisoformat(fecha)).days > dias + margen(clave, reparto)


def principal(d: dict) -> str | None:
    ids = d.get("mbid_artistas") or []
    return ids[0] if ids else None


def todos(d: dict, maximo: int = 4) -> list[str]:
    """N9.103-5.6: TODOS los artistas del disco (no solo el primero), sin repetir y con un tope (`max_artistas_disco`)."""
    vistos: list[str] = []
    for m in d.get("mbid_artistas") or []:
        if m and m not in vistos:
            vistos.append(m)
    return vistos[:max(1, maximo)]


def metodo_identidad(d: dict, resueltos: dict | None = None) -> tuple[str, float]:
    """N9.103-5.6: cómo se identificó el artista del disco y con qué confianza (0–1).
    `disco_mb`: el disco se encontró en MusicBrainz (0,95); `busqueda`: resuelto por nombre con umbral (su puntuación);
    `nombre_unico`: el disco no se encontró y el nombre apunta a un único artista ya conocido (0,7). Sin identificar: ('ninguno', 0)."""
    if not (d.get("mbid_artistas") or []):
        return "ninguno", 0.0
    if d.get("mbid"):
        return "disco_mb", 0.95
    r = (resueltos or {}).get(_clave_nombre(d.get("artista")))
    if r and r.get("m") in (d.get("mbid_artistas") or []):
        return "busqueda", float(r.get("confianza") or 0.0)
    return "nombre_unico", 0.7


def _clave_nombre(nombre: str | None) -> str:
    from .util import normalizar
    return normalizar(nombre or "")


def discos_por_artista(discos: list[dict], resueltos: dict | None = None, maximo: int = 4) -> dict[str, list[dict]]:
    """N9.103-5.6: mbid → los discos donde participa (en cualquier posición), con posición, método y confianza. Una colaboración
    («A & B», «A feat. B») une el disco con CADA integrante; dos artistas distintos nunca se mezclan (la clave es el MBID,
    no el nombre, así que dos homónimos con MBID distinto quedan separados)."""
    res: dict[str, list[dict]] = {}
    for d in discos:
        ids = todos(d, maximo)
        metodo, conf = metodo_identidad(d, resueltos)
        for pos, m in enumerate(ids):
            fila = {"d": d.get("id"), "p": pos, "metodo": metodo, "confianza": conf}
            if len(ids) > 1:
                fila["colab"] = True
            res.setdefault(m, []).append(fila)
    return res


def fecha_repartida(clave: str, dias: int, hoy: dt.date) -> str:
    """N9.103-5.5: fecha de partida para un dato guardado SIN fecha: `hoy` menos un desplazamiento estable (0..dias-1), de modo que
    sus caducidades caigan repartidas a lo largo de `dias` y no todas el mismo día."""
    return (hoy - dt.timedelta(days=desplazamiento(clave, dias))).isoformat()


def semana_de(f: dt.date) -> str:
    """Lunes de la semana de `f` (ISO), como clave."""
    return (f - dt.timedelta(days=f.weekday())).isoformat()


def caducidades_por_semana(fechas: dict[str, str | None], dias: int, reparto: int, hoy: dt.date) -> tuple[dict[str, int], int, int]:
    """N9.103-5.5: ¿cuántas peticiones caducan cada semana? → ({lunes: n}, vencidas ya, sin_fecha). Se calcula con la misma regla que
    `caducado` (fecha + dias + desplazamiento estable por clave)."""
    sem: Counter = Counter()
    vencidas = sin = 0
    for clave, f in fechas.items():
        if not f:
            sin += 1
            continue
        cad = dt.date.fromisoformat(f) + dt.timedelta(days=dias + margen(clave, reparto))
        if cad < hoy:
            vencidas += 1
        else:
            sem[semana_de(cad)] += 1
    return dict(sorted(sem.items())), vencidas, sin


def max_pct_semana(fechas: dict[str, str | None], dias: int, reparto: int, hoy: dt.date) -> float:
    """El mayor % de las fechas con caducidad futura que cae en una sola semana (la meta: ≤ 15 %)."""
    sem, _, _ = caducidades_por_semana(fechas, dias, reparto, hoy)
    total = sum(sem.values())
    return round(100 * max(sem.values()) / total, 1) if total else 0.0


def _taxonomia(R: dict):
    """La taxonomía cerrada (para traducir los géneros del artista); sin ella, el artista queda sin `genero`."""
    from .clasificar import Taxonomia
    from .config import cargar_yaml
    try:
        return Taxonomia(cargar_yaml(R["taxonomia"]))
    except (KeyError, OSError, TypeError):
        return None


# ---------------------------------------------------------------- biografía (Wikidata → Wikipedia, por lotes, API oficial)
def _recortar(texto: str, maximo: int) -> str:
    """Hasta `maximo` caracteres, cortando en el final de una frase si es posible."""
    t = " ".join((texto or "").split())
    if len(t) <= maximo:
        return t
    corte = max(t.rfind(". ", 0, maximo), t.rfind("! ", 0, maximo), t.rfind("? ", 0, maximo))
    return t[:corte + 1] if corte > maximo // 3 else t[:maximo].rstrip() + "…"
