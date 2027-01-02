"""La ficha de cada discográfica (N9.644): país, años, de quién es, fundadores, web, logotipo y texto → data/sellos_info.json

  1. quién es      MusicBrainz dice qué sello publicó cada uno de nuestros discos (muchos discos por consulta): nunca se busca por el nombre, así que no se
                   cuela otro que se llame igual.
  2. sus datos     el volcado libre de sellos de MusicBrainz (180 MB, se lee al vuelo).
  3. logo y texto  Wikidata por el número de MusicBrainz, el logotipo en Wikimedia Commons (solo material libre; se guarda una copia) y la entrada de Wikipedia en inglés.
  4. foto          sin logotipo en Commons, la que el sello puso en su propia página de Bandcamp (se enlaza, no se copia): casi siempre es su logotipo.

Lo que no se sabe no se escribe. No hay fuente gratuita de ventas. Ajustes: data/sellos.yaml → `fichas`."""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
from collections import Counter, defaultdict

from PIL import Image

from . import candidatos_io, fotos, imagenes
from .artistas_ficha import _leer_json, caducado
from .artistas_textos import textos_wikipedia
from .ficheros import escribir
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .musicbrainz import API
from .punto_control import registrar_guardado
from .volcado_mb import BASE, lineas_flujo, ultimo_volcado
from .web.sellos import apuntar, clave_sello, finales_de, nombres_de_sello
from .wikidata_artistas import URL_SPARQL

# redes y tiendas que se enseñan: tipo de enlace de MusicBrainz o servidor → nombre corto
_WEB = ("official site",)
_REDES = {"bandcamp.com": "bandcamp", "youtube.com": "youtube", "instagram.com": "instagram", "facebook.com": "facebook", "discogs.com": "discogs", "soundcloud.com": "soundcloud"}


def claves_de(discos: list[dict], cfg: dict) -> tuple[dict[str, list[dict]], dict[str, set[str]]]:
    """({sello que se enseña: sus discos con número de MusicBrainz, los más nuevos primero}, {sello que se enseña: todas las claves con las que se escribe})."""
    nombres, fin = nombres_de_sello(discos, cfg), finales_de(cfg)
    suyos: dict[str, list[dict]] = defaultdict(list)
    formas: dict[str, set[str]] = defaultdict(set)
    for d in sorted(discos, key=lambda d: d.get("fecha") or "", reverse=True):
        n = nombres.get(d.get("sello"))
        if n:
            formas[n] |= {clave_sello(n, fin), clave_sello(d["sello"], fin)}
            if d.get("mbid"):
                suyos[n].append(d)
    return dict(suyos), dict(formas)


def _guardar(p: str, info: dict) -> None:
    guardar_json(p, info, ensure_ascii=False, indent=0, sort_keys=True)


def apuntar_discos(config: dict, discos: list[dict]) -> None:
    """Antes de guardar los discos (clasificar y la migración): cada uno, a su sello, y la tabla de sellos con todos. Primero la tabla, para que ningún disco apunte a uno que no está."""
    rutas = config.get("rutas") or {}
    p = os.path.join(os.path.dirname(ruta(rutas["discos"])), os.path.basename(rutas["sellos_info"])) if {"discos", "sellos_info"} <= rutas.keys() else ""      # siempre al lado de sus discos
    antes = _leer_json(p, {}) if p else {}
    info = apuntar(discos, copy.deepcopy(antes), cargar_yaml("data/sellos.yaml"))
    if p and info != antes:
        _guardar(p, info)


def _json(nav: Navegador, url: str) -> dict | None:
    r = nav.get(url, usar_cache=False, acepta="application/json")
    return json.loads(r.texto) if r.estado == 200 else None


