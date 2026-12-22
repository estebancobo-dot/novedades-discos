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


def pendiente(cache: dict, d: dict, f: dict, hoy: dt.date, reintento: int, reintento_error: int = 1, sin_buscador: int = 90,
              vetada: int = 30, sin_aciertos: int = 90) -> bool:
    """¿Hay que preguntar a esta revista por este disco? No si ya está hallada (se repone sin preguntar), ni si se
    preguntó hace menos de `reintento` días (un error de red pasajero, solo `reintento_error`; web sin buscador, `sin_buscador`)."""
    visto = cache.get(f"{d['id']}|{f['id']}")
    sb = _dias((cache.get(f"_sin_buscador|{f['id']}") or {}).get("fecha"), hoy)
    if sb is not None and sb < sin_buscador:
        return False
    ve = _dias((cache.get(f"_vetada|{f['id']}") or {}).get("fecha"), hoy)       # N9.321: robots/bloqueo recordado (`vetada_dias`)
    if ve is not None and ve < vetada:
        return False
    sa = _dias((cache.get(f"_sin_aciertos|{f['id']}") or {}).get("fecha"), hoy)     # N9.551
    if sa is not None and sa < sin_aciertos:
        return False
    if not visto:
        return True
    if visto.get("url"):
        return False
    dias = _dias(visto.get("fecha"), hoy)
    if dias is None:
        return True
    return dias >= (reintento_error if visto.get("error") else reintento)


def no_acierta_nunca(cache: dict, f: dict, hoy: dt.date, tope: int, dias: int) -> bool:
    """N9.551: a esta revista ya se le han hecho `tope` preguntas en los últimos `dias` y no ha tenido ninguna reseña (Blues Blast: 339 y 0)."""
    suyas = [v for k, v in list(cache.items()) if k.endswith(f"|{f['id']}") and not k.startswith("_") and not v.get("error")]
    recientes = [v for v in suyas if (n := _dias(v.get("fecha"), hoy)) is not None and n < dias]
    return bool(tope) and len(recientes) >= tope and not any(v.get("url") for v in suyas)


def es_resena(titular: str, url: str | None, excluir: list[str] | None, blanca: list[str] | None = None, categorias: list[str] | None = None,
              secciones: dict | None = None) -> bool:
    """N9.103-3.7: solo reseñas: el titular o la dirección no encajan con ninguna expresión de `busqueda_inversa.no_es_resena`
    (entrevistas, noticias de gira, estrenos de sencillos, listas…). Sin expresiones configuradas, todo vale.
    N9.321: además, si hay lista blanca (`busqueda_inversa.es_resena_blanca`), el titular o la dirección deben encajar con alguna
    («review» en la dirección…): la lista negra sola dejaba pasar noticias que nombran artista y disco."""
    texto = f"{titular} {url or ''}"
    if any(re.search(rx, texto, re.I) for rx in excluir or []):
        return False
    hay = lambda clave: any(re.search(rx, c, re.I) for rx in (secciones or {}).get(clave) or [] for c in categorias or [])
    if hay("vetan"):                    # N9.550: manda la sección en la que la propia revista lo ha publicado, si la dice
        return False
    if hay("aceptan"):
        return True
    if hay("descartan"):
        return False
    return not blanca or any(re.search(rx, texto, re.I) for rx in blanca)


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
    r = nav.get(f"{host}/wp-json/wp/v2/posts?search={q}&per_page=5&_fields=link,title,date,class_list")
    if r.estado >= 500 or r.estado == 408:
        raise ConnectionError(f"http {r.estado}")          # pasajero: se reintenta pronto
    if r.estado != 200 or not r.texto.lstrip().startswith("["):
        raise SinBuscador(f"http {r.estado}")
    return [_limpio(p) for p in json.loads(r.texto)]


# ---- N9.321: índice local por revista. Se bajan los posts de la revista (100 por petición, de más antiguo a más nuevo, retomable) y se
# casan en memoria con TODOS los discos: coste ∝ posts de la revista, no discos × revistas. Mismo ritmo y robots.txt que `Navegador`.
def _limpio(p: dict) -> dict:
    return {"url": p["link"], "titular": html.unescape(re.sub(r"<[^>]+>", "", (p.get("title") or {}).get("rendered", ""))),
            "fecha": (p.get("date") or "")[:10] or None,
            "categorias": [c[9:] for c in p.get("class_list") or [] if str(c).startswith("category-")]}      # N9.550: la sección en la que la revista lo publica


