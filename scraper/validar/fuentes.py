"""Fuentes: estado, ritmo, bloqueos, términos, robots y salud (frescura, caídas, aportación)."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from collections import Counter, defaultdict

from ..config import cargar_yaml, ruta
from ..tablas import leer_listas
from .comun import R, _leer, _leer_yaml, _mediana, comprobacion


@comprobacion
def fuentes_estado(c):
    est = c.estado_fuentes.get("fuentes") or {}
    if not est:
        return R("sin_datos")
    malas = {k: v for k, v in est.items() if v.get("estado") != "ok"}
    pct = round(100 * (len(est) - len(malas)) / len(est), 1)
    minimo = float(c.umb.get("fuentes_ok_min_pct", 90))
    return R("ok" if pct >= minimo else "fallo", pct, f"{len(est) - len(malas)} de {len(est)} fuentes leídas bien",
             [f"{v.get('nombre', k)}: {v.get('estado')} {v.get('detalle', '')[:80]}" for k, v in malas.items()])


@comprobacion
def fuentes_por_familia(c):
    """R15 (K6): 5 fuentes especializadas por familia. Cuentan las activas y las candidatas ya probadas y descartadas con
    su motivo (data/fuentes_candidatas.yaml: robots.txt, 403, 404, sin artista y título…): buscar y proponer es el encargo
    (Q008). Fallo si una candidata «activada» no se usa en ningún sitio, o una «descartada» no trae su motivo."""
    minimo = int(c.umb.get("fuentes_min_por_familia", 5))
    cuenta, probadas = Counter(), Counter()
    for f in c.fuentes.values():
        if f.get("activa", True) is False:
            continue
        for fam in ([f.get("familia")] + [f.get("familia_sin_subgenero")]):
            if fam in c.tax_datos["familias"]:
                cuenta[fam] += 1
    mal, bi = [], c.config.get("busqueda_inversa") or {}
    usadas = set(c.fuentes) | {f["id"] for k in ("solo_titulares", "por_mapa") for f in bi.get(k) or []}      # estas dan reseñas, no discos: no cuentan como fuente de su familia
    for x in ((_leer_yaml("data/fuentes_candidatas.yaml") or {}).get("candidatas") or []):
        if x["resultado"] == "activada":
            if x.get("id") not in usadas:
                mal.append(f"{x['nombre']}: dice activada pero «{x.get('id')}» no está en fuentes.yaml ni en busqueda_inversa (config.yaml)")
        elif x["resultado"] == "descartada":
            if not x.get("motivo"):
                mal.append(f"{x['nombre']}: descartada sin motivo")
            else:
                probadas[x["familia"]] += 1
    pocas = [f"{fam}: {cuenta.get(fam, 0)} activas + {probadas.get(fam, 0)} probadas y descartadas"
             for fam in c.tax_datos["familias"] if cuenta.get(fam, 0) + probadas.get(fam, 0) < minimo]
    if mal:
        return R("fallo", len(mal), "candidatas de fuentes mal anotadas", mal)
    return R("aviso" if pocas else "ok", {"activas": dict(cuenta), "descartadas": dict(probadas)},
             f"fuentes especializadas por familia (mínimo {minimo} entre activas y probadas con motivo)", pocas)


@comprobacion
def ritmo_peticiones(c):
    iv = c.config["peticiones"].get("intervalos") or {}
    bc = max([v for k, v in iv.items() if "bandcamp" in k] or [0])
    mb = max([v for k, v in iv.items() if "musicbrainz" in k] or [0])
    ok = bc >= 4.0 and mb >= 1.0
    return R("ok" if ok else "fallo", {"bandcamp": bc, "musicbrainz": mb}, "Bandcamp ≥ 4 s, MusicBrainz ≥ 1 s")


@comprobacion
def disco_solo_de_fuente_prohibida(c):
    """F1-05: ningún disco tiene como único origen una fuente en estado `prohibida` (robots.txt vetado)."""
    est = c.estado_fuentes.get("fuentes") or {}
    vetadas = {k for k, v in est.items() if v.get("estado") == "prohibida"}
    if not est:
        return R("sin_datos", None, "sin estado de fuentes todavía")
    malos = [f"{d.get('artista')} – {d.get('titulo')} ({', '.join(sorted({f.get('id') for f in d['fuentes']}))})"
             for d in c.discos if d.get("fuentes") and {f.get("id") for f in d["fuentes"]} <= vetadas]
    return R("fallo" if malos else "ok", len(malos), "discos cuyo único origen es una fuente prohibida por su robots.txt", malos)


@comprobacion
def fuente_apagada_con_nota(c):
    """F2-31: toda fuente con `activa: false` deja escrito el motivo en `nota` (no hay fuentes apagadas sin explicar)."""
    sin = [k for k, f in c.fuentes.items() if f.get("activa") is False and not str(f.get("nota") or "").strip()]
    return R("fallo" if sin else "ok", len(sin), "fuentes apagadas sin `nota` con el motivo", sin)


@comprobacion
def portadas_respetan_bloqueo(c):
    """Las portadas van despacio y pasan por la capa de red común, que para ante 403/429/503 y cumple robots.txt (D.2.1, N9.81-A8)."""
    iv = float((c.config.get("portadas_anio") or {}).get("intervalo", 0))
    fuera = [f for f in ("scraper/portadas.py", "scraper/portadas_anio.py") if "urllib.request" in open(ruta(f), encoding="utf-8").read()]
    return R("ok" if iv >= 1.0 and not fuera else "fallo", {"intervalo": iv, "por_su_cuenta": fuera},
             "portadas_anio.intervalo ≥ 1 s y ninguna portada se pide fuera de scraper/http.py", fuera)


def terminos_de(fuente: dict, terminos: dict) -> tuple[str, dict | None]:
    """N9.322: (dominio, términos) de una fuente: la entrada de `dominios` cuyo nombre es el final del dominio de su `web`; si no hay,
    `por_defecto`. Sin `web` → (\"\", None)."""
    from urllib.parse import urlparse
    host = (urlparse(fuente.get("web") or "").hostname or "").lower()
    if not host:
        return "", None
    for dom, t in (terminos.get("dominios") or {}).items():
        if host == dom or host.endswith("." + dom):
            return dom, t
    return "por_defecto", terminos.get("por_defecto")


def terminos_pendientes(fuentes: dict, terminos: dict, hoy: dt.date, raiz_site: str | None = None, apis: list[str] | None = None) -> list[str]:
    """N9.322: problemas del registro de términos (data/terminos.yaml): fuente activa sin términos, sin fecha `revisado` o con la
    revisión más vieja que `revision_max_dias`; servicio de enriquecido (`apis`) sin entrada propia (N9.416); y ficheros `no_publicar` que están en `site/` (la web generada)."""
    max_dias = int(terminos.get("revision_max_dias", 400))
    out, vistos = [], set()
    servicios = {u: {"web": u} for u in apis or []}
    for i, f in {**fuentes, **servicios}.items():
        if f.get("activa", f.get("activo")) is False:
            continue
        dom, t = terminos_de(f, terminos)
        if i in servicios and dom == "por_defecto":        # lo de «páginas de revistas» no vale para una API
            t = None
        if not t:
            out.append(f"{i}: sin términos en data/terminos.yaml")
            continue
        if dom in vistos:
            continue
        vistos.add(dom)
        try:
            dias = (hoy - dt.date.fromisoformat(str(t.get("revisado")))).days
        except ValueError:
            out.append(f"{dom}: falta la fecha `revisado` (AAAA-MM-DD)")
            continue
        if dias > max_dias:
            out.append(f"{dom}: términos revisados hace {dias} días (máximo {max_dias})")
    if raiz_site and os.path.isdir(raiz_site):
        prohibidos = {n for t in (terminos.get("dominios") or {}).values() for n in t.get("no_publicar") or []}
        for dp, _, ficheros in os.walk(raiz_site):
            out += [f"{os.path.join(dp, n)}: no debe publicarse (términos del servicio)" for n in ficheros if n in prohibidos]
    return out


@comprobacion
def terminos_fuentes(c):
    """N9.322: cada fuente activa tiene sus términos de uso revisados (data/terminos.yaml) y nada de lo que el servicio prohíbe
    publicar (p. ej. radar_deezer.json) está en la web generada."""
    p = ruta(c.rutas.get("terminos", "data/terminos.yaml"))
    if not os.path.exists(p):
        return R("fallo", None, "falta data/terminos.yaml")
    mal = terminos_pendientes(c.fuentes, cargar_yaml(p), c.hoy, ruta("site"), (c.config.get("peticiones") or {}).get("apis_documentadas"))
    n = sum(1 for f in c.fuentes.values() if f.get("activa", f.get("activo")) is not False)
    return R("fallo" if mal else "ok", n - len(mal), f"{n} fuentes activas; {len(mal)} con problemas de términos", mal)


@comprobacion
def fuente_con_aporte_unico(c):
    """Una fuente activa que en los últimos N días no aporta ningún disco que no tenga otra fuente es candidata a apagarse (D.5)."""
    dias = int(c.umb.get("aporte_unico_dias", 90))
    desde = (c.hoy - dt.timedelta(days=dias)).isoformat()
    total, unicos = Counter(), Counter()
    for d in c.discos:
        if d.get("fecha", "") < desde:
            continue
        ids = {x["id"] for x in d.get("fuentes", [])}
        for i in ids:
            total[i] += 1
            if len(ids) == 1:
                unicos[i] += 1
    if not total:
        return R("sin_datos")
    activas = [i for i, f in c.fuentes.items() if f.get("activa", True) and f.get("rol") != "lista_anual"]
    sin = [f"{i}: {total[i]} discos, 0 únicos" for i in activas if total[i] and not unicos[i]]
    return R("aviso" if sin else "ok", {i: [total[i], unicos[i]] for i in activas if total[i]},
             f"fuentes sin aporte único en los últimos {dias} días (discos con fecha desde {desde})", sin)


@comprobacion
def intervalo_y_crawl_delay(c):
    """El intervalo efectivo por web es ≥ el Crawl-delay conocido de su robots.txt (http.py lo lee y lo limita a `crawl_delay_maximo`)."""
    p = c.config["peticiones"]
    conocidos = p.get("crawl_delay_conocido") or {}
    tope = float(p.get("crawl_delay_maximo", 30))
    base = float(p.get("intervalo_por_defecto", 2))
    iv = p.get("intervalos") or {}
    mal = []
    for host, cd in conocidos.items():
        efectivo = max(float(iv.get(host, base)), min(float(cd), tope))
        if efectivo < float(cd):
            mal.append(f"{host}: intervalo efectivo {efectivo} s < Crawl-delay {cd} s (crawl_delay_maximo {tope})")
    return R("fallo" if mal else "ok", conocidos, "intervalo efectivo ≥ Crawl-delay de robots.txt", mal)


@comprobacion
def lectura_llega_al_inicio_de_ventana(c):
    """La fecha más antigua que aporta cada fuente de listados/reseñas no debe quedar por detrás del inicio de ventana
    sin explicación: si la lectura no llega hasta ahí, faltan discos del principio."""
    ventana = c.estado_fuentes.get("ventana") or []
    if not ventana or not c.discos:
        return R("sin_datos")
    margen = int(c.config.get("recogida", {}).get("margen_dias_ventana", 45))
    limite = (dt.date.fromisoformat(ventana[0]) + dt.timedelta(days=margen)).isoformat()
    # N9.543: una fuente de una sola página (calendarios, «lo último») no puede llegar más atrás: no es un fallo y tapaba las que sí se cortan.
    # Tampoco las que se leen por años enteros: acaban siempre en el último año pedido.
    pagina = {i: f for i, f in c.fuentes.items() if f.get("wp_rest") or (f.get("paginacion") or {}).get("plantilla")}
    minimas = {}
    for d in c.discos:
        for x in d.get("fuentes", []):
            f = x.get("fecha")
            if f and (x["id"] not in minimas or f < minimas[x["id"]]):
                minimas[x["id"]] = f
    cortas = lecturas_que_no_llegan(c.estado_fuentes.get("fuentes") or {}, pagina)
    cortas += sin_leer_bien(c.estado_fuentes, c.fuentes, int((c.config.get("recogida") or {}).get("dias_relectura_incremental", 21)))
    dichas = {x.split(":")[0] for x in cortas}
    for i, fe in pagina.items():
        if i in dichas or not fe.get("activa", True) or fe.get("rol") not in ("listado", "resena") or fe.get("lector") == "sonda":
            continue
        m = minimas.get(i)
        if m and m > limite:
            cortas.append(f"{i}: su fecha más antigua es {m}, inicio de ventana {ventana[0]}")
    return R("aviso" if cortas else "ok", len(cortas), f"fuentes cuya lectura no llega a {limite} (o a su inicio de lectura)", cortas)


def sin_leer_bien(estado: dict, fuentes: dict, dias: int) -> list[str]:
    """N9.675: fuentes en uso cuya última lectura buena es de hace más de `dias` (lo que se relee cada semana): cuando vuelvan se leerán desde ahí."""
    corte = (dt.date.fromisoformat(estado["fecha"][:10]) - dt.timedelta(days=dias)).isoformat() if estado.get("fecha") else ""
    return [f"{i}: su última lectura buena es del {b}" for i, e in (estado.get("fuentes") or {}).items()
            if (b := e.get("leida_bien")) and b < corte and i in fuentes and fuentes[i].get("activa", True) is not False]


def lecturas_que_no_llegan(estado_fuentes: dict, fuentes: dict) -> list[str]:
    """Fuentes con páginas cuya lectura terminó por `tope` o `error_http` sin alcanzar la fecha de inicio de lectura (F2-02): lo dice la
    propia lectura (recoger guarda `fin` y `fecha_min` por fuente en estado_fuentes.json)."""
    mal = []
    for i, e in estado_fuentes.items():
        if i not in fuentes or fuentes[i].get("activa", True) is False or e.get("estado") not in ("ok", None):
            continue
        fin, fmin, desde = e.get("fin"), e.get("fecha_min"), e.get("lectura_desde")
        if fin in ("tope", "error_http") and desde and not (fmin and fmin <= desde):
            mal.append(f"{i}: la lectura paró por «{fin}» con fecha más antigua {fmin or 'ninguna'}; debía llegar a {desde}")
    return mal


def fechas_amontonadas(discos: list, hoy: dt.date, minimo: int = 15, veces: float = 3) -> list[str]:
    """N9.589: un día por venir en el que una sola fuente pone ella sola `minimo` discos y `veces` más que en su siguiente día: casi siempre es una lista
    sin fecha (rumores, o los del año que viene) pegada al último día del calendario. El 23-dic: 47 el 28-may-2027 y 23 el 25-dic-2026."""
    por: dict = defaultdict(Counter)
    for d in discos:
        fs = d.get("fuentes") or []
        if len(fs) == 1 and not d.get("mbid") and (d.get("fecha") or "") > hoy.isoformat():
            por[fs[0]["id"]][d["fecha"]] += 1
    malas = []
    for i, c in por.items():
        (dia, n), *resto = c.most_common(2)
        if n >= minimo and n > veces * (resto[0][1] if resto else 0):
            malas.append(f"{i}: {n} discos que solo dice ella, todos el {dia}: mirar si es una lista sin fecha")
    return malas


def meses_perdidos(por_mes: dict, hoy: dt.date, minimo: float = 8, fraccion: float = 0.25) -> list[str]:
    """N9.582: meses ya pasados con menos de `fraccion` de la mediana de la fuente, entre su primer y su último mes con discos. Diciembre no
    cuenta (apenas salen discos: baja en todas). Pause & Play no daba marzo, abril, junio, julio ni septiembre porque su dirección no se escribe «mar»."""
    con = sorted(m for m, n in por_mes.items() if n and "" < m < hoy.isoformat()[:7])
    if not con:
        return []
    todos = [f"{a}-{m:02d}" for a in range(int(con[0][:4]), int(con[-1][:4]) + 1) for m in range(1, 12) if con[0] <= f"{a}-{m:02d}" <= con[-1]]
    mediana = _mediana([por_mes.get(m, 0) for m in todos]) or 0
    return [m for m in todos if mediana >= minimo and por_mes.get(m, 0) < fraccion * mediana]


def fuentes_sin_frescura(discos: list, fuentes: dict, hoy: dt.date, minimo_dias: int = 30, factor: float = 3.0,
                         fallo_dias: int = 180) -> tuple[list[str], list[str]]:
    """F1-36 / F2-30: por fuente activa, la fecha de su último item frente a su cadencia (mediana de los huecos entre fechas
    distintas). Aviso si lleva más de `max(minimo_dias, factor × mediana)` sin nada (o `frescura_dias` de la propia fuente);
    fallo si lleva además más de `fallo_dias`: una fuente parada tanto tiempo está obsoleta (holler: 13 meses) y se apaga."""
    fechas, meses = defaultdict(set), defaultdict(lambda: defaultdict(int))
    for d in discos:
        for x in d.get("fuentes", []):
            meses[x["id"]][(d.get("fecha") or "")[:7]] += 1
            f = x.get("fecha") or d.get("fecha")          # N9.582: un listado de lanzamientos no trae fecha propia: vale la del disco (Pause & Play llevaba 6 semanas parada sin aviso)
            if f and f <= hoy.isoformat():            # los calendarios de próximos traen fechas futuras: no son «frescura»
                fechas[x["id"]].add(f)
    avisos, fallos = fechas_amontonadas(discos, hoy), []
    for i, fe in fuentes.items():
        if fe.get("activa", True) is False or fe.get("rol") not in ("listado", "resena", "noticia", "sello") or fe.get("lector") == "sonda":
            continue
        fs = sorted(dt.date.fromisoformat(f) for f in fechas.get(i, ()))
        if len(fs) < 4:
            continue
        desde = ((fe.get("paginacion") or {}).get("anios") or {}).get("desde")      # un calendario que se lee desde 2026: los tres discos de 2025 que se le cruzan no son «meses de alrededor»
        vacios = meses_perdidos({m: n for m, n in meses[i].items() if not isinstance(desde, int) or m >= str(desde)}, hoy)
        if vacios:
            avisos.append(f"{i}: casi nada en {', '.join(vacios)}, y sí en los meses de alrededor")
        mediana = _mediana([(b - a).days for a, b in zip(fs, fs[1:])]) or 1
        umbral = float(fe.get("frescura_dias") or max(minimo_dias, factor * mediana))
        parada = (hoy - fs[-1]).days
        if parada > umbral:
            msg = f"{i}: último item {fs[-1]} ({parada} días; su cadencia es de {mediana:.0f} días y el umbral {umbral:.0f})"
            # mirada a mano hace poco y está viva (`frescura_revisada: {fecha, dice}`): solo aviso. Vale los mismos días que el fallo; después vuelve a rojo
            rev = fe.get("frescura_revisada") or {}
            vale = bool(rev) and (hoy - dt.date.fromisoformat(str(rev["fecha"]))).days <= fallo_dias
            (fallos if parada > max(umbral, fallo_dias) and not vale else avisos).append(msg + (f"; mirada el {rev['fecha']}: {rev['dice']}" if vale else ""))
    return avisos, fallos


@comprobacion
def frescura_fuente(c):
    """F1-36 / F2-30: alarma de frescura por fuente (ver `fuentes_sin_frescura`)."""
    if not c.discos:
        return R("sin_datos")
    u = c.umb.get("frescura_fuente") or {}
    avisos, fallos = fuentes_sin_frescura(c.discos, c.fuentes, c.hoy, int(u.get("minimo_dias", 30)), float(u.get("factor", 3)),
                                          int(u.get("fallo_dias", 180)))
    return R("fallo" if fallos else "aviso" if avisos else "ok", len(avisos) + len(fallos),
             "fuentes activas que llevan mucho más de su cadencia sin aportar nada (fallo: obsoletas, más de 180 días)", fallos + avisos)


def caidas_de_items(estado_fuentes: dict, fuentes: dict, fraccion: float = 0.5, minimo_media: float = 10) -> list[str]:
    """F1-43 / F3-04: fuentes cuya última lectura da menos de `fraccion` de su media anterior (mismo modo: completa/incremental)
    o que `recoger` ya marcó con `aviso_caida`. `historial_items` = [[modo, items], …]; el último es el de esta carga."""
    mal = []
    for i, e in estado_fuentes.items():
        if (fuentes.get(i) or {}).get("activa", True) is False:
            continue
        fr = float((fuentes.get(i) or {}).get("caida_fraccion", fraccion))
        h = [x for x in (e.get("historial_items") or []) if isinstance(x, (list, tuple)) and len(x) == 2]
        if e.get("aviso_caida"):
            mal.append(f"{i}: {e['aviso_caida']}")
        elif len(h) >= 2:
            modo, ahora = h[-1]
            previas = [int(n) for m, n in h[:-1] if m == modo]
            if previas and sum(previas) / len(previas) >= minimo_media and int(ahora) < fr * sum(previas) / len(previas):
                mal.append(f"{i}: {ahora} items frente a una media de {sum(previas) / len(previas):.0f} en las lecturas anteriores ({modo})")
    return mal


@comprobacion
def caida_de_items(c):
    """F1-43 / F3-04: aviso si una fuente da muchos menos items que en sus cargas anteriores (¿caída o cambio de formato?)."""
    est = c.estado_fuentes.get("fuentes") or {}
    if not est:
        return R("sin_datos")
    u = c.umb.get("caida_de_items") or {}
    mal = caidas_de_items(est, c.fuentes, float(u.get("fraccion", 0.5)), float(u.get("minimo_media", 10)))
    return R("aviso" if mal else "ok", len(mal), "fuentes que dan menos de la mitad de su media de items", mal)


@comprobacion
def lo_leido_deja_rastro(c):
    """N9.679: todo lo que lee la recogida acaba en la web, entre los candidatos o descartado con su motivo (lo cuenta `recoger` en `estado_fuentes.json`, `rastro`)."""
    r = c.estado_fuentes.get("rastro")
    if not r:
        return R("sin_datos", None, "estado_fuentes.json todavía no trae `rastro` (la próxima carga lo guarda)")
    perdidos, faltaban = int(r.get("total") or 0), int(r.get("faltaban_al_empezar") or 0)
    ejemplos = ([f"{faltaban} candidatos de la carga anterior no estaban al empezar esta"] if faltaban else []) + list(r.get("ejemplos") or [])
    return R("fallo" if ejemplos or perdidos else "ok", perdidos + faltaban, "lanzamientos leídos que no están ni en la web, ni entre los candidatos, ni descartados", ejemplos)


def fuentes_sin_aportacion(estado_fuentes: dict, fuentes: dict) -> list[str]:
    """N9.103-1.6: fuentes activas que `recoger` marcó con `aviso_aportacion` (varias cargas seguidas sin aportar disco, reseña ni
    mención). Solo se propone apagarlas o corregirlas (`activa: false` lo decide una persona); aquí no se apaga nada."""
    return [f"{i}: {e['aviso_aportacion']}" for i, e in estado_fuentes.items()
            if e.get("aviso_aportacion") and (fuentes.get(i) or {}).get("activa", True) is not False]


@comprobacion
def fuente_sin_aportacion(c):
    """N9.103-1.6: aviso si una fuente lleva `recogida.aportacion.cargas_con_cero` cargas sin aportar nada (lo calcula `recoger` en
    `estado_fuentes.json`: `aporta`, `historial_aporta`, `aviso_aportacion`). Sin dato (⚪) mientras ninguna fuente traiga `aporta`."""
    est = c.estado_fuentes.get("fuentes") or {}
    if not any("aporta" in e for e in est.values()):
        return R("sin_datos", None, "estado_fuentes.json todavía no trae `aporta` por fuente (la próxima carga lo guarda)")
    mal = fuentes_sin_aportacion(est, c.fuentes)
    return R("aviso" if mal else "ok", len(mal), "fuentes activas sin aportar nada en varias cargas seguidas", mal)


def metricas_sin_por_fuente(metricas: dict | None, fuentes: dict) -> tuple[str, str, list[str]]:
    """N9.103-1.1: (estado, detalle, ejemplos) de la última ejecución de data/metricas_carga.json: debe traer `por_fuente` con una
    entrada por cada fuente activa leída. Una carga que no lo guarda es un fallo (se perdería qué fuente gasta qué)."""
    ejec = [e for e in (metricas or {}).get("ejecuciones") or [] if "recoger" in (e.get("fases") or {"recoger": 1})]      # sin leer fuentes no hay nada que repartir
    if not ejec:
        return "sin_datos", "todavía no hay ninguna ejecución en metricas_carga.json", []
    ult = ejec[-1]
    por = ult.get("por_fuente")
    if not por:
        return "fallo", f"la ejecución {ult.get('inicio')} no trae `por_fuente` (peticiones y aportación por fuente)", []
    faltan = sorted(i for i, f in fuentes.items() if f.get("activa", True) is not False and i not in por)
    if faltan:
        return "aviso", f"{len(faltan)} fuentes activas sin entrada en `por_fuente` de la última ejecución", faltan
    return "ok", f"{len(por)} fuentes medidas en la última ejecución", []


@comprobacion
def metricas_por_fuente_guardadas(c):
    """N9.103-1.1: `metricas_carga.json` guarda por fuente sus peticiones y su aportación en cada carga."""
    estado, detalle, ej = metricas_sin_por_fuente(_leer("data/metricas_carga.json", None), c.fuentes)
    return R(estado, len(ej), detalle, ej)


def aciertos_bajos(estado_fuentes: dict, fuentes: dict, minimo: float = 0.10, entradas_minimas: int = 10) -> list[str]:
    """F2-22: fuentes de feed o de páginas donde casi ninguna entrada leída se convierte en item (quietus 1 de 32, dyingscene 0 de 10,
    blabbermouth 0 de 30). Necesita `leidas` por fuente en estado_fuentes.json (`ResultadoFuente.leidas`). `acierto_minimo` de la
    fuente cambia el umbral (0 = esta fuente es así por diseño: noticias con pocos anuncios de discos)."""
    mal = []
    for i, e in estado_fuentes.items():
        fe = fuentes.get(i) or {}
        if fe.get("activa", True) is False or fe.get("rol") in ("lista_anual", "listado") or fe.get("lector") in ("sonda",):
            continue
        leidas = e.get("leidas")
        if not leidas or leidas < entradas_minimas:
            continue
        piso = float(fe.get("acierto_minimo", minimo))
        acierto = (e.get("items") or 0) / leidas
        if acierto <= piso:
            mal.append(f"{i}: {e.get('items', 0)} items de {leidas} entradas leídas ({acierto:.0%}; mínimo {piso:.0%})")
    return mal


@comprobacion
def acierto_por_fuente(c):
    """F2-22: contador de acierto (items / entradas leídas) por fuente y alarma si es casi nulo."""
    est = c.estado_fuentes.get("fuentes") or {}
    con = [e for e in est.values() if e.get("leidas")]
    if not con:
        return R("sin_datos", None, "estado_fuentes.json todavía no trae `leidas` por fuente (la próxima carga lo guarda)")
    u = c.umb.get("acierto_por_fuente") or {}
    mal = aciertos_bajos(est, c.fuentes, float(u.get("minimo", 0.10)), int(u.get("entradas_minimas", 10)))
    return R("aviso" if mal else "ok", len(mal), "fuentes con acierto casi nulo (items / entradas leídas)", mal)


@comprobacion
def estado_sin_novedades_o_aviso(c):
    """F1-28 / F1-37: fuentes cuya última lectura quedó en `aviso` (falta un marcador de recorte) o `sin_novedades` (leyó entradas y
    ninguna encajó con los patrones: formato cambiado o fuente sin anuncios), con el detalle."""
    est = c.estado_fuentes.get("fuentes") or {}
    if not est:
        return R("sin_datos")
    mal = [f"{k}: {v.get('estado')} {str(v.get('detalle', ''))[:90]}" for k, v in est.items()
           if v.get("estado") in ("aviso", "sin_novedades") and (c.fuentes.get(k) or {}).get("activa", True) is not False]
    return R("aviso" if mal else "ok", len(mal), "fuentes en estado «aviso» o «sin_novedades»", mal)


def sin_url_del_anio(fuentes: dict, hoy: dt.date) -> list[str]:
    """F1-27: fuentes con direcciones del año escritas a mano (`anio_escrito`) que no tienen ninguna del año en curso."""
    mal = []
    for i, f in fuentes.items():
        if f.get("activa", True) is False or not f.get("anio_escrito"):
            continue
        urls = " ".join(f.get("urls") or [])
        if str(hoy.year) not in urls:
            mal.append(f"{i}: ninguna dirección de {hoy.year} en `urls` (añadir la del año nuevo; su nombre no sigue un patrón)")
    return mal


@comprobacion
def url_del_anio_en_curso(c):
    """F1-27: ninguna fuente de artículos «del año» se queda sin la dirección del año en curso (scm_radar en enero)."""
    mal = sin_url_del_anio(c.fuentes, c.hoy)
    return R("aviso" if mal else "ok", len(mal), "fuentes de artículos anuales sin la dirección del año en curso", mal)


@comprobacion
def robots_por_fuente(c):
    """F2-29 / F1-47: ninguna fuente activa queda en `prohibida` por su robots.txt, y las apagadas por robots llevan la fecha de su última
    revisión (`revision_robots`, trimestral: F1-48). Si estado_fuentes trae `robots` por web (hash, fecha, crawl-delay) se enseña."""
    est = c.estado_fuentes.get("fuentes") or {}
    prohibidas = [f"{k}: {v.get('detalle', '')[:90]}" for k, v in est.items()
                  if v.get("estado") == "prohibida" and (c.fuentes.get(k) or {}).get("activa", True) is not False]
    if prohibidas:
        return R("fallo", len(prohibidas), "fuentes activas cuya URL el robots.txt no permite (apagarlas con nota)", prohibidas)
    limite = (c.hoy - dt.timedelta(days=int(c.umb.get("revision_robots_dias", 92)))).isoformat()
    sin_revisar = []
    for i, f in c.fuentes.items():
        if f.get("activa", True) is False and f.get("apagada_por") == "robots":
            r = str(f.get("revision_robots") or "")
            if r < limite:
                sin_revisar.append(f"{i}: apagada por robots.txt, última revisión {r or 'nunca'}")
    robots = c.estado_fuentes.get("robots") or {}
    ahora_permiten = [f"{h}: su robots.txt ya permite leer" for h, v in robots.items()
                      if v.get("apagada_por_robots") and v.get("estado") == 200 and not v.get("veta")]
    if ahora_permiten:
        return R("fallo", len(ahora_permiten), "fuentes apagadas por robots.txt que ahora lo permiten (revisar y volver a encender)", ahora_permiten)
    return R("aviso" if sin_revisar else "ok", len(robots), "webs con robots.txt registrado en la última carga; apagadas por robots revisadas cada trimestre", sin_revisar)


@comprobacion
def bloqueos_respetados(c):
    """R18: la detección de bloqueos (captcha, 403) tiene sus textos y las fuentes que se ven bloqueadas o prohibidas salen como
    aviso con su motivo (se dejan de leer; no se intenta saltar el bloqueo)."""
    est = c.estado_fuentes.get("fuentes") or {}
    bloq = [f"{v.get('nombre', k)}: {v.get('detalle', '')[:80]}" for k, v in est.items() if v.get("estado") in ("bloqueada", "prohibida")]
    textos = (c.config.get("bloqueo") or {}).get("textos") or []
    if not textos:
        return R("fallo", len(bloq), "no hay textos de detección de bloqueos en data/config.yaml → bloqueo.textos", bloq)
    return R("aviso" if bloq else "ok", len(bloq), "fuentes bloqueadas o prohibidas ahora mismo (se dejan de leer)", bloq)


@comprobacion
def configuracion_valida(c):
    malas = []
    for f in c.fuentes.values():
        falta = {"id", "nombre", "lector", "familia"} - set(f)
        if falta or f.get("familia") not in set(c.tax_datos["familias"]) | {"todas", "ninguna"}:
            malas.append(f"{f.get('id')}: falta {falta or ''} familia {f.get('familia')}")
    return R("fallo" if malas else "ok", len(c.fuentes), "fuentes configuradas", malas)


@comprobacion
def fuente_wikipedia(c):
    e = (c.estado_fuentes.get("fuentes") or {}).get("wikipedia", {})
    return R("ok" if e.get("estado") == "ok" else "fallo", e.get("items"), e.get("detalle", ""))


@comprobacion
def criticas_de_wikipedia(c):
    """N9.673: ¿lee algo la fase de críticas? Si Wikipedia cambia o frena, la fase sigue con lo guardado y no se notaba: día de la última lectura y parte de los artículos con críticas."""
    u, p = c.umb.get("criticas_de_wikipedia") or {}, ruta(c.rutas.get("cache_criticas_wikipedia", "data/cache/criticas_wikipedia.json"))
    cache = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    if not cache:
        return R("sin_datos", detalle="aún no se ha leído ningún artículo")
    ultima, con = max(e.get("fecha") or "" for e in cache.values()), round(100 * sum(bool(e.get("criticas")) for e in cache.values()) / len(cache), 1)
    dias = (c.hoy - dt.date.fromisoformat(ultima)).days
    mal = dias > int(u.get("max_dias", 14)) or con < float(u.get("con_criticas_min_pct", 40))
    return R("fallo" if mal else "ok", con, f"{len(cache)} artículos, {con} % con críticas; el último, leído hace {dias} días")


@comprobacion
def radares_activos(c):
    est = c.estado_fuentes.get("fuentes") or {}
    r = {k: est.get(k, {}).get("estado") for k in ("radar_musicbrainz", "radar_deezer")}
    return R("ok" if all(v == "ok" for v in r.values()) else "fallo", r)


@comprobacion
def listas_anuales(c):
    p = ruta(c.rutas.get("listas_anuales", "data/listas_anuales.json"))
    if not os.path.exists(p):
        return R("fallo", detalle="no hay listas anuales")
    listas = leer_listas(p)
    desde, minimo = int(c.umb.get("listas_anuales_desde", 2019)), int(c.umb.get("listas_anuales_min", 20))
    pocas = [f"{a}: {len(listas.get(str(a), {}))}" for a in range(desde, c.hoy.year) if len(listas.get(str(a), {})) < minimo]
    return R("fallo" if pocas else "ok", {a: len(v) for a, v in listas.items()}, f"discos en listas de fin de año por año (mínimo {minimo})", pocas)


@comprobacion
def discos_de_las_listas(c):
    """N9.665 (mensaje 597): cada disco de una lista de lo mejor del año, desde el primer año de la web, está en ella o apartado por una regla (EP, reedición…)."""
    from ..web.listas import DeLaWeb
    u = c.umb.get("discos_de_las_listas") or {}
    listas = leer_listas(ruta(c.rutas.get("listas_anuales", "data/listas_anuales.json")))
    if not listas or not c.discos or not u:
        return R("sin_datos")
    en_web, apartados, valido = DeLaWeb(c.discos), DeLaWeb(c.descartados), re.compile(u["motivos_validos"])
    total, con_regla, faltan = 0, Counter(), []
    for anio in sorted(a for a in listas if int(a) >= int(u["desde"])):
        for e in listas[anio].values():
            total += 1
            if en_web(e["artista"], e["titulo"], anio):
                continue
            motivo = (apartados(e["artista"], e["titulo"], anio) or {}).get("motivo") or "sin rastro"
            if m := valido.search(motivo):
                con_regla[m.group(0).lower()] += 1
            else:
                faltan.append(f"{anio} · {e['artista']} – {e['titulo']}: {motivo}")
    if not total:
        return R("sin_datos")
    pct = round(100 * len(faltan) / total, 1)
    return R("fallo" if pct > float(u["max_pct"]) else "ok", len(faltan), f"de {total} discos de las listas, {total - len(faltan) - sum(con_regla.values())} están en la web, {sum(con_regla.values())} "
             f"apartados por una regla ({', '.join(f'{k}: {n}' for k, n in con_regla.most_common(6))}) y {len(faltan)} faltan ({pct} %, tope {u['max_pct']} %)", faltan)


@comprobacion
def anios_por_plantilla(c):
    """Cargar otro año debe ser cambiar un número: ninguna fuente con un año escrito a mano en sus direcciones."""
    con_anio = [(f, u) for f in c.fuentes.values() if f.get("activa", True) for u in f.get("urls", [])
                if re.search(r"(?<!\d)20\d\d(?!\d)", u) and "{anio}" not in u]
    malas = [f"{f['id']}: {u}" for f, u in con_anio if not f.get("anio_escrito") and not f.get("buscar")]      # con `buscar`, la de cada año nuevo se encuentra sola
    # excepciones con motivo (anio_escrito): artículos cuyo nombre no sigue un patrón; para otro año se añaden a mano
    conocidas = sorted({f"{f['id']}: {f['anio_escrito']}" for f, u in con_anio if f.get("anio_escrito")})
    if malas:
        return R("fallo", len(malas), "direcciones con el año escrito a mano", malas)
    # P1 pide "solo configuración": las excepciones se resuelven añadiendo su dirección en data/fuentes.yaml
    return R("ok", len(conocidas),
             "fuentes por año con plantilla; excepciones con motivo (para otro año se añade su dirección en data/fuentes.yaml)",
             conocidas)


CAMPOS = {"portada": lambda d: d.get("portada") or (d.get("deezer") or {}).get("portada"),
          "fecha_exacta": lambda d: d.get("fecha_exacta"), "sello": lambda d: d.get("sello"),
          "pistas": lambda d: d.get("pistas"), "subgenero": lambda d: d.get("subgeneros"),
          "enlace_escucha": lambda d: any(k in (d.get("enlaces") or {}) for k in ("deezer", "bandcamp", "apple", "spotify", "qobuz"))
          or (d.get("deezer") or {}).get("url")}


@comprobacion
def descubrimiento_referencias(c):
    """¿Perdemos discos? Frente a referencias independientes (scraper/referencias.py): de los discos de
    nuestros géneros que tiene la referencia, cuántos no tenemos."""
    ref = _leer("data/referencias.json", {}) or {}
    if not ref.get("referencias"):
        return R("sin_datos", detalle="sin lectura de referencias (python -m scraper.referencias)")
    tope = float(c.umb.get("perdidos_max_pct", 10))
    peor, detalle, ejemplos = "ok", [], []
    for rid, r in ref["referencias"].items():
        cnt = Counter(i["resultado"] for i in r["items"])
        base = cnt["en_web"] + cnt["perdido"]
        pct = round(100 * cnt["perdido"] / base, 1) if base else None
        detalle.append(f"{r['nombre']}: {r['estado']}, {len(r['items'])} discos · en la web {cnt['en_web']} · perdidos {cnt['perdido']} "
                       f"({pct} %) · descartados con motivo {cnt['descartado']} · no son novedad {cnt['no_es_nuevo']} · "
                       f"de otros géneros {cnt['fuera_de_genero']} · sin poder saber su género {cnt['sin_genero']}")
        ejemplos += [f"perdido: {i['artista']} – {i['titulo']} ({', '.join(i.get('generos', [])[:3])})" for i in r["items"] if i["resultado"] == "perdido"]
        ejemplos += [f"sin género: {i['artista']} – {i['titulo']}" for i in r["items"] if i["resultado"] == "sin_genero"]
        if r["estado"] != "ok" or pct is None:
            peor = "aviso" if peor == "ok" else peor
        elif pct > tope:
            peor = "fallo"
    return R(peor, None, " | ".join(detalle) + f" (máximo {tope} % perdidos)", ejemplos)
