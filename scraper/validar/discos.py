"""Datos por disco: portadas, enlaces, reseñas, canciones, duplicados y los que faltan."""
from __future__ import annotations

import csv
import datetime as dt
import os
import re
from collections import Counter, defaultdict

from ..config import ruta
from ..consolidar import canon
from jsonschema import Draft202012Validator

from ..util import clave_nombre, normalizar
from .fuentes import CAMPOS
from .comun import R, _clave_titulo, _leer, _publicados, _yaml, comprobacion, sobre_discos


def fallos_de_modelo(esquema: dict, filas) -> list[str]:
    """Qué filas (clave, dato) no cumplen el JSON Schema de su entidad en data/modelo.yaml."""
    v = Draft202012Validator(esquema)
    return [f"{k}: {'.'.join(map(str, e.path)) or 'campo que falta'}: {e.message[:120]}" for k, x in filas for e in v.iter_errors(x)]


@comprobacion
@sobre_discos
def modelo_de_datos(c):
    """N9.618 (mensaje 524): discos, reseñas y artistas cumplen data/modelo.yaml (tipos, obligatorios) y sus uniones apuntan a algo que existe."""
    ent, artistas = _yaml("data/modelo.yaml")["entidades"], _leer("data/artistas.json", {}) or {}
    malos = fallos_de_modelo(ent["disco"]["esquema"], ((d.get("id"), d) for d in c.discos))
    malos += fallos_de_modelo(ent["resena"]["esquema"], ((d.get("id"), r) for d in c.discos for r in d.get("resenas") or []))
    malos += fallos_de_modelo(ent["artista"]["esquema"], artistas.items())
    sin = sum(1 for d in c.discos if not d.get("mbid_artistas"))
    sueltos = [d["id"] for d in c.discos if d.get("mbid_artistas") and artistas.keys().isdisjoint(d["mbid_artistas"])]
    return R("fallo" if malos else "ok", len(malos),
             f"datos que no cumplen data/modelo.yaml, de {len(c.discos)} discos y {len(artistas)} artistas; sin unir a su artista {sin}; "
             f"unidos a un artista sin ficha todavía {len(sueltos)}", malos[:50] or sueltos[:20])


@comprobacion
@sobre_discos
def sellos_revisados(c):
    """N9.619: ningún par de sellos de nombre parecido se queda sin decidir si son el mismo (data/sellos.yaml). Avisa: no para la publicación."""
    from ..web.sellos import parecidos_sin_revisar
    g = parecidos_sin_revisar(c.discos, _yaml("data/sellos.yaml"))
    return R("aviso" if g else "ok", len(g), "grupos de sellos con nombre parecido y sin revisar", [" | ".join(x) for x in g[:50]])


@comprobacion
@sobre_discos
def ids_unicos(c):
    """N9.309: ningún identificador de disco se repite (cada uno es una página `d/<id>`); 18.091 discos tienen que dar 18.091 páginas."""
    cuenta = Counter(d.get("id") for d in c.discos)
    repetidos = sorted(k for k, v in cuenta.items() if v > 1)
    return R("fallo" if repetidos else "ok", len(repetidos), "identificadores de disco repetidos", [f"{k} ×{cuenta[k]}" for k in repetidos])


@comprobacion
def cobertura_campos(c):
    pub = _publicados(c)
    if not pub:
        return R("sin_datos")
    minimos = c.umb.get("cobertura_min_pct") or {}
    pct = {k: round(100 * sum(1 for d in pub if f(d)) / len(pub), 1) for k, f in CAMPOS.items()}
    bajos = [f"{k}: {v} % (mínimo {minimos[k]} %)" for k, v in pct.items() if k in minimos and v < minimos[k]]
    return R("fallo" if bajos else "ok", pct, f"{len(pub)} discos ya publicados", bajos)


@comprobacion
def cobertura_portadas(c):
    pub = _publicados(c)
    pct = round(100 * sum(1 for d in pub if CAMPOS["portada"](d)) / len(pub), 1) if pub else None
    minimo = (c.umb.get("cobertura_min_pct") or {}).get("portada", 95)
    return R("sin_datos") if pct is None else R("ok" if pct >= minimo else "fallo", pct, f"mínimo {minimo} %")