def quien_es(nav: Navegador, pendientes: list[str], suyos: dict, formas: dict, cfg: dict, fin: list[str], avisos: list[str]) -> dict[str, str | None]:
    """{sello: su número en MusicBrainz, o None si ninguno de sus discos lo dice}. Un disco de cada sello en la primera vuelta; los que no contesten, el siguiente disco.
    Una consulta sin respuesta no tira lo ya averiguado (24-dic: una sola dejó la carga a cero): sus sellos no salen, y vuelven a tocar en la próxima; a la tercera seguida, se para."""
    res: dict[str, str | None] = {}
    lote, tope, vueltas = int(cfg.get("discos_por_consulta", 20)), int(cfg.get("max_consultas", 400)), int(cfg.get("discos_por_sello", 3))
    hechas = seguidas = 0
    sin_respuesta: set[str] = set()
    for v in range(vueltas):
        turno = [n for n in pendientes if n not in res and len(suyos[n]) > v]
        for i in range(0, len(turno), lote):
            if hechas >= tope:
                print(f"  sellos: tope de {tope} consultas; el resto, en la próxima carga")
                return res
            de = {suyos[n][v]["mbid"]: n for n in turno[i:i + lote]}
            q = urllib.parse.urlencode({"query": "rgid:(" + " OR ".join(de) + ")", "limit": 100, "fmt": "json"})
            hechas += 1
            try:
                j, seguidas = _json(nav, f"{API}release?{q}"), 0
                if j is None:
                    raise ConnectionError("no contesta bien")
            except (ConnectionError, ValueError) as e:
                seguidas += 1
                sin_respuesta |= set(de.values())
                if seguidas >= int(cfg.get("fallos_seguidos", 3)):
                    avisos.append(f"MusicBrainz: {e}, {seguidas} veces seguidas en la consulta {hechas}")
                    return res
                continue
            votos: dict[str, Counter] = defaultdict(Counter)
            for r in (j or {}).get("releases") or []:
                n = de.get((r.get("release-group") or {}).get("id"))
                for li in r.get("label-info") or [] if n else []:
                    s = li.get("label") or {}
                    if s.get("id") and clave_sello(s.get("name") or "", fin) in formas[n]:
                        votos[n][s["id"]] += 1
            res.update({n: min(c, key=lambda m: (-c[m], m)) for n, c in votos.items()})
    if sin_respuesta - set(res):
        avisos.append(f"MusicBrainz: {len(sin_respuesta - set(res))} sellos sin respuesta")
    res.update({n: None for n in pendientes if n not in res and n not in sin_respuesta})
    return res


def _pais(f: dict) -> str | None:
    zona = f.get("area") or {}
    codigos = [f.get("country"), *(zona.get("iso-3166-1-codes") or []), *(zona.get("iso-3166-2-codes") or [])]
    p = next((c[:2] for c in codigos if c), None)
    return p if p and p not in ("XW", "XE") else None      # «todo el mundo» y «Europa» no son un país


def _de(f: dict, tipo: str, sentido: str, que: str = "label") -> list[dict]:
    return [r[que] for r in f.get("relations") or [] if r.get("type") == tipo and r.get("direction") == sentido and not r.get("ended") and r.get(que)]


def _ficha(f: dict) -> dict:
    """Lo que se guarda de la fila del volcado."""
    enlaces = [(r["type"], r["url"]["resource"]) for r in f.get("relations") or [] if r.get("target-type") == "url" and not r.get("ended") and r.get("url")]
    redes: dict[str, str] = {}
    for _, u in enlaces:
        host = (urllib.parse.urlparse(u).hostname or "").removeprefix("www.")
        red = next((k for h, k in _REDES.items() if host == h or host.endswith("." + h)), None)
        if red and u.startswith("https://"):
            redes.setdefault(red, u)
    vida = f.get("life-span") or {}
    res = {"nombre": f.get("name"), "pais": _pais(f), "desde": (vida.get("begin") or "")[:4], "hasta": (vida.get("end") or "")[:4],
           "duenos": [{"id": s["id"], "n": s["name"]} for s in _de(f, "label ownership", "backward")],
           "sociedades": [{"id": s["id"], "n": s["name"]} for s in _de(f, "imprint", "backward")],
           "suyos": sorted({s["name"] for s in _de(f, "label ownership", "forward")}),
           "fundadores": list(dict.fromkeys(r["artist"]["name"] for r in f.get("relations") or [] if r.get("type") == "label founder" and r.get("artist"))),
           "web": next((u for t, u in enlaces if t in _WEB and u.startswith("http")), None), "redes": redes}
    return {k: v for k, v in res.items() if v}


