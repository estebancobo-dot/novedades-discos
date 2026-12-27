"""Lectores genéricos. Ninguno sabe nada de una web concreta: todo lo que
necesitan (direcciones, qué parte de la página leer, cómo reconocer artista,
título y fecha) viene de data/fuentes.yaml.

Tipos de lector:
  texto  – una página HTML convertida a texto + expresiones regulares.
  rss    – un feed RSS/Atom; las reglas se aplican al título de cada entrada.
  wp_rest – la API REST de WordPress (más entradas por petición, filtros por fecha y categoría).
  shopify – tiendas Shopify por `products.json` (sin merchandising, sin variantes repetidas).
  sonda  – solo comprueba si la web responde (p. ej. Bandcamp).
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
from dataclasses import dataclass, field
from urllib.parse import quote

from bs4 import BeautifulSoup

from .html_texto import html_a_texto
from .http import Bloqueado, Caida, Navegador, Prohibido
from .resenas import es_resena_por_url
from .util import limpiar, normalizar, parse_fecha

CAMPOS = ("artista", "titulo", "sello", "fecha", "genero", "tipo", "nota", "url", "portada", "extra", "anio", "pistas")


@dataclass
class Item:
    fuente: str
    artista: str
    titulo: str
    fecha: dt.date | None = None
    fecha_tipo: str = "lanzamiento"
    sello: str | None = None
    genero: str | None = None
    tipo: str | None = None
    nota: str | None = None
    url: str | None = None
    portada: str | None = None
    extra: str | None = None
    anio: int | None = None
    pistas: int | None = None
    puesto: int | None = None      # puesto que la página da al disco en su lista anual (N4.22), si lo numera
    mencion: str | None = None     # titular sin artista/título claros: se empareja después
    resenas_extra: list = field(default_factory=list)   # reseñas citadas: [{"medio", "nota"}]
    fecha_publicacion: dt.date | None = None
    etiquetas: list[str] = field(default_factory=list)
    nombres: list[str] = field(default_factory=list)   # nombres que la fuente pone en sus etiquetas (en minúsculas y sin signos): sirven para separar artista y titular
    frase: str | None = None       # reseñas: primeras frases de la entrada del medio (su extracto en el RSS)
    mbid: str | None = None        # N9.311: id del release-group de MusicBrainz cuando la fuente (los radares) ya lo trae: se consulta por id, no por nombre


@dataclass
class ResultadoFuente:
    id: str
    estado: str = "ok"            # ok | aviso | bloqueada | prohibida | error | caida | vacia | sin_novedades
    detalle: str = ""
    paginas: int = 0
    items: list[Item] = field(default_factory=list)
    fin: str = ""                 # F2-02: por qué se dejó de paginar: "fecha" (llegó a lo anterior a la ventana), "sin_entradas", "tope" (se acabaron las páginas configuradas), "repetida", "error_http"
    fecha_min: dt.date | None = None   # fecha más antigua vista en la lectura (para comprobar que la ventana se cubre entera)
    duplicados: int = 0           # F1-30/F2-12: items descartados por ser variantes (o repeticiones) de otro ya leído
    aviso: str = ""               # F1-28: la fuente funciona pero algo cambió (p. ej. falta un marcador `texto.desde`/`hasta`); estado final «aviso»
    leida: str = ""               # N9.535: momento de la lectura; si se reutiliza en otra ejecución es el mismo, y así cuenta una sola vez en el historial
    leidas: int = 0               # F1-37: entradas (o páginas) que la web devolvió bien; con 0 items distingue «vacía» (nada que leer) de «sin_novedades»
    anteriores: int = 0           # F2-13: items descartados en origen por ser anteriores al inicio de la lectura
    muestra: str = ""             # N9.608: cómo empieza su primera página (o sus primeros enlaces); el registro la enseña si la fuente lleva semanas sin nada nuevo


MACROS: dict[str, str] = {}


def expandir(patron: str) -> str:
    """Sustituye {{NOMBRE}} por la macro definida en fuentes.yaml (macros:)."""
    for _ in range(3):
        patron = re.sub(r"\{\{(\w+)\}\}", lambda m: MACROS.get(m.group(1), m.group(0)), patron)
    return patron


def _compilar(lista):
    return [re.compile(expandir(p), re.M) for p in (lista or [])]


def _rx(p):
    return re.compile(expandir(p), re.M) if p else None


def _grupos(m) -> dict:
    """Grupos con nombre; 'fecha_2', 'titulo_2'… cuentan como 'fecha', 'titulo'…"""
    g = {}
    for k, v in m.groupdict().items():
        if v:
            g.setdefault(re.sub(r"_\d+$", "", k), v)
    return g


def fecha_de_pagina(html: str) -> dt.date | None:
    """Fecha de publicación declarada por la página (meta article:published_time, <time>)."""
    for rx in (r'property="article:published_time"\s+content="(\d{4}-\d{2}-\d{2})',
               r'content="(\d{4}-\d{2}-\d{2})[^"]*"\s+property="article:published_time"',
               r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})',
               r'<time[^>]+datetime="(\d{4}-\d{2}-\d{2})'):
        m = re.search(rx, html)
        if m:
            return dt.date.fromisoformat(m.group(1))
    return None


_RX_RENGLON = re.compile(r"^(?!↑)[^«\n]{1,80}(?:\s[-–]\s*|\|\s*)«[^»\n]{2,}»[^\n]*$", re.M)


def renglones_perdidos(texto: str, cfg: dict) -> tuple[list[str], int]:
    """N9.592: renglones «Artista – «Título»» de un calendario que ningún patrón lee, y cuántos hay en total. Wikipedia perdía los que no traen género
    ni sello (400 de 2.400) y The Line of Best Fit los de guion corto (64 de 144), sin que nada avisara."""
    excluir, leido = _rx(cfg.get("excluir")), bytearray(len(texto) + 1)
    for pat in _compilar(cfg.get("patrones")):
        for m in pat.finditer(texto):
            leido[m.start():m.end()] = b"x" * (m.end() - m.start())
    todos = [m for m in _RX_RENGLON.finditer(texto) if not (excluir and excluir.search(m.group(0)))]
    return [m.group(0).strip() for m in todos if not any(leido[m.start():m.end()])], len(todos)


def _items_de_texto(texto: str, cfg: dict, fuente: str, hoy: dt.date, fecha_defecto=None,
                    indice: bool = False) -> list[Item]:
    patrones = _compilar(cfg.get("patrones"))
    cab = _rx(cfg.get("cabecera_fecha"))
    excluir = _rx(cfg.get("excluir"))
    rx_resenas = _rx(cfg.get("resenas_en_texto"))
    dia_primero = bool(cfg.get("dia_primero", False))
    cabeceras = []
    if cab:
        for m in cab.finditer(texto):
            f = parse_fecha(m.groupdict().get("fecha") or m.group(0), hoy, dia_primero)
            if f:
                cabeceras.append((m.start(), f))
    vistos = set()
    items = []
    for pat in patrones:
        for m in pat.finditer(texto):
            if (m.start(), m.end()) in vistos:
                continue
            g = _grupos(m)
            if excluir and excluir.search(m.group(0).replace(g.get("extra") or "\0", "") if g.get("mencion") else m.group(0)):      # el resumen no decide
                continue
            artista, titulo = limpiar(g.get("artista")), limpiar(g.get("titulo"))
            mencion = limpiar(g.get("mencion"))
            if indice and g.get("url"):
                artista, titulo = artista or "", titulo or ""
            elif mencion and not (artista and titulo):
                artista, titulo = artista or "", titulo or ""
            elif not artista or not titulo:
                continue
            vistos.add((m.start(), m.end()))
            fecha = parse_fecha(g.get("fecha"), hoy, dia_primero) if g.get("fecha") else None
            if not fecha:
                previas = [f for pos, f in cabeceras if pos <= m.start()]
                fecha = previas[-1] if previas else fecha_defecto
            it = Item(fuente=fuente, artista=artista, titulo=titulo, fecha=fecha, mencion=mencion)
            for k in ("sello", "genero", "tipo", "nota", "url", "portada", "extra"):
                if g.get(k):
                    setattr(it, k, limpiar(g[k]) if k not in ("url", "portada") else g[k].strip())
            if g.get("anio", "").isdigit():
                it.anio = int(g["anio"])
            if g.get("puesto", "").isdigit():
                it.puesto = int(g["puesto"])
            if rx_resenas:
                for mr in rx_resenas.finditer(m.group(0)):
                    gr = mr.groupdict()
                    if gr.get("medio"):
                        it.resenas_extra.append({"medio": limpiar(gr["medio"]), "nota": limpiar(gr.get("nota"))})
            items.append(it)
    return items


def _aplicar_campos(it: Item, campos: dict | None, texto: str, hoy: dt.date) -> None:
    """campos: {nombre_del_campo: regex}. "fecha" pasa a ser fecha de salida."""
    for campo, rx in (campos or {}).items():
        m = re.search(rx, texto, re.M)
        if not m:
            continue
        crudo = m.groupdict().get(campo) or (m.group(1) if m.groups() else m.group(0))
        v = limpiar(nota_de_estrellas(crudo) if campo == "nota" else crudo)      # antes de limpiar: `limpiar` quita los asteriscos
        if campo == "fecha":
            f = parse_fecha(v, hoy)
            if f:
                it.fecha, it.fecha_tipo = f, "lanzamiento"
        elif campo == "anio" and v and v[:4].isdigit():
            it.anio = int(v[:4])
        elif v:
            setattr(it, campo, v)


def nota_de_estrellas(v: str) -> str:
    """«***1/2» → «3.5/5». Lo que no son asteriscos se devuelve igual."""
    m = re.fullmatch(r"(\*{1,5})\s?(1/2)?", v.strip())
    return f"{len(m.group(1)) + (0.5 if m.group(2) else 0):g}/5" if m else v


def _aplicar_ficha(it: Item, html: str) -> None:
    """La ficha que la propia página declara para los buscadores (schema.org, JSON-LD) en una reseña: «Artista: Título» y nota exacta.
    El nombre sustituye al titular como mención: sigue sumando reseñas solo a discos ya conocidos."""
    for guion in BeautifulSoup(html, "lxml").find_all("script", type="application/ld+json"):
        try:
            d = json.loads(guion.string or "", strict=False)
        except ValueError:
            continue
        r = d.get("review") if isinstance(d, dict) else None
        if not isinstance(r, dict):
            continue
        n = r.get("reviewRating") or {}
        if n.get("ratingValue") and n.get("bestRating"):
            it.nota = f"{n['ratingValue']}/{n['bestRating']}"
        if d.get("name") and it.mencion:
            it.mencion = limpiar(d["name"])
        return


def _detalle(nav: Navegador, it: Item, cfg: dict, hoy: dt.date) -> list[Item]:
    """Abre la página de un item y completa campos (o saca varios items)."""
    r = _get(nav, it.url, cfg, hoy)
    if r.estado != 200:
        return [it]
    t = html_a_texto(r.texto, r.url, **(cfg.get("texto") or {}))
    if cfg.get("patrones"):
        fpag = fecha_de_pagina(r.texto)
        hijos = _items_de_texto(t, cfg, it.fuente, fpag or hoy, fecha_defecto=it.fecha or fpag)
        for h in hijos:
            h.fecha_tipo = it.fecha_tipo
            h.fecha_publicacion = it.fecha_publicacion or fpag
            h.anio = h.anio or it.anio                       # p. ej. el año de una lista de fin de año
            if cfg.get("heredar_nombre") and not h.extra:    # nombre de la lista (medio: título)
                h.extra = f"{it.artista}: {it.titulo}".strip(": ")
            h.url = h.url or it.url
        return hijos
    _aplicar_campos(it, cfg.get("campos"), t, hoy)
    if cfg.get("ficha"):
        _aplicar_ficha(it, r.texto)
    if it.mencion and it.artista and it.titulo:      # la página ya dice cuál es: deja de ser un titular por emparejar
        it.mencion = None
        it.fecha_publicacion = it.fecha_publicacion or fecha_de_pagina(r.texto)
    for campo, rx in (cfg.get("contar") or {}).items():
        n = len(re.findall(rx, t, re.M))
        if n:
            setattr(it, campo, n)
    return [it]


def horas_cache(cfg: dict, url: str, hoy: dt.date) -> float | None:
    """F3-05: las páginas de un año ya cerrado (listas de fin de año de 2024…) no cambian: `cache_cerrada_horas` en la
    fuente las deja en caché ese tiempo (p. ej. 8760 = un año) en lugar de las 20 h de siempre. Año = el primero de 4 cifras de la ruta."""
    h = cfg.get("cache_cerrada_horas")
    if not h:
        return None
    m = re.search(r"(?<!\d)(20\d\d)(?!\d)", url.split("://", 1)[-1].split("/", 1)[-1])
    return float(h) if m and int(m.group(1)) < hoy.year else None


def _get(nav, url: str, cfg: dict, hoy: dt.date):
    h = horas_cache(cfg, url, hoy)
    return nav.get(url, cache_horas=h) if h else nav.get(url)


def _urls(cfg: dict, hoy: dt.date | None = None, desde: dt.date | None = None) -> list[str]:
    """Direcciones de una fuente: fijas, paginadas por número o por fecha.

    paginacion: {plantilla: "...{n}...", desde: 2, hasta: 5}
    paginacion: {fechas: {plantilla: "...{fecha}...", formato: "%b-%-d-%Y", minusculas: true,
                          dia_semana: 4, semanas: 22}}     # 0=lunes … 4=viernes
    """
    urls = list(cfg.get("urls") or [])
    pag = cfg.get("paginacion") or {}
    if pag.get("plantilla"):
        for n in range(int(pag.get("desde", 2)), int(pag.get("hasta", 3)) + 1):
            urls.append(pag["plantilla"].format(n=n))
    an = pag.get("anios")        # {plantilla(s): "...{anio}...", desde: 2016 | ventana, hasta: "actual"}
    if an:
        hoy_ = hoy or dt.date.today()
        h = str(an.get("hasta", "actual"))      # "actual", "anterior" (año cerrado), "siguiente" o un año
        hasta_a = {"actual": hoy_.year, "anterior": hoy_.year - 1, "siguiente": hoy_.year + 1}.get(h) or int(h)
        # "ventana": el primer año de la ventana de data/config.yaml (cargar 2025 = poner 2025 en anios_completos)
        d = an.get("desde", hasta_a)
        mv = re.fullmatch(r"ventana(?:-(\d+))?", str(d))      # "ventana" = 1.er año de la ventana; "ventana-1" = un año de contexto antes (F3-06)
        desde_a = int(cfg.get("_anio_ventana", hoy_.year)) - int(mv.group(1) or 0) if mv else int(d)
        plantillas = an.get("plantillas") or [an["plantilla"]]
        for a in range(desde_a, hasta_a + 1):
            for pl in plantillas:
                urls.append(pl.format(anio=a))
            for n in range(2, int(an.get("paginas", 1)) + 1):     # páginas dentro de cada año
                urls.append(an["plantilla_pagina"].format(anio=a, n=n))
    fx = pag.get("fechas")
    if fx:
        hoy = hoy or dt.date.today()
        d = hoy - dt.timedelta(days=(hoy.weekday() - int(fx.get("dia_semana", 4))) % 7)
        if fx.get("excluir_actual", True):
            d -= dt.timedelta(days=7)
        for _ in range(int(fx.get("semanas", 4))):
            if desde and d < desde - dt.timedelta(days=7):
                break
            f = d.strftime(fx.get("formato", "%Y-%m-%d"))
            if fx.get("meses"):      # N9.582: cada web abrevia los meses a su manera («march», «sept»): `formato` lleva {mes} y aquí están los doce
                f = f.replace("{mes}", fx["meses"][d.month - 1])
            urls.append(fx["plantilla"].format(fecha=f.lower() if fx.get("minusculas") else f))
            d -= dt.timedelta(days=7)
    return urls


def _buscar_en_wordpress(nav, cfg: dict, hoy: dt.date, res: ResultadoFuente) -> list[str]:
    """N9.81-F3-19: direcciones que cambian cada año (llevan el día de publicación): se le preguntan al buscador de la propia web.
    buscar: {api: "https://sitio/wp-json/wp/v2/posts", texto: "best albums of", enlace: 'best-albums-of-(\\d{4})'}   → una por año, desde el año anterior."""
    b = cfg.get("buscar")
    if not b:
        return []
    try:
        r = nav.get(f"{b['api']}?search={quote(b['texto'])}&per_page=20&_fields=link", acepta="application/json")
        enlaces = [str(x.get("link") or "") for x in json.loads(r.texto)] if r.estado == 200 else []
    except (Bloqueado, Prohibido, ConnectionError, ValueError, AttributeError) as e:
        res.detalle += f" no se pudo buscar la lista nueva ({e});"
        return []
    por_anio: dict[int, str] = {}
    for u in enlaces:
        if (m := re.search(b["enlace"], u)) and hoy.year - 1 <= int(m[1]) <= hoy.year:
            por_anio.setdefault(int(m[1]), u)
    return [por_anio[a] for a in sorted(por_anio) if por_anio[a] not in (cfg.get("urls") or [])]


def recortar(texto: str, desde: str | None, hasta: str | None) -> str:
    if desde and desde in texto:
        texto = texto[texto.index(desde) + len(desde):]
    if hasta and hasta in texto:
        texto = texto[: texto.index(hasta)]
    return texto


def _rx_pagina_anio(cfg: dict):
    """Regex de las direcciones `plantilla_pagina` ({anio} y {n}) de una paginación por años, o None."""
    an = (cfg.get("paginacion") or {}).get("anios") or {}
    if not an.get("plantilla_pagina"):
        return None
    rx = re.escape(re.sub(r"\{n:0\d+d\}", "{n}", an["plantilla_pagina"]))      # «{n:03d}» = con ceros delante
    return re.compile(rx.replace(re.escape("{anio}"), r"(?P<anio>\d{4})").replace(re.escape("{n}"), r"(?P<n>\d+)"))


def leer_texto(nav, cfg, hoy, desde=None) -> ResultadoFuente:
    res = ResultadoFuente(cfg["id"])
    tcfg = dict(cfg.get("texto") or {})
    desde_txt, hasta_txt = tcfg.pop("desde", None), tcfg.pop("hasta", None)
    por_fechas = bool((cfg.get("paginacion") or {}).get("fechas"))
    rx_fpag = _rx(cfg.get("fecha_pagina"))
    res.fin = "tope"
    vistas: set = set()          # F1-01: si una página repite entera lo ya leído, la paginación se acabó
    leidas_con_marcador, sin_marcador, corte = 0, [], ""
    rx_pagina_anio = _rx_pagina_anio(cfg)
    fin_anio: dict[str, int] = {}                  # año → primera página que dio 404 (F3-03: las siguientes no se piden)
    mudas = []                                     # N9.582: semanas que se leen y no dan ningún disco: la página cambió de forma
    recientes, hasta_ahora = 0, True
    perdidos, renglones = [], 0
    cortas = []                                    # N9.81-F3-19: listas de «lo mejor del año» que traen menos discos de los que dice su título
    for url in [*_urls(cfg, hoy, desde), *_buscar_en_wordpress(nav, cfg, hoy, res)]:
        ma_ = rx_pagina_anio.fullmatch(url) if rx_pagina_anio else None
        if ma_ and int(ma_.group("n")) >= fin_anio.get(ma_.group("anio"), 10**9):
            continue
        try:
            r = _get(nav, url, cfg, hoy)
        except ConnectionError as e:
            if isinstance(e, Caida) and not res.items:          # F3-02: la web no está; pedirle las demás páginas solo es esperar
                raise
            res.detalle += f" {url} → {e};"
            continue
        except (Bloqueado, Prohibido) as e:      # N9.403: se para, sin insistir, y se conserva lo ya leído
            if not res.items:
                raise
            corte = f"la web cortó en la página {res.paginas + 1} y se conserva lo leído antes: {e}"
            break
        res.paginas += 1
        if r.estado == 404 and ma_:
            fin_anio[ma_.group("anio")] = int(ma_.group("n"))
        if r.estado != 200:
            if not por_fechas:
                res.detalle += f" {url} → HTTP {r.estado};"
            if cfg.get("paginacion") and res.items and not por_fechas and not (cfg.get("paginacion") or {}).get("anios"):
                res.fin = "error_http"
                break
            continue
        completo = html_a_texto(r.texto, r.url, **tcfg)
        res.leidas += 1 if completo.strip() else 0
        if desde_txt or hasta_txt:               # F1-28: sin su marcador `recortar` no corta y el patrón se aplicaría a todo el artículo
            leidas_con_marcador += 1
            faltan = [m for m in (desde_txt, hasta_txt) if m and m not in completo]
            if faltan:
                sin_marcador.append(f"{url} sin «{faltan[0][:40]}»")
        t = recortar(completo, desde_txt, hasta_txt)
        res.muestra = res.muestra or muestra_de(t, url)
        if cfg.get("parar"):                     # N9.589: de aquí al final no hay fechas de salida (rumores); no todas las páginas lo traen
            t = re.split(cfg["parar"], t, maxsplit=1, flags=re.M)[0]
        ref = (fecha_de_pagina(r.texto) if cfg.get("anio_desde_publicacion") else None) or hoy
        if cfg.get("anio_desde_url"):
            ma = re.search(cfg["anio_desde_url"], url)
            if ma:   # fechas sin año: el año que dice la dirección (p. ej. "List_of_2026_albums")
                ref = dt.date(int(ma.group(1)), 7, 1)
        fdef = None
        if rx_fpag:
            mf = rx_fpag.search(completo)
            fdef = parse_fecha(mf.groupdict().get("fecha") or mf.group(0), hoy) if mf else None
        nuevos = _items_de_texto(t, cfg, cfg["id"], ref, fecha_defecto=fdef,
                                 indice=bool((cfg.get("detalle") or {}).get("patrones")))
        if cfg.get("rol") == "listado":
            p_, n_ = renglones_perdidos(t, cfg)
            perdidos, renglones = perdidos + p_, renglones + n_
        if cfg.get("rol") == "lista_anual" and cfg.get("anio_desde_url"):
            ma = re.search(cfg["anio_desde_url"], url)
            for it in nuevos:
                it.anio = it.anio or (int(ma.group(1)) if ma else None)
        if cfg.get("discos_por_lista") and (n_ := len({(i.artista, i.titulo) for i in nuevos})) < 0.9 * int(cfg["discos_por_lista"]):
            cortas.append(f"{url} trae {n_} de {cfg['discos_por_lista']} discos")
        if cfg.get("fecha_por_enlace"):      # F1-02: la fecha de cada reseña está en un <time datetime> junto a su enlace
            _fechas_por_enlace(r.texto, r.url, nuevos)
        for it in nuevos:
            it.fecha_tipo = cfg.get("fecha_es", "lanzamiento")
            if it.fecha_tipo == "publicacion":
                it.fecha_publicacion = it.fecha
        claves = {(i.artista, i.titulo, i.url or i.mencion or "") for i in nuevos}      # Glide: las menciones no traen artista ni título
        repetida = bool(claves) and claves <= vistas and bool(cfg.get("paginacion")) and not por_fechas
        vistas |= claves
        if repetida:
            res.detalle += f" {url} → página repetida: fin de la paginación;"
            res.fin = "repetida"
            break
        res.items.extend(nuevos)
        _anotar_fechas(res, [i.fecha for i in nuevos])
        if por_fechas and not nuevos:
            mudas.append(f"{url} «{' '.join(t.split())[:160]}»")
            recientes += hasta_ahora      # se lee de la semana más nueva a la más vieja: aún no ha salido ningún disco
        elif por_fechas and url not in (cfg.get("urls") or []):
            hasta_ahora = False
        por_anios = bool((cfg.get("paginacion") or {}).get("anios"))
        if cfg.get("paginacion") and not por_fechas and not por_anios and (not nuevos or _todo_antiguo([i.fecha for i in nuevos], desde)):
            res.fin = "sin_entradas" if not nuevos else "fecha"
            break
    if corte:
        res.fin, res.aviso = "cortada", corte
    elif leidas_con_marcador and len(sin_marcador) / leidas_con_marcador > float(cfg.get("marcadores_tolerancia", 0)):
        res.aviso = f"falta el marcador de recorte en {len(sin_marcador)} de {leidas_con_marcador} páginas ({sin_marcador[0]})"
    elif recientes >= 3:                           # N9.582: 6 semanas mudas de 101 no llegaban al 25 %, y eran justo las 6 últimas
        res.aviso = f"las {recientes} semanas más recientes no dan ningún disco: {mudas[0]}"
    elif len(mudas) > 0.25 * max(1, res.leidas):
        res.aviso = f"{len(mudas)} de {res.leidas} páginas sin ningún disco: {mudas[0]}"
    elif cortas:
        res.aviso = "lista a medias: " + "; ".join(cortas)
    elif len(perdidos) >= 10 and len(perdidos) > 0.1 * renglones:
        res.aviso = f"{len(perdidos)} de {renglones} renglones con un disco sin leer, p. ej. «{perdidos[0][:90]}»"
    _seguir_detalles(nav, cfg, res, hoy, desde)
    if cfg.get("dedup_variantes"):                 # F2-12: una ficha por formato del mismo disco
        res.items, res.duplicados = deduplicar_variantes(res.items)
    return res


def _fechas_por_enlace(texto_html: str, url_base: str, items: list) -> None:
    """F1-02: pone a cada item sin fecha la de la etiqueta <time datetime="AAAA-MM-DD…"> que comparte tarjeta con su enlace.
    Se sube desde cada <time> hasta el primer ascendiente que contiene algún <a href> y se asocia esa fecha a esos enlaces."""
    from urllib.parse import urljoin
    sopa = BeautifulSoup(texto_html, "lxml")
    por_enlace: dict[str, dt.date] = {}
    for t in sopa.find_all("time", attrs={"datetime": True}):
        try:
            f = dt.date.fromisoformat(t["datetime"][:10])
        except ValueError:
            continue
        nodo = t.parent
        for _ in range(6):
            if nodo is None:
                break
            enlaces = [a["href"] for a in nodo.find_all("a", href=True)]
            if enlaces:
                for h in enlaces:
                    por_enlace.setdefault(urljoin(url_base, h).split("#")[0], f)
                break
            nodo = nodo.parent
    for it in items:
        if it.url and not it.fecha:
            f = por_enlace.get(urljoin(url_base, it.url).split("#")[0])
            if f:
                it.fecha = f
                it.fecha_publicacion = it.fecha_publicacion or f


def _todo_antiguo(fechas, desde) -> bool:
    fechas = [f for f in fechas if f]
    return bool(desde and fechas and max(fechas) < desde)


def _pagina_o_corte(res: ResultadoFuente, nav, url: str, acepta: str):
    """N9.403: pide una página de la lista. Si la web corta o bloquea cuando ya se ha leído algo, se para ahí (nunca se insiste) pero se conserva
    lo leído, con el aviso; si es la primera página, el fallo sigue su camino y la fuente queda «bloqueada» o con error."""
    try:
        return nav.get(url, acepta=acepta)
    except (Bloqueado, Prohibido, ConnectionError) as e:
        if not res.items:
            raise
        res.fin, res.aviso = "cortada", f"la web cortó en la página {res.paginas + 1} y se conserva lo leído antes: {e}"
        return None


def leer_rss(nav, cfg, hoy, desde=None) -> ResultadoFuente:
    res = ResultadoFuente(cfg["id"])
    comp = _comp(cfg)
    diag = {"http": None, "bytes": 0, "entradas": 0, "sin_patron": 0, "resenas": 0, "resenas_perdidas": []}      # 11-dic: por qué una fuente sale vacía
    res.fin, saltadas = "tope", 0
    for url in _urls(cfg, hoy):
        r = _pagina_o_corte(res, nav, url, "application/rss+xml, application/xml, text/xml")
        if r is None:
            break
        res.paginas += 1
        diag["http"], diag["bytes"] = r.estado, len(r.texto or "")
        if r.estado != 200:
            if r.estado >= 500 and res.items and saltadas < int(cfg.get("paginas_con_error_max", 2)):
                saltadas += 1                    # N9.499: un tropiezo del servidor en una página no es el final (Get Ready to ROCK! se quedaba en la 47)
                res.detalle += f" {url} → HTTP {r.estado}, se salta;"
                continue
            res.fin = "error_http"
            if res.items and r.estado not in (400, 404, 410):       # esos tres son «no hay más páginas»; con otro, falta algo por leer
                res.aviso = f"se dejó de leer en la página {res.paginas} (HTTP {r.estado}): falta lo anterior a {res.fecha_min or 'esa página'}"
            break
        soup = BeautifulSoup(r.texto, "xml")
        entradas = soup.find_all(["item", "entry"])
        if not entradas:
            res.fin = "sin_entradas"
            break
        enlaces_pag = {_txt(e, "link") or (e.find("link").get("href") if e.find("link") else None) for e in entradas}
        if enlaces_pag <= comp["vistos"]:        # el feed ignora `paged` y devuelve otra vez las mismas entradas (Blabbermouth, 13-dic)
            res.fin = "repetida"
            res.detalle += f" {url} → página repetida: fin de la paginación;"
            break
        diag["entradas"] += len(entradas)
        res.leidas += len(entradas)
        fechas_pag = [parse_fecha(_txt(e, "pubDate") or _txt(e, "published") or _txt(e, "updated"), hoy)
                      for e in entradas]
        for e in entradas:
            titulo = re.sub(r"\s+", " ", html.unescape(_txt(e, "title") or "")).strip()
            enlace = _txt(e, "link") or (e.find("link").get("href") if e.find("link") else None)
            fecha = parse_fecha(_txt(e, "pubDate") or _txt(e, "published") or _txt(e, "updated"), hoy)
            cats = [limpiar(c.get_text()) for c in e.find_all("category")]
            contenido = _txt(e, "encoded") or _txt(e, "description") or _txt(e, "content") or ""
            _entrada(cfg, comp, res, diag, hoy, titulo, enlace, fecha, cats, contenido, _txt(e, "description") or _txt(e, "summary") or contenido)
        _anotar_fechas(res, fechas_pag)
        if _todo_antiguo(fechas_pag, desde):
            res.fin = "fecha"
            break
    _seguir_detalles(nav, cfg, res, hoy, desde)
    avisar_perdidas(res, diag)
    if not res.items:
        res.detalle = (res.detalle + " " + detalle_vacia(diag)).strip()
    return res


def _comp(cfg: dict) -> dict:
    """Reglas ya compiladas de una fuente de entradas (RSS o API REST de WordPress) y el conjunto de enlaces vistos."""
    # F2-05: patrones que solo se aplican a entradas de una categoría ({Reviews: [patron…]}): «Artista – Título» sin verbo de noticia
    cat_pat = {str(k).lower(): _compilar(v) for k, v in (cfg.get("patrones_categoria") or {}).items()}
    return {"patrones": _compilar(cfg.get("patrones")), "patrones_categoria": cat_pat, "filtro": _rx(cfg.get("filtro")), "excluir": _rx(cfg.get("excluir")),
            "nota": _rx(cfg.get("nota")), "vistos": set()}


def muestra_de(texto: str, url: str = "", enlaces: int = 8, letras: int = 700) -> str:
    """Lo que hace falta para saber desde el registro si una página ha cambiado: los primeros enlaces de su misma sección (no los del menú) o,
    si no los hay, sus primeras líneas, con «⏎» donde salta la línea (los patrones van línea a línea)."""
    base = url.split("?")[0].rstrip("/") + "/"
    urls = list(dict.fromkeys(u for u in re.findall(r"⟦(https?://[^⟧\s]+)", texto) if url and u.startswith(base) and len(u) > len(base)))
    return " ".join(urls[:enlaces]) if urls else " ⏎ ".join(x for ln in texto.split("\n") if (x := ln.strip()))[:letras]


def _anotar_fechas(res: ResultadoFuente, fechas) -> None:
    ok = [f for f in fechas if f]
    if ok:
        m = min(ok)
        res.fecha_min = m if res.fecha_min is None else min(res.fecha_min, m)


# Entradas que se llaman a sí mismas reseña de un disco (no de un concierto, un single, un libro…)
_RX_RESENA = re.compile(r"(?i)^(?:(?:album|cd|lp|record)\s+)?review\s*[:–|-]|\b(?:album|cd|lp|record)\s+review\s*$")


def avisar_perdidas(res: ResultadoFuente, diag: dict, minimo: int = 5, parte: float = 0.1) -> None:
    """N9.591: reseñas publicadas que ningún patrón entiende. Saving Country Music perdía 176 de 221 («Album Review – Ashley Monroe’s “Dear Nashville”»)
    y no avisaba nada, porque la fuente traía «algo»."""
    n = len(diag["resenas_perdidas"])
    if n >= minimo and n > parte * diag["resenas"]:
        res.aviso = f"{n} de {diag['resenas']} reseñas con un titular que no se entiende, p. ej. «{diag['resenas_perdidas'][0]}»"


def _entrada(cfg, comp, res, diag, hoy, titulo, enlace, fecha, cats, contenido, extracto, destacada=None) -> None:
    """Una entrada (RSS o REST) → como mucho un Item en `res.items`, con las mismas reglas en los dos lectores."""
    if enlace in comp["vistos"]:
        return
    comp["vistos"].add(enlace)
    if comp["filtro"] and not comp["filtro"].search(titulo):
        return
    if comp["excluir"] and comp["excluir"].search(titulo):
        return
    req = cfg.get("categorias_requeridas")          # 11-dic: solo entradas de esas secciones (p. ej. «Music Reviews» de PopMatters)
    if req and not {c.lower() for c in cats if c} & {x.lower() for x in req}:
        return
    texto_cont = BeautifulSoup(contenido, "lxml").get_text(" ") if "<" in contenido else contenido
    # el extracto (description) es lo que el medio elige mostrar; si no hay, el principio del texto
    extracto_crudo = extracto
    extracto = BeautifulSoup(extracto, "lxml").get_text(" ") if "<" in extracto else extracto
    cats_min = {c.lower() for c in cats if c}
    patrones = [p for k, lista in comp["patrones_categoria"].items() if k in cats_min for p in lista] + list(comp["patrones"])
    if not any(pat.search(titulo) for pat in patrones):
        diag["sin_patron"] += 1
        if _RX_RESENA.search(titulo):
            diag["resenas_perdidas"].append(titulo)
    diag["resenas"] += bool(_RX_RESENA.search(titulo))
    for pat in patrones:
        m = pat.search(titulo)
        if not m:
            continue
        g = _grupos(m)
        artista, tit = limpiar(g.get("artista")), limpiar(g.get("titulo"))
        mencion = limpiar(g.get("mencion"))
        if not (artista and tit) and not mencion:
            continue
        it = Item(fuente=cfg["id"], artista=artista or "", titulo=tit or "", fecha=fecha,
                  fecha_tipo="publicacion", fecha_publicacion=fecha, url=enlace,
                  mencion=mencion if not (artista and tit) else None,
                  etiquetas=[c for c in cats if c])
        for k in ("sello", "genero", "tipo", "extra"):
            if g.get(k):
                setattr(it, k, limpiar(g[k]))
        if comp["nota"]:
            mn = comp["nota"].search(texto_cont)
            if mn:
                it.nota = limpiar(mn.groupdict().get("nota") or mn.group(0))
        _aplicar_campos(it, cfg.get("campos_contenido"), texto_cont, hoy)
        if cfg.get("rol") == "resena" or es_resena_por_url(cfg, enlace):
            it.frase = primera_frase(extracto, quitar=cfg.get("frase_quitar"), artista=it.artista, titulo=it.titulo)
        if cfg.get("portada_rss") and not it.portada:
            it.portada = portada_de_rss(contenido + " " + extracto_crudo, cfg["portada_rss"], it.titulo)
        if destacada and not it.portada:          # N9.95: imagen destacada de la API REST si la regla no encontró carátula
            it.portada = destacada
        res.items.append(it)
        break


def _ids_categoria_por_nombre(nav, base: str, nombres, res) -> list[str]:
    """Ids de categoría de WordPress por nombre (sin mayúsculas). Una petición por nombre a `/categories`."""
    raiz = base.split("/posts")[0]
    ids = []
    for nom in nombres:
        r = nav.get(f"{raiz}/categories?per_page=100&search={quote(str(nom))}&_fields=id,name", acepta="application/json")
        res.paginas += 1
        try:
            for c in json.loads(r.texto) if r.estado == 200 else []:
                if html.unescape(c.get("name", "")).strip().lower() == str(nom).strip().lower():
                    ids.append(str(c["id"]))
        except (ValueError, AttributeError):
            pass
    return ids


def _destacada(p: dict) -> str | None:
    """Imagen destacada de una entrada de la API REST, si vino (Jetpack o `_embed`)."""
    u = p.get("jetpack_featured_media_url")
    if not u:
        try:
            u = p["_embedded"]["wp:featuredmedia"][0].get("source_url")
        except (KeyError, IndexError, TypeError, AttributeError):
            u = None
    return u if isinstance(u, str) and u.startswith("http") else None


def leer_wp_rest(nav, cfg, hoy, desde=None) -> ResultadoFuente:
    """F1-10 / F2-03: API REST de WordPress (`/wp-json/wp/v2/posts`) en lugar de `feed/?paged=N`.
    100 entradas por página en vez de 10 y filtro por fecha (`after`), categoría (`categorias`: ids) y texto (`buscar`).
    Mismos patrones, filtros, nota y frase que el lector `rss` (comparten `_entrada`).

        lector: wp_rest
        urls: [https://sitio.example/wp-json/wp/v2/posts]     # o `api:`
        wp_rest: {per_page: 100, max_paginas: 60, categorias: [12, 15], buscar: album, despues: "2025-01-01"}

    N9.95: `categorias_nombre: [Album Reviews]` resuelve los ids por nombre (1 petición a `/categories`);
    con `portada_rss` se pide también `content` para aplicar la misma regla, y `imagen_destacada: true`
    añade la imagen destacada (`jetpack_featured_media_url` o `_embed` de `wp:featuredmedia`) como último recurso.
    """
    res = ResultadoFuente(cfg["id"])
    w = cfg.get("wp_rest") or {}
    base = (cfg.get("urls") or [cfg.get("api")])[0]
    por = max(1, min(100, int(w.get("per_page", 100))))
    params = {"per_page": por, "_fields": "id,date,title,link,excerpt,categories,class_list"}
    ids = [str(c) for c in (w.get("categorias") or [])]
    if w.get("categorias_nombre"):
        ids += _ids_categoria_por_nombre(nav, base, w["categorias_nombre"], res)
        if not ids:
            res.detalle += " categoría por nombre no encontrada;"
            res.fin = "error_http"
            return res
    if ids:
        params["categories"] = ",".join(ids)
    if cfg.get("portada_rss"):
        params["_fields"] += ",content"
    if w.get("imagen_destacada"):
        params["_fields"] += ",jetpack_featured_media_url,_links,_embedded"
        params["_embed"] = "wp:featuredmedia"
    if w.get("buscar"):
        params["search"] = w["buscar"]
    inicio = desde or (dt.date.fromisoformat(str(w["despues"])) if w.get("despues") else None)
    if inicio:
        params["after"] = f"{inicio.isoformat()}T00:00:00"
    comp = _comp(cfg)
    diag = {"http": None, "bytes": 0, "entradas": 0, "sin_patron": 0, "resenas": 0, "resenas_perdidas": []}
    res.fin = "tope"
    for n in range(1, int(w.get("max_paginas", 60)) + 1):
        url = f"{base}{'&' if '?' in base else '?'}" + "&".join(f"{k}={quote(str(v), safe=',:')}" for k, v in {**params, "page": n}.items())
        r = _pagina_o_corte(res, nav, url, "application/json")
        if r is None:
            break
        res.paginas += 1
        diag["http"], diag["bytes"] = r.estado, len(r.texto or "")
        if r.estado != 200:
            res.fin = "sin_entradas" if r.estado == 400 else "error_http"      # 400 rest_post_invalid_page_number = pasada la última página
            break
        try:
            posts = json.loads(r.texto)
        except ValueError:
            res.fin = "error_http"
            res.detalle += f" {url} → no es JSON;"
            break
        if not isinstance(posts, list) or not posts:
            res.fin = "sin_entradas"
            break
        diag["entradas"] += len(posts)
        res.leidas += len(posts)
        fechas = []
        for p in posts:
            try:
                fecha = dt.date.fromisoformat((p.get("date") or "")[:10])
            except ValueError:
                fecha = None
            fechas.append(fecha)
            titulo = re.sub(r"\s+", " ", html.unescape(BeautifulSoup((p.get("title") or {}).get("rendered") or "", "lxml").get_text())).strip()
            extracto = (p.get("excerpt") or {}).get("rendered") or ""
            contenido = (p.get("content") or {}).get("rendered") or extracto
            antes = len(res.items)
            _entrada(cfg, comp, res, diag, hoy, titulo, p.get("link"), fecha, [], contenido, extracto, _destacada(p))
            nombres = [c[4:].replace("-", " ") for c in p.get("class_list") or [] if c.startswith("tag-")]      # «tag-dylan-gossett»
            for it in res.items[antes:]:
                it.nombres = nombres
        _anotar_fechas(res, fechas)
        if len(posts) < por:
            res.fin = "sin_entradas"
            break
        if _todo_antiguo(fechas, desde):
            res.fin = "fecha"
            break
    _seguir_detalles(nav, cfg, res, hoy, desde)
    avisar_perdidas(res, diag)
    if not res.items:
        res.detalle = (res.detalle + " " + detalle_vacia(diag)).strip()
    return res


def detalle_vacia(diag: dict) -> str:
    """Causa de una fuente vacía: la última respuesta HTTP, su tamaño, las entradas leídas y cuántas no encajan con ningún patrón."""
    return (f"vacía: HTTP {diag['http']}, {diag['bytes']} bytes, {diag['entradas']} entradas, "
            f"{diag['sin_patron']} sin patrón")


def _seguir_detalles(nav, cfg, res: ResultadoFuente, hoy, desde=None):
    det = cfg.get("detalle")
    if not det:
        return
    maximo = int(det.get("max", 100))
    solo_si = re.compile(det["solo_si"]) if det.get("solo_si") else None
    ya = cfg.get("con_nota") or ()          # N9.81-F1-44: reseñas cuya nota ya se guardó en otra carga: no gastan una de las `max` páginas
    nuevos, abiertos, parar, abiertas = [], 0, False, set()
    for it in res.items:
        if det.get("patrones") and it.url in abiertas:
            continue
        quiere = it.url and not parar and abiertos < maximo and it.url not in ya
        if quiere and desde and it.fecha and it.fecha < desde:
            quiere = False          # fuera de la lectura de esta ejecución
        if quiere and solo_si:
            quiere = bool(solo_si.search(f"{it.artista} – {it.titulo} {it.extra or ''}"))
        if not quiere:
            if not det.get("patrones"):
                nuevos.append(it)
            continue
        abiertos += 1
        abiertas.add(it.url)
        try:
            nuevos.extend(_detalle(nav, it, {**det, "cache_cerrada_horas": cfg.get("cache_cerrada_horas")}, hoy))
        except (Bloqueado, Prohibido, ConnectionError) as e:
            res.detalle += f" detalle: {e};"
            if not det.get("patrones"):
                nuevos.append(it)
            parar = isinstance(e, Bloqueado)
    res.items = nuevos
    _anotar_fechas(res, [i.fecha_publicacion for i in nuevos])      # las listas sin fechas la tienen dentro (The Line of Best Fit)


# Lo que no es parte de la reseña en los extractos de los RSS (WordPress y similares).
_RX_COLA = re.compile(r"(?is)(\bthe post\b.{0,200}\bappeared first on\b.*|\[(?:…|\.\.\.|&hellip;)\]\s*$|"
                      r"\b(?:continue|keep) reading\b.*|\bread (?:the full|more)\b.*)$")
_RX_METADATO = re.compile(r"(?i)^(rating|score|label|release[ds]?(?: date)?|out now|format|genre|tracklist|"
                          r"producer|produced by|written by|by)\b[^.]{0,80}\.?$|^\W*\d(?:\.\d)?\s*/\s*\d+")


# Cambia este número cuando cambie lo que los lectores sacan de cada entrada: las lecturas guardadas
# (data/cache/lecturas/) dejan de valer y se vuelven a leer (2: frase de las reseñas).
VERSION_LECTURA = 7          # 7: frases que empiezan por el artista (N9.588); 6: nombres de las etiquetas de WordPress y enlace único; 3: portada del RSS (portada_rss); 4: regla "titulo"; 5: mbid de los radares (N9.311)

_RX_IMG = re.compile(r"""<img[^>]+src=["']([^"']+)["']""", re.I)
_RX_CUADRADA = re.compile(r"-(\d{3,4})x\1\.(?:jpe?g|png|webp)(?:\?|$)", re.I)


_RX_TAMANO_WP = re.compile(r"-\d{2,4}x\d{2,4}(?=\.(?:jpe?g|png|webp)(?:\?|$))", re.I)


def _slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]", "", normalizar(texto or ""))


_RX_ALBUM = re.compile(r"album(?:-\d+x\d+)?\.(?:jpe?g|png|webp)$", re.I)       # N9.576: imageofbluealbum.jpg


def portada_de_rss(html_entrada: str, regla, titulo: str | None = None) -> str | None:
    """Primera imagen de la entrada del RSS como portada, solo en las fuentes donde se ha comprobado que es la
    carátula (portada_rss en data/fuentes.yaml):
      "cuadrada": solo si el archivo es cuadrado (300x300…): las fotos del grupo no suelen serlo;
      "titulo":   solo si el nombre del archivo lleva el título del disco o "cover", o acaba en "album" como en Blues Blast (en estas webs la imagen
                  destacada suele ser una foto del grupo); se usa la imagen original, no la miniatura."""
    for url in _RX_IMG.findall(html_entrada or ""):
        if regla == "cuadrada" and not _RX_CUADRADA.search(url):
            continue
        if regla == "titulo":
            archivo = _slug(url.rsplit("/", 1)[-1].split("?")[0])
            t = _slug(titulo)
            if not ((len(t) >= 4 and t in archivo) or "cover" in archivo or _RX_ALBUM.search(url.split("?")[0])):
                continue
            url = _RX_TAMANO_WP.sub("", url.split("?")[0])
        return re.sub(r"^http://", "https://", html.unescape(url))
    return None


_RX_OG_IMAGEN = re.compile(r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']|'
                           r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']og:image["\']', re.I)


_RX_OG_DATOS = re.compile(r'<meta[^>]+property=["\']og:image:(alt|width|height)["\'][^>]+content="([^"]*)"', re.I)


def portada_de_pagina(html_pagina: str, titulo: str | None) -> str | None:
    """J1 (4-dic): la imagen principal (og:image) de la página de una reseña como portada: si el nombre del archivo lleva el título del disco o "cover", si la
    página dice que la imagen es ese disco (og:image:alt), o si es cuadrada (27-dic: 16 de 16 vistas eran la portada). Si no, suele ser una foto del grupo."""
    dice = {k: html.unescape(v) for k, v in reversed(_RX_OG_DATOS.findall(html_pagina or ""))}      # con varias imágenes, lo de la primera
    ancho, alto = (int(v) if (v := dice.get(k) or "").isdecimal() else 0 for k in ("width", "height"))
    cuadrada = min(ancho, alto) >= 300 and abs(ancho - alto) <= 0.02 * alto
    es_el_disco = bool(titulo) and normalizar(dice.get("alt")) == normalizar(titulo)
    for m in _RX_OG_IMAGEN.finditer(html_pagina or ""):
        url = m.group(1) or m.group(2)
        if url and portada_de_rss(f'<img src="{url}">', "titulo", titulo):
            return portada_de_rss(f'<img src="{url}">', "titulo", titulo)
        if url and (cuadrada or es_el_disco) and not re.search(r"logo|default|placeholder|avatar", url, re.I):
            return _RX_TAMANO_WP.sub("", re.sub(r"^http://", "https://", html.unescape(url)))
    return None


# N9.588: lo que sigue a un nombre que es solo un rótulo repetido («Artista – Título It's not every day…», «Título by Artista In the ten years…»). Si sigue
# en minúscula, con «’s» o con una coma, el nombre es el sujeto de la frase: quitarlo dejaba 685 frases sin cabeza («’s debut album arrives…»)
_RX_ROTULO = re.compile(r"^(?:\s*[–—|:-]+\s*(?!’)|\s+(?:by\s+)?(?=[A-Z0-9À-Þ“‘\"(\[]))")


def primera_frase(texto: str | None, minimo: int = 60, maximo: int = 280, quitar: str | None = None,
                  artista: str | None = None, titulo: str | None = None) -> str | None:
    """Primeras frases del extracto de una reseña (lo que el propio medio publica en su RSS), sin datos de
    ficha ("Label: …", "Rating: 4/5"), sin el artista y el título repetidos al principio, sin colas
    ("The post … appeared first on …") y sin lo que diga `quitar` (frase_quitar de la fuente). Hasta `maximo` letras."""
    if not texto:
        return None
    t = re.sub(r"\s+", " ", html.unescape(texto)).strip()
    t = _RX_COLA.sub("", t).strip()
    if quitar:
        t = re.sub(quitar, "", t, count=1).strip()
    for _ in range(3):                       # "Pine Tree Junction Backyard Tales It's not every day…"
        antes = t
        for x in (artista, titulo):
            if x and len(x) > 1 and t[:len(x)].lower() == x.lower() and _RX_ROTULO.match(t[len(x):]):
                t = _RX_ROTULO.sub("", t[len(x):], count=1)
        if t == antes:
            break
    frases = [f.strip() for f in re.split(r"(?<=[.!?…])\s+(?=[\"“‘'(A-Z0-9])", t) if f.strip()]
    salida = ""
    for f in frases:
        if not salida and (_RX_METADATO.search(f) or len(f) < 12):
            continue
        salida = f"{salida} {f}".strip()
        if len(salida) >= minimo:
            break
    if len(salida) > maximo:
        salida = salida[:maximo].rsplit(" ", 1)[0]
    salida = salida.rstrip(",;:–- ")
    if salida and salida[-1] not in ".!?…\"”’)":
        salida += "…"                     # extracto cortado por el propio medio
    return salida if len(salida) >= 30 else None


def _txt(e, nombre):
    x = e.find(nombre)
    return x.get_text() if x else None


def leer_sonda(nav, cfg, hoy, desde=None) -> ResultadoFuente:
    res = ResultadoFuente(cfg["id"])
    for url in _urls(cfg, hoy):
        r = nav.get(url, usar_cache=False)
        res.paginas += 1
        res.detalle = f"responde HTTP {r.estado}"
    return res


def clave_variante(it: Item) -> tuple:
    """F2-12: dos items son el mismo disco si coinciden artista y título (sin mayúsculas, signos ni acentos)."""
    return (_slug(it.artista), _slug(it.titulo))


def deduplicar_variantes(items: list[Item]) -> tuple[list[Item], int]:
    """F2-12: las tiendas de sellos publican una ficha por formato (LP, CD, vinilo de color, firmado…) del mismo disco.
    Se queda la primera de cada (artista, título), con la primera fecha y la primera URL; devuelve (únicos, nº de repetidos)."""
    vistos: dict[tuple, Item] = {}
    for it in items:
        k = clave_variante(it)
        if not k[0] or not k[1]:
            vistos[(id(it),)] = it
            continue
        if k in vistos:
            previo = vistos[k]
            if it.fecha and (not previo.fecha or it.fecha < previo.fecha):
                previo.fecha, previo.fecha_publicacion = it.fecha, it.fecha_publicacion or it.fecha
            previo.portada = previo.portada or it.portada
            continue
        vistos[k] = it
    unicos = list(vistos.values())
    return unicos, len(items) - len(unicos)


def leer_shopify(nav, cfg, hoy, desde=None) -> ResultadoFuente:
    """F2-11 / F2-12 / F2-13: tiendas Shopify por `products.json` (permitido por su robots.txt: solo vetan filtros y orden).
    Cada ficha trae título, tipo de producto y fecha de alta (`published_at`); sin merchandising (`tipos_excluidos`), con el
    mismo `patrones`/`excluir` que el lector de texto sobre el título, sin variantes repetidas y sin lo anterior a `desde`.

        lector: shopify
        urls: [https://tienda.example/collections/new-releases]       # sin /products.json
        shopify: {limit: 250, max_paginas: 6, tipos_excluidos: [Merch, T-shirt], tipos_portada: [CD]}
    tipos_portada: los productos cuya foto es la carátula (la de un vinilo es un montaje con el disco asomando). Solo si es cuadrada.
    """
    res = ResultadoFuente(cfg["id"])
    s = cfg.get("shopify") or {}
    patrones, excluir = _compilar(cfg.get("patrones")), _rx(cfg.get("excluir"))
    tipos_fuera, tipos_foto = ({t.lower() for t in (s.get(k) or [])} for k in ("tipos_excluidos", "tipos_portada"))
    limite = max(1, min(250, int(s.get("limit", 250))))
    crudos: list[Item] = []
    res.fin = "tope"
    for base in _urls(cfg, hoy):
        base = base.split("?")[0].rstrip("/")
        for n in range(1, int(s.get("max_paginas", 6)) + 1):
            r = nav.get(f"{base}/products.json?limit={limite}&page={n}", acepta="application/json")
            res.paginas += 1
            if r.estado != 200:
                res.detalle += f" {base} → HTTP {r.estado};"
                res.fin = "error_http"
                break
            try:
                productos = json.loads(r.texto).get("products") or []
            except (ValueError, AttributeError):
                res.detalle += f" {base} → no es JSON;"
                res.fin = "error_http"
                break
            for p in productos:
                titulo = limpiar(html.unescape(p.get("title") or ""))
                if (p.get("product_type") or "").lower() in tipos_fuera or (excluir and excluir.search(titulo)):
                    continue
                for pat in patrones:
                    m = pat.search(titulo)
                    if not m:
                        continue
                    g = _grupos(m)
                    if not (limpiar(g.get("artista")) and limpiar(g.get("titulo"))):
                        continue
                    try:
                        fecha = dt.date.fromisoformat((p.get("published_at") or "")[:10])
                    except ValueError:
                        fecha = None
                    it = Item(fuente=cfg["id"], artista=limpiar(g["artista"]), titulo=limpiar(g["titulo"]), fecha=fecha,
                              fecha_tipo=cfg.get("fecha_es", "alta"), fecha_publicacion=fecha,
                              url=f"{base.split('/collections')[0]}/products/{p.get('handle')}" if p.get("handle") else None,
                              etiquetas=[t for t in (p.get("tags") or []) if isinstance(t, str)][:12])
                    if g.get("extra"):
                        it.extra = limpiar(g["extra"])
                    if p.get("vendor") and not cfg.get("sello"):
                        it.sello = limpiar(p["vendor"])
                    foto = (p.get("images") or [{}])[0]
                    if (p.get("product_type") or "").lower() in tipos_foto and foto.get("src") and foto.get("width") and foto["width"] == foto.get("height"):
                        it.portada = foto["src"]
                    crudos.append(it)
                    break
            if len(productos) < limite:
                res.fin = "sin_entradas"
                break
    previos = len(crudos)
    if desde:
        crudos = [i for i in crudos if not i.fecha or i.fecha >= desde]
        res.anteriores = previos - len(crudos)
    res.items, res.duplicados = deduplicar_variantes(crudos)
    _anotar_fechas(res, [i.fecha for i in res.items])
    return res


LECTORES = {"texto": leer_texto, "rss": leer_rss, "wp_rest": leer_wp_rest, "sonda": leer_sonda, "shopify": leer_shopify}


def leer_fuente(nav: Navegador, cfg: dict, hoy: dt.date, desde: dt.date | None = None) -> ResultadoFuente:
    try:
        if cfg["lector"] in ("radar_musicbrainz", "radar_deezer", "radar_listenbrainz", "titulares"):
            from .config import cargar_config
            from .radar import leer_radar, leer_radar_deezer, leer_radar_listenbrainz
            from .titulares import leer_titulares
            fn = {"titulares": leer_titulares, "radar_musicbrainz": leer_radar, "radar_deezer": leer_radar_deezer, "radar_listenbrainz": leer_radar_listenbrainz}[cfg["lector"]]
            res = fn(nav, cfg, hoy, desde, cargar_config())
        else:
            res = LECTORES[cfg["lector"]](nav, cfg, hoy, desde)
        if not res.items and cfg["lector"] != "sonda":
            # F1-37: «vacía» = la web no dio nada que leer; «sin_novedades» = dio entradas y ninguna encajó con los patrones
            res.estado = "sin_novedades" if res.leidas or res.anteriores else "vacia"      # un sello que no saca nada estas semanas no está vacío
        elif res.aviso and res.estado == "ok":      # F1-28: lee, pero algo cambió en la página
            res.estado = "aviso"
            res.detalle = (res.detalle + " AVISO: " + res.aviso).strip()
    except Bloqueado as e:
        res = ResultadoFuente(cfg["id"], "bloqueada", str(e))
    except Prohibido as e:
        res = ResultadoFuente(cfg["id"], "prohibida", str(e))
    except Caida as e:              # F3-02/A18: web sin respuesta, suspendida o redirigida; no se reintenta y cuenta para «varias webs caídas»
        res = ResultadoFuente(cfg["id"], "caida", f"sin respuesta: {str(e)[:200]}")
    except ConnectionError as e:
        res = ResultadoFuente(cfg["id"], "error", str(e))
    return res
