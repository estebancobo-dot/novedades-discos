"""Reseñas por revista (N0.30, N9.321):  python -m scraper.busqueda_inversa

El flujo normal lee el feed de cada fuente y saca de ahí los discos. Aquí es al revés: se baja la lista de titulares de cada revista (interfaz pública
de WordPress, 100 por petición, y después solo lo nuevo) y se busca en ella cada disco que ya tenemos. Solo vale un titular que nombra artista y disco
enteros. Respeta robots.txt y el ritmo de `scraper.http.Navegador`: si una web lo prohíbe o pide verificación, se deja `vetada_dias` y no se insiste.
Todo configurable en data/config.yaml → busqueda_inversa. La reseña es el enlace, el titular tal cual y la primera frase del resumen que publica la revista; la nota no se rellena.

Hasta el 22-dic se preguntaba disco a disco al buscador de cada revista: 300 preguntas por carga y entre 13 y 53 reseñas. Con los titulares, unas 310
peticiones dieron 830 y a partir de ahí es una o dos por revista."""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import threading
import time
import urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from . import datos_io, mapas_web
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .lectores import primera_frase
from .resenas import nota_del_texto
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
    if a == d and len(re.findall(f"(?<= ){re.escape(a)}(?= )", t)) < 2:       # homónimo: el nombre tiene que salir dos veces («The Rose – ROSE» casaba con «Rose of Nevada»)
        return False
    if tolerancia_dias is not None and fecha_disco and fecha_resena:
        try:
            if abs((dt.date.fromisoformat(fecha_resena) - dt.date.fromisoformat(fecha_disco)).days) > tolerancia_dias:
                return False
        except ValueError:
            pass
    return True


class SinTitulares(Exception):
    """La web no ofrece la lista de WordPress (404 o una página que no es JSON): no es un fallo pasajero."""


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


def _limpio(p: dict) -> dict:
    return {"url": p["link"], "titular": html.unescape(re.sub(r"<[^>]+>", "", (p.get("title") or {}).get("rendered", ""))),
            "fecha": (p.get("date") or "")[:10] or None,
            "categorias": [c[9:] for c in p.get("class_list") or [] if str(c).startswith("category-")]}      # N9.550: la sección en la que la revista lo publica


def actualizar_indice(nav, host: str, indice: dict, hoy: dt.date, desde_dias: int, por_pagina: int = 100, max_paginas: int = 40, desde: dt.date | None = None) -> int:
    """Añade a `indice` ({«cursor»: fecha-hora del último post, «posts»: [...]}) los posts nuevos de la revista y devuelve las peticiones
    hechas. Retomable: el cursor avanza con cada página (orden ascendente), así que un corte no pierde nada. Tras `max_paginas` para.
    N9.658: si hay discos más antiguos que lo ya leído (`desde`), primero se lee ese hueco (`atras`: {cursor, hasta}), con el mismo tope y también retomable."""
    inicio = min(desde or hoy, hoy - dt.timedelta(days=desde_dias)).isoformat()
    if indice.get("posts"):
        leido = indice.get("desde") or min((p["fecha"] for p in indice["posts"] if p.get("fecha")), default=inicio)
        if not indice.get("atras") and inicio < leido:
            indice["atras"] = {"cursor": f"{inicio}T00:00:00", "hasta": f"{leido}T23:59:59"}
    if not indice.get("posts") or indice.get("atras"):
        indice["desde"] = min(inicio, indice.get("desde") or inicio)
    peticiones = 0
    if indice.get("atras"):
        peticiones, acabado = _leer_tramo(nav, host, indice, indice["atras"], por_pagina, max_paginas)
        if acabado:
            del indice["atras"]
    indice.setdefault("cursor", f"{inicio}T00:00:00")
    return peticiones + (_leer_tramo(nav, host, indice, indice, por_pagina, max_paginas - peticiones)[0] if max_paginas > peticiones else 0)