def del_volcado(filas, ids: set[str], antes_a_mano: dict[str, str] | None = None) -> dict[str, dict]:
    """Las fichas de `ids`. Al dueño que es la misma empresa con otro nombre («Atlantic Recording Corporation») se le pregunta a su vez de quién es."""
    antes_a_mano = {n: v for n, v in (antes_a_mano or {}).items() if n in ids}
    pedidos, ids = ids, ids | set(antes_a_mano.values())
    fichas, duenos, desde, antes = {}, {}, {}, {}
    for f in filas:
        previos = [r["label"]["id"] for r in f.get("relations") or [] if r.get("type") == "label rename" and r.get("label") and r.get("direction") == "backward"]
        if previos or any(r.get("type") == "label rename" for r in f.get("relations") or []):
            antes[f["id"]], desde[f["id"]] = previos, ((f.get("life-span") or {}).get("begin") or "")[:4]
        if f.get("id") in ids:
            fichas[f["id"]] = _ficha(f)
        d = _de(f, "label ownership", "backward")
        if d:
            duenos[f["id"]] = [{"id": s["id"], "n": s["name"]} for s in d]
    cuantos = Counter(s["id"] for l in duenos.values() for s in l)
    for n, v in antes_a_mano.items():                  # lo que MusicBrainz solo cuenta en una nota: lo que falta en la ficha nueva está en la de antes
        if n in fichas and v in fichas:
            viejo = fichas[v]
            fichas[n] = {**viejo, **fichas[n], "desde": min(filter(None, (viejo.get("desde"), fichas[n].get("desde"))), default=None), "redes": {**(viejo.get("redes") or {}), **(fichas[n].get("redes") or {})}}
    fichas = {m: x for m, x in fichas.items() if m in pedidos}
    for m, x in fichas.items():
        vistos, cola = {m}, list(antes.get(m) or [])
        while cola:                                    # cambió de nombre: su año es el del primero («Nuclear Blast», 1987; «Nuclear Blast Records», 2022)
            a = cola.pop()
            if a not in vistos:
                vistos.add(a)
                cola += antes.get(a) or []
                x["desde"] = min(filter(None, (x.get("desde"), desde.get(a))), default=None)
        x["_arriba"] = {s["id"]: duenos[s["id"]] for s in (x.get("duenos") or []) + (x.get("sociedades") or []) if s["id"] in duenos}
        x["_cuantos"] = {s["id"]: cuantos[s["id"]] for s in [*(x.get("duenos") or []), *(x.get("sociedades") or []), *(d for l in x["_arriba"].values() for d in l)]}
    return fichas


def fotos_bandcamp(nav: Navegador, info: dict[str, dict], orden: list[str], cfg: dict, hoy: dt.date) -> None:
    """La foto del perfil de cada sello en su Bandcamp, a los que no tienen logotipo; los que más discos tienen, primero, y como mucho `max_fotos` por carga (una petición cada 4 s)."""
    pedidas = 0
    for k in orden:
        x = info.get(k) or {}
        u = (x.get("redes") or {}).get("bandcamp")
        if not u or x.get("logo") or not caducado(x.get("foto_vista"), int(cfg.get("refrescar_foto_dias", 180)), k, hoy, 0):
            continue
        if pedidas >= int(cfg.get("max_fotos", 300)):
            break
        pedidas += 1
        try:
            r = nav.get(u, usar_cache=False)
        except Prohibido:
            r = None
        x["foto_vista"] = hoy.isoformat()
        m = re.search(r'<img src="([^"]+)" class="band-photo"', r.texto) if r and r.estado == 200 else None
        f = m and imagenes.de(m[1])
        if f and f["origen"] == "bandcamp":
            fotos.de_sello(x, {k: imagenes.con_lado(m[1], lado) for k, lado in zip("up", imagenes.tabla()["origenes"]["bandcamp"]["foto_sello"].values())})