def actualizar_indice(nav, host: str, indice: dict, hoy: dt.date, desde_dias: int, por_pagina: int = 100, max_paginas: int = 40) -> int:
    """Añade a `indice` ({«cursor»: fecha-hora del último post, «posts»: [...]}) los posts nuevos de la revista y devuelve las peticiones
    hechas. Retomable: el cursor avanza con cada página (orden ascendente), así que un corte no pierde nada. Tras `max_paginas` para."""
    cursor = indice.get("cursor") or f"{(hoy - dt.timedelta(days=desde_dias)).isoformat()}T00:00:00"
    vistos = {p["url"] for p in indice.setdefault("posts", [])}
    peticiones = 0
    for pagina in range(1, max_paginas + 1):
        r = nav.get(f"{host}/wp-json/wp/v2/posts?per_page={por_pagina}&page={pagina}&orderby=date&order=asc"
                    f"&after={urllib.parse.quote(cursor)}&_fields=link,title,date,class_list")
        peticiones += 1
        if r.estado == 400:                                  # WordPress: «página fuera de rango» = no quedan más
            break
        if r.estado >= 500 or r.estado == 408:
            raise ConnectionError(f"http {r.estado}")
        if r.estado != 200 or not r.texto.lstrip().startswith("["):
            raise SinBuscador(f"http {r.estado}")
        lote = json.loads(r.texto)
        for p in lote:
            q = _limpio(p)
            if q["url"] not in vistos:
                vistos.add(q["url"])
                indice["posts"].append(q)
        if lote:
            indice["cursor"] = (lote[-1].get("date") or cursor)[:19]
        if len(lote) < por_pagina:
            break
    return peticiones


def casar_indice(posts: list[dict], discos: list[dict], excluir: list[str] | None, blanca: list[str] | None, titulo_min: int,
                 tolerancia: int | None, secciones: dict | None = None) -> dict[str, dict]:
    """{id del disco: post} con el primer post que es reseña de ese disco. Sin red: un índice de palabras (la menos frecuente del
    artista) deja pocos candidatos por disco, así que 17.000 discos × 30.000 posts son segundos."""
    por_palabra: dict[str, list[int]] = {}
    for i, p in enumerate(posts):
        for w in set(normalizar(p["titular"]).split()):
            por_palabra.setdefault(w, []).append(i)
    out = {}
    for d in discos:
        a = normalizar(d.get("artista"))
        if not a or not d.get("titulo"):
            continue
        for i in min((por_palabra.get(w, []) for w in a.split()), key=len):
            x = posts[i]
            if es_resena(x["titular"], x["url"], excluir, blanca, x.get("categorias"), secciones) and coincide(x["titular"], d["artista"], d["titulo"], titulo_min,
                                                                              d.get("fecha"), x.get("fecha"), tolerancia):
                out[d["id"]] = x
                break
    return out


