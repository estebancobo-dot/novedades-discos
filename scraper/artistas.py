"""Datos de cada artista publicado (W7): origen (J4: ciudad y país), discografía (J6: álbumes, EP, directos…) de
MusicBrainz y popularidad de cada disco (J5) de ListenBrainz.

- Origen: la ficha del artista en MusicBrainz ("begin-area" y "area"/"country"). Se reutiliza la respuesta que ya
  guardó el enriquecimiento (data/cache/http, sin mirar su edad: el origen no cambia); si no está, se pide.
- Discografía: los "release-groups" del artista (MusicBrainz, 1 petición/s). Se guarda en data/cache/artistas.json
  y se vuelve a pedir pasados `refrescar_discografia_dias`. Como mucho `max_consultas` por ejecución (reanudable:
  la siguiente sigue por donde se quedó).
- Popularidad: oyentes y escuchas de cada disco (ListenBrainz, en lotes; sin clave).
- Fama del artista (4-dic, para poner primero los discos conocidos): oyentes del artista en ListenBrainz (en lotes)
  y seguidores en Deezer (1 consulta por artista; su número de Deezer sale de las canciones del disco ya guardadas).
  Se guarda en data/fama_artistas.json y se vuelve a pedir pasados `fama.refrescar_dias`.
  Solo esta parte:  python -m scraper.artistas --solo-fama

Salidas: data/artistas.json (por MBID), data/popularidad.json (por MBID del disco) y data/fama_artistas.json. La web las lee (scraper/web.py).
Todo configurable en data/config.yaml → artistas. Sin datos inventados: si no hay MBID o la fuente no lo sabe, no
se pone nada."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
import threading
import urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .cache_almacen import registro_guardado
from .config import RAIZ, cargar_config, ruta
from .consolidar import quitar_artistas_especiales
from .artistas_estado import Estado, Plazo, agotado, huella
from .http import Bloqueado, Caida, Navegador, Prohibido, guardar_json
from . import wikidata_artistas as W
from .musicbrainz import url_ficha
from .punto_control import registrar, registrar_guardado, volcar_unidades     # N9.301: si paran la fase a mitad (SIGTERM), se guarda lo que hay en memoria

API_MB = "https://musicbrainz.org/ws/2/"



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
    r = registro_guardado(nav, url)
    try:
        return json.loads(r["texto"]) if r and r.get("estado") == 200 else None
    except (ValueError, KeyError, TypeError):
        return None


VERSION_FICHA = 2          # N9.100: las fichas guardadas con otra versión se recargan, escalonadas (`wd_max_por_ejecucion`)
def _anio(x) -> str | None:
    return (x or "")[:4] or None


def generos_de(info: dict, tax, maximo: int = 3) -> list[str]:
    """`genero` del artista: los géneros de MusicBrainz (más votados primero) traducidos a la taxonomía cerrada
    (ids de data/taxonomia.yaml). Lo que no encaja se descarta: nunca se crea un subgénero."""
    if tax is None:
        return []
    from .mapear import por_palabras
    res: list[str] = []
    for g in sorted(info.get("genres") or [], key=lambda g: -(g.get("count") or 0)):
        sid = por_palabras(g.get("name") or "", tax)
        if sid and sid not in res:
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


def origen(info: dict, tax=None, cfg: dict | None = None) -> dict:
    """{ciudad, pais (código ISO), tipo, inicio, fin, genero, miembros, miembro_de, colaboraciones, wikidata} a partir de la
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
            "genero": generos_de(info, tax, int(cfg.get("genero_max", 3)))}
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


def artista_deezer(canciones: list[dict], artista: str) -> int | None:
    """El número de Deezer del artista del disco: el que más se repite en sus canciones, prefiriendo el que se
    llama como el artista del disco (en una canción con invitados, el primero puede ser otro)."""
    from .util import similitud
    ids = Counter()
    nombres = {}
    for c in canciones or []:
        a = c.get("artist") or {}
        if a.get("id"):
            ids[a["id"]] += 1
            nombres[a["id"]] = a.get("name") or ""
    if not ids:
        return None
    iguales = [i for i in ids if similitud(nombres[i], artista) >= 0.85]
    return max(iguales or ids, key=lambda i: ids[i])


def _guardar_fama(p: str, fama: dict, candado: threading.Lock) -> None:
    with candado:
        guardar_json(p, fama, ensure_ascii=False, indent=0, sort_keys=True)


def _fama_lb(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock, plazo: Plazo | None = None) -> str | None:
    """ListenBrainz: oyentes de cada artista, en lotes (sin clave). Devuelve el motivo si la web bloquea."""
    mbids = sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    hoy = dt.date.today()
    fama.setdefault("lb_fecha", {})
    dias_lb = int(cfg.get("refrescar_lb_dias", 14))               # T-A5: pedir solo nuevos o con dato de más de N días
    mbids_pedir = [m for m in mbids if caducado(fama["lb_fecha"].get(m), dias_lb, m, hoy, dias_lb)]
    lote = int(cfg.get("lote", 100))
    url = cfg.get("url_listenbrainz", "https://api.listenbrainz.org/1/popularity/artist")
    hechos = 0
    for j in range(0, len(mbids_pedir), lote):
        if agotado(plazo):
            print("  fama: se acabó el presupuesto de minutos; lo que falta sigue en la próxima ejecución")
            break
        try:
            datos = _json_lb(nav, url, {"artist_mbids": mbids_pedir[j:j + lote]})
        except (Bloqueado, Prohibido) as e:      # regla del usuario: parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            return str(e)
        except ConnectionError as e:             # no es imprescindible: se avisa y se sigue
            print(f"  fama: lote {j // lote + 1} de ListenBrainz sin respuesta ({e})")
            continue
        hechos += len(mbids_pedir[j:j + lote])
        with candado:
            for x in datos:
                if x.get("artist_mbid"):
                    fama["lb"][x["artist_mbid"]] = x.get("total_user_count") or 0
                    fama["lb_fecha"][x["artist_mbid"]] = hoy.isoformat()
    if plazo:
        plazo.pendientes = len(mbids_pedir) - hechos
    print(f"fama: {sum(1 for m in mbids if fama['lb'].get(m))} artistas con oyentes en ListenBrainz (de {len(mbids)}; {len(mbids_pedir)} pedidos)")
    return None