def volcado(nav: Navegador):
    """Las filas del último volcado de sellos, leídas al vuelo."""
    r = nav.flujo(f"{BASE}{ultimo_volcado(nav)}/label.tar.xz")
    try:
        yield from lineas_flujo(r.raw, exigir_fin=True)
    finally:
        r.close()


def dueno(f: dict, fin: list[str], oficiales=(), texto: str = "", minimo: int = 2) -> str | None:
    """De quién es, o None si no está claro. Manda Wikidata (`oficiales`); si da varios, el que nombra el texto o el que también dice MusicBrainz.
    Sin Wikidata, el de MusicBrainz (o, si no dice dueño, la casa que lo usa como marca) solo si es uno y tiene `minimo` sellos o lo nombra el texto: allí hay anotaciones
    sueltas (24-dic: Warner Records salía como de «Recordcore»). Si el texto lo llama independiente, MusicBrainz solo vale si el texto nombra a ese dueño
    (Fat Possum → Epitaph), y «independiente de X» descarta a X aunque lo diga Wikidata (Planet Mu → Virgin)."""
    propio, texto = clave_sello(f.get("nombre") or "", fin), texto.casefold()

    def ajeno(n: str) -> bool:      # no es el mismo sello ni su sociedad («Relapse Records, Inc.»)
        k = clave_sello(n, fin)
        return bool(k) and not k.startswith(propio) and not propio.startswith(k)
    directos, casas, arriba = list(f.get("duenos") or []), list(f.get("sociedades") or []), f.get("_arriba") or {}
    suben = [x for s in directos + casas if not ajeno(s["n"]) for x in arriba.get(s["id"], [])]
    mb = {clave_sello(s["n"], fin): s for s in directos + suben if ajeno(s["n"])} or {clave_sello(s["n"], fin): s for s in casas if ajeno(s["n"])}
    wd = {clave_sello(n, fin): n for n in oficiales if clave_sello(n, fin) not in ("", propio)}      # aquí «Warner Music Group» no es «Warner Records» con otro nombre
    if not wd:
        libre = "independent" in texto
        wd = {k: s["n"] for k, s in mb.items() if (not libre and (f.get("_cuantos") or {}).get(s["id"], 0) >= minimo) or s["n"].casefold() in texto}
        wd = {k: n for k, n in wd.items() if not any(k != o and k.startswith(o) for o in wd)}      # «Concord» y «Concord Music Group»: la misma casa
    wd = {k: n for k, n in wd.items() if not re.search(r"independent(?:ly)? (?:of|from) (?:the )?" + re.escape(n.casefold().split()[0]) + r"(?!\w)", texto)}
    for criba in (lambda k: True, lambda k: wd[k].casefold() in texto, lambda k: k in mb):
        quedan = [k for k in wd if criba(k)]
        if len(quedan) == 1:
            return wd[quedan[0]]
    return None


def duenos_wikidata(nav: Navegador, ids: list[str], url: str = URL_SPARQL) -> dict[str, list[str]] | None:
    """{número de MusicBrainz: sus dueños de hoy} (empresa matriz y «propiedad de», sin las que ya terminaron). Personas no: suelen ser
    fundadores que ya vendieron (28-dic: Bloodshot salía como de Rob Miller, y es de Exceleration desde 2021)."""
    consulta = """SELECT DISTINCT ?m ?n WHERE { VALUES ?m { %s } ?q wdt:P966 ?m . VALUES (?p ?v) { (p:P749 ps:P749) (p:P127 ps:P127) } ?q ?p ?s . ?s ?v ?d ; a wikibase:BestRank .
      FILTER NOT EXISTS { ?s pq:P582 ?fin } FILTER NOT EXISTS { ?d wdt:P576 ?cerrada } FILTER NOT EXISTS { ?d wdt:P31 wd:Q5 } ?d rdfs:label ?n FILTER(lang(?n) = "en") }""" % " ".join(f'"{m}"' for m in ids)
    r = nav.post_json(url, ("query=" + urllib.parse.quote(consulta, safe="")).encode(), acepta="application/sparql-results+json", tipo="application/x-www-form-urlencoded")
    if r.estado != 200:
        return None
    res: dict[str, list[str]] = {}
    for f in json.loads(r.texto)["results"]["bindings"]:
        if "m" in f and "n" in f:
            res.setdefault(f["m"]["value"], []).append(f["n"]["value"])
    return res