@comprobacion
def portadas_primera_pantalla(c):
    """X316: cuántos de los 12 primeros discos de «Esta semana» tienen portada. Lo miraba la prueba de la web (B1), pero depende de los datos: en Navidad salen
    pocos discos, y con 8 de 12 no dejaba entrar en `main` el código que encuentra las que faltan (27-dic)."""
    from ..web.fama import interes
    from ..web.previa import _primeras_de
    discos = [dict(d, resenas=[0] * int(d.get("n_resenas") or 0)) for d in c.web.get("discos") or [] if d.get("fecha")]
    niveles = interes({d["id"]: d.get("fama") or 0 for d in discos}) if discos else {}
    primeros = _primeras_de([dict(d, interes=niveles[d["id"]]) for d in discos], c.hoy.isoformat(), 12)
    if not primeros:
        return R("sin_datos")
    sin = [f"{d['artista']} – {d['titulo']}" for d in primeros if not d.get("portada")]
    pct, minimo = round(100 * (1 - len(sin) / len(primeros))), int(c.umb.get("portadas_primera_pantalla_pct_min", 75))
    return R("ok" if pct >= minimo else "fallo", pct, f"{len(primeros) - len(sin)} de los {len(primeros)} primeros (mínimo {minimo} %)", sin)


@comprobacion
def enlace_directo(c):
    """N2.6: qué parte de los discos publicados tiene enlace directo (no solo búsqueda) en Tidal, Spotify y Apple Music."""
    pub = _publicados(c)
    if not pub:
        return R("sin_datos")
    minimos = c.umb.get("enlace_directo_min_pct") or {}
    # 11-dic (N0.24): como las reseñas, se mide en los discos con alguna fuente editorial; los que solo traen los radares (33 %
    # del total) casi no tienen enlaces directos (tidal 23,7 %, apple 31,5 %) y se vigilan con su propio tope (resenas_cobertura)
    pub = [d for d in pub if not all(str(f.get("id", "")).startswith("radar") for f in d.get("fuentes", []))] or pub
    pct = {k: round(100 * sum(1 for d in pub if (d.get("enlaces") or {}).get(k)) / len(pub), 1) for k in minimos}
    bajos = [f"{k} {v} % (mínimo {minimos[k]} %)" for k, v in pct.items() if v < minimos[k]]
    return R("fallo" if bajos else "ok", " · ".join(f"{k} {v} %" for k, v in pct.items()), "enlace directo por servicio", bajos)


@comprobacion
@sobre_discos
def fuente_por_disco(c):
    malos = [d for d in c.discos if not d.get("fuentes") or not any(x.get("id") for x in d["fuentes"])]
    return R("fallo" if malos else "ok", len(malos), "discos sin fuente", [f"{d['artista']} – {d['titulo']}" for d in malos])


@comprobacion
def pruebas_por_fuente(c):
    """P7 (K5): cada disco con sus fuentes y fechas, una confianza en su fecha (alta / media / baja según cuántas
    pruebas independientes coinciden) y, por fuente, qué parte de sus fechas de lanzamiento coincide con la publicada
    (data/confianza_fuentes.json, lo escribe la fase web). Aviso si una fuente de lanzamientos acierta menos del
    mínimo (validacion.fuente_exactitud_min) con 30 fechas o más: hay que revisarla o bajarle el peso."""
    from ..web import confianza_fecha
    if not c.discos:
        return R("sin_datos")
    niveles = Counter(confianza_fecha(d)[0] for d in c.discos)
    con_fuente = sum(1 for d in c.discos if d.get("fuentes"))
    ex = _leer("data/confianza_fuentes.json", None)
    if ex is None:
        return R("fallo", None, "falta data/confianza_fuentes.json (se escribe al construir la web)")
    minimo = float(c.umb.get("fuente_exactitud_min", 50))
    bajas = [f"{k}: {v['exactitud']} % de {v['con_fecha']} fechas" for k, v in ex.items() if v["con_fecha"] >= 30 and v["exactitud"] < minimo]
    detalle = (f"{con_fuente} de {len(c.discos)} discos con fuente; confianza en la fecha: {niveles['alta']} alta, "
               f"{niveles['media']} media, {niveles['baja']} baja; {len(ex)} fuentes medidas")
    return R("aviso" if bajas else "ok", dict(niveles), detalle, bajas)


