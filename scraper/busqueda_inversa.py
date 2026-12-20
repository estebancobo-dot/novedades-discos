"""Búsqueda inversa de reseñas (N0.30, 11-dic-2026):  python -m scraper.busqueda_inversa

El flujo normal va de la revista al disco (se lee el feed y se busca el disco). Este va al revés: para un disco que
aún no tiene reseña, se pregunta al buscador de cada revista conocida de su género si lo reseñó
(`/wp-json/wp/v2/posts?search=…`, la interfaz pública de lectura de WordPress). Solo se aceptan resultados cuyo título
contiene el artista y el título del disco enteros. Respeta robots.txt y el ritmo por web de `scraper.http.Navegador`
(si una web lo prohíbe, se anota y no se vuelve a pedir). Caché de lo ya preguntado en `busqueda_inversa.cache`.
Todo configurable en data/config.yaml → busqueda_inversa. Sin datos inventados: la reseña es el enlace y el titular
tal cual; la nota no se rellena."""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from . import datos_io
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .util import normalizar


def coincide(titular: str, artista: str, titulo: str, titulo_min: int = 1, fecha_disco: str | None = None,
             fecha_resena: str | None = None, tolerancia_dias: int | None = None) -> bool:
    """El titular de la reseña nombra al artista y al disco enteros (comparación normalizada, por palabras).
    I5: un título de menos de `titulo_min` letras (p. ej. «Up», «Go») no basta para fiarse, y si se conocen las dos fechas la reseña
    debe caer a `tolerancia_dias` o menos de la fecha del disco (una reseña de 2019 no es del disco de 2026)."""
    t = f" {normalizar(titular)} "
    a, d = normalizar(artista), normalizar(titulo)
    if not (a and d) or len(d) < titulo_min or f" {a} " not in t or f" {d} " not in t:
        return False
    if tolerancia_dias is not None and fecha_disco and fecha_resena:
        try:
            if abs((dt.date.fromisoformat(fecha_resena) - dt.date.fromisoformat(fecha_disco)).days) > tolerancia_dias:
                return False
        except ValueError:
            pass
    return True


class SinBuscador(Exception):
    """La web no ofrece el buscador de WordPress (404 o una página que no es JSON): no es un fallo pasajero."""


def vale(f: dict, d: dict) -> bool:
    """La revista sirve para el disco: su familia es una de las del disco, o es `todas` (vale para cualquiera, I1)."""
    fam = f.get("familia")
    return fam == "todas" or fam in (d.get("familias") or [])


def _dias(fecha: str | None, hoy: dt.date) -> int | None:
    try:
        return (hoy - dt.date.fromisoformat(fecha)).days
    except (TypeError, ValueError):
        return None


def pendiente(cache: dict, d: dict, f: dict, hoy: dt.date, reintento: int, reintento_error: int = 1, sin_buscador: int = 90) -> bool:
    """¿Hay que preguntar a esta revista por este disco? No si ya está hallada (se repone sin preguntar), ni si se
    preguntó hace menos de `reintento` días (un error de red pasajero, solo `reintento_error`; web sin buscador, `sin_buscador`)."""
    visto = cache.get(f"{d['id']}|{f['id']}")
    sb = _dias((cache.get(f"_sin_buscador|{f['id']}") or {}).get("fecha"), hoy)
    if sb is not None and sb < sin_buscador:
        return False
    if not visto:
        return True
    if visto.get("url"):
        return False
    dias = _dias(visto.get("fecha"), hoy)
    if dias is None:
        return True
    return dias >= (reintento_error if visto.get("error") else reintento)


def es_resena(titular: str, url: str | None, excluir: list[str] | None) -> bool:
    """N9.103-3.7: solo reseñas: el titular o la dirección no encajan con ninguna expresión de `busqueda_inversa.no_es_resena`
    (entrevistas, noticias de gira, estrenos de sencillos, listas…). Sin expresiones configuradas, todo vale."""
    return not any(re.search(rx, f"{titular} {url or ''}", re.I) for rx in excluir or [])