def _leer_tramo(nav, host: str, indice: dict, tramo: dict, por_pagina: int, max_paginas: int) -> tuple[int, bool]:
    """Los posts desde `tramo["cursor"]` (y hasta `tramo["hasta"]`, si lo lleva), del más antiguo al más nuevo. Devuelve (peticiones, si ha llegado al final)."""
    cursor = tramo["cursor"]
    vistos = {p["url"] for p in indice.setdefault("posts", [])}
    peticiones, hasta = 0, f"&before={urllib.parse.quote(tramo['hasta'])}" if tramo.get("hasta") else ""
    for pagina in range(1, max_paginas + 1):
        r = nav.get(f"{host}/wp-json/wp/v2/posts?per_page={por_pagina}&page={pagina}&orderby=date&order=asc"
                    f"&after={urllib.parse.quote(cursor)}{hasta}&_fields=link,title,date,class_list")
        peticiones += 1
        if r.estado == 400:                                  # WordPress: «página fuera de rango» = no quedan más
            return peticiones, True
        if r.estado >= 500 or r.estado == 408:
            raise ConnectionError(f"http {r.estado}")
        if r.estado != 200 or not r.texto.lstrip().startswith("["):
            raise SinTitulares(f"http {r.estado}")
        lote = json.loads(r.texto)
        for p in lote:
            q = _limpio(p)
            if q["url"] not in vistos:
                vistos.add(q["url"])
                indice["posts"].append(q)
        if lote:
            tramo["cursor"] = (lote[-1].get("date") or cursor)[:19]
        if len(lote) < por_pagina:
            return peticiones, True
    return peticiones, False


_RX_CODIGO = re.compile(r"\[/?(?:vc_|[a-z_]+\s+[a-z_-]+=)[^\]]*(?:\]|$)")          # restos de maquetación de WordPress: «[vc_row type="…"]»


def pedir_frases(nav, host: str, posts: list[dict], por_peticion: int = 50, discos: dict[str, dict] | None = None, quitar: str | None = None, nota: bool = False) -> int:
    """N9.588 (J2): la frase de las reseñas halladas que aún no la tienen, del resumen que da la misma interfaz, muchas por petición. Queda en
    cada post (`frase`, vacía si la revista no publica resumen) y no se vuelve a pedir. `discos` ({url: disco}) sirve para no repetir su artista y su
    título al principio. Con `nota`, también la nota que lleve escrita el texto entero. Devuelve las peticiones hechas."""
    nombre = lambda u: urllib.parse.unquote(urllib.parse.urlsplit(u).path.rstrip("/").rsplit("/", 1)[-1])
    faltan = [p for p in posts if ("frase" not in p or (nota and "nota" not in p)) and nombre(p["url"])]
    peticiones = 0
    for i in range(0, len(faltan), por_peticion):
        lote = faltan[i:i + por_peticion]
        r = nav.get(f"{host}/wp-json/wp/v2/posts?per_page=100&_fields=link,excerpt{',content' if nota else ''}&slug={urllib.parse.quote(','.join(nombre(p['url']) for p in lote))}")
        peticiones += 1
        if r.estado != 200 or not r.texto.lstrip().startswith("["):
            raise ConnectionError(f"frases: http {r.estado}")
        entradas = {x["link"]: x for x in json.loads(r.texto)}
        dado = lambda p, campo: html.unescape(re.sub(r"<[^>]+>", " ", ((entradas.get(p["url"]) or {}).get(campo) or {}).get("rendered") or ""))
        for p in lote:
            if nota:
                p["nota"] = nota_del_texto(" ".join(dado(p, "content").split())) or ""
            if "frase" in p:
                continue
            d = (discos or {}).get(p["url"]) or {}
            texto = _RX_CODIGO.sub(" ", dado(p, "excerpt"))
            frase = primera_frase(texto, quitar=quitar, artista=d.get("artista"), titulo=d.get("titulo")) or ""
            p["frase"] = "" if normalizar(frase) in normalizar(p.get("titular")) else frase
    return peticiones


def nombra_solo(titular: str, artista: str, titulo: str, sobran: set[str]) -> bool:
    """El titular es el artista y el disco y nada más, salvo palabras como «album review» (`palabras_de_resena`). Para las revistas que se leen por su mapa web:
    no hay sección que diga si es una reseña, y «run-the-jewels-run-the-jewels-3» no es del disco «Rún» de Rún."""
    quedan = Counter(normalizar(titular).split()) - Counter(f"{normalizar(artista)} {normalizar(titulo)}".split())
    return not set(quedan) - sobran