def de_wikidata(nav: Navegador, ids: list[str], url: str = URL_SPARQL) -> dict[str, dict] | None:
    """{número de MusicBrainz: {logo, pais, desde, titulo}} de los sellos que están en Wikidata. None si la consulta falla."""
    consulta = """SELECT ?m (SAMPLE(?lo) AS ?logo) (SAMPLE(?p) AS ?pais) (MIN(?f) AS ?desde) (SAMPLE(?t) AS ?titulo) WHERE { VALUES ?m { %s } ?q wdt:P966 ?m .
      OPTIONAL { ?q wdt:P154 ?lo } OPTIONAL { ?q wdt:P17/wdt:P297 ?p } OPTIONAL { ?q wdt:P571 ?f }
      OPTIONAL { ?a schema:about ?q ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t } } GROUP BY ?m""" % " ".join(f'"{m}"' for m in ids)
    r = nav.post_json(url, ("query=" + urllib.parse.quote(consulta, safe="")).encode(), acepta="application/sparql-results+json", tipo="application/x-www-form-urlencoded")
    if r.estado != 200:
        return None
    return {f["m"]["value"]: {k: v["value"] for k, v in f.items() if k != "m" and v.get("value")} for f in json.loads(r.texto)["results"]["bindings"]}


def logos(nav: Navegador, ficheros: list[str], cfg: dict) -> dict[str, str]:
    """{fichero de Commons: dirección de su copia pequeña}: Commons dice la dirección exacta (una inventada puede no existir)."""
    api, ancho, res = cfg.get("api_commons", "https://commons.wikimedia.org/w/api.php"), int(cfg.get("logo_ancho", 330)), {}
    for i in range(0, len(ficheros), 50):
        titulos = "|".join("File:" + f for f in ficheros[i:i + 50])
        q = urllib.parse.urlencode({"action": "query", "prop": "imageinfo", "iiprop": "url|size", "iiurlwidth": ancho, "titles": titulos, "format": "json", "formatversion": 2, "maxlag": 5})
        j = (_json(nav, f"{api}?{q}") or {}).get("query") or {}
        antes = {x["to"]: x["from"] for x in j.get("normalized") or []}
        for p in j.get("pages") or []:
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("thumburl"):
                res[antes.get(p["title"], p["title"]).removeprefix("File:")] = ii["thumburl"].split("?")[0]
    return res


def _se_ve(fichero: str) -> bool:
    """False si el dibujo es casi blanco sobre transparente: la web lo pone sobre blanco (el de Rimas no se veía)."""
    try:
        with Image.open(fichero) as im:
            m = im.convert("RGBA")
    except OSError:
        return True
    m.thumbnail((80, 80))
    b = m.tobytes()
    puntos = [b[i:i + 4] for i in range(0, len(b), 4)]
    tinta = [sum(p[:3]) / 3 for p in puntos if p[3] > 128]
    return not tinta or len(tinta) == len(puntos) or sum(x < 225 for x in tinta) / len(tinta) > 0.06