def enlazar_deezer(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock) -> list[int]:
    """Los artistas sin enlace con Deezer (sus discos no están allí: conciertos, reediciones) salían sin foto ni seguidores: 1.883 el 22-dic,
    Queen y Metallica entre ellos. Su número se pide a Wikidata, en lotes, y se guarda en `fama["dz_mb"]` {mbid: {id?, f}}. Devuelve los números."""
    hoy, dias, lote = dt.date.today(), int(cfg.get("refrescar_enlace_dias", 180)), int(cfg.get("lote_enlace", 400))
    con, todos_ = set(), []
    for d in discos:
        m = principal(d)
        if m:
            todos_.append(m)
            if fama["dz_disco"].get(str((d.get("deezer") or {}).get("id"))):
                con.add(m)
    enlaces = fama.setdefault("dz_mb", {})
    sin = [m for m in dict.fromkeys(todos_) if m not in con]
    pedir = [m for m in sin if caducado((enlaces.get(m) or {}).get("f"), dias, m, hoy, 60)]
    for j in range(0, len(pedir), lote):
        try:
            r = W.deezer_por_mbid(nav, pedir[j:j + lote])
        except (Bloqueado, Prohibido) as e:              # regla del usuario: parar y avisar; Deezer sigue con lo que ya sabe
            print(f"  ⚠ Wikidata bloquea: {e}. Se para y se avisa.")
            break
        except ConnectionError as e:
            print(f"  fama Deezer: Wikidata sin respuesta ({e}); se pide en la próxima ejecución")
            break
        if r is None:
            print(f"  fama Deezer: falló la consulta a Wikidata de {len(pedir[j:j + lote])} artistas; se repite en la próxima ejecución")
            continue
        with candado:
            for m in pedir[j:j + lote]:
                enlaces[m] = {"f": hoy.isoformat(), **({"id": r[m]} if m in r else {})}
    ids = [enlaces[m]["id"] for m in sin if (enlaces.get(m) or {}).get("id")]
    if sin:
        print(f"fama: {len(ids)} de {len(sin)} artistas sin disco en Deezer, enlazados por Wikidata")
    return ids


def foto_deezer(info: dict) -> str:
    """El identificador de la foto en el servidor de imágenes de Deezer ('' = no tiene): la web la pide directamente (medido el 22-dic: 0,2 s en vez
    de 1 s pasando por api.deezer.com, que contesta con otra dirección). Es un enlace, no una copia: sus condiciones no dejan copiarla."""
    m = re.search(r"/artist/([0-9a-f]{32})/", info.get("picture_big") or "")
    return m[1] if m else ""