def _poner(d: dict, f: dict, url: str, fecha: str | None) -> int:
    from .resenas import medio_id, no_son_resenas
    if url in no_son_resenas() or any(r.get("url") == url or medio_id(r.get("nombre")) == medio_id(f["nombre"]) for r in d.get("resenas") or []):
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
    blanca = cfg.get("es_resena_blanca") or []        # N9.321
    secciones = cfg.get("secciones") or {}            # N9.550
    blanca_de = {f["id"]: (f.get("busqueda_inversa") or {}).get("es_resena_blanca", blanca) for f in fuentes}   # cada revista puede pisarla (`[]` = sin lista blanca)
    vetada_dias = int(cfg.get("vetada_dias", 30))     # N9.321: una web que prohíbe o bloquea se deja este tiempo sin preguntar
    cfg_ind = cfg.get("indice") or {}                 # N9.321: modo «indice» o «buscador»; cada revista puede pisarlo
    dir_ind = ruta(cfg_ind.get("carpeta", "data/cache/indice_revistas"))
    famosos = args.famosos if args.famosos is not None else (int(dirigida["famosos"]) if args.seco and dirigida.get("famosos") else None)
    tope_sin, dias_sin = int(cfg.get("sin_aciertos_tope", 100)), int(cfg.get("sin_aciertos_dias", 90))

    def dejar_si_no_acierta(f: dict) -> bool:
        if not no_acierta_nunca(cache, f, hoy, tope_sin, dias_sin):
            return False
        if not cache.get(f"_sin_aciertos|{f['id']}") or _dias(cache[f"_sin_aciertos|{f['id']}"].get("fecha"), hoy) >= dias_sin:
            cache[f"_sin_aciertos|{f['id']}"] = {"fecha": hoy.isoformat()}
            print(f"  {f['id']}: {tope_sin} preguntas o más sin una sola reseña, se deja {dias_sin} días")
        return True

    for f in fuentes:                  # antes de elegir: sus discos no ocupan la plaza de otros
        dejar_si_no_acierta(f)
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
    repuestas = 0
    for d in discos:
        for f in fuentes:
            visto = cache.get(f"{d['id']}|{f['id']}")
            if vale(f, d) and visto and visto.get("url"):
                repuestas += _poner(d, f, visto["url"], visto.get("fecha_resena"))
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

    def por_indice(f: dict, host: str, pr: dict) -> None:
        """N9.321: baja lo nuevo de la revista a su índice y casa TODOS los discos con déficit (no solo los `elegidos`: casar no gasta red)."""
        ve = _dias((cache.get(f"_vetada|{f['id']}") or {}).get("fecha"), hoy)
        sb = _dias((cache.get(f"_sin_buscador|{f['id']}") or {}).get("fecha"), hoy)
        if (ve is not None and ve < vetada_dias) or (sb is not None and sb < sin_busc):
            return
        con_deficit = [d for d in discos if len(d.get("resenas") or []) < deficit and vale(f, d)]
        if not con_deficit:
            return
        p_ind = os.path.join(dir_ind, f"{f['id']}.json")
        try:
            indice = json.load(open(p_ind, encoding="utf-8"))
        except (OSError, ValueError):
            indice = {}
        try:
            n = actualizar_indice(nav, host, indice, hoy, int(cfg_ind.get("desde_dias", 400)), int(cfg_ind.get("por_pagina", 100)),
                                  int(cfg_ind.get("max_paginas", 40)))
        except (Prohibido, Bloqueado):
            cache[f"_vetada|{f['id']}"] = {"fecha": hoy.isoformat()}
            print(f"  {f['id']}: robots o bloqueo, se deja {vetada_dias} días")
            return
        except SinBuscador:
            cache[f"_sin_buscador|{f['id']}"] = {"fecha": hoy.isoformat()}
            print(f"  {f['id']}: sin API de WordPress, se deja {sin_busc} días")
            return
        except Exception:
            with candado:
                est["errores"] += 1
                pr["errores"] += 1
            return
        os.makedirs(dir_ind, exist_ok=True)
        guardar_json(p_ind, indice, ensure_ascii=False, indent=0)
        halladas = casar_indice(indice["posts"], con_deficit, no_resena, blanca_de[f["id"]], titulo_min, tolerancia, secciones)
        with candado:
            est["consultas"] += n
            pr["consultas"] += n
            for d in con_deficit:
                x = halladas.get(d["id"])
                if x:
                    cache[f"{d['id']}|{f['id']}"] = {"fecha": hoy.isoformat(), "url": x["url"], "fecha_resena": x["fecha"]}
                    est["nuevas"] += _poner(d, f, x["url"], x["fecha"])
                    pr["aciertos"] += 1

    def revista(f: dict) -> None:
        """I4: una revista = un hilo (cada web lleva su propio ritmo en `Navegador`); la caché se guarda cada N consultas."""
        host = re.match(r"https?://[^/]+", f["web"]).group(0)
        pr = por_revista[f["id"]]
        if (f.get("busqueda_inversa") or {}).get("modo", cfg_ind.get("modo", "buscador")) == "indice":
            return por_indice(f, host, pr)
        for d in elegidos:
            if not vale(f, d) or not pendiente(cache, d, f, hoy, reintento, r_error, sin_busc, vetada_dias, dias_sin):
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
                cache[f"_vetada|{f['id']}"] = {"fecha": hoy.isoformat()}      # N9.321: se recuerda, no se vuelve a pedir en `vetada_dias`
                print(f"  {f['id']}: no se pregunta más (robots o bloqueo), se deja {vetada_dias} días")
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
            hallada = next((x for x in res if es_resena(x["titular"], x["url"], no_resena, blanca_de[f["id"]], x.get("categorias"), secciones) and coincide(x["titular"], d["artista"], d["titulo"], titulo_min, d.get("fecha"), x.get("fecha"), tolerancia)), None)
            cache[clave] = {"fecha": hoy.isoformat(), "url": hallada["url"] if hallada else None,
                            "fecha_resena": hallada["fecha"] if hallada else None}
            if hallada:
                with candado:
                    est["nuevas"] += _poner(d, f, hallada["url"], hallada["fecha"])
                    pr["aciertos"] += 1
            else:
                with candado:
                    if dejar_si_no_acierta(f):
                        return
            if guardar:
                with candado:
                    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)

    with ThreadPoolExecutor(max(1, len(fuentes))) as ex:
        list(ex.map(revista, fuentes))
    consultas, errores, nuevas = est["consultas"], est["errores"], est["nuevas"]
    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
    if nuevas or repuestas:
        datos_io.escribir(config, "candidato", cand)
    datos_io.terminar(config, "busqueda_inversa")
    _resumen(config, {"fecha": hoy.isoformat(), "segundos": round(time.time() - t0, 1), "discos": len(elegidos), "consultas": consultas,
                      "errores": errores, "resenas_nuevas": nuevas, "resenas_repuestas": repuestas, "por_revista": por_revista,
                      "motivo": "sin discos pendientes de preguntar" if not elegidos else
                                ("tope de consultas" if consultas >= maximo else "tope de tiempo" if max_seg and time.time() - t0 > max_seg else "completa")})
    print(f"búsqueda inversa: {len(elegidos)} discos sin reseña, {consultas} consultas ({errores} con error pasajero), {nuevas} reseñas nuevas y {repuestas} de otras cargas")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
