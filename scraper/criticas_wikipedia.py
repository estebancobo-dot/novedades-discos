"""Críticas de los medios desde Wikipedia: la tabla «Album ratings» del artículo de cada disco conocido.

Por qué (4-dic-2026): discos muy conocidos (p. ej. Ella Langley – Dandelion) no tenían ninguna reseña porque
ninguna de nuestras webs de críticas los había reseñado y AnyDecentMusic solo guarda los discos del momento. El
artículo de Wikipedia de esos discos trae la tabla de críticas profesionales: medio, nota y la cita de cada crítica
(enlace, título, autor y fecha), además de la nota de Metacritic.

Cómo:
1. Las listas «List of AAAA albums» de Wikipedia enlazan cada disco con su artículo: de ahí sale qué artículo es el
   de cada disco nuestro (mismo artista y título). Sin búsquedas a ciegas: si el disco no está enlazado, no se toca.
2. De cada artículo se lee su texto (por lotes, con la API de MediaWiki: decisión del usuario del 13-dic; sin camino «uno a uno») y se sacan las críticas de la plantilla. Se guarda en una caché y solo se vuelve a leer si el
   disco es reciente (las críticas se van añadiendo las primeras semanas).
3. Se añaden al disco como reseñas (vía «wikipedia»); si ya había una del mismo medio, se completa.

Todo configurable en data/config.yaml → criticas_wikipedia. Sin datos inventados: solo lo que dice la tabla."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse

import mwparserfromhell as mw

from . import datos_io
from .config import RAIZ, cargar_config, ruta
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .punto_control import registrar_guardado
from .referencia_wikipedia import clave_disco, es_de_nuestras_familias, guardar_referencia  # noqa: F401  (reexportadas: antes vivían aquí)
from .resenas import fusionar_resenas
from .util import dias_escalonados, normalizar, parse_fecha
from .wikidata_artistas import articulos_por_mbid, articulos_por_titulo

VERSION_LECTURA = 3          # 2 = 22-dic: tablas con comentarios y «Album reviews». 3 = 26-dic: críticas contadas en el texto (N9.673). Al subirla se releen los artículos que quedaron sin críticas
_CITAS = ("cite web", "cite news", "cite magazine", "cite journal", "cite av media", "cite")


# ------------------------------------------------------------------ texto de Wikipedia (N9.510: lo lee la librería mwparserfromhell)
def _referencias(codigo):
    return codigo.ifilter_tags(matches=lambda t: str(t.tag).strip().lower() == "ref")


def limpiar_wiki(valor) -> str:
    """El texto a la vista: [[A|B]] → B, ''x'' → x, sin plantillas, referencias ni comentarios."""
    codigo = mw.parse(str(valor or ""))
    for t in list(_referencias(codigo)):
        codigo.remove(t)
    for t in codigo.filter_templates(recursive=codigo.RECURSE_OTHERS):          # {{ill|Metalitalia|it}}: enlace a la Wikipedia de otro idioma; se borraba y el medio se quedaba en «'»
        if normalizar(t.name.strip_code()) in ("ill", "interlanguage link", "nowrap") and t.has("1"):
            codigo.replace(t, (t.get("lt") if t.has("lt", ignore_empty=True) else t.get("1")).value)
    return re.sub(r"\s+", " ", codigo.strip_code().replace("\xa0", " ")).strip()


def plantilla(codigo, nombres):
    """La primera plantilla con uno de esos nombres (los comentarios y los «_» no cuentan), o None."""
    buscados = {normalizar(n) for n in nombres}
    return next((p for p in codigo.ifilter_templates() if normalizar(p.name.strip_code().replace("_", " ")) in buscados), None)


def parametros(p) -> dict:
    return {str(x.name.strip_code()).strip().lower(): x.value for x in p.params if x.showkey}


def nota(valor) -> str | None:
    """«{{Rating|4.5|5}}» → «4.5/5»; «{{Rating-10|8}}» → «8/10»; «7.5/10», «B+» se dejan como están."""
    for p in mw.parse(valor).ifilter_templates(recursive=False):
        m = re.fullmatch(r"rating(?:-(\d+))?", str(p.name).strip().lower())
        v = [limpiar_wiki(x.value) for x in p.params if not x.showkey]
        if m and v and re.fullmatch(r"[\d.]+", v[0]) and (m.group(1) or v[1:] and v[1].isdigit()):
            return f"{float(v[0]):g}/{m.group(1) or v[1]}"
    codigo = mw.parse(str(valor or ""))
    for t in codigo.filter_tags(matches=lambda t: str(t.tag).strip().lower() == "br"):      # dos notas en dos líneas: «9.1/10<br>8.0/10» se leía «9.1/108.0/10», un cero (N9.673)
        codigo.replace(t, " ")
    t = limpiar_wiki(codigo)
    notas = re.findall(r"\d+(?:\.\d+)?/\d+", t)
    return " ".join(notas) if len(t) > 20 and notas else t[:20] or None      # «8/10 (Pt.1), 6/10 (Pt.2)» se cortaba por la mitad de la segunda


_NUMEROS = {n: i for i, n in enumerate("zero one two three four five six seven eight nine ten".split())}
_NUM = r"(\d+(?:\.\d+)?|" + "|".join(_NUMEROS) + r")"
_RX_DE = re.compile(rf"\b{_NUM}(\s+and\s+a\s+half)?(?:\s+stars?)?\s*(?:/|\s+out\s+of(?:\s+a\s+possible)?\s+)\s*{_NUM}\b", re.I)


def nota_en_frase(texto: str) -> str | None:
    """«gave it four and a half stars out of five» → «4.5/5»; «8 out of 10» → «8/10». Con dos notas distintas no se sabe cuál es: None."""
    v = lambda x: float(_NUMEROS.get(x.lower(), x) if x[0].isalpha() else x)
    n = {(v(a) + (0.5 if medio else 0), v(b)) for a, medio, b in _RX_DE.findall(texto)}
    n = {(a, b) for a, b in n if b in (5, 10, 100) and a <= b}
    return "{:g}/{:g}".format(*n.pop()) if len(n) == 1 else None


def criticas_en_texto(codigo, cfg: dict) -> list[dict]:
    """N9.673: las críticas de un artículo sin tabla, contadas en su apartado de recepción. Una referencia es una crítica si su medio está nombrado en la frase que la
    lleva, trae nota o su titular o su dirección dicen que es una reseña, y nada habla de listas, premios, ventas, noticias o películas (`cfg`: criticas_wikipedia.en_texto)."""
    apartado = next(iter(codigo.get_sections(matches=cfg["apartado"], flags=re.I, include_headings=False)), None)
    if apartado is None:
        return []
    con_nombre = {_nombre_ref(t): t.contents for t in _referencias(codigo) if _nombre_ref(t) and not t.self_closing and t.contents}
    fuera, dentro, out, vistos, frase = re.compile(cfg["no_es_critica"], re.I), re.compile(cfg["es_critica"], re.I), [], {normalizar(m) for m in cfg.get("no_son_medios") or []}, ""
    for trozo in re.split(r"(<ref[^>]*?/>|<ref.*?</ref>|\n)", str(apartado), flags=re.S | re.I):
        if not trozo.lower().startswith("<ref"):
            texto = limpiar_wiki(trozo)
            if texto or trozo == "\n":                       # varias referencias seguidas cierran la misma frase
                frase = re.split(r"(?<=[.!?”\"])\s+(?=[A-Z])", texto)[-1] if re.search(r"[.!?”\"]\s*$", texto) else texto
            continue
        c = cita_de(trozo, con_nombre)
        medio = c.pop("medio", None)
        if not medio or not c.get("url") or not frase or fuera.search(f"{frase} {c.get('titulo') or ''} {c['url']}") or normalizar(medio) in vistos:
            continue
        puntos = nota_en_frase(frase)
        if f" {normalizar(medio)} " in f" {normalizar(frase)} " and (puntos or dentro.search(f"{c.get('titulo') or ''} {c['url']}")):
            vistos.add(normalizar(medio))
            out.append({"medio": medio, "nota": puntos, **c})
    return out


def _nombre_ref(t) -> str | None:
    return next((str(a.value).strip() for a in t.attributes if str(a.name).strip().lower() == "name" and a.value), None)


def cita_de(valor, con_nombre: dict) -> dict:
    """Lo de `cita` más el medio que nombra la referencia."""
    return cita(valor, con_nombre, ("work", "website", "magazine", "newspaper", "journal", "publisher"))


def cita(valor, con_nombre: dict, medio: tuple = ()) -> dict:
    """{url, titulo, fecha, autor} de la referencia que acompaña a la nota (en línea o por nombre)."""
    for t in _referencias(mw.parse(valor)):
        contenido = con_nombre.get(_nombre_ref(t)) if t.self_closing or not t.contents else t.contents
        if not contenido:
            continue
        p = plantilla(contenido, _CITAS)
        if p is None:
            enlace = next(contenido.ifilter_external_links(), None)
            if enlace is not None:
                return {"url": str(enlace.url)}
            continue
        c = {k: limpiar_wiki(v) for k, v in parametros(p).items()}
        autor = c.get("author") or " ".join(x for x in (c.get("first") or c.get("first1"), c.get("last") or c.get("last1")) if x)
        return {k: v for k, v in {"medio": next((c[k] for k in medio if c.get(k)), None), "url": c.get("url"), "titulo": c.get("title"), "fecha": c.get("date"), "autor": autor}.items() if v}
    return {}


def criticas(texto: str, nombres: list[str], en_texto: dict | None = None) -> tuple[list[dict], dict]:
    """→ ([{medio, nota, url, titulo, fecha, autor}], {"MC": "86/100", …}) de la tabla de críticas del artículo; sin tabla y con `en_texto`, de su apartado de recepción."""
    if re.search(r"\{\{\s*infobox[ _](song|single)\b", texto, re.I) and not re.search(r"\{\{\s*infobox[ _]album\b", texto, re.I):
        return [], {}                              # el artículo es el de la canción que se llama como el disco
    codigo = mw.parse(texto)
    tabla = plantilla(codigo, nombres)
    if tabla is None:
        return (criticas_en_texto(codigo, en_texto), {}) if en_texto else ([], {})
    p = parametros(tabla)
    con_nombre: dict = {}
    for t in _referencias(codigo):
        if _nombre_ref(t) and not t.self_closing and t.contents:
            con_nombre.setdefault(_nombre_ref(t), t.contents)
    out = []
    for k in sorted((k for k in p if re.fullmatch(r"rev\d+", k)), key=lambda k: int(k[3:])):
        medio, valor = limpiar_wiki(p[k]), p.get(f"{k}score", "")
        if re.search(r"\w", medio):
            out.append({"medio": medio, "nota": nota(valor), **cita(valor, con_nombre)})
    return out, {k.upper(): nota(v) for k, v in p.items() if k in ("mc", "adm", "aoty") and nota(v)}


def articulos_de_lista(texto: str) -> dict[str, str]:
    """{clave del disco: título del artículo} de una lista «List of AAAA albums» (filas de tabla: el artista y,
    en la celda siguiente, el título en cursiva enlazado a su artículo)."""
    out = {}
    for fila in re.split(r"\n\|-[^\n]*", texto):
        celdas = [c.strip() for c in re.split(r"\n\s*[|!]", "\n" + fila) if c.strip()]
        for i, celda in enumerate(celdas):
            m = re.match(r"^(?:[^|]*\|)?\s*''\s*\[\[([^\]|]+)(?:\|([^\]]+))?\]\]\s*''", celda)
            if not m or i == 0:
                continue
            artista = limpiar_wiki(re.sub(r"^[^|\[]*\|(?!\])", "", celdas[i - 1]))
            titulo = limpiar_wiki(m.group(2) or m.group(1))
            if artista and titulo:
                out[clave_disco(artista, titulo)] = m.group(1).strip()
            break
    return out


def _frase(titulo_cita: str | None, d: dict) -> str | None:
    """El titular de la crítica, si dice algo más que el artista y el título («Dandelion — Ella Langley» no)."""
    if not titulo_cita:
        return None
    resto = set(normalizar(titulo_cita).split()) - set(normalizar(d.get("artista")).split()) \
        - set(normalizar(d.get("titulo")).split()) - {"review", "album", "by", "s"}
    return titulo_cita if len(resto) >= 4 else None


# ------------------------------------------------------------------ lectura por lotes (C3, decisión del usuario 13-dic)
def textos_de_lote(respuesta: str, pedidos: list[str]) -> dict[str, str]:
    """Texto wiki de cada título pedido a partir de una respuesta de `action=query&prop=revisions` (con `redirects=1`,
    `formatversion=2`). El que la API dice que no existe (`missing`) da "": así se apunta y no se vuelve a pedir en cada carga. Sigue las
    normalizaciones y redirecciones de la API. Una respuesta con `error` o que no es JSON da {}."""
    try:
        d = json.loads(respuesta)
    except ValueError:
        return {}
    q = d.get("query") or {}
    if d.get("error") or not q:
        return {}
    destino = {}
    for pagina in q.get("pages") or []:
        if pagina.get("missing"):
            destino[pagina["title"]] = ""
            continue
        try:
            destino[pagina["title"]] = pagina["revisions"][0]["slots"]["main"]["content"]
        except (KeyError, IndexError, TypeError):
            continue
    salto = {}
    for x in (q.get("normalized") or []) + (q.get("redirects") or []):
        salto[x["from"]] = x["to"]
    out = {}
    for t in pedidos:
        t2 = t
        for _ in range(4):
            t2 = salto.get(t2) or salto.get(t2.replace(" ", "_"), t2)      # se piden con «_»: así vuelve «Artificial_(2026_film)#Music»
        if t2 not in destino and t2.replace("_", " ") in destino:      # la API cuenta «_» y « » como lo mismo
            t2 = t2.replace("_", " ")
        if t2 in destino:
            out[t] = destino[t2]
    return out


def ocupada(respuesta: str) -> str | None:
    """El código con el que la API pide volver más tarde (https://www.mediawiki.org/wiki/Manual:Maxlag_parameter), o None."""
    try:
        codigo = (json.loads(respuesta).get("error") or {}).get("code")
    except (ValueError, AttributeError):
        return None
    return codigo if codigo in ("maxlag", "ratelimited", "readonly") else None


def lotes(titulos: list[str], n: int):
    for i in range(0, len(titulos), n):
        yield titulos[i:i + n]


def motivo_lectura(e: dict | None, d: dict, art: str, hoy: dt.date, refrescar: int, dispersion: int, recientes: int,
                   antiguos: int = 0, antiguos_sin_tabla: int = 0) -> str | None:
    """Por qué hay que (volver a) leer un artículo, o None si no hace falta (N9.103-3.14):
    - "nuevo": sin caché, o leído por una versión anterior sin críticas o con dos notas pegadas («9.1/108.0/10») o un medio sin nombre.  - "caducado": disco reciente (< `recientes` días) y caché más vieja que `refrescar` (+ dispersión por artículo).
    - "antiguo": disco de `recientes` días o más: antes NO se volvía a leer nunca; ahora, cada `antiguos` días (0 = como antes, nunca), y si la
      última lectura no tenía tabla de críticas, solo cada `antiguos_sin_tabla` días (0 = igual que `antiguos`): sin llamadas inútiles."""
    if not e or e.get("v") != VERSION_LECTURA and (not e.get("criticas") or any(str(c.get("nota") or "").count("/") > 1 or "<" in str(c.get("nota")) or not re.search(r"\w", c.get("medio") or "") for c in e["criticas"])):
        return "nuevo"
    try:
        edad = (hoy - dt.date.fromisoformat(d["fecha"])).days
    except (KeyError, TypeError, ValueError):
        edad = 0
    try:
        en_cache = (hoy - dt.date.fromisoformat(e["fecha"])).days
    except (KeyError, TypeError, ValueError):
        return "caducado"
    if edad < recientes:
        return "caducado" if en_cache > dias_escalonados(refrescar, dispersion, art) else None
    limite = (antiguos_sin_tabla or antiguos) if not e.get("criticas") else antiguos
    if limite and en_cache > dias_escalonados(limite, dispersion, art):
        return "antiguo"
    return None


def leer_por_lotes(nav, api: dict, titulos: list[str], bloqueo: list[str]) -> dict[str, str]:
    """{título: texto wiki} de los títulos que existen, pedidos a la API de MediaWiki en lotes. Un bloqueo (429, captcha) corta
    todo y se anota en `bloqueo`: no se insiste ni se busca otro camino (regla del usuario). Un lote «ocupado» se repite tras esperar;
    los que no se pudieron leer se avisan y quedan para la próxima carga."""
    out: dict[str, str] = {}
    perdidos, motivos = 0, set()
    if not (api.get("activo") and api.get("url")):
        if titulos:
            print("!! críticas de Wikipedia: la API por lotes está desactivada (criticas_wikipedia.api.activo): no se lee nada nuevo.", flush=True)
        return out
    for grupo in lotes(titulos, int(api.get("lote", 20))):
        if bloqueo:
            break
        url = api["url"].format(titulos=urllib.parse.quote("|".join(t.replace(" ", "_") for t in grupo), safe="_(),'!-."))
        try:
            r = nav.get(url)
            for _ in range(int(api.get("reintentos_ocupado", 0))):
                if not ocupada(r.texto):
                    break
                time.sleep(float(api.get("espera_ocupado_seg", 5)))
                r = nav.get(url, usar_cache=False)
        except (Bloqueado, Prohibido) as e:               # regla del usuario: parar y avisar (sin saltarlo)
            bloqueo.append(str(e))
            print(f"!! críticas de Wikipedia (API): {e}. No se le pide nada más a Wikipedia en esta ejecución; "
                  f"se usan las críticas ya guardadas y el resto de fases sigue.", flush=True)
            break
        except ConnectionError as e:
            perdidos, motivos = perdidos + len(grupo), motivos | {str(e)[:80]}
            continue
        textos = textos_de_lote(r.texto, grupo) if r.estado == 200 else {}
        if not textos:
            perdidos, motivos = perdidos + len(grupo), motivos | {ocupada(r.texto) or f"HTTP {r.estado}: {r.texto[:160]}"}
        out.update(textos)
    if perdidos:
        print(f"!! críticas de Wikipedia: {perdidos} artículos sin leer ({', '.join(sorted(motivos))}); quedan para la próxima carga.", flush=True)
    return out


# ------------------------------------------------------------------ proceso
def main(argv: list[str] | None = None) -> int:
    config = cargar_config()
    cfg = config.get("criticas_wikipedia") or {}
    if not cfg.get("activo", True):
        print("críticas de Wikipedia: desactivado en data/config.yaml")
        return 0
    R = config["rutas"]
    hoy = dt.date.today()
    datos_io.preparar(config, "criticas")         # N9.102-P4: contrato (lee candidatos del almacén)
    candidatos = datos_io.leer(config, "candidato")
    discos = candidatos
    nav = Navegador(config, RAIZ)
    nombres = cfg.get("plantillas") or ["Album ratings", "Music ratings"]
    api = cfg.get("api") or {}
    bloqueo: list[str] = []          # si Wikipedia nos frena (429/bloqueo): no se le pide nada más, se sigue con la caché

    def leer_lotes(titulos: list[str]) -> dict[str, str]:
        return leer_por_lotes(nav, api, titulos, bloqueo)

    # 1. qué artículo es el de cada disco (las listas del año se piden también por lotes)
    anios = sorted({d["fecha"][:4] for d in discos if (d.get("fecha") or "")[:4].isdigit()})
    articulos: dict[str, str] = {}
    paginas = [p.format(anio=a) for a in anios for p in cfg.get("listas") or []]
    for texto in leer_lotes(paginas).values():
        articulos.update(articulos_de_lista(texto))
    print(f"críticas de Wikipedia: {len(articulos)} discos con artículo en las listas de {', '.join(anios)}")
    guardar_referencia(config, articulos)
    por_id, por_titulo = {}, {}
    if cfg.get("por_identificador") and anios:        # N9.106-A4: los que no están en las listas, por su identificador de MusicBrainz
        try:
            por_id = articulos_por_mbid(nav, f"{anios[0]}-01-01") or {}
            por_titulo = articulos_por_titulo(nav, f"{anios[0]}-01-01", clave_disco) or {}
        except (Bloqueado, Prohibido, ConnectionError) as e:
            print(f"!! críticas de Wikipedia: Wikidata no contesta ({e}); solo se usan las listas del año", flush=True)

    def articulo(d: dict) -> str | None:
        clave = clave_disco(d.get("artista", ""), d.get("titulo", ""))
        return articulos.get(clave) or por_id.get(d.get("mbid")) or por_titulo.get(clave)
    print(f"  por identificador: {sum(1 for d in discos if articulo(d) and d.get('mbid') in por_id and clave_disco(d.get('artista', ''), d.get('titulo', '')) not in articulos)} discos más; "
          f"por artista y título en Wikidata: {sum(1 for d in discos if articulo(d) and d.get('mbid') not in por_id and clave_disco(d.get('artista', ''), d.get('titulo', '')) not in articulos)} más")

    # 2. críticas de cada artículo (con caché)
    p_cache = ruta(R.get("cache_criticas_wikipedia", "data/cache/criticas_wikipedia.json"))
    cache = json.load(open(p_cache, encoding="utf-8")) if os.path.exists(p_cache) else {}
    refrescar = int(cfg.get("refrescar_dias", 14))
    dispersion = int(cfg.get("dispersion_dias", 0))      # C1: cada artículo caduca a refrescar_dias + 0..dispersion (fijo por artículo)
    recientes = int(cfg.get("refrescar_si_menos_de_dias", 240))
    maximo = int(cfg.get("max_articulos", 1500))
    antiguos = int(cfg.get("refrescar_antiguos_dias", 0))        # N9.103-3.14: 0 = los discos de 240+ días no se vuelven a leer (como antes)
    antiguos_sin_tabla = int(cfg.get("refrescar_antiguos_sin_tabla_dias", 0))
    max_antiguos = int(cfg.get("max_antiguos", 0))
    registrar_guardado(p_cache, cache)                          # N9.536
    leidos = con_tabla = nuevas = 0
    # Los artículos que toca leer se piden por lotes a la API de Wikipedia (N9.103-3.6: ya no hay camino «uno a uno»). Lo que el
    # lote no trae (error, maxlag, bloqueo) conserva su caché y se vuelve a intentar en la próxima ejecución.
    toca, viejos, vistos = [], [], set()
    for d in discos:
        art = articulo(d)
        if not art or art in vistos:
            continue
        m = motivo_lectura(cache.get(art), d, art, hoy, refrescar, dispersion, recientes, antiguos, antiguos_sin_tabla)
        if m:
            vistos.add(art)
            (viejos if m == "antiguo" else toca).append(art)
    # N9.103-3.14: los antiguos (disco de 240+ días) van detrás y con tope propio: las más antiguas primero, sin pasar de `max_antiguos`
    viejos.sort(key=lambda a: cache[a].get("fecha") or "")
    pedir = (toca + viejos[:max_antiguos])[:maximo]
    por_lote = leer_lotes(pedir)
    print(f"  API de Wikipedia: {len(por_lote)} de {len(pedir)} artículos por lotes ({len(viejos[:max_antiguos])} antiguos de {len(viejos)} que tocan)", flush=True)
    for d in discos:
        art = articulo(d)
        if not art:
            continue
        e = cache.get(art)
        if art in por_lote:
            lista, agregadas = criticas(por_lote.pop(art), nombres, cfg.get("en_texto"))
            leidos += 1
            e = cache[art] = {"fecha": hoy.isoformat(), "criticas": lista, "agregadas": agregadas, "v": VERSION_LECTURA}
        if e and e.get("agregadas"):                # aunque la tabla solo traiga la media (Metacritic) y ninguna crítica
            d["notas_agregadas"] = e["agregadas"]
        if not e or not e.get("criticas"):
            continue
        con_tabla += 1
        d["wikipedia"] = art
        resenas = []
        for c in e["criticas"]:
            f = parse_fecha(c.get("fecha"), hoy) if c.get("fecha") else None
            resenas.append({"medio": c["medio"], "nota": c.get("nota"), "url": c.get("url"),
                            "frase": _frase(c.get("titulo"), d), "fecha": f.isoformat() if f else None,
                            "autor": c.get("autor")})
        nuevas += fusionar_resenas(d, resenas, "wikipedia")
    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
    datos_io.escribir(config, "candidato", candidatos)
    datos_io.terminar(config, "criticas")
    if bloqueo:
        print("!! AVISO: Wikipedia frenó las lecturas; las críticas nuevas quedan para la próxima ejecución.", flush=True)
    print(f"críticas de Wikipedia: {con_tabla} discos con críticas · {nuevas} reseñas nuevas · "
          f"{leidos} artículos leídos ahora")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