def _fama_dz(cfg: dict, discos: list[dict], nav: Navegador, fama: dict, candado: threading.Lock, p: str, plazo: Plazo | None = None) -> str | None:
    """Deezer: el número del artista sale de las canciones del disco (ya guardadas) y sus seguidores, de su ficha."""
    hoy = dt.date.today()
    refrescar, maximo = int(cfg.get("refrescar_dias", 90)), int(cfg.get("max_consultas_deezer", 4000))
    consultas, cortado = 0, False
    enlazados = enlazar_deezer(cfg, discos, nav, fama, candado) if cfg.get("enlazar_wikidata", True) else []
    for i, d in enumerate([*discos, *({"_dz": a} for a in dict.fromkeys(enlazados))]):
        if agotado(plazo):
            cortado = True
            print("  fama Deezer: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        alb = (d.get("deezer") or {}).get("id")
        if not alb and not d.get("_dz"):
            continue
        k = str(alb)
        if alb and k not in fama["dz_disco"]:
            url = f"https://api.deezer.com/album/{alb}/tracks?limit=100"
            r = _cache_http(nav, url)
            if r is None and consultas < maximo:
                try:
                    pag = nav.get(url, usar_cache=True, acepta="application/json")
                    consultas += 1
                    r = json.loads(pag.texto) if pag.estado == 200 else None
                except (Bloqueado, Prohibido) as e:      # regla del usuario: parar y avisar
                    print(f"  ⚠ Deezer bloquea: {e}. Se para y se avisa.")
                    return str(e)
                except (ConnectionError, ValueError):
                    r = None
            aid = artista_deezer((r or {}).get("data") or [], d.get("artista") or "")
            if aid:
                with candado:
                    fama["dz_disco"][k] = aid
        aid = d.get("_dz") or fama["dz_disco"].get(k)
        if not aid:
            continue
        e = fama["dz"].get(str(aid)) or {}
        if e.get("fecha") and "foto" in e and (hoy - dt.date.fromisoformat(e["fecha"])).days <= refrescar:
            continue
        if consultas >= maximo:
            cortado = True
            break
        try:
            pag = nav.get(f"https://api.deezer.com/artist/{aid}", usar_cache=True, acepta="application/json")
            consultas += 1
            info = json.loads(pag.texto) if pag.estado == 200 else {}
        except (Bloqueado, Prohibido) as e:
            print(f"  ⚠ Deezer bloquea: {e}. Se para y se avisa.")
            return str(e)
        except (ConnectionError, ValueError):
            continue
        if "nb_fan" in info:
            with candado:
                fama["dz"][str(aid)] = {"fans": info["nb_fan"], "foto": foto_deezer(info), "fecha": hoy.isoformat()}
        if consultas % 200 == 0:
            _guardar_fama(p, fama, candado)
            print(f"  fama: {i}/{len(discos)} discos · {consultas} consultas a Deezer", flush=True)
    print(f"fama: {len(fama['dz'])} artistas con seguidores en Deezer · {consultas} consultas")
    if plazo:
        plazo.pendientes = 1 if cortado else 0
    return None


def fama_artistas(config: dict, discos: list[dict], nav: Navegador) -> dict:
    """Oyentes de cada artista en ListenBrainz y seguidores en Deezer → data/fama_artistas.json
    {lb: {mbid: oyentes}, dz: {id_deezer: {fans, foto, fecha}}, dz_disco: {id_album_deezer: id_artista_deezer}}.
    T-A10: ListenBrainz y Deezer van a la vez (un hilo por servidor)."""
    cfg = (config.get("artistas") or {}).get("fama") or {}
    p = ruta(config["rutas"].get("fama_artistas", "data/fama_artistas.json"))
    fama = _leer_json(p, {})
    fama.setdefault("lb", {}), fama.setdefault("dz", {}), fama.setdefault("dz_disco", {})
    if not cfg.get("activo", True):
        return fama
    candado = threading.Lock()
    with ThreadPoolExecutor(2) as ex:
        f1 = ex.submit(_fama_lb, cfg, discos, nav, fama, candado)
        f2 = ex.submit(_fama_dz, cfg, discos, nav, fama, candado, p)
        f1.result(), f2.result()
    _guardar_fama(p, fama, candado)
    return fama


def parecidos_locales(cache: dict, mbids: list[str], datos: dict, maximo: int = 12, minimo_generos: int = 1) -> int:
    """N9.314, plan B sin red: a los artistas a los que ListenBrainz ya contestó SIN parecidos (`p` vacío) les pone los de nuestra caché
    que comparten miembros / grupos (pesan 10) o géneros de la taxonomía (pesan 1); hace falta algún lazo o `minimo_generos` géneros.
    Marca `o: "local"` para que se vea de dónde salen y no se confundan con los de ListenBrainz. Devuelve cuántos artistas rellena."""
    nuestros = set(mbids)
    lazos, generos = {}, {}
    for m in nuestros:
        o = (cache.get(m) or {}).get("origen") or {}
        lazos[m] = {x.get("m") for k in ("miembros", "miembro_de") for x in o.get(k) or [] if x.get("m")}
        generos[m] = set(o.get("genero") or [])
    por_lazo: dict[str, list[str]] = {}
    por_genero: dict[str, list[str]] = {}
    for m in sorted(nuestros):
        for z in lazos[m]:
            por_lazo.setdefault(z, []).append(m)
        for g in generos[m]:
            por_genero.setdefault(g, []).append(m)
    n = 0
    for m in sorted(nuestros):
        e = datos.get(m)
        if not e or e.get("p") or not e.get("f"):          # solo los que ListenBrainz ya contestó y dejó vacíos
            continue
        puntos: Counter = Counter()
        gen_com: Counter = Counter()
        for z in lazos[m]:
            for x in por_lazo.get(z, ()):
                if x != m:
                    puntos[x] += 10
        for g in generos[m]:
            for x in por_genero.get(g, ()):
                if x != m:
                    puntos[x] += 1
                    gen_com[x] += 1
        buenos = [x for x in puntos if puntos[x] >= 10 or gen_com[x] >= minimo_generos]
        elegidos = sorted(buenos, key=lambda x: (-puntos[x], x))[:maximo]
        lista = [{"m": x, "n": (cache.get(x) or {}).get("nombre")} for x in elegidos if (cache.get(x) or {}).get("nombre")]
        if lista:
            e["p"], e["o"] = lista, "local"
            n += 1
    return n


def parecidos_artistas(config: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None) -> dict:
    """N9.31: artistas parecidos de cada artista (ListenBrainz «similar-artists», API gratuita sin clave) →
    data/parecidos_artistas.json {mbid: {"f": fecha, "p": [{"m": mbid, "n": nombre}]}}. Cada ejecución consulta como mucho
    `maximo` artistas (los sin dato o con el dato más viejo) y para ante un 429; la siguiente sigue por donde se quedó."""
    cfg = (config.get("artistas") or {}).get("parecidos") or {}
    p = ruta(config["rutas"].get("parecidos_artistas", "data/parecidos_artistas.json"))
    datos = _leer_json(p, {})
    registrar_guardado(p, datos)
    if not cfg.get("activo", True):
        return datos
    hoy = dt.date.today()
    vence, reparto = int(cfg.get("refrescar_dias", 90)), int(cfg.get("reparto_caducidad_dias", 60))
    mbids = sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    pendientes = sorted((m for m in mbids if m not in datos or caducado(datos[m].get("f"), vence, m, hoy, reparto)), key=lambda m: datos.get(m, {}).get("f", ""))
    url = cfg.get("url", "https://labs.api.listenbrainz.org/similar-artists/json")
    hechos = 0
    cada = int(cfg.get("guardar_cada", 200))
    a_pedir = pendientes[:int(cfg.get("maximo", 600))]
    respondidos = 0
    for m in a_pedir:
        if agotado(plazo):           # N9.314: carril propio con presupuesto; lo que falta sigue mañana (el dato lleva fecha por artista)
            print("  parecidos: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        try:
            r = _json_lb(nav, f"{url}?artist_mbids={m}&algorithm={cfg['algoritmo']}")
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  parecidos: ListenBrainz bloquea ({e}). Se para.")
            break
        except ConnectionError as e:
            print(f"  parecidos: sin respuesta ({e})")
            continue
        respondidos += 1
        datos[m] = {"f": hoy.isoformat(), "p": [{"m": x["artist_mbid"], "n": x["name"]} for x in (r or [])[:int(cfg.get("guardar", 12))]
                                                 if x.get("artist_mbid") and x.get("name")]}
        hechos += 1
        if cada and hechos % cada == 0:                  # N9.301: el bucle dura ~50 min; el punto de control periódico sube lo que haya en disco
            guardar_json(p, datos, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:
        plazo.pendientes = len(pendientes) - respondidos
    loc = cfg.get("local") or (config.get("artistas") or {}).get("parecidos_local") or {}
    if loc.get("activo", True):             # plan B local: solo para los vacíos; sin red
        cache_art = _leer_json(ruta(config["rutas"].get("cache_artistas", "data/cache/artistas.json")), {})
        n_loc = parecidos_locales(cache_art, mbids, datos, int(loc.get("maximo", 12)), int(loc.get("minimo_generos", 1)))
        if n_loc:
            print(f"parecidos: {n_loc} artistas sin parecidos en ListenBrainz los reciben de la caché local (géneros / miembros)")
    guardar_json(p, datos, ensure_ascii=False, indent=0, sort_keys=True)
    print(f"parecidos: {hechos} artistas consultados ahora · {sum(1 for v in datos.values() if v.get('p'))} con parecidos de {len(mbids)}")
    return datos


def _indice_volcado(cfg: dict, R: dict, hoy: dt.date):
    """N9.312: el índice del volcado de artistas (`volcado_mb.IndiceArtistas`) si está activo, existe, entero y con menos de `max_dias`
    (data/volcados.yaml); si no, None y todo va por la API como siempre."""
    if not (cfg.get("volcado") or {}).get("activo", True) or not R.get("indice_volcado_artistas"):
        return None
    from .config import cargar_yaml
    from .volcado_mb import IndiceArtistas
    p = ruta(R["indice_volcado_artistas"])
    if not os.path.exists(p):
        return None
    ind = IndiceArtistas.cargar(p)
    try:
        maximo = int((cargar_yaml("data/volcados.yaml") or {}).get("max_dias", 14))
    except (OSError, ValueError):
        maximo = 14
    edad = ind.edad_dias(hoy) if ind else None
    if ind is None or edad is None or edad > maximo:
        print(f"artistas: índice del volcado {'viejo (' + str(edad) + ' días)' if ind else 'dañado o cortado'}: se usa la API")
        return None
    print(f"artistas: índice del volcado {ind.volcado}: {len(ind.fichas)} fichas (de {edad} días)")
    return ind


def _discografias(cfg: dict, R: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None) -> str | None:
    """Origen y discografía de cada artista (MusicBrainz, ≤ 1/s). Devuelve el motivo si la web bloquea."""
    hoy = dt.date.today()
    vol = _indice_volcado(cfg, R, hoy)          # N9.312: ficha y discografía del volcado; la API solo para los que no están
    tax = _taxonomia(R)
    p_cache = ruta(R.get("cache_artistas", "data/cache/artistas.json"))
    cache = _leer_json(p_cache, {})
    registrar_guardado(p_cache, cache)
    tipos = cfg.get("tipos_discografia") or ["Album", "EP"]
    refrescar = int(cfg.get("refrescar_discografia_dias", 60))
    maximo = int(cfg.get("max_consultas", 4000))

    maxart = int(cfg.get("max_artistas_disco", 4))                 # N9.103-5.6: todos los artistas del disco, no solo el primero
    mbids = Counter(m for d in discos for m in todos(d, maxart))
    print(f"artistas: {len(mbids)} con identificador de MusicBrainz (de {len(discos)} discos)")
    consultas, bloqueo = 0, None
    estado_ultimo: int | None = None        # N9.313: cómo contestó la última petición (404 = no existe; 5xx / sin respuesta = fallo temporal)
    caida = False                           # el cortacircuitos de la capa común dio MusicBrainz por caído en esta ejecución
    seguidos, max_seguidos = 0, int(cfg.get("fallos_seguidos_mb", 30))
    sin_hacer = temporales = 0              # artistas que quedaron con trabajo por hacer (plazo, tope, fallo temporal)

    def pedir(url: str) -> dict | None:
        nonlocal consultas, bloqueo, estado_ultimo, caida, seguidos
        estado_ultimo = None
        if bloqueo or caida or consultas >= maximo:
            return None
        try:
            r = nav.get(url, usar_cache=True, acepta="application/json")
        except Bloqueado as e:              # regla del usuario: parar y avisar, sin intentar saltárselo
            bloqueo = str(e)
            print(f"  ⚠ MusicBrainz bloquea: {e}. Se para y se avisa.")
            return None
        except Caida as e:
            caida = True
            print(f"  ⚠ MusicBrainz caído en esta ejecución ({e}): se deja el bucle sin marcar fallos")
            return None
        except ConnectionError:
            seguidos += 1
            return None
        estado_ultimo = r.estado
        if not getattr(r, "desde_cache", False):
            consultas += 1                  # solo cuentan las peticiones de verdad, no las respuestas de la caché
        seguidos = 0 if r.estado == 200 else seguidos + 1
        if r.estado != 200:
            return None
        try:
            return json.loads(r.texto)
        except ValueError:
            return None

    reparto = int(cfg.get("reparto_caducidad_dias", 60))            # T-A4 / N9.103-5.5: el reparto cubre la caducidad entera
    dias_ficha = int(cfg.get("refrescar_ficha_dias", 180))          # N9.103-5.5: la ficha (origen, miembros…) también caduca
    reparto_ficha = int(cfg.get("reparto_ficha_dias", 90))
    wd_tope = int(cfg.get("wd_max_por_ejecucion", 1000))            # T-A1: recarga escalonada (por versión o por caducidad)
    reintento_fallo = int(cfg.get("reintento_fallo_dias", 30))      # T-A3
    pagina = 100
    max_paginas = int(cfg.get("max_paginas_discografia", 5))        # T-A8
    wd_recargas = 0
    orden = sorted(mbids, key=lambda x: (-mbids[x], x))          # N9.313: con el mismo nº de discos, por MBID: el orden no cambia entre ejecuciones
    for i, m in enumerate(orden):
        volcar_unidades(i, len(orden), "fichas_y_discografias")        # N9.317: progreso (se escribe como mucho cada 5 s)
        if bloqueo or caida or consultas >= maximo or agotado(plazo) or seguidos >= max_seguidos:
            sin_hacer = len(orden) - i
            if seguidos >= max_seguidos:
                print(f"  ⚠ {seguidos} fallos seguidos de MusicBrainz: se deja el bucle (sin marcar fallo; sigue en la próxima ejecución)")
            elif agotado(plazo):
                print("  fichas: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        e = cache.get(m) or {}
        if e.get("origen") is not None and not e.get("fecha_ficha"):
            e["fecha_ficha"] = fecha_repartida(m, dias_ficha, hoy)   # N9.103-5.5: ficha sin fecha → se reparte, no caduca toda junta
        falta_origen = "origen" not in e
        falta_wd = not falta_origen and (e.get("wd_visto") != VERSION_FICHA or caducado(e.get("fecha_ficha"), dias_ficha, m, hoy, reparto_ficha))
        info = vol.ficha(m) if vol else None                   # N9.538: lo que está en la copia de MusicBrainz no gasta el tope (no se pide nada)
        if falta_wd and not info and wd_recargas >= wd_tope:
            falta_wd = False
        fallo_reciente = e.get("fallo") and not caducado(e["fallo"], reintento_fallo, m, hoy)
        if (falta_origen or falta_wd) and not fallo_reciente:
            url = url_ficha(m)          # N9.103-5.3: la misma URL que usa recoger → su respuesta ya está en la caché
            if info:
                e["fuente_ficha"] = "volcado"
            else:
                wd_recargas += 1 if falta_wd else 0
                info = _cache_http(nav, url) or pedir(url)
                e.pop("fuente_ficha", None)
            if info:
                e["nombre"], e["origen"], e["wd_visto"] = info.get("name"), origen(info, tax, cfg), VERSION_FICHA
                e["fecha_ficha"] = hoy.isoformat()
                e.pop("fallo", None)
            elif not bloqueo and consultas < maximo and estado_ultimo == 404:
                e["fallo"] = hoy.isoformat()                         # T-A3: no repetir cada día un 404 (N9.313: solo con 404; un 5xx o un corte se reintenta)
            else:
                temporales += 1
        gratis = vol and m in vol.fichas and "rg_total" not in e           # N9.538: leída con una sola página y ahora la copia la tiene entera
        if gratis or caducado(e.get("fecha_discografia"), refrescar, m, hoy, reparto) or necesita_repaginar(e, pagina, max_paginas):
            grupos, total, off, completo = [], None, 0, True
            if vol and m in vol.fichas:                    # N9.312: el volcado trae TODOS sus release-groups (sin páginas ni tope)
                grupos = vol.grupos(m)
                total = len(grupos)
                e["fuente_discografia"] = "volcado"
            else:
                e.pop("fuente_discografia", None)
            for _ in range(0 if e.get("fuente_discografia") == "volcado" else max_paginas):
                sufijo = f"&offset={off}" if off else ""          # la primera página conserva su URL (caché ya hecha)
                d = pedir(f"{API_MB}release-group?artist={m}&limit={pagina}{sufijo}&fmt=json")
                if d is None:
                    completo = False
                    break
                grupos += d.get("release-groups") or []
                total = d.get("release-group-count") or len(grupos)
                off += pagina
                if off >= total:
                    break
            if completo and total is not None:
                e["discografia"] = discografia(grupos, tipos)
                e["fecha_discografia"] = hoy.isoformat()
                e["rg_total"], e["rg_leidos"] = total, len(grupos)   # N9.103-5.7: cuántos release-groups hay y cuántos se leyeron
                if total > len(grupos):
                    e["truncada"] = True
                else:
                    e.pop("truncada", None)                           # N9.103-5.7: ya completa → sin marca vieja
            else:
                temporales += 1
        if e:
            cache[m] = e
        if i % 100 == 0:
            guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
            lat = (getattr(nav, "latencias_ms", {}) or {}).get("musicbrainz.org")
            print(f"  {i}/{len(mbids)} · {consultas} consultas" + (f" · {sum(lat) // len(lat)} ms por petición" if lat else ""), flush=True)
    for m, perfil in (vol.perfiles if vol else {}).items():      # N9.412: texto de Discogs, para los que no tienen Wikipedia
        if m in cache:
            cache[m]["perfil"] = perfil
    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:                                        # N9.313: los artistas con ficha o discografía sin hacer (al volver a pasar, se retoman por su fecha)
        plazo.pendientes = sin_hacer + temporales
    con_origen = sum(1 for m in mbids if (cache.get(m) or {}).get("origen", {}).get("pais"))
    con_disco = sum(1 for m in mbids if (cache.get(m) or {}).get("discografia"))
    print(f"artistas: {sum(1 for m in mbids if m in cache)} guardados · con país {con_origen} · con discografía {con_disco} · {consultas} consultas"
          + (f" · BLOQUEO: {bloqueo}" if bloqueo else ""))
    return bloqueo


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


def biografias(config: dict, cache_artistas: dict, nav: Navegador, plazo: Plazo | None = None) -> str | None:
    """N9.40/N9.100: biografía corta de cada artista con ficha de Wikidata → data/cache/bio_artistas.json
    {Qxxx: {t: texto, u: url de Wikipedia, f: fecha}} (u/t ausentes = no hay artículo; se reintenta a `reintento_dias`).
    Solo la API oficial por lotes (Wikidata `wbgetentities`, 50 ids; Wikipedia `extracts`, 20 títulos), sin leer HTML.
    Como mucho `maximo` artistas por ejecución (los de más discos primero). Devuelve el motivo si la web bloquea."""
    cfg = (config.get("artistas") or {}).get("biografia") or {}
    if not cfg.get("activo", True):
        return None
    p = ruta(config["rutas"].get("cache_bio_artistas", "data/cache/bio_artistas.json"))
    cache = _leer_json(p, {})
    registrar_guardado(p, cache)
    hoy = dt.date.today()
    refrescar, reintento = int(cfg.get("refrescar_dias", 180)), int(cfg.get("reintento_dias", 30))
    reparto = int(cfg.get("reparto_caducidad_dias", 30))
    qs = sorted({v["origen"]["wikidata"] for v in cache_artistas.values()
                 if (v.get("origen") or {}).get("wikidata", "").startswith("Q")})
    def toca(q):
        e = cache.get(q)
        return not e or caducado(e.get("f"), refrescar if e.get("t") else reintento, q, hoy, reparto)
    por_hacer = [q for q in qs if toca(q)]
    pendientes = por_hacer[:int(cfg.get("maximo", 2000))]
    if plazo:
        plazo.pendientes = 0
    if not pendientes:
        if plazo:
            plazo.pendientes = 0
        if not os.path.exists(p):                       # N9.103-5.2: el fichero existe tras la carga aunque no haya nada que pedir
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            guardar_json(p, cache, ensure_ascii=False, indent=0, sort_keys=True)
        return None
    api_wd, api_wp = cfg.get("api_wikidata", "https://www.wikidata.org/w/api.php"), cfg.get("api_wikipedia", "https://en.wikipedia.org/w/api.php")
    lote_wd, lote_wp = min(50, int(cfg.get("lote_wikidata", 50))), min(20, int(cfg.get("lote_wikipedia", 20)))
    maximo_car, bloqueo = int(cfg.get("caracteres", 600)), None
    titulos: dict[str, str] = {}
    sp = cfg.get("sparql") or {}                        # N9.314: títulos de Wikipedia por SPARQL en lotes (cientos de Q por consulta)
    lote_sp = max(int(sp.get("lote", 300)), 1) if sp.get("activo", False) else 0
    try:
        j = 0
        while j < len(pendientes):
            if agotado(plazo):
                print("  biografías: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
                break
            lote = pendientes[j:j + (lote_sp or lote_wd)]
            j += len(lote)
            filas = None
            if lote_sp:
                try:
                    filas = W.traer_lote(nav, lote, sp.get("url") or W.URL_SPARQL)
                except ConnectionError as e:
                    print(f"  biografías: SPARQL sin respuesta ({e}); se usa la API por lotes de {lote_wd}")
                if filas is None:
                    print(f"  biografías: la consulta SPARQL de {len(lote)} falló; se usa la API por lotes de {lote_wd}")
            if filas is not None:
                for q in lote:
                    t = (filas.get(q) or {}).get("enwiki")
                    if t:
                        titulos[q] = t
                    else:
                        cache[q] = {"f": hoy.isoformat()}             # sin artículo en inglés (o sin entidad): no se repite hasta `reintento_dias`
                continue
            for k in range(0, len(lote), lote_wd):
                sub = lote[k:k + lote_wd]
                pag = nav.get(f"{api_wd}?action=wbgetentities&ids={'|'.join(sub)}&props=sitelinks&sitefilter=enwiki&format=json&maxlag=5", usar_cache=True, acepta="application/json")
                ents = (json.loads(pag.texto) if pag.estado == 200 else {}).get("entities") or {}
                for q in sub:
                    t = ((ents.get(q) or {}).get("sitelinks") or {}).get("enwiki", {}).get("title")
                    if t:
                        titulos[q] = t
                    elif q in ents:
                        cache[q] = {"f": hoy.isoformat()}                 # sin artículo en inglés: no se repite hasta `reintento_dias`
        por_titulo: dict[str, list[str]] = {}
        for q, t in titulos.items():
            por_titulo.setdefault(t, []).append(q)
        nombres = sorted(por_titulo)
        for j in range(0, len(nombres), lote_wp):
            if agotado(plazo):
                break
            lote = nombres[j:j + lote_wp]
            url = (f"{api_wp}?action=query&prop=extracts&exintro=1&explaintext=1&exlimit=max&redirects=1&format=json&formatversion=2"
                   f"&maxlag=5&titles={'|'.join(urllib.parse.quote(t) for t in lote)}")
            pag = nav.get(url, usar_cache=True, acepta="application/json")
            consulta = (json.loads(pag.texto) if pag.estado == 200 else {}).get("query") or {}
            redir = {x["from"]: x["to"] for x in (consulta.get("normalized") or []) + (consulta.get("redirects") or []) if x.get("from")}
            paginas = {x.get("title"): x for x in consulta.get("pages") or []}
            for t in lote:
                destino = t
                for _ in range(3):
                    destino = redir.get(destino, destino)
                pg = paginas.get(destino) or {}
                texto = _recortar(pg.get("extract") or "", maximo_car) if not pg.get("missing") else ""
                for q in por_titulo[t]:
                    cache[q] = ({"t": texto, "u": "https://en.wikipedia.org/wiki/" + urllib.parse.quote((pg.get("title") or t).replace(" ", "_")),
                                 "f": hoy.isoformat()} if texto else {"f": hoy.isoformat()})
    except (Bloqueado, Prohibido) as e:      # parar y avisar
        print(f"  ⚠ Wikidata/Wikipedia bloquea: {e}. Se para y se avisa.")
        bloqueo = str(e)
    except (ConnectionError, ValueError) as e:
        print(f"  biografías: corte ({e}); lo hecho se guarda y la siguiente sigue")
    guardar_json(p, cache, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:
        plazo.pendientes = len(por_hacer) - sum(1 for q in pendientes if (cache.get(q) or {}).get("f") == hoy.isoformat())
    print(f"biografías: {sum(1 for e in cache.values() if e.get('t'))} con texto · {len(pendientes)} pedidas ahora")
    return bloqueo


# ---------------------------------------------------------------- N9.103-5.10: artistas sin MBID, por búsqueda con umbral
def elegir_por_busqueda(resultados: list[dict], nombre: str, umbral_nombre: float = 0.92, score_min: int = 95, margen: int = 10) -> dict | None:
    """Elige el artista de una búsqueda de MusicBrainz o ninguno (nunca se adivina). Vale un resultado si su nombre se parece al
    buscado (≥ `umbral_nombre`) y MusicBrainz le da ≥ `score_min`. Con dos candidatos válidos distintos (homónimos) solo si el mejor
    saca `margen` puntos al segundo; si no, es ambiguo y no se elige. → {m, nombre, score, confianza} o None."""
    from .util import similitud
    validos = []
    for a in resultados or []:
        sim = similitud(a.get("name"), nombre)
        try:
            score = int(a.get("score") or 0)
        except (TypeError, ValueError):
            score = 0
        if a.get("id") and sim >= umbral_nombre and score >= score_min:
            validos.append((score, sim, a))
    if not validos:
        return None
    validos.sort(key=lambda x: (-x[0], -x[1]))
    mejor = validos[0]
    if len(validos) > 1 and mejor[0] - validos[1][0] < margen:
        return None                                      # homónimos: no se mezcla
    return {"m": mejor[2]["id"], "nombre": mejor[2].get("name"), "score": mejor[0], "confianza": round(mejor[0] / 100 * mejor[1], 3)}


def nombres_sin_mbid(discos: list[dict]) -> Counter:
    """Nombre (tal como sale en el disco) → nº de discos, solo de discos SIN ningún artista identificado."""
    return Counter(d["artista"] for d in discos if d.get("artista") and not (d.get("mbid_artistas") or []))


def aplicar_resueltos(discos: list[dict], busqueda: dict) -> int:
    """Pone `mbid_artistas` en los discos sin él cuyo nombre se resolvió por búsqueda (en memoria; no toca discos.json). → nº de discos."""
    n = 0
    for d in discos:
        if d.get("mbid_artistas") or not d.get("artista"):
            continue
        r = busqueda.get(_clave_nombre(d["artista"]))
        if r and r.get("m"):
            d["mbid_artistas"] = [r["m"]]
            n += 1
    return n


def resolver_nombres(config: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None, ind=None) -> tuple[dict, str | None]:
    """Resuelve los nombres sin MBID → data/cache/artistas_busqueda.json. Primero con el índice del volcado (`ind`), sin preguntar: si un solo artista de todo
    MusicBrainz se llama así, es ese (22-dic: 2.338 de 2.343 aciertos con artistas conocidos, y las mismas 95 que dio la búsqueda); si no hay ninguno, no está.
    Los homónimos y los nombres que el índice no buscó van por búsqueda (artist/?query=, ≤ 1/s).
    {clave: {n, m|None, score, confianza, f}}. Solo `maximo` por ejecución (los de más discos primero); un «ninguno» se repite a
    los `reintento_dias`. Devuelve (los resueltos {clave: {m, confianza}}, motivo si la web bloquea)."""
    cfg = (config.get("artistas") or {}).get("resolver_nombres") or {}
    p = ruta(config["rutas"].get("cache_artistas_busqueda", "data/cache/artistas_busqueda.json"))
    cache = _leer_json(p, {})
    registrar_guardado(p, cache)
    bloqueo = None
    if cfg.get("activo", True):
        hoy = dt.date.today()
        reint, refresco = int(cfg.get("reintento_dias", 90)), int(cfg.get("refrescar_dias", 365))
        por_clave: dict[str, tuple[str, int]] = {}
        for nombre, n in nombres_sin_mbid(discos).items():
            k = _clave_nombre(nombre)
            if k and (k not in por_clave or n > por_clave[k][1]):
                por_clave[k] = (nombre, n)
        hechos, quedan, sin_preguntar = 0, 0, 0
        for k, (nombre, _) in sorted(por_clave.items(), key=lambda x: (-x[1][1], x[0])):
            e = cache.get(k)
            ids = ind.por_nombre(nombre) if ind else None
            if e and not caducado(e.get("f"), refresco if e.get("m") else reint, k, hoy, 30) and (e.get("m") or ids is None or len(ids) != 1):
                continue
            if ids is not None and len(ids) < 2:
                cache[k] = {"n": nombre, "f": hoy.isoformat(), **({"m": ids[0], "confianza": 0.95} if ids else {"m": None})}
                sin_preguntar += 1
                continue
            if hechos >= int(cfg.get("maximo", 300)) or agotado(plazo):
                quedan += 1                       # N9.313: con tope o sin minutos, los que faltan se cuentan y siguen en la próxima ejecución
                continue
            try:
                r = nav.get(f"{API_MB}artist/?fmt=json&limit=5&query=" + urllib.parse.quote(f'artist:"{nombre}"'), usar_cache=True, acepta="application/json")
            except (Bloqueado, Prohibido) as ex:          # regla del usuario: parar y avisar
                bloqueo = str(ex)
                print(f"  ⚠ MusicBrainz bloquea: {ex}. Se para y se avisa.")
                break
            except ConnectionError:
                continue
            hechos += 1
            if r.estado != 200:
                continue
            try:
                lista = json.loads(r.texto).get("artists") or []
            except ValueError:
                continue
            el = elegir_por_busqueda(lista, nombre, float(cfg.get("umbral_nombre", 0.92)), int(cfg.get("score_min", 95)), int(cfg.get("margen", 10)))
            cache[k] = {"n": nombre, "f": hoy.isoformat(), **({"m": el["m"], "score": el["score"], "confianza": el["confianza"]} if el else {"m": None})}
        if plazo:
            plazo.pendientes = quedan
        if hechos or sin_preguntar:
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            guardar_json(p, cache, ensure_ascii=False, indent=0, sort_keys=True)
        print(f"resolver nombres: {sin_preguntar} con el índice del volcado, {hechos} búsquedas · {sum(1 for v in cache.values() if v.get('m'))} nombres resueltos de {len(cache)} buscados")
    return {k: {"m": v["m"], "confianza": v.get("confianza") or 0.0} for k, v in cache.items() if v.get("m")}, bloqueo


# ---------------------------------------------------------------- nombres, índice y salida
def conciliar_nombres(discos: list[dict], cache: dict) -> dict[str, list[str]]:
    """«Pretenders» sin MBID aunque existe «The Pretenders»: mbid → nombres con que aparece en discos sin identificar.
    El nombre se compara sin «The», sin acentos, con «&» = «and» (`util.normalizar`). Con dos artistas posibles no se adivina."""
    from .util import normalizar
    por_nombre: dict[str, set[str]] = {}
    for d in discos:
        if (m := principal(d)) and d.get("artista"):
            por_nombre.setdefault(normalizar(d["artista"]), set()).add(m)
    for m, e in cache.items():
        if e.get("nombre"):
            por_nombre.setdefault(normalizar(e["nombre"]), set()).add(m)
    alias: dict[str, set[str]] = {}
    for d in discos:
        if principal(d) or not d.get("artista"):
            continue
        ms = por_nombre.get(normalizar(d["artista"])) or set()
        if len(ms) == 1:
            alias.setdefault(next(iter(ms)), set()).add(d["artista"])
    return {m: sorted(ns) for m, ns in alias.items()}


def bandcamp_de(discos: list[dict]) -> dict[str, str]:
    """mbid → enlace del artista en Bandcamp (el que ya guardó `recoger`; sin peticiones nuevas)."""
    res: dict[str, str] = {}
    for d in discos:
        if (m := principal(d)) and d.get("enlace_artista_bandcamp"):
            res.setdefault(m, d["enlace_artista_bandcamp"])
    return res


def indice_artistas(salida: dict, discos: list[dict]) -> dict:
    """artistas/indice.json (A–Z ligero para la web): {v: 1, a: [[nombre, nº de discos nuestros]]} ordenado sin acentos.
    Pensado para < 200 KB comprimido: solo nombre y cuenta."""
    from .util import normalizar
    cuenta: Counter = Counter(d["artista"] for d in discos if d.get("artista"))
    return {"v": 1, "a": [[n, c] for n, c in sorted(cuenta.items(), key=lambda x: (normalizar(x[0]), x[0]))]}


# N9.103-5.13: los ficheros que escribe la fase para la web, en un solo sitio (clave de `rutas` → ruta por defecto).
# Al llegar el almacén (5.4) cambiará solo `exportar_artistas`; los 7 JSON se borrarán cuando el coordinador lo confirme.
FICHEROS_EXPORTADOS = {"artistas": "data/artistas.json", "indice_artistas": "data/artistas_indice.json",
                       "artistas_discos": "data/artistas_discos.json"}
FICHEROS_FASE = {**FICHEROS_EXPORTADOS, "fama_artistas": "data/fama_artistas.json", "parecidos_artistas": "data/parecidos_artistas.json",
                 "popularidad": "data/popularidad.json", "popularidad_estado": "data/popularidad_estado.json",
                 "cache_bio_artistas": "data/cache/bio_artistas.json", "cache_artistas_busqueda": "data/cache/artistas_busqueda.json",
                 "cache_artistas": "data/cache/artistas.json"}
# N9.103-5.13: código que ya no usa ningún camino de producción (solo pruebas). NO se borra todavía: lo comprueba
# tests/test_artistas_exportar.py (si alguien lo vuelve a usar o lo borra, la prueba avisa y se actualiza esta lista).
def exportar_artistas(config: dict, discos: list[dict], fama: dict | None = None, escribir: bool = True) -> dict:
    """UNA función para sacar los artistas: {artistas, indice, artistas_discos} a partir de lo ya guardado (sin peticiones).
    - artistas: la ficha de cada artista con MBID + `lb` (oyentes), `bandcamp`, `alias`, `bio` y `bio_url` dentro de `origen`
      (así `web.py` los copia a site/data/artistas sin cambiar).
    - indice: A–Z ligero (nombre, nº de discos nuestros).
    - artistas_discos (N9.103-5.6): discos de cada artista (todas las posiciones; una colaboración une el disco con cada integrante),
      con método y confianza.
    Con `escribir=False` solo calcula (así el almacén, 5.4, podrá guardar lo mismo sin pasar por ficheros)."""
    R = config["rutas"]
    cache = _leer_json(ruta(R.get("cache_artistas", "data/cache/artistas.json")), {})
    fama = fama if fama is not None else _leer_json(ruta(R.get("fama_artistas", "data/fama_artistas.json")), {})
    bios = _leer_json(ruta(R.get("cache_bio_artistas", "data/cache/bio_artistas.json")), {})
    maxart = int((config.get("artistas") or {}).get("max_artistas_disco", 4))
    mbids = {m for d in discos for m in todos(d, maxart)}
    alias, bandcamp = conciliar_nombres(discos, cache), bandcamp_de(discos)
    salida = {}
    for m in sorted(mbids):
        if m not in cache:
            continue
        e = dict(cache[m])
        o = dict(e.get("origen") or {})
        bio = bios.get(o.get("wikidata") or "") or {}
        bio = bio if bio.get("t") else e.pop("perfil", None) or {}
        e.pop("perfil", None)
        extra = {"lb": (fama.get("lb") or {}).get(m), "bandcamp": bandcamp.get(m), "alias": alias.get(m),
                 "bio": bio.get("t"), "bio_url": bio.get("u") if bio.get("t") else None}
        e["origen"] = {**o, **{k: v for k, v in extra.items() if v}}
        salida[m] = e
    busq = _leer_json(ruta(R.get("cache_artistas_busqueda", "data/cache/artistas_busqueda.json")), {})
    res = {"artistas": salida, "indice": indice_artistas(salida, discos),
           "artistas_discos": discos_por_artista(discos, {k: v for k, v in busq.items() if v.get("m")}, maxart)}
    if escribir:
        for clave, dato, kw in (("artistas", res["artistas"], dict(ensure_ascii=False, indent=0, sort_keys=True)),
                                ("indice_artistas", res["indice"], dict(ensure_ascii=False, separators=(",", ":"))),
                                ("artistas_discos", res["artistas_discos"], dict(ensure_ascii=False, separators=(",", ":"), sort_keys=True))):
            p = ruta(R.get(clave, FICHEROS_EXPORTADOS[clave]))
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            guardar_json(p, dato, **kw)
    return res


def componer_salida(config: dict, discos: list[dict], fama: dict | None = None) -> dict:
    """data/artistas.json (lo que lee la web) y compañía: envoltorio de `exportar_artistas` que devuelve solo las fichas."""
    return exportar_artistas(config, discos, fama)["artistas"]


def _popularidad(cfg: dict, R: dict, discos: list[dict], nav: Navegador, plazo: Plazo | None = None) -> str | None:
    """Popularidad (ListenBrainz): oyentes y escuchas de cada disco, en lotes. Devuelve el motivo si la web bloquea."""
    pop_cfg = cfg.get("popularidad") or {}
    if not pop_cfg.get("activo", True):
        return None
    from . import popularidad as P
    p_pop = ruta(R.get("popularidad", "data/popularidad.json"))
    p_est = ruta(R.get("popularidad_estado", "data/popularidad_estado.json"))
    pop, est = _leer_json(p_pop, {}), _leer_json(p_est, {})
    registrar_guardado(p_est, est)
    registrar_guardado(p_pop, pop)
    hoy = dt.date.today()
    rgs = [d["mbid"] for d in discos if d.get("mbid")]
    # N9.103-5.11: los que ya traían oyentes antes de existir el estado se anotan hoy repartidos (no se vuelven a pedir todos a la vez)
    for m in pop:
        est.setdefault(m, {"f": fecha_repartida(m, int(pop_cfg.get("refrescar_dias", 30)), hoy), "r": P.DATO})
    pend = [m for m in dict.fromkeys(rgs) if P.toca_preguntar(est, m, hoy, int(pop_cfg.get("refrescar_dias", 30)),
                                                              int(pop_cfg.get("sin_dato_dias", 90)), int(pop_cfg.get("reparto_caducidad_dias", 30)))]
    lote = int(pop_cfg.get("lote", 100))
    url = pop_cfg.get("url", "https://api.listenbrainz.org/1/popularity/release-group")
    ok, bloq, preguntados = 0, None, 0
    for j in range(0, len(pend), lote):
        if agotado(plazo):
            print("  popularidad: se acabó el presupuesto de minutos; el resto sigue en la próxima ejecución")
            break
        try:
            datos = _json_lb(nav, url, {"release_group_mbids": pend[j:j + lote]})
        except (Bloqueado, Prohibido) as e:      # parar y avisar
            print(f"  ⚠ ListenBrainz bloquea: {e}. Se para y se avisa.")
            bloq = str(e)
            break
        except ConnectionError as e:             # no es imprescindible: se avisa y se sigue con el resto
            print(f"  popularidad: lote {j // lote + 1} sin respuesta ({e})")
            continue
        ok += P.registrar_lote(pop, est, pend[j:j + lote], datos, hoy)[0]
        preguntados += len(pend[j:j + lote])
        cada = int(pop_cfg.get("guardar_cada_lotes", 10))
        if cada and (j // lote + 1) % cada == 0:        # N9.301: el punto de control periódico sube lo que haya en disco
            guardar_json(p_est, est, ensure_ascii=False, indent=0, sort_keys=True)
            guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    guardar_json(p_est, est, ensure_ascii=False, indent=0, sort_keys=True)
    guardar_json(p_pop, pop, ensure_ascii=False, indent=0, sort_keys=True)
    if plazo:
        plazo.pendientes = len(pend) - preguntados
    print(f"popularidad: {len(pop)} discos con oyentes en ListenBrainz (de {len(rgs)} con identificador; {len(pend)} preguntados ahora, {ok} con dato)")
    return bloq


def main(argv: list[str] | None = None) -> int:
    argv = argv or []
    config = cargar_config()
    cfg = config.get("artistas") or {}
    if not cfg.get("activo", True):
        print("artistas: desactivado en data/config.yaml")
        return 0
    R = config["rutas"]
    discos = _leer_json(ruta(R["discos"]), [])
    discos = quitar_artistas_especiales(discos["discos"] if isinstance(discos, dict) else discos, config)
    nav = Navegador(config, RAIZ)
    resueltos = {k: v for k, v in _leer_json(ruta(R.get("cache_artistas_busqueda", "data/cache/artistas_busqueda.json")), {}).items() if v.get("m")}
    aplicar_resueltos(discos, resueltos)             # N9.103-5.10: lo ya resuelto en cargas anteriores (sin peticiones)
    if "--solo-fama" in argv:
        fama_artistas(config, discos, nav)
        parecidos_artistas(config, discos, nav)          # T-A2: N9.31, antes nunca se llamaba desde la fase
        return 0
    # T-A10: un hilo por servidor (MusicBrainz / ListenBrainz / Deezer): el tiempo es el del más lento, no la suma.
    # Un bloqueo para solo al servidor que bloquea (cada uno lleva su propio ritmo y su propia parada).
    fama_cfg = cfg.get("fama") or {}
    fama_p = ruta(R.get("fama_artistas", "data/fama_artistas.json"))
    fama = _leer_json(fama_p, {})
    fama.setdefault("lb", {}), fama.setdefault("dz", {}), fama.setdefault("dz_disco", {})
    candado = threading.Lock()
    registrar_guardado(fama_p, fama, candado)          # N9.301: el `finally` de abajo NO corre con SIGTERM (os._exit): se vacía antes
    from .artistas_metricas import Medidor            # N9.103-5.12: segundos, peticiones, caché y errores de cada trabajo
    medidor = Medidor(nav)
    p_metricas = ruta(R.get("metricas_artistas", "data/metricas_artistas.json"))
    registrar(lambda: componer_salida(config, discos, fama))      # se ejecuta DESPUÉS de los guardados de arriba (artistas.json, índice…)
    registrar(lambda: medidor.guardar(p_metricas))
    W_LB, W_DZ, W_MB = ["api.listenbrainz.org", "labs.api.listenbrainz.org"], ["api.deezer.com"], ["musicbrainz.org"]
    W_WIKI = ["wikidata.org", "query.wikidata.org", "en.wikipedia.org"]
    # N9.313: cada subpaso con su estado (hecho hoy + misma huella → se salta) y su presupuesto de minutos (al agotarse guarda y sigue)
    estado = Estado(ruta(R.get("estado_artistas", "data/estado_artistas.json")))
    registrar_guardado(estado.ruta, lambda: estado.datos)
    sub_cfg = cfg.get("subpasos") or {}

    def subpaso(nombre: str, ids, webs: list[str], fn):
        sc = sub_cfg.get(nombre) or {}
        lista_ids = sorted(ids() if callable(ids) else ids)
        h = huella(lista_ids, {k: cfg.get(k) for k in sc.get("claves") or []})
        if estado.hecho_hoy(nombre, h):
            print(f"artistas: {nombre} ya está hecho hoy con los mismos datos: se salta")
            volcar_unidades(len(lista_ids), len(lista_ids), nombre, forzar=True)      # N9.317: lo saltado cuenta como hecho
            return None
        volcar_unidades(0, len(lista_ids), nombre, forzar=True)
        plazo = Plazo(sc.get("minutos"))
        with medidor.trabajo(nombre, webs):
            r = fn(plazo)
        if r:                                        # bloqueo: el subpaso no terminó
            plazo.pendientes = max(plazo.pendientes or 0, 1)
        estado.anotar(nombre, h, plazo, (medidor.trabajos.get(nombre) or {}).get("peticiones", 0))
        volcar_unidades(max(0, len(lista_ids) - int(plazo.pendientes or 0)), len(lista_ids), nombre, forzar=True)   # N9.317
        return r if isinstance(r, str) else None

    ids_rg = lambda: [d["mbid"] for d in discos if d.get("mbid")]
    ids_art1 = lambda: sorted({m for d in discos for m in (d.get("mbid_artistas") or [])[:1]})
    maxart = int(cfg.get("max_artistas_disco", 4))

    def lb():
        bloq = subpaso("popularidad", ids_rg, W_LB, lambda pl: _popularidad(cfg, R, discos, nav, pl))
        if not bloq and fama_cfg.get("activo", True):
            bloq = subpaso("fama_listenbrainz", ids_art1, W_LB, lambda pl: _fama_lb(fama_cfg, discos, nav, fama, candado, pl))
        return bloq

    def pa():                                        # N9.314: parecidos en su carril (hilo) propio, con presupuesto y guardado incremental
        subpaso("parecidos", ids_art1, ["labs.api.listenbrainz.org"], lambda pl: parecidos_artistas(config, discos, nav, pl) and None)

    def dz():
        if not fama_cfg.get("activo", True):
            return None
        return subpaso("fama_deezer", lambda: [str((d.get("deezer") or {}).get("id") or principal(d)) for d in discos if (d.get("deezer") or {}).get("id") or principal(d)],
                       W_DZ, lambda pl: _fama_dz(fama_cfg, discos, nav, fama, candado, fama_p, pl))

    def mb():
        nombres = lambda: [_clave_nombre(n) for n in nombres_sin_mbid(discos)]
        res: dict = {}
        def nombres_fn(pl):
            nonlocal res
            res, b_ = resolver_nombres(config, discos, nav, pl, _indice_volcado(cfg, R, dt.date.today()))
            return b_
        b_res = subpaso("resolver_nombres", nombres, W_MB, nombres_fn)
        aplicar_resueltos(discos, res)
        b = subpaso("fichas_y_discografias", lambda: list(Counter(m for d in discos for m in todos(d, maxart))), W_MB,
                    lambda pl: _discografias(cfg, R, discos, nav, pl)) or b_res
        # N9.40: biografías (Wikidata y Wikipedia, otros servidores): después de las fichas, con los Q ya conocidos
        cache_art = lambda: _leer_json(ruta(R.get("cache_artistas", "data/cache/artistas.json")), {})
        qs = lambda: [v["origen"]["wikidata"] for v in cache_art().values() if (v.get("origen") or {}).get("wikidata", "").startswith("Q")]
        b_wiki = subpaso("biografias", qs, W_WIKI, lambda pl: biografias(config, cache_art(), nav, pl))
        return b, b_wiki

    try:
        with ThreadPoolExecutor(4) as ex:
            f_mb, f_lb, f_dz, f_pa = ex.submit(mb), ex.submit(lb), ex.submit(dz), ex.submit(pa)
            (bloqueo, bloq_wiki), bloq_lb, bloq_dz, _ = f_mb.result(), f_lb.result(), f_dz.result(), f_pa.result()
    finally:
        if fama_cfg.get("activo", True):
            _guardar_fama(fama_p, fama, candado)
        componer_salida(config, discos, fama)        # lo guardado hasta aquí, aunque la fase termine con aviso
        medidor.guardar(p_metricas)
    if estado.pendientes():
        print("artistas: quedan pendientes (siguen en la próxima ejecución, la fase no se bloquea): "
              + ", ".join(f"{k} {v}" for k, v in sorted(estado.pendientes().items())))
    avisos = [f"{n}: {b}" for n, b in (("MusicBrainz", bloqueo), ("Wikidata/Wikipedia", bloq_wiki), ("ListenBrainz", bloq_lb), ("Deezer", bloq_dz)) if b]
    if avisos:
        print("artistas: FASE CON AVISO por bloqueo (T-A7) en " + " · ".join(avisos))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