@comprobacion
@sobre_discos
def duplicados(c):
    vistos, dup = {}, []
    for d in c.discos:
        k = (clave_nombre(d["artista"]), canon(d["titulo"]).replace(" ", ""))
        if k in vistos:
            dup.append(f"{d['artista']} – {d['titulo']} ({d['fecha']} y {vistos[k]})")
        vistos[k] = d["fecha"]
    mb = Counter(d.get("mbid") for d in c.discos if d.get("mbid"))
    dup += [f"MusicBrainz {k} repetido {n} veces" for k, n in mb.items() if n > 1]
    return R("fallo" if dup else "ok", len(dup), "mismo artista y título, o mismo disco de MusicBrainz", dup)


@comprobacion
def resenas_discos_conocidos(c):
    """Los discos conocidos (con nota de Metacritic en su artículo de Wikipedia) deben tener sus críticas: ≥ 3
    reseñas. Nació del caso Ella Langley – Dandelion (4-dic): muy conocido y sin ninguna reseña en la web."""
    conocidos = [d for d in _publicados(c) if (d.get("notas_agregadas") or {}).get("MC")]
    if not conocidos:
        return R("sin_datos")
    minimo_n = int(c.umb.get("resenas_conocidos_min", 3))
    pocos = [d for d in conocidos if len(d.get("resenas", [])) < minimo_n]
    pct = round(100 * (len(conocidos) - len(pocos)) / len(conocidos), 1)
    minimo = float(c.umb.get("resenas_conocidos_min_pct", 90))
    return R("ok" if pct >= minimo else "fallo", pct,
             f"{len(conocidos) - len(pocos)} de {len(conocidos)} discos con nota de Metacritic tienen ≥ {minimo_n} reseñas (mínimo {minimo} %)",
             [f"{d['artista']} – {d['titulo']}: {len(d.get('resenas', []))} reseñas" for d in pocos])


@comprobacion
def resenas_enlazan_a_su_disco(c):
    """N9.103-2.7: casi todas las revistas ponen el artista y el título en la dirección de la reseña. Si no aparece ninguno de los dos, la reseña es de otro
    disco o el disco se emparejó mal. Es una prueba independiente de nuestro emparejado, con todos los discos y no con una muestra. No cuentan las páginas
    con varios discos (misma dirección en dos fichas) ni las webs cuyas direcciones no llevan nombres (archive.org)."""
    from urllib.parse import unquote, urlparse
    palabras = lambda s: {x for x in re.findall(r"[a-z0-9]{2,}", normalizar(s or "")) if x not in {"the", "of", "and", "an", "in", "to", "for", "de", "la", "el"}}
    veces = Counter(u for d in c.discos for u in {r["url"] for r in d.get("resenas") or [] if r.get("url")})
    por_web, malas = defaultdict(lambda: [0, 0]), []
    for d in c.discos:
        nombres = palabras(d.get("artista")) | palabras(d.get("titulo"))
        for r in d.get("resenas") or []:
            camino = normalizar(unquote(urlparse(r.get("url") or "").path))
            if not nombres or veces[r.get("url")] != 1 or len(re.findall(r"[a-z]{3,}", camino)) < 3:
                continue
            web, junto = urlparse(r["url"]).netloc.removeprefix("www."), re.sub(r"[^a-z0-9]", "", camino)
            bien = any(x in junto for x in nombres)
            por_web[web][0] += 1
            por_web[web][1] += bien
            if not bien:
                malas.append((web, f"{d['artista']} – {d['titulo']}: {r['url']}"))
    con_nombres = {w for w, (n, b) in por_web.items() if n >= 5 and b >= 0.7 * n}
    n, malas = sum(por_web[w][0] for w in con_nombres), [x for w, x in malas if w in con_nombres]
    if not n:
        return R("sin_datos")
    pct = round(100 * (1 - len(malas) / n), 2)
    return R("ok" if pct >= float(c.umb.get("resenas_de_su_disco_min_pct", 98)) else "fallo", pct,
             f"{n - len(malas)} de {n} direcciones de reseña nombran a su disco ({len(con_nombres)} webs)", malas)