def _de_antes(visto: str | None, d: dict, tolerancia: int | None) -> bool:
    """La página dejó de cambiar mucho antes de salir el disco: es de otro del mismo nombre."""
    if not visto or tolerancia is None or len(d.get("fecha") or "") < 10:
        return False
    return (dt.date.fromisoformat(d["fecha"][:10]) - dt.date.fromisoformat(visto)).days > tolerancia


def casar_indice(posts: list[dict], discos: list[dict], excluir: list[str] | None, blanca: list[str] | None, titulo_min: int,
                 tolerancia: int | None, secciones: dict | None = None, sobran: set[str] | None = None) -> dict[str, dict]:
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
            if sobran is not None and (_de_antes(x.get("visto"), d, tolerancia) or not nombra_solo(x["titular"], d["artista"], d["titulo"], sobran)):
                continue
            if es_resena(x["titular"], x["url"], excluir, blanca, x.get("categorias"), secciones) and coincide(
                    x["titular"], d["artista"], d["titulo"], titulo_min, d.get("fecha"), x.get("fecha"),
                    tolerancia if d.get("fecha_exacta", True) or tolerancia is None else max(tolerancia, 365)):      # del disco solo se sabe el año
                out[d["id"]] = x
                break
    return out


def _poner(d: dict, f: dict, url: str, fecha: str | None, frase: str | None = None, nota: str | None = None) -> int:
    from .resenas import medio_id, no_son_resenas
    for r in d.get("resenas") or []:
        if frase and r.get("url") == url and not r.get("frase"):
            r["frase"] = frase
        if nota and r.get("url") == url and not r.get("nota"):
            r["nota"] = nota
    if url in no_son_resenas() or any(r.get("url") == url or medio_id(r.get("nombre")) == medio_id(f["nombre"]) for r in d.get("resenas") or []):
        return 0                                        # N9.103-3.4: un medio, una reseña por disco
    d.setdefault("resenas", []).append({"fuente": f["id"], "nombre": f["nombre"], "url": url, "nota": nota or None,
                                        "fecha": fecha, "via": "busqueda_inversa", **({"frase": frase} if frase else {})})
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


def _leer_json(p: str) -> dict:
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def revistas(cfg: dict) -> list[dict]:
    """Las fuentes de data/fuentes.yaml que además se miran así y las que solo se usan para esto (`solo_titulares`)."""
    ids = set(cfg.get("fuentes") or [])
    propias = [f for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f["id"] in ids and f.get("activa", True) is not False]
    todas = [{**f, **(f.get("busqueda_inversa") or {})} for f in propias] \
        + [{**(cfg.get("solo_titulares_reglas") or {}), **f} for f in cfg.get("solo_titulares") or []] \
        + [{"es_resena_blanca": [], "web": f.get("lista") or f["mapa"][0], **f} for f in cfg.get("por_mapa") or []]          # `resena` ya dice qué direcciones son reseñas
    return [f for f in todas if f["id"] in cfg["solo"]] if cfg.get("solo") else todas          # `solo`: la carga de prueba no molesta a las 63


def _sin_pedir(f: dict, hoy: dt.date) -> bool:
    """A esta revista no se le pide nada (`sin_pedir`), o no todavía (`sin_pedir_hasta: fecha`); lo ya leído de ella sigue valiendo."""
    return bool(f.get("sin_pedir")) or (bool(f.get("sin_pedir_hasta")) and hoy < f["sin_pedir_hasta"])


