"""Previa y precarga de index.html (primeras tarjetas de «Esta semana») y versión de app.js/styles.css."""
from __future__ import annotations

import datetime as dt
import glob
import json
import hashlib
import os
import re
from xml.sax.saxutils import escape
from ..ficheros import escribir
from ..config import cargar_config
from . import comun
from .comun import marcar_modo
from .fama import interes
from .portadas import TAMANOS_HEROE, TAMANOS_TARJETA, expandir_portada, srcset_portada


def regenerar_previa():
    """Solo la previa y la precarga de index.html, a partir de site/data/discos.json (los datos con los que se publica).
    Durante una carga larga la rama `datos` puede traer el index.html de otra fase; esto lo deja coherente con los datos
    sin recalcular nada más (python -m scraper.web --previa; lo usan Pruebas y Publicar)."""
    base = comun.ruta("site")
    with open(os.path.join(base, "data/discos.json"), encoding="utf-8") as f:
        datos = json.load(f)
    discos = datos["discos"]
    niveles = interes({d["id"]: d.get("fama") or 0 for d in discos})        # los puntos no van en el índice: se recalculan igual que en main()
    for d in discos:
        d["interes"] = niveles[d["id"]]
        d.setdefault("resenas", [0] * int(d.get("n_resenas") or 0))
        for k in ("portada", "portada_alt"):        # N9.94 (F1): discos.json las lleva abreviadas; la previa necesita direcciones completas
            if d.get(k):
                d[k] = expandir_portada(d[k])
    _precargar_portadas(base, discos, datos["actualizado"])
    _previa_portada(base, discos, datos["actualizado"], int(((cargar_config().get("web") or {}).get("previa_tarjetas", 6))), datos.get("familias"))
    _versionar_shell(base)
    if not os.path.isdir(os.path.join(base, "d")):
        marcar_modo(base, "previa")                 # sin páginas de disco: la validación no las exige
    print("previa de index.html regenerada con", len(discos), "discos")


def marcar_publicada(base: str | None = None, ahora: str | None = None) -> str:
    """N9.632: la hora de publicación, en index.html (la página que se ve) y en version.json (la última publicada). La web las compara y avisa si hay otra (python -m scraper.web --publicada)."""
    base, ahora = base or comun.ruta("site"), ahora or f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}"
    p = os.path.join(base, "index.html")
    with open(p, encoding="utf-8") as f:
        html = f.read()
    with escribir(p) as f:
        f.write(re.sub(r'(<meta name="publicada" content=")[^"]*', rf"\g<1>{ahora}", html))
    with escribir(os.path.join(base, "version.json")) as f:
        f.write(json.dumps({"publicada": ahora}))
    return ahora


def _versionar_shell(base: str) -> None:
    """N9.94 (F8): los scripts site/js/*.js (N9.110) y styles.css llevan en index.html su versión por contenido (?v=<hash>). GitHub Pages no deja cambiar cabeceras;
    así el service worker puede servir index.html «de lo guardado y actualizar detrás» sin que una página vieja pida un app.js nuevo:
    cada index.html pide exactamente los archivos con los que se publicó."""
    p = os.path.join(base, "index.html")
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        html = f.read()
    def con_hash(m):
        f = os.path.join(base, m.group("ruta"))
        if not os.path.exists(f):
            return m.group(0)
        return f'{m.group("ini")}{m.group("ruta")}?v={hashlib.sha1(open(f, "rb").read()).hexdigest()[:8]}{m.group("fin")}'
    nuevo = re.sub(r'(?P<ini><script src=")(?P<ruta>js/[\w.-]+\.js)(?:\?v=[0-9a-f]+)?(?P<fin>")', con_hash, html)
    nuevo = re.sub(r'(?P<ini><link rel="stylesheet" href=")(?P<ruta>styles\.css)(?:\?v=[0-9a-f]+)?(?P<fin>")', con_hash, nuevo)
    # los textos de los idiomas, con una sola versión para todos: sin ella, el idioma que no se usa se quedaba con los de antes tras publicar
    if textos := b"".join(open(f, "rb").read() for f in sorted(glob.glob(os.path.join(base, "i18n", "*.json")))):
        nuevo = re.sub(r'(<html\b[^>]*?)(?: data-textos="[^"]*")?>', rf'\g<1> data-textos="?v={hashlib.sha1(textos).hexdigest()[:8]}">', nuevo, count=1)
    if nuevo != html:
        with escribir(p) as f:
            f.write(nuevo)