@comprobacion
def resenas_cobertura(c):
    """N9.103-3.11: UNA sola cifra de cobertura de reseñas: % de los discos publicados (todos, también los que solo trae un radar) con
    alguna reseña (`valor`; mínimo `validacion.resenas_min_pct`). El resto (tres o más, por familia, peso de los «solo radar») es
    desglose en el detalle: el tope de «solo radar» sigue vigilándose, pero ya no cambia el denominador de la cifra."""
    from ..resenas import cobertura_resenas
    pub = _publicados(c)
    if not pub:
        return R("sin_datos")
    m = cobertura_resenas(pub)
    solo_radar = [d for d in pub if all(str(f.get("id", "")).startswith("radar") for f in d.get("fuentes", []))]
    pct_radar = round(100 * len(solo_radar) / len(pub), 1)
    minimo = float(c.umb.get("resenas_min_pct", 50))
    minimo_fam = float(c.umb.get("resenas_familia_min_pct", 0))
    tope_radar = float(c.umb.get("solo_radar_max_pct", 40))
    flojas = {f: v for f, v in m["por_familia"].items() if v["pct"] < minimo_fam}
    ok = m["con_resena_pct"] >= minimo and pct_radar <= tope_radar and not flojas
    por_fam = "; ".join(f"{f} {v['pct']} %" for f, v in m["por_familia"].items())
    return R("ok" if ok else "fallo", m["con_resena_pct"],
             f"{m['con_resena']} de {m['total']} discos publicados tienen reseña = {m['con_resena_pct']} % (mínimo {minimo} %); "
             f"tres o más: {m['con_3_o_mas_pct']} %; por familia: {por_fam}; {len(solo_radar)} discos solo de radar = {pct_radar} % "
             f"(máximo {tope_radar} %)",
             [f"familia {f}: {v['pct']} % (mínimo {minimo_fam} %)" for f, v in flojas.items()])


@comprobacion
def reseñas_con_frase(c):
    total = con = 0
    sin_cabeza = []
    for v in c.fichas.values():
        for r in v.get("resenas", []):
            total += 1
            con += bool(r.get("frase"))
            if re.match(r"[a-z’',;)]", r.get("frase") or ""):          # N9.588: «’s debut album arrives…»: le falta el sujeto
                sin_cabeza.append(f"{r.get('medio')}: {r['frase'][:60]}")
    pct = round(100 * con / total, 1) if total else None
    if pct is None:
        return R("sin_datos")
    texto = f"{con} de {total} reseñas con frase; {len(sin_cabeza)} empiezan a medias"
    muchas = len(sin_cabeza) > con * c.umb.get("frase_a_medias_max_pct", 2) / 100
    return R("fallo" if pct < c.umb.get("frase_min_pct", 50) else "aviso" if muchas else "ok", pct, texto, sin_cabeza[:20])


@comprobacion
def canciones(c):
    total = con = 0
    for v in c.fichas.values():
        total += 1
        con += bool(v.get("canciones"))
    pct = round(100 * con / total, 1) if total else None
    return R("sin_datos") if pct is None else R("ok" if pct >= c.umb.get("canciones_min_pct", 60) else "fallo", pct, f"{con} de {total} fichas con lista de canciones")


@comprobacion
def popularidad_discos(c):
    """J5: popularidad de ListenBrainz (oyentes). Solo la tienen los discos que alguien ha escuchado allí: se
    comprueba que la consulta se hizo y trae datos, y el porcentaje queda como dato."""
    discos = c.discos["discos"] if isinstance(c.discos, dict) else c.discos
    pop = _leer(c.config["rutas"].get("popularidad", "data/popularidad.json"), None)
    if pop is None:
        return R("sin_datos", detalle="aún no se ha consultado ListenBrainz")
    con_mbid = [d for d in discos if d.get("mbid")]
    con = sum(1 for d in con_mbid if d["mbid"] in pop)
    pct = round(100 * con / len(con_mbid), 1) if con_mbid else 0
    minimo = float((c.config.get("validacion") or {}).get("popularidad_min_pct", 5))
    return R("ok" if pct >= minimo else "fallo", pct, f"% de discos (con identificador) con oyentes en ListenBrainz (mínimo {minimo:g} %)")