def elegir_discos(discos: list[dict], hoy: dt.date, dias_atras: int, dias_adelante: int, maximo: int, fuentes,
                  cache: dict | None = None, reintento: int = 30, reintento_error: int = 1, sin_buscador: int = 90,
                  min_resenas: int = 1) -> list[dict]:
    """Discos con déficit de reseñas (menos de `min_resenas`; 1 = solo los que no tienen ninguna; N9.103-3.7: 3) con alguna revista que
    les valga, en la ventana de fechas; antes los de más déficit y luego los que más fuentes mencionan.
    Con `cache`, los `maximo` discos son los que aún tienen preguntas pendientes (I2): lo ya preguntado no ocupa plaza.
    `fuentes` es la lista de revistas (dicts); por compatibilidad se acepta un conjunto de familias."""
    if not isinstance(fuentes, list):
        fuentes = [{"id": f"_{x}", "familia": x} for x in fuentes]
    out = []
    for d in discos:
        if len(d.get("resenas") or []) >= min_resenas or not any(vale(f, d) for f in fuentes):
            continue
        dias = _dias(d.get("fecha"), hoy)
        if dias is None or not (-dias_atras <= -dias <= dias_adelante):
            continue
        out.append(d)
    out.sort(key=lambda d: (len(d.get("resenas") or []), -len(d.get("fuentes") or []), d.get("fecha") or ""))
    if cache is not None:
        out = [d for d in out if any(vale(f, d) and pendiente(cache, d, f, hoy, reintento, reintento_error, sin_buscador) for f in fuentes)]
    return out[:maximo]


def elegir_famosos(discos: list[dict], hoy: dt.date, cuantos: int, fuentes, cache: dict | None = None, min_fuentes: int = 2,
                   min_resenas: int = 1, reintento: int = 30, reintento_error: int = 1, sin_buscador: int = 90) -> list[dict]:
    """N0.30 (ejecución dirigida): los `cuantos` discos MÁS MENCIONADOS (más fuentes los citan; es la medida de fama que hay en local,
    sin pedir nada) con menos de `min_resenas` reseñas, SIN límite de fecha, y que aún tengan alguna pregunta pendiente. Un disco con
    menos de `min_fuentes` menciones no cuenta como famoso. Mismo desempate que `elegir_discos`: más fuentes, luego fecha más reciente."""
    if not isinstance(fuentes, list):
        fuentes = [{"id": f"_{x}", "familia": x} for x in fuentes]
    out = [d for d in discos
           if len(d.get("resenas") or []) < min_resenas and len(d.get("fuentes") or []) >= min_fuentes and any(vale(f, d) for f in fuentes)]
    out.sort(key=lambda d: (-len(d.get("fuentes") or []), _neg_fecha(d.get("fecha")), d.get("id") or ""))
    if cache is not None:
        out = [d for d in out if any(vale(f, d) and pendiente(cache, d, f, hoy, reintento, reintento_error, sin_buscador) for f in fuentes)]
    return out[:cuantos]


def _neg_fecha(fecha: str | None) -> int:
    try:
        return -dt.date.fromisoformat(fecha).toordinal()
    except (TypeError, ValueError):
        return 0


def plan(elegidos: list[dict], fuentes: list[dict], cache: dict, hoy: dt.date, reintento: int, reintento_error: int, sin_buscador: int,
         max_consultas: int) -> dict:
    """Qué se preguntaría, SIN red: {por_revista: {id: nº de preguntas}, total, con_tope}. Sirve para `--seco` y para comprobar el tope
    antes de lanzar nada. El reparto real lo hace `main` (un hilo por revista); aquí cada revista se limita sola al tope total."""
    por = {f["id"]: sum(1 for d in elegidos if vale(f, d) and pendiente(cache, d, f, hoy, reintento, reintento_error, sin_buscador))
           for f in fuentes}
    total = sum(por.values())
    return {"por_revista": por, "total": total, "con_tope": min(total, max_consultas) if max_consultas else total}


def buscar(nav, host: str, artista: str, titulo: str) -> list[dict]:
    q = urllib.parse.quote(f"{artista} {titulo}")
    r = nav.get(f"{host}/wp-json/wp/v2/posts?search={q}&per_page=5&_fields=link,title,date")
    if r.estado >= 500 or r.estado == 408:
        raise ConnectionError(f"http {r.estado}")          # pasajero: se reintenta pronto
    if r.estado != 200 or not r.texto.lstrip().startswith("["):
        raise SinBuscador(f"http {r.estado}")
    return [{"url": p["link"], "titular": html.unescape(re.sub(r"<[^>]+>", "", (p.get("title") or {}).get("rendered", ""))),
             "fecha": (p.get("date") or "")[:10] or None} for p in json.loads(r.texto)]


def _poner(d: dict, f: dict, url: str, fecha: str | None) -> int:
    from .resenas import medio_id
    if any(r.get("url") == url or medio_id(r.get("nombre")) == medio_id(f["nombre"]) for r in d.get("resenas") or []):
        return 0                                        # N9.103-3.4: un medio, una reseña por disco
    d.setdefault("resenas", []).append({"fuente": f["id"], "nombre": f["nombre"], "url": url, "nota": None,
                                        "fecha": fecha, "via": "busqueda_inversa"})
    return 1