def copiar_logos(nav: Navegador, de: dict[str, str], carpeta: str, res: dict[str, str]) -> None:
    """Apunta en `res` {número del sello: su copia en site/img/sellos}, según llegan: si cortan a mitad, lo copiado vale. Son de licencia libre y Commons no quiere que otra web enseñe los suyos (429, 24-dic): se guarda una copia."""
    os.makedirs(carpeta, exist_ok=True)
    for m, u in de.items():
        nombre = f"{m}{os.path.splitext(u)[1].lower()}"
        destino = os.path.join(carpeta, nombre)
        if not os.path.exists(destino):
            r = nav.flujo(u)
            try:
                datos = r.raw.read(400_001, decode_content=True)
            finally:
                r.close()
            if not datos or len(datos) > 400_000:
                continue
            with escribir(destino, "wb") as f:
                f.write(datos)
        if _se_ve(destino):
            res[m] = f"img/sellos/{nombre}"


def fichas(config: dict, discos: list[dict], nav: Navegador, filas=None) -> int:
    """Pone al día data/sellos_info.json: {clave del sello: ficha}. `filas`: el volcado ya abierto (pruebas)."""
    cfg_s = cargar_yaml("data/sellos.yaml")
    cfg, fin, hoy = cfg_s.get("fichas") or {}, finales_de(cfg_s), dt.date.today()
    if not cfg.get("activo", True):
        return 0
    p = ruta(config["rutas"].get("sellos_info", "data/sellos_info.json"))
    info: dict[str, dict] = _leer_json(p, {})
    registrar_guardado(p, info)
    apuntar(discos, info, cfg_s)
    suyos, formas = claves_de(discos, cfg_s)
    dias, sin = int(cfg.get("refrescar_dias", 90)), int(cfg.get("reintento_dias", 45))
    k, regla = {n: clave_sello(n, fin) for n in suyos}, int(cfg.get("regla", 1))
    def toca(n):
        x = info.get(k[n]) or {}
        return not x.get("f") or (x.get("id") and x.get("v") != regla) or caducado(x.get("f"), int(cfg.get("reintento_corte_dias", 7)) if x.get("a_medias") else dias if x.get("id") else sin, k[n], hoy, 0 if x.get("a_medias") else 30)
    por_hacer = sorted((n for n in suyos if toca(n)), key=lambda n: (-len(suyos[n]), n))
    if len(por_hacer) < int(cfg.get("minimo_nuevos", 20)):
        print(f"sellos: {sum('f' in x for x in info.values())} con ficha; {len(por_hacer)} nuevos, aún no compensa leer el volcado")
        por_hacer = []
    avisos: list[str] = []
    sin_quien: list[str] = []      # aparte: un sello por el que no se pudo preguntar no deja a medias las fichas de los demás

    def paso(que: str, hacer, defecto):
        """Si una web se niega, se para con ella y se avisa; lo de las demás se guarda igual."""
        try:
            return hacer()
        except (Bloqueado, Prohibido, ConnectionError, ValueError) as e:      # EstadoHTTP es un ConnectionError
            avisos.append(f"{que}: {e}")
            return defecto

    # si solo cambió la regla (`regla` en data/sellos.yaml), ya se sabe quién es: no se vuelve a preguntar disco a disco
    ids = {n: x["id"] for n in por_hacer if (x := info.get(k[n]) or {}).get("id") and x.get("v") != regla}
    nuevos = [n for n in por_hacer if n not in ids]
    ids |= {} if not nuevos else paso("MusicBrainz", lambda: quien_es(nav, nuevos, suyos, formas, cfg, fin, sin_quien), {})
    con = {m for m in ids.values() if m}
    datos = paso("volcado de sellos", lambda: del_volcado(filas if filas is not None else volcado(nav), con, cfg.get("antes")), {}) if con else {}
    if con and not datos:
        print("sellos: FASE CON AVISO: " + " · ".join(sin_quien + avisos or ["el volcado no trae ninguno"]) + ". Se queda lo que había")
        return 1
    lista, wd, casas, sin_casa = sorted(con), {}, {}, set()
    for i in range(0, len(lista), 300):
        wd.update(paso("Wikidata", lambda i=i: de_wikidata(nav, lista[i:i + 300]), None) or {})
        de = paso("dueños de Wikidata", lambda i=i: duenos_wikidata(nav, lista[i:i + 300]), None)
        casas.update(de or {})
        sin_casa |= set(lista[i:i + 300]) if de is None else set()      # sin Wikidata no se decide de quién es: se queda lo que se sabía con esta misma regla
    nombre_logo = {m: urllib.parse.unquote(x["logo"].rsplit("/", 1)[-1]).replace("_", " ") for m, x in wd.items() if x.get("logo")}
    en_commons = paso("Wikimedia Commons", lambda: logos(nav, sorted(set(nombre_logo.values())), cfg), {})
    copias: dict[str, str] = {}
    paso("copia de los logotipos", lambda: copiar_logos(nav, {m: en_commons[n] for m, n in nombre_logo.items() if n in en_commons}, ruta(cfg.get("carpeta_logos", "site/img/sellos")), copias), None)
    textos = paso("Wikipedia", lambda: textos_wikipedia(nav, sorted({x["titulo"] for x in wd.values() if x.get("titulo")}), cfg), {})
    for n, m in ids.items():
        f, w = datos.get(m) or {}, wd.get(m) or {}
        t = textos.get(w.get("titulo") or "") or {}
        previo = info.get(k[n]) or {}
        mismo = previo if m and previo.get("id") == m else {}
        suya = {"foto_vista": mismo.get("foto_vista"), "imagenes": [q for q in fotos.sus_fotos(mismo) if avisos or not q.get("c")]}      # el logotipo de Commons se vuelve a mirar cada vez
        fotos.de_sello(suya, {"u": copias[m], "c": nombre_logo[m]} if m in copias else None)
        casa = (mismo.get("dueno") if mismo.get("v") == regla else None) if m in sin_casa else dueno(f, fin, casas.get(m, ()), t.get("t") or mismo.get("texto") or "", int(cfg.get("dueno_min_sellos", 2)))
        info[k[n]] = {c: previo[c] for c in ("nombre", "formas") if c in previo} | ({c: v for c, v in mismo.items() if c != "dueno"} if avisos else {}) | {c: v for c, v in {      # en una pasada cortada, lo que ya se sabía se queda
            "f": hoy.isoformat(), "a_medias": bool(avisos and m), "id": m, "v": m and m not in sin_casa and regla, "pais": f.get("pais") or w.get("pais"), "desde": f.get("desde") or (w.get("desde") or "")[:4], "hasta": f.get("hasta"),
            "dueno": casa, "suyos": f.get("suyos"), "fundadores": f.get("fundadores"), "web": f.get("web"), "redes": f.get("redes"),
            **suya, "texto": t.get("t"), "texto_url": t.get("u")}.items() if v}
    for x in info.values():      # «Recordcore» no enseña a Warner Records como suyo si Warner no dice que es de Recordcore
        if x.get("suyos"):
            x["suyos"] = [s for s in x["suyos"] if not (y := info.get(clave_sello(s, fin)) or {}).get("id") or info.get(clave_sello(y.get("dueno") or "", fin)) is x]
    paso("Bandcamp", lambda: fotos_bandcamp(nav, info, [k[n] for n in sorted(suyos, key=lambda n: (-len(suyos[n]), n))], cfg, hoy), None)
    avisos = sin_quien + avisos
    _guardar(p, info)
    y = [x for x in info.values() if x.get("id")]
    print(f"sellos: {sum('f' in x for x in info.values())} mirados, {len(y)} identificados · " + ", ".join(f"{c} {sum(1 for x in y if x.get(c))}" for c in ("pais", "desde", "dueno", "web", "logo", "texto")))
    if avisos:
        print("sellos: FASE CON AVISO: " + " · ".join(avisos) + ". No se insiste; lo que falta, en otra carga")
        return 1
    return 0


def main(_argv: list[str] | None = None) -> int:
    config = cargar_config()
    return fichas(config, candidatos_io.leer(ruta(config["rutas"]["discos"]), []), Navegador(config, RAIZ))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