@comprobacion
def resenas_por_mes(c):
    """30-nov: las reseñas tienen que llegar a todo el año, no solo a los últimos meses (las fuentes se leían hasta
    un número fijo de páginas y de enero a junio faltaban: Ella Langley – Dandelion). Por familia y mes: % de discos
    con alguna reseña; fallo si un mes (con 15 discos o más) queda por debajo de la mitad de la media de su familia
    (validacion.resenas_mes_min_fraccion)."""
    anios = {str(a) for a in c.config["ventana"].get("anios_completos") or []}
    pub = [d for d in _publicados(c) if d.get("fecha", "")[:4] in anios]
    cuenta = {}
    for d in pub:
        for f in d.get("familias") or []:
            t, n = cuenta.get((f, d["fecha"][:7]), (0, 0))
            cuenta[(f, d["fecha"][:7])] = (t + 1, n + (1 if d.get("resenas") else 0))
    # 6-dic: las reseñas tardan semanas en salir; un mes solo se mide cuando han pasado `resenas_mes_espera_dias`
    # desde su último día (noviembre no se mide hasta el 30 de diciembre)
    espera = int(c.umb.get("resenas_mes_espera_dias", 30))
    limite = (dt.date.today() - dt.timedelta(days=espera)).isoformat()[:7]
    cuenta = {k: v for k, v in cuenta.items() if v[0] >= 15 and k[1] < limite}
    if not cuenta:
        return R("sin_datos")
    fr = float(c.umb.get("resenas_mes_min_fraccion", 0.5))
    excepciones = set(c.umb.get("resenas_mes_excepciones") or [])      # documentadas en data/config.yaml
    tabla, bajos = {}, []
    for f in sorted({k[0] for k in cuenta}):
        pct = {m: round(100 * n / t, 1) for (g, m), (t, n) in sorted(cuenta.items()) if g == f}
        media = sum(pct.values()) / len(pct)
        tabla[f] = pct
        bajos += [f"{f} {m}: {v} % (media de la familia {media:.0f} %)" for m, v in pct.items()
                  if v < fr * media and f"{f} {m}" not in excepciones]
    return R("fallo" if bajos else "ok", tabla, f"% de discos con reseña por familia y mes; ningún mes por debajo del {fr:.0%} de su media", bajos)


@comprobacion
def famosos_presentes(c):
    """De los discos conocidos de nuestros géneros (con artículo en las listas «List of AAAA albums» de
    Wikipedia, que guarda la fase criticas en data/referencia_wikipedia.json), cuántos están en la web."""
    from ..util import clave_nombre
    ref = _leer(c.rutas.get("referencia_wikipedia", "data/referencia_wikipedia.json"), None)
    if not ref:
        return R("sin_datos")
    pub = _publicados(c)
    claves = {(clave_nombre(d["artista"]), _clave_titulo(d["titulo"])) for d in pub}
    por_artista = defaultdict(list)
    for d in pub:
        por_artista[clave_nombre(d["artista"])].append(_clave_titulo(d["titulo"]))
    desc = {(clave_nombre(x.get("artista")), _clave_titulo(x.get("titulo"))): x.get("motivo") for x in c.descartados}
    hoy = c.hoy.isoformat()
    nuestros = [x for x in ref.get("discos", []) if x.get("nuestro") and not x.get("ep") and (x.get("fecha") or "") <= hoy]
    if not nuestros:
        return R("sin_datos")
    faltan, explicados = [], []
    rx_valido = re.compile(c.umb["famosos_motivos_validos"]) if c.umb.get("famosos_motivos_validos") else None
    for x in nuestros:
        a, t = clave_nombre(x["artista"]), _clave_titulo(x["titulo"])
        if (a, t) in claves:
            continue
        # «Ei8ht» / «Eight», «Part III» / «Pt. III»: mismo artista y título muy parecido
        import difflib
        if any(difflib.SequenceMatcher(None, t, o).ratio() >= 0.8 for o in por_artista.get(a, [])):
            continue
        motivo = desc.get((a, t))
        texto = f"{x['artista']} – {x['titulo']} ({x.get('genero') or 's/g'})" + (f": descartado, {motivo}" if motivo else "")
        # apartado por una regla del usuario (EP, reedición, recopilatorio, otro idioma…): no es un disco perdido
        (explicados if motivo and rx_valido and rx_valido.search(motivo) else faltan).append(texto)
    base = len(nuestros) - len(explicados)
    pct = round(100 * (base - len(faltan)) / base, 1) if base else None
    minimo = float(c.umb.get("famosos_min_pct", 95))
    return R("ok" if pct is not None and pct >= minimo else "fallo", pct,
             f"{base - len(faltan)} de {base} discos conocidos de nuestros géneros están en la web (mínimo {minimo} %); "
             f"{len(explicados)} apartados por las reglas (EP, reedición, otro idioma…)", faltan + [f"(regla) {e}" for e in explicados])