def _resumen(config: dict, datos: dict) -> None:
    """I6: tiempo, consultas y aciertos por revista de la última ejecución, en data/estado_fuentes.json → busqueda_inversa.
    N9.102-1a: además queda en su propio fichero (rutas.busqueda_inversa_resumen, rama `datos`) con las últimas ejecuciones y la
    identidad de la carga (id y rama), porque `recoger` reescribe estado_fuentes.json y antes no quedaba rastro."""
    from .pipeline import identidad_ejecucion
    datos = {**datos, "ejecucion": identidad_ejecucion()}
    pr = ruta(config["rutas"].get("busqueda_inversa_resumen", "data/busqueda_inversa.json"))
    try:
        previo = json.load(open(pr, encoding="utf-8"))
    except (OSError, ValueError):
        previo = {}
    hist = [h for h in (previo.get("ejecuciones") or []) if (h.get("ejecucion") or {}).get("id") != datos["ejecucion"]["id"]] + [datos]
    guardar_json(pr, {"ultima": datos, "ejecuciones": hist[-30:]}, ensure_ascii=False, indent=1)
    p = ruta(config["rutas"]["estado_fuentes"])
    try:
        estado = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        estado = {}
    estado["busqueda_inversa"] = datos
    guardar_json(p, estado, ensure_ascii=False, indent=1)


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="scraper.busqueda_inversa", description="Búsqueda inversa de reseñas (N0.30 / N9.103-3.1)")
    ap.add_argument("--seco", action="store_true", help="solo calcula el plan (qué se preguntaría y a quién): sin red y sin escribir nada")
    ap.add_argument("--famosos", type=int, metavar="N", help="ejecución dirigida: los N discos más mencionados sin reseña, sin límite de fecha "
                    "(por defecto busqueda_inversa.dirigida.famosos)")
    ap.add_argument("--fuentes", help="solo estas revistas (ids separados por coma; deben estar en busqueda_inversa.fuentes)")
    ap.add_argument("--max-consultas", type=int, help="tope de consultas de esta ejecución (pisa busqueda_inversa.max_consultas)")
    return ap.parse_args(argv or [])


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    config = cargar_config()
    cfg = dict(config.get("busqueda_inversa") or {})
    dirigida = cfg.get("dirigida") or {}
    if args.max_consultas is not None:
        cfg["max_consultas"] = args.max_consultas
    if args.fuentes:
        cfg["fuentes"] = [x for x in args.fuentes.split(",") if x in (cfg.get("fuentes") or [])]
    R = config["rutas"]
    hoy = dt.date.today()
    if not cfg.get("activo", True) and not args.seco:
        # N9.103-3.1: aunque no busque, deja rastro (antes no había ni fichero y no se podía saber si la fase había corrido)
        _resumen(config, {"fecha": hoy.isoformat(), "segundos": 0, "discos": 0, "consultas": 0, "errores": 0, "resenas_nuevas": 0,
                          "por_revista": {}, "motivo": "desactivada en config.busqueda_inversa.activo"})
        print("búsqueda inversa: desactivada")
        return 0
    fuentes = [f for f in cargar_yaml("data/fuentes.yaml")["fuentes"]
               if f["id"] in (cfg.get("fuentes") or []) and f.get("activa", f.get("activo")) is not False]
    datos_io.preparar(config, "busqueda_inversa")  # N9.102-P4: contrato (lee candidatos del almacén)
    cand = datos_io.leer(config, "candidato")
    discos = cand
    p_cache = ruta(cfg.get("cache", "data/cache/busqueda_inversa.json"))
    cache = json.load(open(p_cache, encoding="utf-8")) if os.path.exists(p_cache) else {}
    reintento = int(cfg.get("reintento_dias", 30))
    r_error = int(cfg.get("reintento_error_dias", 1))
    sin_busc = int(cfg.get("sin_buscador_dias", 90))
    ventana = (int(cfg.get("dias_atras", 150)), int(cfg.get("dias_adelante", 0)))
    # los discos con preguntas pendientes se eligen ANTES de reponer (después ya tendrían reseña); lo ya preguntado no ocupa plaza
    deficit = int(cfg.get("min_resenas", 3))          # N9.103-3.7: se busca para todo disco con menos de N reseñas, no solo para los de 0
    no_resena = cfg.get("no_es_resena") or []
    famosos = args.famosos if args.famosos is not None else (int(dirigida["famosos"]) if args.seco and dirigida.get("famosos") else None)
    if famosos:        # N0.30: ejecución dirigida a los discos más mencionados sin reseña (sin ventana de fechas)
        elegidos = elegir_famosos(discos, hoy, famosos, fuentes, cache, int(dirigida.get("min_fuentes", 2)), int(dirigida.get("min_resenas", 1)),
                                  reintento, r_error, sin_busc)
    else:
        elegidos = elegir_discos(discos, hoy, *ventana, int(cfg.get("max_discos", 250)), fuentes, cache, reintento, r_error, sin_busc, deficit)
    if args.seco:
        pl = plan(elegidos, fuentes, cache, hoy, reintento, r_error, sin_busc, int(cfg.get("max_consultas", 300)))
        print(f"búsqueda inversa (plan, sin red): {len(elegidos)} discos, {pl['total']} preguntas posibles, "
              f"{pl['con_tope']} con el tope de {cfg.get('max_consultas', 300)}")
        for k, v in sorted(pl["por_revista"].items(), key=lambda kv: -kv[1]):
            print(f"  {k}: {v}")
        return 0
    # se reponen TODAS las reseñas ya halladas (recoger las reconstruye cada vez; no cuentan como consulta ni tope)
    nuevas = 0
    for d in discos:
        for f in fuentes:
            visto = cache.get(f"{d['id']}|{f['id']}")
            if vale(f, d) and visto and visto.get("url"):
                nuevas += _poner(d, f, visto["url"], visto.get("fecha_resena"))
    nav = Navegador(config, RAIZ)
    maximo = int(cfg.get("max_consultas", 300))
    max_seg = float(cfg.get("max_segundos", 900))     # N9.103-3.1: la fase nunca se come la carga: pasado este tiempo deja de preguntar
    cada = int(cfg.get("guardar_cada", 100))
    titulo_min = int(cfg.get("coincide_titulo_min_letras", 3))
    tolerancia = cfg.get("coincide_fecha_tolerancia_dias", 120)
    tolerancia = int(tolerancia) if tolerancia not in (None, False) else None
    candado = threading.Lock()
    est = {"consultas": 0, "errores": 0, "nuevas": 0}
    por_revista = {f["id"]: {"consultas": 0, "aciertos": 0, "errores": 0} for f in fuentes}
    t0 = time.time()

    def revista(f: dict) -> None:
        """I4: una revista = un hilo (cada web lleva su propio ritmo en `Navegador`); la caché se guarda cada N consultas."""
        host = re.match(r"https?://[^/]+", f["web"]).group(0)
        pr = por_revista[f["id"]]
        for d in elegidos:
            if not vale(f, d) or not pendiente(cache, d, f, hoy, reintento, r_error, sin_busc):
                continue
            with candado:
                if est["consultas"] >= maximo or (max_seg and time.time() - t0 > max_seg):
                    return
                est["consultas"] += 1
                pr["consultas"] += 1
                guardar = bool(cada) and est["consultas"] % cada == 0
            clave = f"{d['id']}|{f['id']}"
            try:
                res = buscar(nav, host, d["artista"], d["titulo"])
            except (Prohibido, Bloqueado):
                print(f"  {f['id']}: no se pregunta más (robots o bloqueo)")
                return
            except SinBuscador:                              # la web no tiene buscador: se anota la web, no cada disco
                cache[f"_sin_buscador|{f['id']}"] = {"fecha": hoy.isoformat()}
                print(f"  {f['id']}: sin buscador de WordPress, se deja {sin_busc} días")
                return
            except Exception:                                # red o 5xx: se reintenta mañana, no en 30 días
                cache[clave] = {"fecha": hoy.isoformat(), "url": None, "error": True}
                with candado:
                    est["errores"] += 1
                    pr["errores"] += 1
                continue
            hallada = next((x for x in res if es_resena(x["titular"], x["url"], no_resena) and coincide(x["titular"], d["artista"], d["titulo"], titulo_min, d.get("fecha"), x.get("fecha"), tolerancia)), None)
            cache[clave] = {"fecha": hoy.isoformat(), "url": hallada["url"] if hallada else None,
                            "fecha_resena": hallada["fecha"] if hallada else None}
            if hallada:
                with candado:
                    est["nuevas"] += _poner(d, f, hallada["url"], hallada["fecha"])
                    pr["aciertos"] += 1
            if guardar:
                with candado:
                    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)

    with ThreadPoolExecutor(max(1, len(fuentes))) as ex:
        list(ex.map(revista, fuentes))
    consultas, errores, nuevas = est["consultas"], est["errores"], nuevas + est["nuevas"]
    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
    if nuevas:
        datos_io.escribir(config, "candidato", cand)
    datos_io.terminar(config, "busqueda_inversa")
    _resumen(config, {"fecha": hoy.isoformat(), "segundos": round(time.time() - t0, 1), "discos": len(elegidos), "consultas": consultas,
                      "errores": errores, "resenas_nuevas": nuevas, "por_revista": por_revista,
                      "motivo": "sin discos pendientes de preguntar" if not elegidos else
                                ("tope de consultas" if consultas >= maximo else "tope de tiempo" if max_seg and time.time() - t0 > max_seg else "completa")})
    print(f"búsqueda inversa: {len(elegidos)} discos sin reseña, {consultas} consultas ({errores} con error pasajero), {nuevas} reseñas nuevas")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