_RX_LIGERA = re.compile(r"^img/|/portadas-\d+/|dzcdn\.net|coverartarchive\.org|bcbits\.com|mzstatic\.com")


def _orden_semana(d: dict) -> tuple:
    """Orden de cada semana (igual que ordenFama en site/app.js, R42): más puntos de fama primero; dentro de cada
    nivel, con portada antes, por fama, las portadas de tamaño de tarjeta antes que las grandes (la primera imagen
    llega antes), más reseñas y, para desempatar, el id (igual en Python y en JavaScript: antes era el nombre del
    artista, que Python y localeCompare ordenan distinto y hacía que la previa de la página no coincidiera con la web)."""
    return (-(d.get("interes") or 0), not d.get("portada"), -(d.get("fama") or 0),
            not _RX_LIGERA.search(d.get("portada") or ""), -len(d.get("resenas", [])), d["id"])


MIN_ESTA_SEMANA, MAX_POR_ARTISTA = 4, 2        # deben coincidir con los de site/js/04-vistas.js (rejillaFama)


def _a_la_vista(discos: list[dict]) -> list[dict]:
    """Los que la web enseña sin desplegar (igual que rejillaFama): los conocidos y, hasta 4, los demás, con dos por artista como mucho (N9.498)."""
    n, vis, de = max(MIN_ESTA_SEMANA, sum(1 for d in discos if (d.get("interes") or 0) >= 3)), [], {}
    for d in discos:
        if (d.get("interes") or 0) < 3:
            if len(vis) >= n:
                continue
            de[d["artista"]] = de.get(d["artista"], 0) + 1
            if de[d["artista"]] > MAX_POR_ARTISTA:
                continue
        vis.append(d)
    return vis