@comprobacion
def perdidos_reportados(c):
    """Los discos que el usuario dijo que faltaban (data/revision_perdidos.csv) están en la web, o tienen apuntada
    una causa comprobada que lo impide (p. ej. sale después de la última recogida)."""
    from ..util import clave_nombre
    p = ruta("data/revision_perdidos.csv")
    if not os.path.exists(p):
        return R("sin_datos")
    filas = list(csv.DictReader(open(p, encoding="utf-8")))
    claves = {(clave_nombre(d["artista"]), _clave_titulo(d["titulo"])) for d in _publicados(c)}
    faltan, explicados = [], []
    for f in filas:
        if (clave_nombre(f["artista"]), _clave_titulo(f["titulo"])) in claves:
            continue
        (explicados if (f.get("causa") or "").strip() else faltan).append(
            f"{f['artista']} – {f['titulo']}" + (f": {f['causa']}" if f.get("causa") else ""))
    estado = "fallo" if faltan else ("aviso" if explicados else "ok")
    return R(estado, len(filas) - len(faltan) - len(explicados),
             f"{len(filas) - len(faltan) - len(explicados)} de {len(filas)} en la web; {len(explicados)} con causa apuntada",
             faltan + explicados)


def cobertura_universo_pct(universo: list[dict], tax, en_web: set, descartados: set) -> tuple[int, int, int]:
    """(total, en la web, descartados con motivo) de los álbumes del universo de MusicBrainz con 2 o más etiquetas y alguna
    etiqueta de nuestros géneros (alias de la taxonomía que no sean géneros ajenos). Subconjunto elegido el 11-dic (N0.20):
    los álbumes con una sola etiqueta o ninguna de las nuestras no se consideran alcanzables."""
    from ..util import normalizar
    total = web = desc = 0
    for x in universo:
        et = x.get("etiquetas") or []
        if len(et) < 2 or not any(normalizar(t) in tax.alias and normalizar(t) not in tax.ajenos for t in et):
            continue
        total += 1
        k = (clave_nombre(x.get("artista")), _clave_titulo(x.get("titulo")))
        if k in en_web:
            web += 1
        elif k in descartados:
            desc += 1
    return total, web, desc


@comprobacion
def cobertura_universo(c):
    """N0.20: ¿qué parte de lo que MusicBrainz tiene de nuestros géneros (2025-26) está en la web o descartada con motivo?
    Sin el volcado (data/universo_mb.json, workflow universo.yml) no hay medida."""
    u = (_leer("data/universo_mb.json", {}) or {}).get("discos")
    if not u:
        return R("sin_datos", detalle="falta data/universo_mb.json")
    k = lambda d: (clave_nombre(d.get("artista")), _clave_titulo(d.get("titulo")))
    total, web, desc = cobertura_universo_pct(u, c.tax, {k(d) for d in c.discos}, {k(d) for d in c.descartados})
    if not total:
        return R("sin_datos")
    pct_web, pct_total = round(100 * web / total, 1), round(100 * (web + desc) / total, 1)
    minimo = float(c.umb.get("universo_min_pct", 40))
    return R("ok" if pct_total >= minimo else "fallo", pct_total,
             f"{total} álbumes de MusicBrainz con 2 o más etiquetas y alguna de las nuestras: {web} en la web ({pct_web} %), "
             f"{desc} descartados con motivo; mínimo {minimo} % (web + descartados)")