def leer_revista(nav, f: dict, indice: dict, cache: dict, cfg: dict, hoy: dt.date, mas_antiguo: dt.date, pr: dict) -> bool:
    """Pone al día los titulares de una revista (`indice`). Devuelve si se puede seguir pidiéndole cosas (las frases). Lo leído hace menos de `horas_validez`
    no se pide otra vez: la fase `titulares` ya lo ha hecho antes de `recoger`; si allí falló, aquí se reintenta."""
    veto, ahora = f"_vetada|{f['id']}", dt.datetime.now(dt.timezone.utc)
    vetada, leida = cache.get(veto), indice.get("leida") or {}
    if vetada and vetada["fecha"] == hoy.isoformat() and vetada.get("motivo"):
        pr["motivo"] = vetada["motivo"]
    if _sin_pedir(f, hoy) or (vetada and (hoy - dt.date.fromisoformat(vetada["fecha"])).days < int(cfg["vetada_dias"])):
        return False
    if leida and ahora - dt.datetime.fromisoformat(leida["hora"]) < dt.timedelta(hours=float(cfg["horas_validez"])):
        pr["peticiones"] = leida["peticiones"]
        return True
    cache.pop(veto, None)
    try:
        pr["peticiones"] = mapas_web.leer_lista(nav, f, indice) if f.get("lista") \
            else mapas_web.actualizar(nav, f, indice, min(mas_antiguo, hoy - dt.timedelta(days=int(cfg["desde_dias"]))).isoformat()) if f.get("mapa") \
            else actualizar_indice(nav, re.match(r"https?://[^/]+", f["web"]).group(0), indice, hoy, int(cfg["desde_dias"]), int(cfg["por_pagina"]), int(cfg["max_paginas"]), mas_antiguo)
        indice["leida"] = {"hora": ahora.isoformat(timespec="seconds"), "peticiones": pr["peticiones"]}
        return True
    except (Prohibido, Bloqueado, SinTitulares) as e:
        pr["motivo"] = f"{type(e).__name__}: {e}"[:150]
        cache[veto] = {"fecha": hoy.isoformat(), "motivo": pr["motivo"]}
        print(f"  {f['id']}: {pr['motivo']}; se deja {cfg['vetada_dias']} días", flush=True)
    except Exception as e:  # noqa: BLE001 — red o 5xx: se reintenta más tarde, desde donde se quedó
        pr["error"] = f"{type(e).__name__}: {e}"[:150]
    return False