DIAS_ESCRITOS = 7
MESES = {"es": "ene feb mar abr may jun jul ago sept oct nov dic".split(), "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()}      # como `FMT.corta` de 01-base.js


def _textos(base: str) -> dict[str, dict]:
    res = {}
    for lang in MESES:
        p = os.path.join(base, "i18n", f"{lang}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                res[lang] = json.load(f)
    return res


def _en_dos_idiomas(textos: dict[str, dict], hacer, marca: str = "span", atributos: str = "") -> str:
    """`hacer(textos, idioma)` en español y, en `data-en`, en inglés: index.html pone el que toca antes de pintar. Sin textos, un hueco del mismo alto."""
    if not {"es", "en"} <= set(textos):
        return f"<{marca}{atributos}>&nbsp;</{marca}>"
    return f'<{marca}{atributos} data-en="{escape(hacer(textos["en"], "en"), {chr(34): "&quot;"})}">{hacer(textos["es"], "es")}</{marca}>'


def _fecha_corta(iso: str, lang: str) -> str:
    x = dt.date.fromisoformat(iso)
    return f"{x.day} {MESES[lang][x.month - 1]}" if lang == "es" else f"{MESES[lang][x.month - 1]} {x.day}"


def _cuantos(txt: dict, clave: str, n: int) -> str:
    return txt[clave]["one" if n == 1 else "other"].replace("{n}", str(n))


def _primeras_de(discos: list[dict], dia: str, n: int) -> list[dict]:
    """Las `n` primeras tarjetas de «Esta semana» para quien abra la web ese día."""
    lunes = lambda f: (dt.date.fromisoformat(f) - dt.timedelta(days=dt.date.fromisoformat(f).weekday())).isoformat()
    publ = [d for d in discos if d["fecha"] <= dia]
    semana = max((lunes(d["fecha"]) for d in publ), default=None)
    return _a_la_vista(sorted((d for d in publ if lunes(d["fecha"]) == semana), key=_orden_semana))[:n]


def _titulo_semana(discos: list[dict], dia: dt.date, textos: dict[str, dict]) -> str:
    """El título de «Esta semana» tal y como lo escribe la web ese día (tituloSemana() en 04-vistas.js), con su semana y su número de discos."""
    lunes = lambda f: f - dt.timedelta(days=f.weekday())
    fechas = [dt.date.fromisoformat(d["fecha"]) for d in discos if d["fecha"] <= dia.isoformat()]
    if not fechas:
        return "<span>&nbsp;</span>"
    k = max(map(lunes, fechas))
    n = sum(1 for f in fechas if lunes(f) == k)

    def hacer(txt: dict, lang: str) -> str:
        semana = txt["inicio.semana_del"].replace("{fecha}", _fecha_corta(k.isoformat(), lang))
        titulo = txt["inicio.esta_semana"] if k == lunes(dia) else txt["inicio.semana_pasada"] if k == lunes(dia) - dt.timedelta(days=7) else semana
        return f'{titulo}<small class="b-cuantos">{semana}<span class="nb"> · {_cuantos(txt, "discos.n", n)}</span></small>'
    return _en_dos_idiomas(textos, hacer)


def _previa_portada(base: str, discos: list[dict], hoy: str, n: int = 6, familias: dict | None = None) -> None:
    """U10: las primeras tarjetas de "Esta semana" ya escritas en index.html, para que la primera portada se vea
    sin esperar a descargar y leer los datos. Misma estructura que tarjeta() y mismo orden que site/app.js: la web
    las transforma al cargar sin volver a crear la imagen (así la portada que ya se ve no se vuelve a pintar)."""
    p = os.path.join(base, "index.html")
    if not os.path.exists(p):
        return
    # N9.587: las de cada uno de los próximos días, y el guion de index.html deja solo las de hoy. Con las del día de los datos bastaba que al día
    # siguiente saliera un disco para que todas las portadas corrieran un puesto y se volvieran a crear
    textos, titulos = _textos(base), {}
    dias: dict[str, list[str]] = {}
    puesto: dict[str, int] = {}
    primeros: dict[str, str] = {}
    for k in range(DIAS_ESCRITOS):
        dia = dt.date.fromisoformat(hoy) + dt.timedelta(days=k)
        for i, d in enumerate(_primeras_de(discos, dia.isoformat(), n)):
            dias.setdefault(d["id"], []).append(f"{dia:%m%d}")
            puesto[d["id"]] = min(i, puesto.get(d["id"], i))
            primeros.setdefault(f"{dia:%m%d}", d["id"])
        titulos.setdefault(_titulo_semana(discos, dia, textos), []).append(f"{dia:%m%d}")
    # N9.629: el primero de cada día va aparte, a todo el ancho (heroe() en 03-listado.js); un disco puede ser el primero un día y uno más de la fila al siguiente
    def tarjeta(d: dict, i: int, cuando: list[str], es_heroe: bool) -> str:
        img = ""
        if d.get("portada"):
            juego = srcset_portada(d["portada"], es_heroe)
            srcset = f' srcset="{escape(juego)}" sizes="{TAMANOS_HEROE if es_heroe else TAMANOS_TARJETA}"' if juego else ""
            # N9.470 (D1): solo la primera portada lleva prioridad alta (la del LCP); las otras tres de la primera fila, «eager» sin prioridad
            carga = (' loading="eager" fetchpriority="high"' if es_heroe else ' loading="eager"') if i < 4 else ' loading="lazy"'
            # N9.680: las de la primera pantalla se pintan a la vez que su tarjeta (con «async», el iPhone enseñaba antes el vinilo gris, de 0,8 a 2,4 s)
            img = f'<img src="{escape(d["portada"])}"{srcset} alt=""{carga} decoding="{"sync" if i < 4 else "async"}" data-previa="1">'
        nota = ""
        if d.get("nota") is not None:
            clase = "verde" if d["nota"] >= 8 else "amarillo" if d["nota"] >= 6 else "rojo"
            nota = f'<span class="nota-caja {clase}" data-en="{d["nota"]}">{str(d["nota"]).replace(".", ",")}</span>'
        tono = f"--tono:#{d['tono']};" if re.fullmatch(r"[0-9a-f]{6}", d.get("tono") or "") else ""
        if es_heroe and d.get("portada"):
            tono += f"--amb:url('{re.sub(r'/250x250-', '/56x56-', d['portada'])}');"
        tono = f' style="{escape(tono)}"' if tono else ""
        # N9.94 (F4): la tarjeta de la previa mide lo mismo que la final (con la línea de estilos si el disco los tiene): al llegar los datos nada se mueve
        estilo = '<div class="t-estilo">&nbsp;</div>' if d.get("subgeneros") or d.get("familias") else ""
        frase = (d.get("cita") or {}).get("f") if es_heroe else None
        cita = f'<div class="t-cita h-cita"><q>{escape(frase)}</q> <span class="t-cita-medio">{escape(d["cita"].get("m") or "")}</span></div>' if frase else ""
        cuantas = int(d.get("n_resenas") or len(d.get("resenas") or []))
        cuando_sale = _en_dos_idiomas(textos if d.get("fecha_exacta") is not False else {}, lambda txt, lang: _fecha_corta(d["fecha"], lang) + (f" · {_cuantos(txt, 'resenas.n', cuantas)}" if cuantas else ""),
                                      atributos=' class="t-fecha-res"')
        vacia = f'<div class="vacia tono"{" style=" + chr(34) + "background:#" + d["tono"] + chr(34) if re.fullmatch(r"[0-9a-f]{6}", d.get("tono") or "") else ""} aria-hidden="true"></div>' if d.get("portada") else '<div class="vacia" aria-hidden="true"></div>'      # el vinilo, solo si no hay foto
        return (f'<button class="tarjeta{" con-ambiente" if es_heroe else ""}" data-id="{escape(d["id"])}"{tono} data-dias="{" ".join(cuando)}" tabindex="-1"><div class="t-img"><div class="portada">{vacia}{img}</div>'
                f'</div><div class="t-texto"><div class="t-titulo">{escape(d["titulo"])}</div>'
                f'<div class="t-artista">{escape(d["artista"])}</div><div class="t-meta">{nota}{cuando_sale}</div>{estilo}{cita}</div></button>')
    heroes, fila = [], []
    for d in sorted((d for d in discos if d["id"] in dias), key=_orden_semana):
        de_primero = [x for x in dias[d["id"]] if primeros[x] == d["id"]]
        if de_primero:
            heroes.append(tarjeta(d, 0, de_primero, True))
        if otros := [x for x in dias[d["id"]] if x not in de_primero]:
            fila.append(tarjeta(d, max(1, puesto[d["id"]]), otros, False))
    ver = (f'<button class="abre-leyenda" tabindex="-1"><i class="ico-i">i</i></button>{_en_dos_idiomas(textos, lambda txt, lang: escape(txt["inicio.ver_todo"]), "a", chr(32) + "class=" + chr(34) + "ver-todo" + chr(34))}' if textos else "")
    previa = (f'<section class="semana previa" aria-hidden="true"><h2 class="barra-lista">{"".join(x.replace("<span", f'<span data-dias="{" ".join(ds)}"', 1) for x, ds in titulos.items())}{ver}<span class="vistas vistas-lista fantasma"><button tabindex="-1">&nbsp;</button></span><span class="vista-sel"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z" fill="currentColor"/></svg></span></h2><p class="sub-semana"><span class="fantasma">Semana del 30 nov 2026 · 158 discos</span></p>'
              f'<div class="rejilla protagonista">{"".join(heroes)}</div><div class="rejilla carril">{"".join(fila)}</div></section>') if heroes else ""
    with open(p, encoding="utf-8") as f:
        html = f.read()
    nuevo = re.sub(r"<!-- previa:inicio -->.*?<!-- previa:fin -->",
                   lambda m: f"<!-- previa:inicio -->{previa}<!-- previa:fin -->", html, flags=re.S)
    if familias and {"es", "en"} <= set(textos):      # las pestañas de género, como las hace pintarFamilias() en 03-listado.js
        en = lambda f: ((f.get("i18n") or {}).get("en") or {})
        pestanas = "".join(f'<button role="tab" data-f="{escape(k)}" aria-selected="{"true" if k == "todas" else "false"}" data-en="{escape(b)}">{escape(a)}</button>'
                           for k, a, b in [("todas", textos["es"]["cab.todo"], textos["en"]["cab.todo"]),
                                           *((k, f.get("corto") or f["nombre"], en(f).get("corto") or en(f).get("nombre") or f.get("corto") or f["nombre"]) for k, f in familias.items())])
        # y los textos en inglés de la cabecera y la barra, para que a quien entra en inglés no le falten hasta que llega el programa
        cab = {k: textos["en"][k] for k in re.findall(r'data-i18n="([^"]+)"', html.split("<main", 1)[0] + (re.search(r'<nav class="secciones".*?</nav>', html, re.S) or [""])[0]) if isinstance(textos["en"].get(k), str)}
        pestanas += f'<script type="application/json">{json.dumps(cab, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>'
        nuevo = re.sub(r"<!-- familias:inicio -->.*?<!-- familias:fin -->", lambda m: f"<!-- familias:inicio -->{pestanas}<!-- familias:fin -->", nuevo, flags=re.S)
    if nuevo != html:
        with escribir(p) as f:
            f.write(nuevo)


def _precargar_portadas(base: str, discos: list[dict], hoy: str, n: int = 2) -> None:
    """Escribe en index.html la precarga de las primeras portadas que verá quien abra la web (las primeras
    de "Esta semana"), para que se descarguen a la vez que el código y los datos y no después (mejor LCP).
    Debe seguir el orden de "Esta semana" en site/app.js (pintar → ordenSemana)."""
    p = os.path.join(base, "index.html")
    if not os.path.exists(p):
        return
    # N9.635: las de cada uno de los próximos días, como la previa (index.html deja solo las de hoy): con las del día de los datos, al día siguiente se bajaba una foto que ya no salía
    dias: dict[tuple[str, bool], list[str]] = {}
    for k in range(DIAS_ESCRITOS):
        dia = dt.date.fromisoformat(hoy) + dt.timedelta(days=k)
        for i, u in enumerate([d["portada"] for d in _primeras_de(discos, dia.isoformat(), len(discos)) if d.get("portada")][:n]):
            dias.setdefault((u, i == 0), []).append(f"{dia:%m%d}")

    def enlace(u: str, alta: bool, cuando: list[str]) -> str:
        juego = srcset_portada(u, alta)
        srcset = f' imagesrcset="{escape(juego)}" imagesizes="{TAMANOS_HEROE if alta else TAMANOS_TARJETA}"' if juego else ""
        prio = ' fetchpriority="high"' if alta else ""
        return f'<link rel="preload" as="image" href="{escape(u)}"{srcset}{prio} data-dias="{" ".join(cuando)}">'
    # N9.470 (D1): solo la primera precarga lleva fetchpriority="high" (con la <img> de la previa y el JSON de datos: 3 «high» en el DOM, no 7)
    enlaces = "".join(enlace(u, alta, cuando) for (u, alta), cuando in dias.items())
    with open(p, encoding="utf-8") as f:
        html = f.read()
    nuevo = re.sub(r"<!-- precarga:inicio -->.*?<!-- precarga:fin -->",
                   lambda m: f"<!-- precarga:inicio -->{enlaces}<!-- precarga:fin -->", html, flags=re.S)
    if nuevo != html:
        with escribir(p) as f:
            f.write(nuevo)
