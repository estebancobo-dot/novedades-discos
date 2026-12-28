"""Recogida completa:  python -m scraper.recoger [--incremental] [--fusionar] [--refrescar]
                                                [--sin-bandcamp] [--sin-mb] [--solo=ID,ID]

--refrescar: no reutiliza las lecturas guardadas de las fuentes (data/cache/lecturas/).

1. Lee todas las fuentes activas de data/fuentes.yaml.
2. Junta los discos repetidos (artista + título normalizados).
3. Completa datos con MusicBrainz y, si hay enlace, con la página de Bandcamp.
4. Aplica las reglas de data/config.yaml (ventana de fechas, EP, idioma, reediciones).
5. Escribe data/discos.json, data/descartados.json y data/estado_fuentes.json.
La clasificación por subgénero se hace después (scraper.clasificar)."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from collections import defaultdict
from urllib.parse import urlparse

from . import datos_io
from .punto_control import volcar_unidades
from .bandcamp import Bandcamp
from .clasificar import Taxonomia, cargar_mapeo
from .config import RAIZ, cargar_config, cargar_fuentes, cargar_yaml, desde_anio, ruta
from .fusion import dia_de_la_lista
from .http import Navegador
from .lectores import Item, ResultadoFuente, leer_fuente
from .musicbrainz import MusicBrainz, alarma_repetidas
from .pipeline import identidad_ejecucion
from .util import clave, de_una_lista, fraccion_no_latina, normalizar, restar_meses
from .detalles_mb import Detalles
from .recogida.disco import (
    _anadir_fuente, _args_bandcamp, _bc_seguro, _descartado, _disco, _fecha_mb, _fin_periodo, _fusionar, _mixta, artista_desde_etiquetas, caducados,
    fusionar_descartados, mbid_rg_de, orden_emparejado, sencillo_previo, separar_conocidos, sin_rastro,
    completar_con_la_copia, fechas_de_la_copia,
)
from .recogida.lecturas import (
    _escribir, _huella, _iso, aportacion_por_fuente, bloqueadas_nuevas, caidas_para_parcial, cargar_lectura, cuenta_en_historial, evaluar_aportacion,
    evaluar_caida, guardar_lectura, leer_desde, leida_bien, lo_mas_nuevo, log, sellos_de_lo_leido, semanas_cortas, ventana_huella,
)
from .recogida.menciones import emparejar_mencion, indexar_discos
from .recogida.disco import _slug, claves_candidato, claves_item, huella_contrato  # noqa: F401  (las usan otros módulos y las pruebas desde aquí)


NUMEROS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                       "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}


def robots_de(nav, web: str | None) -> dict | None:
    """N9.102-1b: lo que dijo el robots.txt de la web de la fuente en esta carga (None si no se pidió: lectura guardada, API documentada)."""
    host = (urlparse(web).hostname or "") if web else ""
    host = host[4:] if host.startswith("www.") else host
    info = (getattr(nav, "robots_info", None) or {}).get(host)
    return dict(info) if info else None


def main():
    """Recogida en 6 fases sobre un contexto común (N9.103-1.3): preparar, leer, agrupar, enriquecer, reglas, menciones y escribir.
    La lógica es la de siempre; tests/test_recoger_equivalencia.py fija qué sale."""
    c = SimpleNamespace()
    fase_preparar(c)
    for fase in (fase_leer, fase_agrupar, fase_enriquecer, fase_reglas, fase_menciones):
        fase(c)
    return fase_escribir(c)


def fase_preparar(c):
    """Fase 0: argumentos, configuración, ventana de fechas y reglas ya compiladas."""
    args = sys.argv[1:]
    config = cargar_config()
    reglas = config["reglas"]
    fuentes = cargar_fuentes(config)
    datos_io.preparar(config, "recoger")          # N9.102-P4: contrato de la fase (almacén al día con los JSON; recoger no exige nada)
    solo = next((a.split("=", 1)[1].split(",") for a in args if a.startswith("--solo=")), None)
    if solo:
        fuentes = [f for f in fuentes if f["id"] in solo]
    hoy = dt.date.today()
    desde = restar_meses(hoy, config["ventana"]["meses_atras"])
    anios = [int(a) for a in (config["ventana"].get("anios_completos") or [])]
    if anios:                       # años enteros además de los últimos N meses
        desde = min(desde, dt.date(min(anios), 1, 1))
    hasta = restar_meses(hoy, -config["ventana"]["meses_adelante"])
    fechas = next((a.split("=", 1)[1] for a in args if a.startswith("--fechas=")), None)
    c.ventana_desde = desde
    if fechas:                      # un caso concreto: «2025-12-01:2025-12-31» (un mes), «2026-01-01:2026-12-31» (un año)…
        desde, hasta_pedida = (dt.date.fromisoformat(x) for x in fechas.split(":"))
        hasta = max(hasta_pedida, hasta)     # 8-dic: con «…:2026-12-08» se perdieron los 198 discos próximos; el tramo es lo que se LEE, no lo que se descarta
        if fuentes and desde.year < int(fuentes[0].get("_anio_ventana") or desde.year):      # N9.658: un año anterior a la ventana también cambia las direcciones por año
            desde_anio(fuentes, desde.year)
    # 23-dic: desde dónde se CONSERVA lo de cargas anteriores. `--fechas` solo cambia lo que se lee: con la misma fecha para todo, releer noviembre borraba lo de antes
    c.ventana_desde = min(c.ventana_desde, desde)
    margen = dt.timedelta(days=int(reglas.get("margen_dias", 14)))
    hay_candidatos = datos_io.existe(config, "candidato")
    pide_incremental = "--incremental" in args
    # N9.300: una incremental sin candidatos previos NO se degrada en silencio a completa (relee toda la ventana y no fusiona):
    # falla con un aviso claro. La primera carga (sin candidatos y sin --incremental) sigue funcionando.
    if pide_incremental and not hay_candidatos and (config.get("recogida") or {}).get("incremental_exige_candidatos", True):
        raise SystemExit("recoger --incremental: no hay candidatos previos (data/candidatos/*.jsonl ni almacén). No se sigue en modo "
                         "completa a escondidas: lanza la carga completa (sin --incremental) o restaura la rama `datos`.")
    incremental = pide_incremental and hay_candidatos
    # --fusionar: lee toda la ventana (no solo las últimas semanas) pero conserva lo recogido antes;
    # útil con --solo para añadir fuentes nuevas sin rehacer la recogida completa.
    fusionar = incremental or ("--fusionar" in args and hay_candidatos)
    rec = config.get("recogida") or {}
    # 27-dic: con `--fechas` se lee ese tramo también en la incremental; se quedaba en las tres semanas de siempre sin decir nada
    lectura_desde = hoy - dt.timedelta(days=int(rec.get("dias_relectura_incremental", 21))) if incremental and not fechas else desde - margen
    log(f"Modo de lectura: {'incremental' if incremental else 'completa'} (pedido: {'incremental' if pide_incremental else 'completa'}; candidatos previos: {'sí' if hay_candidatos else 'no'}); se lee desde {lectura_desde.isoformat()}")
    c.huella_ventana = ventana_huella(config, args, incremental)
    nav = Navegador(config, RAIZ)
    por_id = {f["id"]: f for f in fuentes}

    rx_ep = re.compile(reglas["ep"])
    rx_ep_desc = re.compile(reglas.get("ep_en_descripcion") or reglas["ep"])
    corta = int(reglas.get("largo_nota_corta", 30))
    rx_reed = re.compile(reglas["reedicion"])
    rx_reed_desc = re.compile(reglas.get("reedicion_en_descripcion") or reglas["reedicion"])
    rx_homo = re.compile(reglas["titulo_homonimo"])
    rx_no_disco = re.compile(reglas["no_es_disco"]) if reglas.get("no_es_disco") else None
    rx_generico = re.compile(reglas["artista_generico"]) if reglas.get("artista_generico") else None
    rx_resto = re.compile(reglas["artista_resto_titular"]) if reglas.get("artista_resto_titular") else None
    rx_pistas = re.compile(reglas["pistas_en_texto"])
    c.args, c.config, c.corta, c.desde, c.fuentes, c.fusionar, c.hasta, c.hoy, c.incremental, c.lectura_desde, c.margen, c.nav, c.por_id, c.rec, c.reglas, c.rx_ep, c.rx_ep_desc, c.rx_generico, c.rx_homo, c.rx_no_disco, c.rx_pistas, c.rx_reed, c.rx_reed_desc, c.rx_resto, c.solo = args, config, corta, desde, fuentes, fusionar, hasta, hoy, incremental, lectura_desde, margen, nav, por_id, rec, reglas, rx_ep, rx_ep_desc, rx_generico, rx_homo, rx_no_disco, rx_pistas, rx_reed, rx_reed_desc, rx_resto, solo


def fase_leer(c):
    """Fase 1: lee cada fuente (con su lectura guardada o de la red), reintenta las que vuelven vacías y apunta su estado."""
    args, config, fuentes, hasta, hoy, incremental, lectura_desde, nav, rec = c.args, c.config, c.fuentes, c.hasta, c.hoy, c.incremental, c.lectura_desde, c.nav, c.rec
    # ------------------------------------------------------------ 1. leer
    estado = {"fecha": hoy.isoformat(), "ventana": [c.ventana_desde.isoformat(), hasta.isoformat()], "fuentes": {},
              "ejecucion": identidad_ejecucion("incremental" if incremental else "completa")}      # N9.102-1d: para comparar cargas
    items: list[Item] = []
    carpeta_lecturas = ruta(config["rutas"].get("cache_lecturas", "data/cache/lecturas"))
    horas_lectura = 0 if "--refrescar" in args else float(rec.get("horas_validez_lecturas", 30))
    con_nota: dict[str, set] = defaultdict(set)      # N9.81-F1-44: direcciones de reseñas con la nota ya guardada
    da_frase = {f["id"] for f in fuentes if "extra" in ((f.get("detalle") or {}).get("campos") or {})}      # N9.588: su ficha da también la frase
    for d in datos_io.leer(config, "disco", []) or []:
        for r in d.get("resenas") or []:
            if r.get("nota") and r.get("url") and (r.get("frase") or r["fuente"] not in da_frase):
                con_nota[r["fuente"]].add(r["url"])
    con_sus_notas = lambda f: {**f, "con_nota": con_nota.get(f["id"]) or ()} if f.get("detalle") else f
    p_estado_prev = ruta(config["rutas"]["estado_fuentes"])
    previo = (json.load(open(p_estado_prev, encoding="utf-8")).get("fuentes", {}) if os.path.exists(p_estado_prev) else {})
    # N9.675: en la incremental, cada fuente desde su última lectura buena; sin estado anterior (o en la completa), todas desde el mismo día
    margen = int(config.get("reglas", {}).get("margen_dias", 14))
    desde_f = {f["id"]: leer_desde(previo.get(f["id"]), lectura_desde, c.desde - c.margen, margen) if incremental and previo and not any(a.startswith("--fechas=") for a in args) else lectura_desde for f in fuentes}
    huella_f = {f["id"]: _huella(f, c.huella_ventana) for f in fuentes}
    for i, d in desde_f.items():
        if d < lectura_desde:
            log(f"  {i}: se lee desde {d.isoformat()}, donde se quedó su última lectura buena")
    leidas_f: list[int] = []                # N9.317: fuentes ya leídas (append es atómico entre hilos)
    def leer_una(f):
        huella = huella_f[f["id"]]
        res = cargar_lectura(carpeta_lecturas, f["id"], huella, 0 if f.get("releer_siempre") else horas_lectura, float(rec.get("horas_validez_avisos", 6)), desde_f[f["id"]])
        if res is not None:
            res.detalle = (res.detalle + " (lectura guardada)").strip()
        else:
            try:
                res = leer_fuente(nav, con_sus_notas(f), hoy, desde_f[f["id"]])
            except Exception as e:          # un fallo inesperado en una fuente no tumba la recogida
                res = ResultadoFuente(f["id"], "error", f"{type(e).__name__}: {str(e)[:200]}")
            guardar_lectura(carpeta_lecturas, res, huella, desde_f[f["id"]])
        log(f"  leída {f['id']}: {res.estado} · {len(res.items)} items")
        leidas_f.append(1)
        volcar_unidades(len(leidas_f), len(fuentes), "fuentes", forzar=len(leidas_f) >= len(fuentes))
        return f, res

    # Varias fuentes a la vez: son webs distintas y cada web conserva su propio ritmo (candado por web).
    hilos_fuentes = max(1, int(config["peticiones"].get("hilos_fuentes", 1)))
    with ThreadPoolExecutor(max_workers=hilos_fuentes) as ex_fuentes:
        lecturas = list(ex_fuentes.map(leer_una, fuentes))
    # Una fuente que vuelve vacía o con error cuando en la recogida anterior sí tenía discos suele ser
    # un fallo pasajero (una página que no respondió): se reintenta una vez, sin caché.
    for i, (f, res) in enumerate(lecturas):
        if res.estado in ("vacia", "error") and (previo.get(f["id"]) or {}).get("items", 0) > 0:
            log(f"  reintento de {f['id']} ({res.estado}; antes tenía {previo[f['id']]['items']} items)")
            try:
                nuevo = leer_fuente(nav, con_sus_notas(f), hoy, desde_f[f["id"]])
            except Exception as e:
                nuevo = ResultadoFuente(f["id"], "error", f"{type(e).__name__}: {str(e)[:200]}")
            if nuevo.items:
                nuevo.detalle = (nuevo.detalle + " (al reintentar)").strip()
                guardar_lectura(carpeta_lecturas, nuevo, huella_f[f["id"]], desde_f[f["id"]])
                lecturas[i] = (f, nuevo)
    modo_lectura = "incremental" if incremental else "completa"
    cfg_caida = rec.get("caida_fuente") or {}
    estado["lectura_desde"] = lectura_desde.isoformat()
    for f, res in lecturas:
        log(f"· {f['id']} …")
        estado["fuentes"][f["id"]] = {"nombre": f["nombre"], "web": f.get("web"), "familia": f.get("familia"),
                                     "rol": f.get("rol"), "estado": res.estado, "detalle": res.detalle.strip(),
                                     "paginas": res.paginas, "items": len(res.items),
                                     "fin": res.fin, "fecha_min": _iso(res.fecha_min), "lectura_desde": desde_f[f["id"]].isoformat(),   # F2-02
                                     "leida_bien": leida_bien(previo.get(f["id"]), res, desde_f[f["id"]], hoy),
                                     # N9.102-1b: cuántas entradas leyó la web, cuántos items repetidos/antiguos se quitaron en origen y el aviso
                                     "leidas": res.leidas, "duplicados": res.duplicados, "anteriores": res.anteriores, "aviso": res.aviso}
        ri = robots_de(nav, f.get("web")) or (previo.get(f["id"]) or {}).get("robots_info")      # lectura guardada: no se vuelve a pedir robots.txt
        if ri:
            estado["fuentes"][f["id"]]["robots_info"] = ri
        # A22: historial de items por modo y aviso si la fuente da muchos menos de lo habitual (una lectura guardada no cuenta dos veces)
        hist = (previo.get(f["id"]) or {}).get("historial_items") or []
        contada = (previo.get(f["id"]) or {}).get("historial_leida")
        if cuenta_en_historial(res, contada, tramo=any(a.startswith("--fechas=") for a in c.args)):
            hist, aviso = evaluar_caida(hist, modo_lectura, len(res.items), cfg_caida)
            if aviso:
                log(f"  !! {f['id']}: {aviso}")
            estado["fuentes"][f["id"]]["aviso_caida"] = aviso
        estado["fuentes"][f["id"]]["historial_items"] = hist
        estado["fuentes"][f["id"]]["historial_leida"] = res.leida or contada
        estado["fuentes"][f["id"]]["historial_aporta"] = (previo.get(f["id"]) or {}).get("historial_aporta") or []      # N9.103-1.6
        log(f"  {res.estado} · {len(res.items)} items · {' · '.join(x for x in (res.detalle.strip()[:120], res.aviso[:300], lo_mas_nuevo(f, res, hoy)) if x)}")
        items.extend(res.items)
    estado["bloqueadas_nuevas"] = bloqueadas_nuevas(estado["fuentes"], previo)      # N9.81-A16: lo dice el aviso de fin de carga
    c.estado, c.items, c.lecturas, c.p_estado_prev = estado, items, lecturas, p_estado_prev


def fase_agrupar(c):
    """Fase 2: limpia los items, separa listas anuales y menciones, agrupa por disco y descarta lo que la fuente ya dice que no vale."""
    corta, desde, hasta, items, margen, por_id, rec, rx_ep, rx_ep_desc, rx_generico, rx_homo, rx_no_disco, rx_pistas, rx_reed, rx_reed_desc, rx_resto = c.corta, c.desde, c.hasta, c.items, c.margen, c.por_id, c.rec, c.rx_ep, c.rx_ep_desc, c.rx_generico, c.rx_homo, c.rx_no_disco, c.rx_pistas, c.rx_reed, c.rx_reed_desc, c.rx_resto
    # ------------------------------------------------- 2. limpiar y agrupar
    descartados = []
    grupos: dict[str, list[Item]] = defaultdict(list)
    menciones: list[Item] = []
    listas = defaultdict(dict)        # año → clave → {artista, titulo, listas}
    # las listas de fin de año del año de la ventana también descubren discos (los más destacados del
    # año; algunos no salen en ninguna otra fuente). Pasan por las mismas reglas que cualquier otro.
    anios_ventana = set(range(desde.year, hasta.year + 1))
    descubrir_listas = bool(rec.get("descubrir_en_listas_anuales", True))
    contador_puestos = defaultdict(int)   # (año, lista) → nº de discos vistos, para listas con puesto (N4.7)
    for it in items:
        f = por_id[it.fuente]
        if f.get("rol") == "lista_anual":          # listas de fin de año: para "lo mejor de cada año"
            if it.anio:
                e = listas[str(it.anio)].setdefault(clave(it.artista, it.titulo),
                                                    {"artista": it.artista, "titulo": it.titulo, "listas": [], "familias": []})
                nombre_lista = (it.extra if f.get("lista_por_item") and it.extra else f["nombre"])
                if nombre_lista not in e["listas"]:
                    e["listas"].append(nombre_lista)
                    if f.get("con_puesto") == "numerado":      # la página numera los discos (aunque sea de mayor a menor): se usa su número
                        if it.puesto:
                            e.setdefault("puestos", {})[nombre_lista] = it.puesto
                    elif f.get("con_puesto"):      # la fuente ya viene ordenada de mejor a peor: el puesto es el orden de lectura
                        clave_c = (str(it.anio), nombre_lista)
                        contador_puestos[clave_c] += 1
                        e.setdefault("puestos", {})[nombre_lista] = contador_puestos[clave_c]
                if f.get("familia") and f["familia"] not in e["familias"]:
                    e["familias"].append(f["familia"])
            if not (descubrir_listas and it.anio and int(it.anio) in anios_ventana):
                continue
            it.fecha_tipo = "publicacion"            # la fecha es la de la lista, no la de salida
        if it.mencion:
            menciones.append(it)
            continue
        if rx_no_disco and rx_no_disco.search(f"{it.artista} – {it.titulo}"):
            descartados.append(_descartado([it], "no es un disco: titular de noticia (estreno, fichaje, anuncio)", por_id))
            continue
        if rx_generico and rx_generico.match(it.artista or ""):
            descartados.append(_descartado([it], f"no es un disco de un artista: recopilatorio de varios («{it.artista}»)", por_id))
            continue
        if rx_resto and (it.etiquetas or it.nombres):
            it.artista = artista_desde_etiquetas(it.artista, it.etiquetas + it.nombres, rx_resto)
        if rx_homo.match(it.titulo or ""):
            it.titulo = it.artista
        texto_tipo = " ".join(x for x in (it.tipo, it.extra, it.genero) if x)
        it.extra = it.extra or ""
        m = rx_pistas.search(texto_tipo)
        if m and not it.pistas:
            n = m.group(1).lower()
            it.pistas = int(n) if n.isdigit() else NUMEROS.get(n)
        grupos[clave(it.artista, it.titulo)].append(it)

    discos = []
    for k, grupo in grupos.items():
        d = {"clave": k, "items": grupo, "anio_lista": max((int(i.anio) for i in grupo if i.anio and por_id[i.fuente].get("rol") == "lista_anual"), default=None)}
        # N9.665 (mensaje 597): lo que sale en una lista de lo mejor del año entra sea del género que sea
        d["elegido"] = bool(d["anio_lista"]) and bool(rec.get("listas_de_cualquier_genero", True))
        # Campos cortos (tipo, título, género, notas breves) con la regla normal; las descripciones
        # largas, con la estricta: "Box Set, containing CD, splatter vinyl" son los formatos del disco nuevo.
        textos = " ".join(" ".join(x for x in (i.tipo, i.genero, i.titulo, i.extra if i.extra and len(i.extra) <= corta else None) if x)
                          for i in grupo)
        largas = [i.extra for i in grupo if i.extra and len(i.extra) > corta]
        d["ep_fuente"] = any(rx_ep.search(" ".join(x for x in (i.tipo, i.titulo) if x))
                             or (i.extra and (rx_ep.search(i.extra) if len(i.extra) <= corta else rx_ep_desc.search(i.extra)))
                             for i in grupo)
        d["reedicion_fuente"] = bool(rx_reed.search(textos)) or any(rx_reed_desc.search(t) for t in largas) \
            or any((i.tipo or "").lower() == "reissue" for i in grupo)
        fechas_lanz = [i.fecha for i in grupo if i.fecha and i.fecha_tipo == "lanzamiento"]
        fechas_pub = [i.fecha_publicacion or i.fecha for i in grupo if (i.fecha_publicacion or i.fecha) and i.fecha_tipo != "lanzamiento"]
        d["fecha_fuente"] = min(fechas_lanz) if fechas_lanz else None
        d["fecha_pub"] = min(fechas_pub) if fechas_pub else None
        motivo = None
        if d["ep_fuente"]:
            motivo = "EP (según la fuente)"
        elif d["reedicion_fuente"]:
            motivo = "reedición o formato especial (según la fuente)"
        elif d["fecha_fuente"] and max(fechas_lanz) < desde - margen:
            motivo = f"fuera de la ventana (salió el {max(fechas_lanz)})"
        elif not fechas_lanz and d["fecha_pub"] and d["fecha_pub"] < desde - dt.timedelta(days=int(rec.get("dias_mencion_antes_ventana", 60))):
            motivo = f"mencionado solo antes de la ventana ({d['fecha_pub']})"
        if motivo:
            descartados.append(_descartado(grupo, motivo, por_id))
        else:
            discos.append(d)
    log(f"Candidatos: {len(discos)} · descartados por la fuente: {len(descartados)} · menciones: {len(menciones)}")
    c.descartados, c.discos, c.listas, c.menciones = descartados, discos, listas, menciones


def _fichas_de_artistas(config: dict):
    """El índice semanal de artistas, si está (el mismo que usa la fase `artistas`)."""
    if not config["rutas"].get("indice_volcado_artistas"):
        return None
    from .artistas import _indice_volcado
    return _indice_volcado(config.get("artistas") or {}, config["rutas"], dt.date.today())


def fase_enriquecer(c):
    """Fase 3: empareja cada candidato con MusicBrainz (y Bandcamp en paralelo) y descarta lo de otros géneros."""
    args, config, discos, nav, por_id, rec, reglas = c.args, c.config, c.discos, c.nav, c.por_id, c.rec, c.reglas
    # ---------------------------------------------------- 3. enriquecer
    umbral = float(reglas.get("similitud_minima", 0.86))
    mb = MusicBrainz(nav, ruta(config["rutas"]["cache_musicbrainz"]), umbral,
                     int(rec.get("dias_reintento_musicbrainz", 10)),
                     int(rec.get("dispersion_reintento_musicbrainz", 0)),
                     int(rec.get("factor_reintento_musicbrainz_max", 1)),
                     _indice_local(config), int(rec.get("max_llamadas_musicbrainz", 0)),
                     bool(rec.get("escalonar_no_encontrado_tras_volcado", True)),
                     Detalles.abrir(ruta(config["rutas"].get("indice_detalles_mb", "data/cache/volcado_detalles.db"))),
                     _fichas_de_artistas(config)) \
        if config["enriquecimiento"].get("musicbrainz") and "--sin-mb" not in args else None
    # modo humo: MusicBrainz solo para los primeros N discos (0 = todos); el resto sigue sin MusicBrainz, no se descarta
    limite_mb = int(rec.get("max_discos_musicbrainz", 0))
    con_mb = {d["clave"] for d in discos[:limite_mb]} if limite_mb else None
    if mb:
        mb.reintentos_pendientes = rec.get("reintentos_musicbrainz_por_ejecucion") if getattr(mb, "volcado_id", None) else None
        mb.creditos_pendientes = int(rec.get("creditos_por_ejecucion", 300))      # N9.100: créditos de discos ya completados (tope por carga)
    bc_cfg = config["enriquecimiento"].get("bandcamp") or {}
    bc = Bandcamp(nav, ruta(config["rutas"]["cache_bandcamp"]), int(bc_cfg.get("max_paginas_por_ejecucion", 500)), umbral, int(bc_cfg.get("reintento_error_dias", 30))) \
        if bc_cfg.get("activo") and "--sin-bandcamp" not in args else None
    tax = Taxonomia(cargar_yaml(config["rutas"]["taxonomia"]))
    # etiquetas ya mapeadas a un subgénero (data/mapeo_etiquetas.csv): "screamo", "bedroom pop"...
    mapeadas = {k for k, v in cargar_mapeo(ruta(config["rutas"]["mapeo_etiquetas"])).items()
                if v["subgenero"] not in ("pendiente", "", "ninguno")}
    rx_ajena = re.compile(reglas["descripcion_ajena"]) if reglas.get("descripcion_ajena") else None

    ambiguos = {normalizar(a) for a in reglas.get("alias_ambiguos") or []}
    no_genero = {normalizar(a) for a in reglas.get("etiquetas_no_genero") or []}

    def de_nuestras_familias(textos: list[str]) -> bool:
        for t in textos:
            n = normalizar(t)
            if n in ambiguos:              # «R&B» solo no basta (reglas.alias_ambiguos)
                continue
            if n in tax.alias or n in tax.genericas or n in mapeadas:
                return True
            palabras = set(n.split())
            if palabras & {a for a in tax.alias if " " not in a} or palabras & {g for g in tax.genericas if " " not in g}:
                return True
            if tax.rx_texto and tax.rx_texto.search(n):
                return True
        return False

    sin_artista = set(config["reglas"].get("mbid_sin_artista") or [])

    def enriquecer_mb(d: dict) -> None:
        it0 = d["items"][0]
        inter = any(por_id[i.fuente].get("intercambiable") for i in d["items"])
        solo_mixta = all(_mixta(por_id[i.fuente]) for i in d["items"]) and not d.get("elegido")
        if solo_mixta and rx_ajena:
            textos = [x for i in d["items"] for x in (i.extra, i.genero) if x]
            if any(rx_ajena.search(t) for t in textos) and not de_nuestras_familias(textos):
                d["ajeno"] = "según la descripción de la fuente"
                return
        if con_mb is not None and d["clave"] not in con_mb:
            d["mb"], d["mb_artistas"] = None, []
            return
        # N9.311: un disco de radar ya trae su mbid: se consulta por id (una ficha), no con la búsqueda por nombre; si falla, la de siempre
        gid = mbid_rg_de(d)
        d["mb"] = (mb.por_gid(gid, completar=not solo_mixta) if gid else None) if mb else None
        if mb and not d["mb"]:
            d["mb"] = mb.buscar(it0.artista, it0.titulo, inter, completar=not solo_mixta)
        ids = [a for a in (d["mb"] or {}).get("artistas_id", []) if a not in sin_artista]          # N9.609: «Various Artists» no dice nada del disco
        d["mb_artistas"] = [mb.artista(a) for a in ids[:int(rec.get("artistas_mb_por_disco", 2))]] if mb else []
        if solo_mixta and d["mb"]:
            etiquetas = [e for a in d["mb_artistas"] for e in (a.get("generos") or []) + (a.get("etiquetas") or [])
                         if normalizar(e) not in no_genero]
            if etiquetas and not de_nuestras_familias(etiquetas):
                d["ajeno"] = "según MusicBrainz: " + ", ".join(etiquetas[:3])
                return
            mb.completar(d["mb"])
        if ex_bc is not None and mb and d["mb"]:
            _prefetch_bandcamp(d)

    # MusicBrainz tarda segundos en responder: con varios hilos se aprovecha la espera, pero el
    # ritmo sigue limitado por el intervalo de config (una petición cada 1,1 s como máximo).
    from .punto_control import registrar, volcar_unidades          # R4: si la paran a mitad (SIGTERM), se vacían las cachés de MusicBrainz y Bandcamp
    if mb:
        registrar(mb.guardar)
    if bc:
        registrar(bc.guardar)
    hilos = max(1, int(config["peticiones"].get("hilos_musicbrainz", 1)))
    # N9.81-H: Bandcamp (1 página cada 4 s, host distinto) se lee MIENTRAS MusicBrainz sigue emparejando, no después: en la #100
    # esos ~600 páginas eran 39 min en serie al final. Un solo hilo (ritmo de Bandcamp) y la misma clave de caché que usa `_disco`,
    # que luego solo encuentra las páginas ya leídas.
    ex_bc = ThreadPoolExecutor(max_workers=1) if bc and bc_cfg.get("en_paralelo", True) else None

    def _prefetch_bandcamp(d: dict) -> None:
        if bc.bloqueado or bc.abiertas >= bc.maximo:
            return
        a = _args_bandcamp(d, por_id)
        if a:
            ex_bc.submit(_bc_seguro, bc, *a)
    fallos: list[str] = []

    def uno(d: dict) -> None:
        """N9.403: un disco que falla se queda sin MusicBrainz en esta carga; los demás siguen."""
        try:
            enriquecer_mb(d)
        except Exception as e:
            d["mb"], d["mb_artistas"] = None, []
            fallos.append(f"{d['clave']}: {type(e).__name__}: {e}")
            if len(fallos) > max(20, len(discos) * float(rec.get("max_discos_con_fallo", 0.01))):      # tantos no son discos raros: es un error nuestro
                raise
    ultimo_guardado = time.time()
    t_mb, avisado = time.time(), False
    with ThreadPoolExecutor(max_workers=hilos) as ex:
        for n, _ in enumerate(ex.map(uno, orden_emparejado(discos)), 1):
            volcar_unidades(n, len(discos), "discos_mb", forzar=n == len(discos))      # N9.317: ritmo para estimar el restante
            if n % int(rec.get("log_cada_discos", 50)) == 0:
                if mb:
                    lat = mb.seg_en_get / max(1, mb.llamadas_reales)
                    log(f"  MusicBrainz {n}/{len(discos)} · consultas {mb.consultas} (red {mb.llamadas_reales}, caché {mb.desde_cache}, "
                        f"volcado {mb.desde_local}, copia completa {getattr(mb, 'desde_detalles', 0)}, ya guardados {getattr(mb, 'reutilizados', 0)}) · {lat:.1f} s por llamada, contando la cola de {hilos} hilos · Bandcamp {bc.abiertas if bc else 0} páginas")
                    if not avisado and (aviso := alarma_repetidas(mb, **(rec.get("alarma_repetidas") or {}))):      # N9.476: en los primeros minutos, no a las 5 h
                        avisado = True
                        log(f"::warning title=Carga pidiendo lo que ya tiene::{aviso}")
                else:
                    log(f"  MusicBrainz {n}/{len(discos)} · consultas 0")
                # guardar 26 MB cada 50 discos (0,6 s entre guardados cuando todo viene de caché) era trabajo inútil: cada 2 min
                if mb and time.time() - ultimo_guardado >= float(rec.get("guardar_mb_cada_seg", 120)):
                    mb.guardar()
                    ultimo_guardado = time.time()
    if ex_bc:
        ex_bc.shutdown(wait=True)
    if fallos:
        log(f"::warning title=Discos sin emparejar por un error::{len(fallos)} de {len(discos)}: " + " · ".join(fallos[:5]))
    seg_mb = time.time() - t_mb
    if mb:
        mb.guardar()
    c.bc, c.hilos, c.mb, c.seg_mb = bc, hilos, mb, seg_mb


def fase_reglas(c):
    """Fase 4: fecha definitiva y reglas (ventana, tipo, idioma, alfabeto) que dejan el disco o lo descartan."""
    bc, config, descartados, desde, discos, hasta, hoy, margen, por_id, rec, reglas = c.bc, c.config, c.descartados, c.desde, c.discos, c.hasta, c.hoy, c.margen, c.por_id, c.rec, c.reglas
    # ------------------------------------------- 4. reglas y salida final
    tipos_excl = set(reglas.get("tipos_secundarios_excluidos", []))
    idiomas = set(reglas.get("idiomas_permitidos", ["eng"]))
    fusionar = getattr(c, "fusionar", False)
    previos = _cargar_previos(config, "candidato")
    previos.update(_cargar_previos(config, "disco"))
    salida, guardadas = [], bc.abiertas if bc else 0
    for d in discos:
        grupo, m = d["items"], d.get("mb") or {}
        previo = previos.get(_slug(d["clave"])) if fusionar else None      # N9.654: un disco que ya está se juzga con todo lo que se sabe, no solo con lo leído hoy
        if d.get("ajeno") and not previo:
            descartados.append(_descartado(grupo, f"otro género ({d['ajeno']})", por_id))
            continue
        motivo, de_lista = None, bool(d.get("elegido") or (previo and de_una_lista(previo)))
        otra_lengua = de_lista and bool(rec.get("listas_de_cualquier_idioma"))
        fecha, exacta, origen = None, False, None
        fmb, exacta_mb = _fecha_mb(m.get("primera_fecha"))
        fmb_fin = _fin_periodo(m.get("primera_fecha"))
        # Disco homónimo con fecha antigua en MusicBrainz y fecha nueva en la fuente:
        # casi seguro es otro disco con el mismo título (p. ej. un debut homónimo).
        if fmb_fin and fmb_fin < desde - margen and d["fecha_fuente"] and d["fecha_fuente"] >= desde - margen \
                and normalizar(grupo[0].titulo) == normalizar(grupo[0].artista):
            d["mb"], m, d["mb_artistas"] = None, {}, d.get("mb_artistas")
            fmb, exacta_mb, fmb_fin = None, False, None
        if sencillo_previo(m, d["fecha_fuente"], int(reglas.get("dias_adelanto", 21))):
            d["mb"], m, d["mb_artistas"] = None, {}, d.get("mb_artistas")
            fmb, exacta_mb, fmb_fin = None, False, None
        relleno = fmb and (fmb.month, fmb.day) == (1, 1) and d["fecha_fuente"] and d["fecha_fuente"].year == fmb.year      # N9.593: «1 de enero» es «este año»
        if fmb and exacta_mb and not relleno:
            fecha, exacta, origen = fmb, True, "musicbrainz"
        elif d["fecha_fuente"]:
            fecha, exacta, origen = d["fecha_fuente"], True, "fuente"
        elif fmb:
            fecha, exacta, origen = fmb, False, "musicbrainz"
        elif d["fecha_pub"] and not (d.get("elegido") and all(por_id[i.fuente].get("rol") == "lista_anual" for i in grupo)):      # el día en que se publicó la lista no es el del disco
            fecha, exacta, origen = d["fecha_pub"], False, "reseña"
        elif previo and previo.get("fecha") and not dia_de_la_lista(previo):
            fecha, exacta, origen = dt.date.fromisoformat(previo["fecha"]), bool(previo.get("fecha_exacta")), previo.get("fecha_origen")
        elif d.get("elegido"):          # de una lista de fin de año solo se sabe el año (la web enseña «2025»); Deezer da luego el día
            fecha, exacta, origen = dt.date(d["anio_lista"], 1, 1), False, "lista"
        tipo = (m.get("tipo") or "").lower()
        sec = set(m.get("tipos_secundarios") or [])
        prohibidos = sec & tipos_excl - (set(rec.get("listas_tipos_admitidos") or []) if de_lista else set())
        pistas = m.get("pistas") or next((i.pistas for i in grupo if i.pistas), None)
        if not fecha:
            motivo = "sin fecha conocida"
        elif fmb_fin and fmb_fin < desde:
            motivo = f"no es nuevo: MusicBrainz lo fecha el {m.get('primera_fecha')}"
        elif fecha < desde:
            motivo = f"fuera de la ventana ({fecha})"
        elif fecha > hasta:
            motivo = f"demasiado lejos en el futuro ({fecha})"
        elif tipo in ("ep", "single"):
            motivo = f"{tipo.upper()} según MusicBrainz"
        elif prohibidos:
            motivo = "tipo excluido: " + ", ".join(sorted(prohibidos))
        elif not tipo and pistas and pistas <= int(reglas.get("pistas_max_ep", 6)):
            motivo = f"probable EP ({pistas} pistas)"
        elif not otra_lengua and reglas.get("max_no_latino") is not None and fraccion_no_latina(f"{grupo[0].artista} {grupo[0].titulo}") > float(reglas["max_no_latino"]):
            motivo = "alfabeto no latino (no es un disco en inglés)"      # N9.107: MusicBrainz marca «eng» discos japoneses, rusos o griegos
        elif not otra_lengua and m.get("idioma") and m["idioma"] not in idiomas and m["idioma"] not in ("zxx", "mul"):
            motivo = f"idioma {m['idioma']}"
        elif not otra_lengua and not m.get("idioma") and reglas.get("idioma_desconocido") == "descartar":
            motivo = "idioma sin verificar"
        if motivo:
            descartados.append(_descartado(grupo, motivo, por_id))
            continue
        salida.append(_disco(d, fecha, exacta, origen, pistas, sec, por_id, hoy, previos, bc,
                             int(rec.get("descripciones_max", 5))))
        if bc and bc.abiertas - guardadas >= int(rec.get("guardar_bandcamp_cada", 25)):        # páginas abiertas, no discos: se reescribía entero 968 veces sin nada nuevo
            bc.guardar()
            guardadas = bc.abiertas
    if bc:
        bc.guardar()
    c.fuera = set()
    if fusionar:
        descartados[:], c.fuera = separar_conocidos(descartados, previos, int(reglas.get("pistas_max_ep", 6)), int(reglas.get("resenas_que_confirman_album", 2)))
        c.fuera -= {s["id"] for s in salida}
        for i in sorted(c.fuera):
            log(f"  sale del catálogo: {previos[i].get('artista')} – {previos[i].get('titulo')}")
    c.previos, c.salida = previos, salida


def fase_menciones(c):
    """Fase 5: empareja los titulares (menciones) con los discos ya aceptados."""
    estado, menciones, por_id, salida = c.estado, c.menciones, c.por_id, c.salida
    # ------------------------------------------- 5. menciones (titulares)
    indice = indexar_discos(salida, c.reglas.get("artista_corto"))                      # textos normalizados UNA vez (R1: 15 min → < 1 s)
    sin_pareja = 0
    men_fuente: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "emparejadas": 0, "sin_pareja": 0})
    for it in menciones:
        encontrado = emparejar_mencion(it.mencion, indice, _iso(it.fecha_publicacion))
        mf = men_fuente[it.fuente]
        mf["total"] += 1
        if encontrado:
            _anadir_fuente(encontrado, it, por_id)
            mf["emparejadas"] += 1
        else:
            sin_pareja += 1
            mf["sin_pareja"] += 1
    for fid, mf in men_fuente.items():         # N9.102-1i: solo informa; no cambia qué se decide
        if fid in estado["fuentes"]:
            estado["fuentes"][fid]["menciones"] = dict(mf)
    log(f"Menciones emparejadas: {len(menciones) - sin_pareja}/{len(menciones)}")
    c.men_fuente, c.sin_pareja = men_fuente, sin_pareja


def quitar_mal_escritos(guardadas: dict, leidas: dict) -> int:
    """Lo leído antes con el título sucio, si la misma lista lo da ahora limpio: «Game of Faces (Nuclear Blast)», con el sello pegado, seguía al lado de «Game of Faces»
    y contaba como un disco que falta (25-dic: 20). Solo del mismo artista y si el de antes empieza igual; lo que hoy simplemente no sale se queda."""
    limpios = defaultdict(set)
    for e in leidas.values():
        for n in e.get("listas", []):
            limpios[n, normalizar(e["artista"])].add(normalizar(e["titulo"]))
    quitadas = 0
    for k in [k for k in guardadas if k not in leidas]:
        e = guardadas[k]
        a, t = normalizar(e["artista"]), normalizar(e["titulo"])
        sobran = [n for n in e.get("listas", []) if "(" in e["titulo"] and any(x and t.startswith(x + " ") for x in limpios.get((n, a), ()))]
        if not sobran:
            continue
        e["listas"] = [n for n in e["listas"] if n not in sobran]
        for n in sobran:
            (e.get("puestos") or {}).pop(n, None)
        if not e["listas"]:
            del guardadas[k]
            quitadas += 1
    return quitadas


def fase_escribir(c):
    """Fase 6: fusiona con lo anterior, listas de fin de año, estado de la carga y escritura de candidatos y descartados."""
    bc, config, descartados, estado, fusionar, hilos, lecturas, listas, mb, men_fuente, menciones, nav, p_estado_prev, previos, salida, seg_mb, sin_pareja, solo = c.bc, c.config, c.descartados, c.estado, c.fusionar, c.hilos, c.lecturas, c.listas, c.mb, c.men_fuente, c.menciones, c.nav, c.p_estado_prev, c.previos, c.salida, c.seg_mb, c.sin_pareja, c.solo
    if fusionar:
        salida = _fusionar(salida, previos, c.ventana_desde, c.hoy, int((config.get("recogida") or {}).get("descripciones_max", 5)), getattr(c, "fuera", None))
        descartados = descartados + caducados(salida, previos, getattr(c, "fuera", None))
    if (copia := getattr(mb, "detalles", None)):
        nuevos = completar_con_la_copia(salida, copia, set(config["reglas"].get("idiomas_permitidos", ["eng"])), {p.get("mbid") for p in previos.values()})
        log("  de la copia de MusicBrainz, sin preguntar: " + " · ".join(f"{n} {k}" for k, n in nuevos.items()))
        if getattr(mb, "local", None):
            log(f"  fechas corregidas por MusicBrainz en discos que hoy no se han leído: {fechas_de_la_copia(salida, mb.local, c.hoy, int((config.get('recogida') or {}).get('dias_relectura_incremental', 21)))}")
        log(f"  sellos que resultan ser de una fuente ya leída: {sellos_de_lo_leido(salida, ruta(config['rutas'].get('cache_lecturas', 'data/cache/lecturas')))}")
        estado["copia_musicbrainz"] = {"volcado": copia.volcado, "discos": copia.discos, "completados": nuevos}
    # listas de fin de año: se guardan aparte y se marcan en los discos que las tienen
    p_listas = ruta(config["rutas"].get("listas_anuales", "data/listas_anuales.json"))
    previas = json.load(open(p_listas, encoding="utf-8")) if os.path.exists(p_listas) else {}
    for anio, entradas in listas.items():
        del_anio = previas.setdefault(anio, {})
        quitar_mal_escritos(del_anio, entradas)
        for k, e in entradas.items():          # se suman las listas, no se sustituyen
            if k in del_anio:
                for campo in ("listas", "familias"):
                    del_anio[k][campo] = del_anio[k].get(campo, []) + [x for x in e.get(campo, []) if x not in del_anio[k].get(campo, [])]
                if e.get("puestos"):
                    del_anio[k].setdefault("puestos", {}).update(e["puestos"])
            else:
                del_anio[k] = e
    if listas or previas:
        _escribir(p_listas, previas)
    for s_ in salida:
        k = clave(s_["artista"], s_["titulo"])
        en = previas.get(s_["fecha"][:4], {}).get(k)
        if en:
            s_["listas_anuales"] = en["listas"]
    salida.sort(key=lambda s: (s["fecha"], s["artista"].lower()), reverse=True)
    # N9.103-1.6: aportación por fuente (se actualiza solo la de las leídas de verdad en esta ejecución, no las de lectura guardada ni caídas)
    aporte = aportacion_por_fuente(salida, men_fuente)
    cargas_cero = int(((config.get("recogida") or {}).get("aportacion") or {}).get("cargas_con_cero", 3))
    for f_, r_ in lecturas:
        ef = estado["fuentes"].get(f_["id"])
        if ef is None:
            continue
        ef["aporta"] = aporte.get(f_["id"], {"discos": 0, "unicos": 0, "resenas": 0, "menciones": 0})
        if r_.estado == "ok" and "(lectura guardada)" not in r_.detalle and (corta := semanas_cortas(
                r_.items, list(previos.values()), f_["id"], c.lectura_desde, min(c.hoy, c.hasta), (config.get("recogida") or {}).get("caida_fuente"))):
            ef["aviso_caida"] = " · ".join(x for x in (ef.get("aviso_caida"), corta) if x)
            log(f"  !! {f_['id']}: {corta}")
        if r_.estado != "caida" and f_.get("rol") != "sonda" and "(lectura guardada)" not in r_.detalle:      # una sonda solo mira si la web contesta
            ef["historial_aporta"], ef["aviso_aportacion"] = evaluar_aportacion(ef.get("historial_aporta"), ef["aporta"], cargas_cero)
            if ef["aviso_aportacion"]:
                log(f"  !! {f_['id']}: {ef['aviso_aportacion']}")
    estado["musicbrainz"] = {"consultas": mb.consultas if mb else 0, "llamadas_reales": mb.llamadas_reales if mb else 0,
                             "desde_cache": mb.desde_cache if mb else 0, "bloqueado": mb.bloqueado if mb else None,
                             # N9.81-H: dónde se va el tiempo (claves nuevas, opcionales para quien lea el estado)
                             "desde_volcado": mb.desde_local if mb else 0, "desde_copia": getattr(mb, "desde_detalles", 0) if mb else 0, "segundos_fase": round(seg_mb),
                             "segundos_por_llamada": round(mb.seg_en_get / max(1, mb.llamadas_reales), 2) if mb else 0,
                             "hilos": hilos}
    estado["hosts_caidos"] = dict(nav.hosts_caidos)
    estado["bandcamp"] = {"paginas": bc.abiertas if bc else 0, "bloqueado": bc.bloqueado if bc else None}
    estado["peticiones"] = nav.peticiones
    estado["hosts_bloqueados"] = nav.hosts_bloqueados
    estado["menciones"] = {"total": len(menciones), "sin_pareja": sin_pareja, "emparejadas": len(menciones) - sin_pareja,
                           "por_fuente": {k: dict(v) for k, v in sorted(men_fuente.items())}}
    datos_io.escribir(config, "candidato", salida, default=_iso)     # N9.102-P4: almacén (solo los meses que cambian) + JSON si hay doble escritura
    antes = list(previos.values()) if fusionar else []
    if fusionar and datos_io.existe(config, "descartado"):
        desc_antes = datos_io.leer(config, "descartado")
        antes += [] if solo else desc_antes           # con --solo, el descarte de una fuente releída que ya no sale se quita a propósito
        descartados = fusionar_descartados(desc_antes, descartados, salida, set(solo) if solo else None,
                                           c.lectura_desde.isoformat() if c.incremental or c.desde > c.ventana_desde else "")
    datos_io.escribir(config, "descartado", sorted(descartados, key=lambda x: x["motivo"]), default=_iso)
    if solo and os.path.exists(ruta(config["rutas"]["estado_fuentes"])):
        with open(ruta(config["rutas"]["estado_fuentes"]), encoding="utf-8") as fe:
            previo_estado = json.load(fe)
        previo_estado.get("fuentes", {}).update(estado["fuentes"])
        estado["fuentes"] = previo_estado.get("fuentes", estado["fuentes"])
        # la fecha de la recogida es la de la última lectura de todas las fuentes (la semanal o la completa);
        # una lectura parcial se apunta aparte (la comprobación datos_al_dia mira la primera)
        estado["fecha_lectura_parcial"], estado["fecha"] = estado["fecha"], previo_estado.get("fecha", estado["fecha"])
        # los bloqueos de las demás webs siguen apuntados (regla del usuario: avisar de cada bloqueo)
        estado["hosts_bloqueados"] = {**(previo_estado.get("hosts_bloqueados") or {}), **(estado.get("hosts_bloqueados") or {})}
    guardados = 0
    if os.path.exists(p_estado_prev):      # lo escriben otras fases: una recogida nueva no lo borra
        try:
            de_otras = json.load(open(p_estado_prev, encoding="utf-8"))
        except (OSError, ValueError):
            de_otras = {}
        if de_otras.get("busqueda_inversa"):
            estado.setdefault("busqueda_inversa", de_otras["busqueda_inversa"])
        guardados = int((de_otras.get("rastro") or {}).get("candidatos") or 0)
    # N9.679: qué se ha leído (o ya estaba) y no ha quedado en ningún sitio, y cuántos candidatos de la carga anterior no estaban al empezar esta (el 14-dic se borraron todos)
    estado["rastro"] = {"candidatos": len(salida), "faltaban_al_empezar": max(0, guardados - len(previos)),
                        **sin_rastro(c.items, antes, salida, descartados, {k for x in previas.values() for k in x})}
    if estado["rastro"]["total"] or estado["rastro"]["faltaban_al_empezar"]:
        log(f"  !! sin rastro: {estado['rastro']}")
    _escribir(ruta(config["rutas"]["estado_fuentes"]), estado)
    log(f"Discos: {len(salida)} · descartados: {len(descartados)} · peticiones: {nav.peticiones}")
    caidas = sorted(f["id"] for f, r in lecturas if r.estado == "caida")
    if caidas_para_parcial(len(caidas), config):
        # N9.81-H: antes salía con 75 («parada por tiempo») y el pipeline se saltaba clasificar/web y se relanzaba en bucle.
        # Unas fuentes sin respuesta NO son una parada: se avisa a la vista y la ejecución sigue (la lectura caída no se guarda como
        # buena, así que la próxima recogida la vuelve a intentar). El código 75 queda solo para la parada por tiempo (TERM).
        log(f"##[warning]{len(caidas)} fuentes sin respuesta ({', '.join(caidas)}): la recogida sigue; esas fuentes se releen en la próxima.")
        estado_av = ruta(config["rutas"]["estado_fuentes"])
        try:
            with open(estado_av, encoding="utf-8") as fe:
                e2 = json.load(fe)
            e2["aviso_fuentes_caidas"] = caidas
            _escribir(estado_av, e2)
        except (OSError, ValueError):
            pass
    datos_io.terminar(config, "recoger")          # N9.102-P4: lo que recoger debe dejar (candidatos) está en el almacén
    return 0


def _indice_local(config: dict):
    """Índice del volcado de MusicBrainz si existe el fichero (`enriquecimiento.musicbrainz_indice`); si no, None (todo por la API)."""
    r = (config.get("enriquecimiento") or {}).get("musicbrainz_indice")
    if not r:
        return None
    if not os.path.exists(ruta(r)):              # N9.404: sin él todo va por la API, a una petición por segundo: la carga pasa de horas a días
        print(f"::warning title=Falta el índice de MusicBrainz::No está {r}: cada disco se preguntará por la API y la carga tardará mucho más. Lo construye el proceso «Volcados».", flush=True)
        return None
    try:
        from .volcado_mb import Indice
        ind = Indice.cargar(ruta(r))
        log(f"  índice local del volcado de MusicBrainz: {len(ind)} release-groups")
        return ind
    except (OSError, ValueError, KeyError) as e:
        log(f"  (índice local no usable: {type(e).__name__}: {e})")
        return None


def _cargar_previos(config, t):
    if not datos_io.existe(config, t):
        return {}
    return {d["id"]: d for d in datos_io.leer(config, t)}


if __name__ == "__main__":
    sys.exit(main() or 0)