def titulos_casi_iguales(discos: list[dict], minimo: int = 88) -> list[tuple[dict, dict, int]]:
    """Pares del mismo artista con títulos casi iguales (rapidfuzz ≥ `minimo`) y los mismos números o cifras romanas
    («Vol. 3» ≠ «Vol. 4»). Medido el 12-dic (N0.21): 20 pares en 12.840 discos y unos 15 eran el mismo disco con una errata o un
    sufijo «(Live)»; solo se avisa, no se unen solos (un «Vol. 3» y un «Vol. 4» no son duplicados)."""
    import re
    from collections import defaultdict
    from rapidfuzz import fuzz
    from ..util import normalizar
    por = defaultdict(list)
    for d in discos:
        por[normalizar(d["artista"])].append((d, normalizar(d["titulo"])))
    cifras = lambda t: set(re.findall(r"\b(?:\d+|[ivxlc]+)\b", t))
    out = []
    for lista in por.values():
        for i in range(len(lista)):
            for j in range(i + 1, len(lista)):
                (a, ta), (b, tb) = lista[i], lista[j]
                if ta != tb and cifras(ta) == cifras(tb):
                    r = fuzz.token_sort_ratio(ta, tb)
                    if r >= minimo:
                        out.append((a, b, round(r)))
    return out


@comprobacion
@sobre_discos
def duplicados_parecidos(c):
    """N0.21: discos del mismo artista con títulos casi iguales (errata, «(Live)», «No. 3»/«3»): posibles duplicados sin unir."""
    pares = titulos_casi_iguales(c.discos, int(c.umb.get("duplicados_parecidos_min", 88)))
    ejemplos = [f"{a['artista']}: «{a['titulo']}» ~ «{b['titulo']}» ({r})" for a, b, r in pares]
    maximo = int(c.umb.get("duplicados_parecidos_max", 30))
    return R("ok" if len(pares) <= maximo else "aviso", len(pares), f"{len(pares)} pares sospechosos (aviso a partir de {maximo})", ejemplos)


ROTO = re.compile(r"\ufffd|&(?:#\d+|#x[0-9a-fA-F]+|[a-z]+\d*);")          # «Pr��tz», «&ndash;»


@comprobacion
@sobre_discos
def datos_que_se_contradicen(c):
    """N9.675: lo que un campo bien formado no enseña: dos discos con el mismo álbum en un servicio, letras rotas a la vista y canciones de 0 segundos."""
    de_quien, malos = defaultdict(list), []
    for d in c.discos:
        n, enlaces = f"{d.get('artista')} – {d.get('titulo')}", d.get("enlaces") or {}
        de_quien["Deezer", (d.get("deezer") or {}).get("id")].append(n)
        for s in ("bandcamp", "spotify"):
            de_quien[s.capitalize(), enlaces.get(s) if "/album/" in (enlaces.get(s) or "") else None].append(n)
        a_la_vista = [d.get("artista"), d.get("titulo"), d.get("sello"), *(r.get("frase") for r in d.get("resenas") or []), *(x.get("t") for x in d.get("canciones") or [])]
        if roto := next((x for x in a_la_vista if x and ROTO.search(x)), None):
            malos.append(f"letras rotas en {n}: {roto[:80]}")
        if any(x.get("s") == 0 for x in d.get("canciones") or []):
            malos.append(f"canciones de 0 segundos en {n}")
    malos += [f"mismo álbum en {s}: {' | '.join(ns)}" for (s, album), ns in de_quien.items() if album and len(ns) > 1]
    maximo = int(c.umb.get("contradicciones_max", 0))
    return R("ok" if len(malos) <= maximo else "aviso", len(malos), f"datos que se contradicen entre sí o con lo que se ve (aviso a partir de {maximo + 1})", sorted(malos))