def main(args: list[str] | None = None) -> int:
    """`--leer` (fase `titulares`, antes de `recoger`): solo baja los titulares, para que los discos nuevos que reseñan entren en esta misma carga."""
    solo_leer = "--leer" in (sys.argv[1:] if args is None else args)
    config = cargar_config()
    cfg = config.get("busqueda_inversa") or {}
    hoy = dt.date.today()
    if solo_leer and not cfg.get("activo", True):
        return 0
    if not cfg.get("activo", True):        # N9.103-3.1: aunque no busque, deja rastro
        _resumen(config, {"fecha": hoy.isoformat(), "segundos": 0, "peticiones": 0, "errores": 0, "resenas_nuevas": 0, "por_revista": {},
                          "motivo": "desactivada en config.busqueda_inversa.activo"})
        print("reseñas por revista: desactivada")
        return 0
    if solo_leer:
        discos = datos_io.leer(config, "candidato") if datos_io.existe(config, "candidato") else []      # los de la carga anterior: solo para saber desde qué fecha leer
    else:
        datos_io.preparar(config, "busqueda_inversa")  # N9.102-P4: contrato (lee candidatos del almacén)
        discos = datos_io.leer(config, "candidato")
    por_id = {d["id"]: d for d in discos}
    p_cache = ruta(cfg["cache"])
    # de cargas anteriores solo cuentan las reseñas halladas y las webs vetadas (hasta el 22-dic guardaba también cada pregunta sin respuesta)
    cache = {k: v for k, v in _leer_json(p_cache).items() if v.get("url") or k.startswith("_vetada|")}
    tolerancia, titulo_min = int(cfg["coincide_fecha_tolerancia_dias"]), int(cfg["coincide_titulo_min_letras"])
    nav, candado, t0 = Navegador(config, RAIZ), threading.Lock(), time.time()
    por_revista: dict[str, dict] = {}
    lista = revistas(cfg)
    mas_antiguo = dt.date.fromisoformat(min((d["fecha"][:10] for d in discos if len(d.get("fecha") or "") >= 10), default=hoy.isoformat())) - dt.timedelta(days=30)      # las revistas escriben algo antes de que salga

    def revista(f: dict) -> None:
        """Una revista = un hilo (cada web lleva su propio ritmo en `Navegador`)."""
        pr = por_revista[f["id"]] = {"peticiones": 0, "titulares": 0, "aciertos": 0}
        p_ind = os.path.join(ruta(cfg["carpeta"]), f"{f['id']}.json")
        indice, host = _leer_json(p_ind), re.match(r"https?://[^/]+", f["web"]).group(0)
        por_direccion = bool(f.get("mapa") or f.get("lista"))          # el titular es el nombre de la página: reglas más estrictas
        leida = leer_revista(nav, f, indice, cache, cfg, hoy, mas_antiguo, pr)
        if not _sin_pedir(f, hoy):
            os.makedirs(os.path.dirname(p_ind), exist_ok=True)
            guardar_json(p_ind, indice, ensure_ascii=False, indent=0)          # lo leído hasta un corte también vale
        if solo_leer:
            pr["titulares"] = len(indice.get("posts") or [])
            return
        posts = indice.get("posts") or []
        halladas = casar_indice(posts, discos, cfg.get("no_es_resena"), f.get("es_resena_blanca", cfg.get("es_resena_blanca")), titulo_min, tolerancia,
                                {**(cfg.get("secciones") or {}), **(f.get("secciones") or {})}, set(cfg["palabras_de_resena"]) if por_direccion else None)
        if leida:
            try:
                unicas, de_quien = list({x["url"]: x for x in halladas.values()}.values()), {x["url"]: por_id[i] for i, x in halladas.items()}
                en_pagina = f.get("nota_en") == "pagina"
                if not por_direccion:
                    pr["peticiones"] += pedir_frases(nav, host, unicas, int(cfg["frases_por_peticion"]), de_quien, f.get("frase_quitar"), f.get("nota_en") == "texto")
                if por_direccion or en_pagina:
                    pr["peticiones"] += mapas_web.pedir_paginas(nav, unicas, int(cfg["paginas_por_carga"]), de_quien, f.get("frase_quitar"), por_direccion and not f.get("sin_frase"), en_pagina)
            except (Prohibido, Bloqueado) as e:
                cache[f"_vetada|{f['id']}"] = {"fecha": hoy.isoformat()}
                pr["motivo"] = f"frases: {type(e).__name__}: {e}"[:150]
            except Exception as e:  # noqa: BLE001 — la reseña vale sin frase; las que falten se piden en la próxima carga
                pr["error"] = f"{type(e).__name__}: {e}"[:150]
            guardar_json(p_ind, indice, ensure_ascii=False, indent=0)
        leidas = {p["url"]: p for p in posts}
        with candado:
            pr["titulares"] = len(posts)
            for k in [k for k, v in cache.items() if k.endswith(f"|{f['id']}") and v.get("url") in leidas]:
                del cache[k]                              # lo que está en la lista se decide otra vez con las reglas de hoy
            for i, x in halladas.items():
                cache[f"{i}|{f['id']}"] = {"url": x["url"], "fecha_resena": x["fecha"]}
            for k, v in cache.items():
                i, _, fid = k.rpartition("|")
                if fid == f["id"] and v.get("url") and i in por_id:
                    p = leidas.get(v["url"]) or {}
                    pr["aciertos"] += _poner(por_id[i], f, v["url"], v.get("fecha_resena"), p.get("frase"), p.get("nota"))

    with ThreadPoolExecutor(max(1, len(lista))) as ex:
        list(ex.map(revista, lista))
    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
    if solo_leer:
        print(f"titulares: {len(lista)} revistas, {sum(p['titulares'] for p in por_revista.values())} titulares, {sum(p['peticiones'] for p in por_revista.values())} peticiones, "
              f"{sum('error' in p for p in por_revista.values())} con error (se reintentan en busqueda_inversa)")
        return 0
    datos_io.escribir(config, "candidato", discos)
    datos_io.terminar(config, "busqueda_inversa")
    puestas, errores = sum(p["aciertos"] for p in por_revista.values()), sum("error" in p for p in por_revista.values())
    _resumen(config, {"fecha": hoy.isoformat(), "segundos": round(time.time() - t0, 1), "peticiones": sum(p["peticiones"] for p in por_revista.values()),
                      "errores": errores, "resenas_nuevas": puestas, "por_revista": dict(sorted(por_revista.items())), "motivo": "completa"})
    print(f"reseñas por revista: {len(lista)} revistas, {sum(p['titulares'] for p in por_revista.values())} titulares, {puestas} reseñas puestas "
          f"({errores} revistas con error pasajero)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
