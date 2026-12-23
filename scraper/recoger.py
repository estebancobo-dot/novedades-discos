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

import dataclasses
import datetime as dt
import hashlib
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import sys
import time
from collections import defaultdict
from urllib.parse import urlparse

from . import datos_io, fusion
from .punto_control import volcar_unidades          # N9.317: unidades hechas/totales para el estimador
from .bandcamp import Bandcamp
from .clasificar import Taxonomia, cargar_mapeo
from .config import RAIZ, cargar_config, cargar_fuentes, cargar_yaml, ruta
from .http import Navegador, guardar_json
from .lectores import Item, ResultadoFuente, leer_fuente, primera_frase
from .musicbrainz import MusicBrainz, alarma_repetidas
from .pipeline import identidad_ejecucion
from .resenas import es_anuncio_por_url, es_resena_por_url
from .util import clave, fraccion_no_latina, limpiar, normalizar, restar_meses

NUMEROS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                       "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}


def log(*a):
    print(*a, flush=True)


def _iso(d):
    return d.isoformat() if isinstance(d, dt.date) else d


def _fecha_mb(s: str | None) -> tuple[dt.date | None, bool]:
    """'2026-09-25' → (fecha, exacta). '2026-09' o '2026' → (primer día, aproximada)."""
    if not s:
        return None, False
    p = s.split("-")
    try:
        if len(p) == 3:
            return dt.date(int(p[0]), int(p[1]), int(p[2])), True
        if len(p) == 2:
            return dt.date(int(p[0]), int(p[1]), 1), False
        return dt.date(int(p[0]), 1, 1), False
    except ValueError:
        return None, False


def _fin_periodo(s: str | None) -> dt.date | None:
    """Último día que cubre una fecha de MusicBrainz ('2026' → 31-dic-2026)."""
    if not s:
        return None
    p = s.split("-")
    try:
        if len(p) == 3:
            return dt.date(int(p[0]), int(p[1]), int(p[2]))
        if len(p) == 2:
            y, mth = int(p[0]), int(p[1])
            return (dt.date(y + (mth == 12), mth % 12 + 1, 1) - dt.timedelta(days=1))
        return dt.date(int(p[0]), 12, 31)
    except ValueError:
        return None


# ------------------------------------------------------------ lecturas guardadas
# Cada fuente leída se guarda al momento en data/cache/lecturas/<id>.json. Si la recogida se
# corta (reinicio de la máquina, límite de tiempo de la Action…), al relanzarla se reutilizan
# las lecturas recientes y solo se leen las fuentes que faltaban.
_CAMPOS_FECHA = ("fecha", "fecha_publicacion")


def ventana_huella(config: dict, args: list, incremental: bool) -> list:
    """Qué tramo se lee, SIN la fecha de hoy (N9.315): modo y tamaño de la ventana. Con la fecha, una reanudación tras
    medianoche UTC invalidaba todas las lecturas aunque tuvieran pocas horas."""
    rec = config.get("recogida") or {}
    if incremental:
        return ["incremental", int(rec.get("dias_relectura_incremental", 21))]
    v = config.get("ventana") or {}
    fechas = next((a.split("=", 1)[1] for a in args if a.startswith("--fechas=")), None)
    return ["completa", v.get("meses_atras"), v.get("anios_completos"), (config.get("reglas") or {}).get("margen_dias"), fechas]


def _huella(cfg: dict, ventana) -> str:
    """Cambia si cambia la definición de la fuente o el tramo a leer (`ventana`: ver `ventana_huella`; una fecha también vale)."""
    from .lectores import VERSION_LECTURA     # y si cambia lo que sacan los lectores (VERSION_LECTURA)
    return hashlib.sha1(json.dumps([cfg, ventana.isoformat() if hasattr(ventana, 'isoformat') else ventana, VERSION_LECTURA], sort_keys=True, default=str).encode()).hexdigest()


def guardar_lectura(carpeta: str, res: ResultadoFuente, huella: str) -> None:
    os.makedirs(carpeta, exist_ok=True)
    res.leida = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    items = [{k: _iso(v) for k, v in dataclasses.asdict(it).items()} for it in res.items]
    guardar_json(os.path.join(carpeta, f"{res.id}.json"),
                 {"leida": res.leida, "huella": huella,
                  "estado": res.estado, "detalle": res.detalle, "paginas": res.paginas, "items": items,
                  "fin": res.fin, "fecha_min": _iso(res.fecha_min), "leidas": res.leidas, "duplicados": res.duplicados,
                  "anteriores": res.anteriores, "aviso": res.aviso, "muestra": res.muestra},
                 ensure_ascii=False)


def cargar_lectura(carpeta: str, id_: str, huella: str, horas: float) -> ResultadoFuente | None:
    """La lectura guardada, si es de la misma definición, reciente y correcta ("ok"); si no, None.
    Una lectura vacía, bloqueada o con error se vuelve a hacer (puede ser algo pasajero)."""
    p = os.path.join(carpeta, f"{id_}.json")
    if horas <= 0 or not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        edad = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(d["leida"])
        if d.get("huella") != huella or edad > dt.timedelta(hours=horas) or d["estado"] != "ok":
            return None
        items = []
        for x in d["items"]:
            for k in _CAMPOS_FECHA:
                x[k] = dt.date.fromisoformat(x[k]) if x.get(k) else None
            items.append(Item(**x))
        fmin = dt.date.fromisoformat(d["fecha_min"]) if d.get("fecha_min") else None
        return ResultadoFuente(id_, d["estado"], d.get("detalle", ""), d.get("paginas", 0), items, d.get("fin", ""), fmin,
                               duplicados=int(d.get("duplicados") or 0), aviso=d.get("aviso") or "", leidas=int(d.get("leidas") or 0),
                               anteriores=int(d.get("anteriores") or 0), leida=d["leida"], muestra=d.get("muestra") or "")
    except (ValueError, KeyError, TypeError, OSError):
        return None          # lectura guardada dañada o de otra versión: se vuelve a leer


def cuenta_en_historial(res: ResultadoFuente, contada: str | None) -> bool:
    """N9.535: una lectura hecha antes de un corte y reutilizada al reanudar cuenta igual, una sola vez (se conoce por su momento)."""
    if res.estado == "caida":
        return False
    return res.leida != contada if res.leida else "(lectura guardada)" not in res.detalle


def evaluar_caida(historial: list, modo: str, n_items: int, cfg: dict | None = None) -> tuple[list, str | None]:
    """A22: compara los items de esta lectura con la media de las últimas del mismo modo (completa/incremental; no son comparables).
    Devuelve (historial nuevo, aviso o None). Aviso si la media previa es ≥ `minimo_media` y ahora hay menos de `fraccion_minima` de ella."""
    cfg = cfg or {}
    n_hist = int(cfg.get("lecturas_historial", 4))
    previas = [int(x[1]) for x in historial if isinstance(x, (list, tuple)) and len(x) == 2 and x[0] == modo][-n_hist:]
    aviso = None
    if previas:
        media = sum(previas) / len(previas)
        if media >= float(cfg.get("minimo_media", 10)) and n_items < media * float(cfg.get("fraccion_minima", 0.5)):
            aviso = f"{n_items} items frente a una media de {media:.0f} en las últimas {len(previas)} lecturas: ¿caída o cambio de formato?"
    return (list(historial) + [[modo, n_items]])[-(n_hist * 2):], aviso


def aportacion_por_fuente(salida: list[dict], men_fuente: dict | None = None) -> dict[str, dict]:
    """N9.103-1.6: qué aporta cada fuente a lo que se publica: `discos` (discos en los que figura), `unicos` (discos en los que es la ÚNICA fuente),
    `resenas` (reseñas suyas, incluidas las que cita un agregador: «id:medio») y `menciones` (titulares emparejados con un disco)."""
    out: dict[str, dict] = defaultdict(lambda: {"discos": 0, "unicos": 0, "resenas": 0, "menciones": 0})
    for d in salida:
        ids = {x["id"] for x in d.get("fuentes") or []}
        for i in ids:
            out[i]["discos"] += 1
        if len(ids) == 1:
            out[next(iter(ids))]["unicos"] += 1
        for r in d.get("resenas") or []:
            out[str(r.get("fuente", "")).split(":")[0]]["resenas"] += 1
    for fid, mf in (men_fuente or {}).items():
        out[fid]["menciones"] += int(mf.get("emparejadas", 0))
    return dict(out)


def evaluar_aportacion(historial: list, aporte: dict | None, cargas: int = 3) -> tuple[list, str | None]:
    """N9.103-1.6: historial de lo que aporta una fuente (total de discos + reseñas + menciones por carga) y aviso si las últimas `cargas`
    cargas dieron 0. Una fuente que se lee bien pero no aporta nada es candidata a apagarse o a corregirse (popmatters, glide, dyingscene…)."""
    total = sum(int((aporte or {}).get(k, 0)) for k in ("discos", "resenas", "menciones"))
    hist = [int(x) for x in historial or []] + [total]
    hist = hist[-max(cargas, 1) * 2:]
    ultimas = hist[-cargas:]
    aviso = (f"{cargas} cargas seguidas sin aportar ningún disco, reseña ni mención: ¿fuente inútil, mal configurada o cambiada?"
             if cargas > 0 and len(ultimas) >= cargas and not any(ultimas) else None)
    return hist, aviso


def _mayusculas(s: str) -> bool:
    letras = [c for c in s if c.isalpha()]
    return len(letras) > 3 and sum(c.isupper() for c in letras) / len(letras) > 0.8



def artista_desde_etiquetas(artista: str, etiquetas: list[str], rx_resto: re.Pattern) -> str:
    """Si el titular se leyó entero como artista ("Jack Barksdale Finds His Place on"), el artista es la etiqueta
    de la fuente que lo empieza ("Jack Barksdale"), siempre que lo que sobra encaje en `rx_resto` (regla
    reglas.artista_resto_titular). Solo etiquetas de 2 palabras o más; si no, se deja como estaba."""
    a = artista or ""
    palabras = list(re.finditer(r"\S+", a))
    cortes = {}                                     # «dylan gossett» → dónde acaba en el titular; «Muscadine Bloodline’s» también es «muscadine bloodline»
    for m in palabras:
        fin = m.end() - (2 if re.search(r"[’']s$", m.group()) else 0)
        cortes[normalizar(a[:fin])] = fin
    for e in sorted((normalizar(e) for e in etiquetas if e), key=len, reverse=True):
        fin = cortes.get(e)
        if fin and len(e.split()) >= 2 and fin < len(a) and rx_resto.match(a[fin:]):
            return a[:fin]
    return a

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
    if fechas:                      # un caso concreto: «2025-12-01:2025-12-31» (un mes), «2026-01-01:2026-12-31» (un año)…
        desde, hasta_pedida = (dt.date.fromisoformat(x) for x in fechas.split(":"))
        hasta = max(hasta_pedida, hasta)     # 8-dic: con «…:2026-12-08» se perdieron los 198 discos próximos; el tramo es lo que se LEE, no lo que se descarta
    margen = dt.timedelta(days=int(reglas.get("margen_dias", 14)))
    hay_candidatos = datos_io.existe(config, "candidato")
    pide_incremental = "--incremental" in args
    # N9.300: una incremental sin candidatos previos NO se degrada en silencio a completa (relee toda la ventana y no fusiona):
    # falla con un aviso claro. La primera carga (sin candidatos y sin --incremental) sigue funcionando.
    if pide_incremental and not hay_candidatos and (config.get("recogida") or {}).get("incremental_exige_candidatos", True):
        raise SystemExit("recoger --incremental: no hay candidatos previos (data/candidatos/*.jsonl.gz ni almacén). No se sigue en modo "
                         "completa a escondidas: lanza la carga completa (sin --incremental) o restaura la rama `datos`.")
    incremental = pide_incremental and hay_candidatos
    # --fusionar: lee toda la ventana (no solo las últimas semanas) pero conserva lo recogido antes;
    # útil con --solo para añadir fuentes nuevas sin rehacer la recogida completa.
    fusionar = incremental or ("--fusionar" in args and hay_candidatos)
    rec = config.get("recogida") or {}
    lectura_desde = hoy - dt.timedelta(days=int(rec.get("dias_relectura_incremental", 21))) if incremental else desde - margen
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
    args, config, desde, fuentes, hasta, hoy, incremental, lectura_desde, nav, rec = c.args, c.config, c.desde, c.fuentes, c.hasta, c.hoy, c.incremental, c.lectura_desde, c.nav, c.rec
    # ------------------------------------------------------------ 1. leer
    estado = {"fecha": hoy.isoformat(), "ventana": [desde.isoformat(), hasta.isoformat()], "fuentes": {},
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
    leidas_f: list[int] = []                # N9.317: fuentes ya leídas (append es atómico entre hilos)
    def leer_una(f):
        huella = _huella(f, c.huella_ventana)
        res = cargar_lectura(carpeta_lecturas, f["id"], huella, horas_lectura)
        if res is not None:
            res.detalle = (res.detalle + " (lectura guardada)").strip()
        else:
            try:
                res = leer_fuente(nav, {**f, "con_nota": con_nota.get(f["id"]) or ()} if f.get("detalle") else f, hoy, lectura_desde)
            except Exception as e:          # un fallo inesperado en una fuente no tumba la recogida
                res = ResultadoFuente(f["id"], "error", f"{type(e).__name__}: {str(e)[:200]}")
            guardar_lectura(carpeta_lecturas, res, huella)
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
    p_estado_prev = ruta(config["rutas"]["estado_fuentes"])
    previo = (json.load(open(p_estado_prev, encoding="utf-8")).get("fuentes", {}) if os.path.exists(p_estado_prev) else {})
    for i, (f, res) in enumerate(lecturas):
        if res.estado in ("vacia", "error") and (previo.get(f["id"]) or {}).get("items", 0) > 0:
            log(f"  reintento de {f['id']} ({res.estado}; antes tenía {previo[f['id']]['items']} items)")
            try:
                nuevo = leer_fuente(nav, f, hoy, lectura_desde)
            except Exception as e:
                nuevo = ResultadoFuente(f["id"], "error", f"{type(e).__name__}: {str(e)[:200]}")
            if nuevo.items:
                nuevo.detalle = (nuevo.detalle + " (al reintentar)").strip()
                guardar_lectura(carpeta_lecturas, nuevo, _huella(f, c.huella_ventana))
                lecturas[i] = (f, nuevo)
    modo_lectura = "incremental" if incremental else "completa"
    cfg_caida = rec.get("caida_fuente") or {}
    estado["lectura_desde"] = lectura_desde.isoformat()
    for f, res in lecturas:
        log(f"· {f['id']} …")
        estado["fuentes"][f["id"]] = {"nombre": f["nombre"], "web": f.get("web"), "familia": f.get("familia"),
                                     "rol": f.get("rol"), "estado": res.estado, "detalle": res.detalle.strip(),
                                     "paginas": res.paginas, "items": len(res.items),
                                     "fin": res.fin, "fecha_min": _iso(res.fecha_min), "lectura_desde": lectura_desde.isoformat(),   # F2-02
                                     # N9.102-1b: cuántas entradas leyó la web, cuántos items repetidos/antiguos se quitaron en origen y el aviso
                                     "leidas": res.leidas, "duplicados": res.duplicados, "anteriores": res.anteriores, "aviso": res.aviso}
        ri = robots_de(nav, f.get("web")) or (previo.get(f["id"]) or {}).get("robots_info")      # lectura guardada: no se vuelve a pedir robots.txt
        if ri:
            estado["fuentes"][f["id"]]["robots_info"] = ri
        # A22: historial de items por modo y aviso si la fuente da muchos menos de lo habitual (una lectura guardada no cuenta dos veces)
        hist = (previo.get(f["id"]) or {}).get("historial_items") or []
        contada = (previo.get(f["id"]) or {}).get("historial_leida")
        if cuenta_en_historial(res, contada):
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

def lo_mas_nuevo(f: dict, res, hoy: dt.date) -> str:
    """N9.608 (mensaje 513): «ok · 432 items» no decía que lo último era de hace un mes. Fecha de lo más nuevo ya salido y, si es viejo, cómo empieza la página."""
    fechas = [x for i in res.items if (x := i.fecha_publicacion or i.fecha) and x <= hoy]
    if f.get("rol") not in ("resena", "listado", "noticia") or not (fechas or res.muestra):
        return ""
    dias = (hoy - max(fechas)).days if fechas else None
    texto = f"lo más nuevo: {max(fechas)}" if fechas else "nada con fecha"
    return texto + (f" · ¿ha cambiado? {res.muestra}" if res.muestra and (dias is None or dias > int(f.get("frescura_dias") or 21)) else "")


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
        d = {"clave": k, "items": grupo}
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
                     bool(rec.get("escalonar_no_encontrado_tras_volcado", True))) \
        if config["enriquecimiento"].get("musicbrainz") and "--sin-mb" not in args else None
    # modo humo: MusicBrainz solo para los primeros N discos (0 = todos); el resto sigue sin MusicBrainz, no se descarta
    limite_mb = int(rec.get("max_discos_musicbrainz", 0))
    con_mb = {d["clave"] for d in discos[:limite_mb]} if limite_mb else None
    if mb:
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

    def enriquecer_mb(d: dict) -> None:
        it0 = d["items"][0]
        inter = any(por_id[i.fuente].get("intercambiable") for i in d["items"])
        solo_mixta = all(_mixta(por_id[i.fuente]) for i in d["items"])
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
        d["mb_artistas"] = [mb.artista(a) for a in (d["mb"] or {}).get("artistas_id", [])[:int(rec.get("artistas_mb_por_disco", 2))]] if mb and d["mb"] else []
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
                        f"volcado {mb.desde_local}, ya guardados {getattr(mb, 'reutilizados', 0)}) · {lat:.1f} s por llamada con {hilos} hilos · Bandcamp {bc.abiertas if bc else 0} páginas")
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

def sencillo_previo(m: dict, fecha_fuente: dt.date | None, dias: int) -> bool:
    """N9.603: MusicBrainz solo tiene el sencillo que se llama como el álbum: salió semanas antes que el disco que anuncia la fuente («Arion – Like The
    Phoenix I Will Rise», 17-ene y 28-feb). Si las fechas casi coinciden, es de verdad un sencillo."""
    f, exacta = _fecha_mb(m.get("primera_fecha"))
    return (m.get("tipo") or "").lower() == "single" and bool(f and exacta and fecha_fuente) and (fecha_fuente - f).days >= dias


def fase_reglas(c):
    """Fase 4: fecha definitiva y reglas (ventana, tipo, idioma, alfabeto) que dejan el disco o lo descartan."""
    bc, config, descartados, desde, discos, hasta, hoy, margen, por_id, rec, reglas = c.bc, c.config, c.descartados, c.desde, c.discos, c.hasta, c.hoy, c.margen, c.por_id, c.rec, c.reglas
    # ------------------------------------------- 4. reglas y salida final
    tipos_excl = set(reglas.get("tipos_secundarios_excluidos", []))
    idiomas = set(reglas.get("idiomas_permitidos", ["eng"]))
    previos = _cargar_previos(config, "candidato")
    previos.update(_cargar_previos(config, "disco"))
    salida = []
    for d in discos:
        grupo, m = d["items"], d.get("mb") or {}
        if d.get("ajeno"):
            descartados.append(_descartado(grupo, f"otro género ({d['ajeno']})", por_id))
            continue
        motivo = None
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
        elif d["fecha_pub"]:
            fecha, exacta, origen = d["fecha_pub"], False, "reseña"
        tipo = (m.get("tipo") or "").lower()
        sec = set(m.get("tipos_secundarios") or [])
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
        elif sec & tipos_excl:
            motivo = "tipo excluido: " + ", ".join(sorted(sec & tipos_excl))
        elif not tipo and pistas and pistas <= int(reglas.get("pistas_max_ep", 6)):
            motivo = f"probable EP ({pistas} pistas)"
        elif reglas.get("max_no_latino") is not None and fraccion_no_latina(f"{grupo[0].artista} {grupo[0].titulo}") > float(reglas["max_no_latino"]):
            motivo = "alfabeto no latino (no es un disco en inglés)"      # N9.107: MusicBrainz marca «eng» discos japoneses, rusos o griegos
        elif m.get("idioma") and m["idioma"] not in idiomas and m["idioma"] not in ("zxx", "mul"):
            motivo = f"idioma {m['idioma']}"
        elif not m.get("idioma") and reglas.get("idioma_desconocido") == "descartar":
            motivo = "idioma sin verificar"
        if motivo:
            descartados.append(_descartado(grupo, motivo, por_id))
            continue
        salida.append(_disco(d, fecha, exacta, origen, pistas, sec, por_id, hoy, previos, bc,
                             int(rec.get("descripciones_max", 5))))
        if bc and len(salida) % int(rec.get("guardar_bandcamp_cada", 25)) == 0:
            bc.guardar()
    if bc:
        bc.guardar()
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

def fase_escribir(c):
    """Fase 6: fusiona con lo anterior, listas de fin de año, estado de la carga y escritura de candidatos y descartados."""
    bc, config, descartados, desde, estado, fusionar, hilos, lecturas, listas, mb, men_fuente, menciones, nav, p_estado_prev, previos, salida, seg_mb, sin_pareja, solo = c.bc, c.config, c.descartados, c.desde, c.estado, c.fusionar, c.hilos, c.lecturas, c.listas, c.mb, c.men_fuente, c.menciones, c.nav, c.p_estado_prev, c.previos, c.salida, c.seg_mb, c.sin_pareja, c.solo
    if fusionar:
        salida = _fusionar(salida, previos, desde, c.hoy, int((config.get("recogida") or {}).get("descripciones_max", 5)))
    # listas de fin de año: se guardan aparte y se marcan en los discos que las tienen
    p_listas = ruta(config["rutas"].get("listas_anuales", "data/listas_anuales.json"))
    previas = json.load(open(p_listas, encoding="utf-8")) if os.path.exists(p_listas) else {}
    for anio, entradas in listas.items():
        del_anio = previas.setdefault(anio, {})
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
        if r_.estado != "caida" and "(lectura guardada)" not in r_.detalle:
            ef["historial_aporta"], ef["aviso_aportacion"] = evaluar_aportacion(ef.get("historial_aporta"), ef["aporta"], cargas_cero)
            if ef["aviso_aportacion"]:
                log(f"  !! {f_['id']}: {ef['aviso_aportacion']}")
    estado["musicbrainz"] = {"consultas": mb.consultas if mb else 0, "llamadas_reales": mb.llamadas_reales if mb else 0,
                             "desde_cache": mb.desde_cache if mb else 0, "bloqueado": mb.bloqueado if mb else None,
                             # N9.81-H: dónde se va el tiempo (claves nuevas, opcionales para quien lea el estado)
                             "desde_volcado": mb.desde_local if mb else 0, "segundos_fase": round(seg_mb),
                             "segundos_por_llamada": round(mb.seg_en_get / max(1, mb.llamadas_reales), 2) if mb else 0,
                             "hilos": hilos}
    estado["hosts_caidos"] = dict(nav.hosts_caidos)
    estado["bandcamp"] = {"paginas": bc.abiertas if bc else 0, "bloqueado": bc.bloqueado if bc else None}
    estado["peticiones"] = nav.peticiones
    estado["hosts_bloqueados"] = nav.hosts_bloqueados
    estado["menciones"] = {"total": len(menciones), "sin_pareja": sin_pareja, "emparejadas": len(menciones) - sin_pareja,
                           "por_fuente": {k: dict(v) for k, v in sorted(men_fuente.items())}}
    datos_io.escribir(config, "candidato", salida, default=_iso)     # N9.102-P4: almacén (solo los meses que cambian) + JSON si hay doble escritura
    if fusionar and datos_io.existe(config, "descartado"):
        descartados = fusionar_descartados(datos_io.leer(config, "descartado"), descartados, salida, set(solo) if solo else None,
                                           desde.isoformat())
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
    if os.path.exists(p_estado_prev):      # lo escriben otras fases: una recogida nueva no lo borra
        try:
            de_otras = json.load(open(p_estado_prev, encoding="utf-8"))
        except (OSError, ValueError):
            de_otras = {}
        for k in ("busqueda_inversa", "reparado_desde"):
            if de_otras.get(k):
                estado.setdefault(k, de_otras[k])
    _escribir(ruta(config["rutas"]["estado_fuentes"]), estado)
    log(f"Discos: {len(salida)} · descartados: {len(descartados)} · peticiones: {nav.peticiones}")
    caidas = sorted(f["id"] for f, r in lecturas if r.estado == "caida")
    if caidas_para_parcial(len(caidas), config):
        # N9.81-H: antes salía con 75 («parada por tiempo») y el pipeline se saltaba clasificar/mapear/web y se relanzaba en bucle.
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


# ---------------------------------------------------------------- helpers
def bloqueadas_nuevas(ahora: dict, antes: dict) -> dict[str, str]:
    """{nombre: motivo} de las fuentes que hoy no se dejan leer (bloqueada o prohibida) y en la recogida anterior sí."""
    mal = ("bloqueada", "prohibida")
    return {v.get("nombre") or k: f"{v['estado']}: {(v.get('detalle') or '').strip()[:120]}" for k, v in ahora.items()
            if v.get("estado") in mal and (antes.get(k) or {}).get("estado") not in mal}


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


def _args_bandcamp(d: dict, por_id: dict):
    """(título, enlace al disco, enlace del artista) con los que `_disco` pedirá la página de Bandcamp; None si no hay enlace."""
    grupo, m = d["items"], d.get("mb") or {}
    cand = sorted(grupo, key=lambda i: (_mayusculas(i.artista) or _mayusculas(i.titulo), por_id[i.fuente].get("rol") != "listado"))
    titulo = m.get("titulo") or cand[0].titulo
    if _mayusculas(titulo) and not _mayusculas(cand[0].titulo):
        titulo = cand[0].titulo
    enl = (m.get("enlaces") or {}).get("bandcamp")
    art = {}
    for a in d.get("mb_artistas") or []:
        for k, v in (a.get("enlaces") or {}).items():
            art.setdefault(k, v)
    if not (enl or art.get("bandcamp")):
        return None
    return titulo, enl if "/album/" in (enl or "") else None, art.get("bandcamp")


def _bc_seguro(bc, titulo, url_disco, url_artista) -> None:
    try:
        bc.disco(titulo, url_disco, url_artista)
    except Exception:            # noqa: BLE001 — la lectura adelantada nunca tumba la recogida; `_disco` lo reintentará
        pass


def caidas_para_parcial(n: int, config: dict) -> bool:
    """A18: ¿hay tantas fuentes sin respuesta (red caída) que la recogida debe acabar parcial?"""
    tope = int((config.get("recogida") or {}).get("fuentes_caidas_para_parcial", 3))
    return tope > 0 and n >= tope


def _fusionar(nuevos: list[dict], previos: dict, limite: dt.date, hoy: dt.date, max_descripciones: int = 5) -> list[dict]:
    """Modo incremental: conserva lo recogido antes (si sigue en la ventana) y lo suma a lo recién leído de cada disco (fusion.sumar)."""
    por_id = {d["id"]: d for d in nuevos}
    for pid, p in previos.items():
        if pid in por_id:
            fusion.sumar(por_id[pid], p, hoy, max_descripciones)
        elif p.get("fecha", "") >= limite.isoformat():
            por_id[pid] = p
    return list(por_id.values())


def fusionar_descartados(previos: list[dict], nuevos: list[dict], aceptados: list[dict], leidas: set | None,
                         desde: str) -> list[dict]:
    """Lecturas parciales (la semanal solo relee las últimas semanas; --solo, unas pocas fuentes): se conservan los
    descartes anteriores para que siga apuntado por qué falta un disco. Antes se sobrescribían (4-dic). Se quita un
    descarte anterior si el disco ya entró, si se ha vuelto a descartar ahora, si viene solo de fuentes releídas
    con --solo o si quedó fuera de la ventana de fechas."""
    clave_d = lambda x: clave(x.get("artista") or "", x.get("titulo") or "")
    fuera = {clave_d(x) for x in aceptados} | {clave_d(x) for x in nuevos}
    quedan = [x for x in previos if clave_d(x) not in fuera and (x.get("fecha") or "9999") >= desde
              and not (leidas and set(x.get("fuentes") or []) <= leidas)]
    return quedan + nuevos


def _leer(p: str):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _descartado(grupo, motivo, por_id):
    i = grupo[0]
    return {"artista": i.artista, "titulo": i.titulo, "motivo": motivo,
            "fuentes": sorted({g.fuente for g in grupo}),
            "fecha": _iso(i.fecha), "familia": sorted({str(por_id[g.fuente].get("familia")) for g in grupo})}


def _mixta(f: dict) -> bool:
    """Fuente que mezcla géneros: las marcadas como mixtas y las listas de fin de año generales (cuando
    aportan discos, solo entran los de nuestros géneros)."""
    return bool(f.get("mixta")) or (f.get("rol") == "lista_anual" and f.get("familia") in (None, "todas"))


def _cargar_previos(config, t):
    if not datos_io.existe(config, t):
        return {}
    return {d["id"]: d for d in datos_io.leer(config, t)}


def _slug(s):
    r = re.sub(r"[^a-z0-9]+", "-", normalizar(s.replace("|", " – "))).strip("-")[:90]
    if len(r) < 3:     # 14-dic (N9.107): un título sin letras latinas dejaba ids como «7» o vacíos, y discos distintos se fundían; se añade una huella
        r = (r + "-" if r else "") + hashlib.sha1(s.encode("utf-8")).hexdigest()[:8]
    return r



def _anadir_fuente(disco, it: Item, por_id):
    f = por_id[it.fuente]
    if not any(x["id"] == f["id"] for x in disco["fuentes"]):
        disco["fuentes"].append({"id": f["id"], "nombre": f["nombre"], "rol": f.get("rol"), "url": it.url or f.get("web"),
                                 "fecha": _iso(it.fecha_publicacion or (it.fecha if it.fecha_tipo != "lanzamiento" else None))})
    if ((f.get("rol") == "resena" and not es_anuncio_por_url(f, it.url)) or es_resena_por_url(f, it.url)) and not it.resenas_extra:
        if not it.frase and it.extra:       # lectores de páginas: la descripción de la entrada
            it.frase = primera_frase(it.extra, quitar=f.get("frase_quitar"), artista=it.artista, titulo=it.titulo)
        previa = next((r for r in disco["resenas"] if r["fuente"] == f["id"]), None)
        if not previa:
            disco["resenas"].append({"fuente": f["id"], "nombre": f["nombre"], "url": it.url, "nota": it.nota,
                                     "fecha": _iso(it.fecha_publicacion or it.fecha),
                                     **({"frase": it.frase} if it.frase else {})})
        else:                                   # una lectura nueva completa la reseña guardada antes
            for campo in ("frase", "nota"):
                if getattr(it, campo) and not previa.get(campo):
                    previa[campo] = getattr(it, campo)
    for rx in it.resenas_extra:      # reseñas de otros medios citadas por un agregador
        clave_r = f"{f['id']}:{normalizar(rx['medio'])}"
        if not any(r["fuente"] == clave_r for r in disco["resenas"]):
            disco["resenas"].append({"fuente": clave_r, "nombre": f"{rx['medio']} (vía {f['nombre'].split(' –')[0]})",
                                     "url": it.url, "nota": rx.get("nota"), "fecha": _iso(it.fecha_publicacion)})
    for e in it.etiquetas + ([it.genero] if it.genero else []):
        if e and e not in disco["etiquetas_originales"]:
            disco["etiquetas_originales"].append(e)
    fp = it.fecha_publicacion or (it.fecha if it.fecha_tipo == "publicacion" else None)
    if fp and (not disco.get("primera_mencion") or _iso(fp) < disco["primera_mencion"]):
        disco["primera_mencion"] = _iso(fp)


def _disco(d, fecha, exacta, origen, pistas, sec, por_id, hoy, previos, bc, max_descripciones: int = 5):
    grupo, m = d["items"], d.get("mb") or {}
    # nombre a mostrar: MusicBrainz, o la versión de la fuente que no esté en mayúsculas
    cand = sorted(grupo, key=lambda i: (_mayusculas(i.artista) or _mayusculas(i.titulo), por_id[i.fuente].get("rol") != "listado"))
    artista = m.get("artista") or cand[0].artista
    titulo = m.get("titulo") or cand[0].titulo
    if _mayusculas(artista) and not _mayusculas(cand[0].artista):
        artista = cand[0].artista
    if _mayusculas(titulo) and not _mayusculas(cand[0].titulo):
        titulo = cand[0].titulo
    sello = (m.get("sellos") or [None])[0] or next((i.sello for i in cand if i.sello), None) \
        or next((por_id[i.fuente].get("sello") for i in grupo if por_id[i.fuente].get("sello")), None)
    enlaces = dict(m.get("enlaces") or {})
    art_enl = {}
    etiquetas = []
    for a in d.get("mb_artistas") or []:
        for k, v in (a.get("enlaces") or {}).items():
            art_enl.setdefault(k, v)
        for e in (a.get("generos") or []) + (a.get("etiquetas") or []):
            if e not in etiquetas:
                etiquetas.append(e)
    if m.get("rg"):
        enlaces["musicbrainz"] = f"https://musicbrainz.org/release-group/{m['rg']}"
    portada = m.get("portada")
    # Bandcamp
    bcd = None
    if bc and (enlaces.get("bandcamp") or art_enl.get("bandcamp")):
        bcd = bc.disco(titulo, enlaces.get("bandcamp") if "/album/" in (enlaces.get("bandcamp") or "") else None,
                       art_enl.get("bandcamp"))
    if bcd:
        enlaces["bandcamp"] = bcd["url"]
        portada = portada or bcd.get("portada")
        pistas = pistas or bcd.get("pistas")
        for e in bcd.get("etiquetas") or []:
            if e not in etiquetas:
                etiquetas.append(e)
    portada = portada or next((i.portada for i in grupo if i.portada), None)
    ident = _slug(d["clave"])
    previo = previos.get(ident, {})
    de_listas = {i.extra for i in grupo if por_id[i.fuente].get("rol") == "lista_anual"}
    disco = {
        "id": ident,
        "artista": limpiar(artista), "titulo": limpiar(titulo),
        "fecha": fecha.isoformat(), "fecha_exacta": exacta, "fecha_origen": origen,
        "estado": "proximamente" if fecha > hoy else "publicado",
        "sello": sello,
        "familias": sorted({por_id[i.fuente].get("familia") for i in grupo
                            if por_id[i.fuente].get("familia") not in (None, "todas", "ninguna")}),
        "subgeneros": previo.get("subgeneros", []),
        "etiquetas_originales": [],
        # N9.569: los nombres de las listas de fin de año, al final: empiezan por mayúscula y ocupaban las 5 plazas (247 discos perdían su descripción)
        "descripciones": sorted({i.extra for i in grupo if i.extra and len(i.extra) > 3},
                                key=lambda x: (x in de_listas, x))[:max_descripciones],
        "etiquetas_musicbrainz_bandcamp": etiquetas,
        "portada": portada,
        "pistas": pistas,
        "tipo": "álbum (directo)" if "Live" in sec else "álbum",
        "tipo_verificado": bool(m.get("tipo")),
        "idioma": m.get("idioma"),
        "creditos": m.get("creditos") or [],        # N9.100: productor y músicos (relaciones de MusicBrainz)
        "fuentes": [], "resenas": [],
        "enlaces": enlaces,
        "enlace_artista_bandcamp": art_enl.get("bandcamp"),
        "en_bandcamp": bool(enlaces.get("bandcamp") or art_enl.get("bandcamp")),
        "mbid": m.get("rg"),
        "mbid_artistas": m.get("artistas_id", []),
        "requiere_subgenero": all(_mixta(por_id[i.fuente]) for i in grupo),
        "primera_mencion": None,
        "detectado": previo.get("detectado") or hoy.isoformat(),
    }
    for it in grupo:
        _anadir_fuente(disco, it, por_id)
    return disco


def orden_emparejado(discos: list[dict]) -> list[dict]:
    """Primero los que más valen si la carga se corta (N9.403): los que ya traen su identificador de MusicBrainz y, dentro de cada grupo, los más recientes."""
    fecha = lambda d: max((i.fecha for i in d["items"] if i.fecha), default=dt.date.min)
    return sorted(discos, key=lambda d: (mbid_rg_de(d) is None, -fecha(d).toordinal()))


def mbid_rg_de(d: dict) -> str | None:
    """N9.311: el mbid del release-group que traen los items del grupo (los radares de MusicBrainz y ListenBrainz), o None."""
    return next((i.mbid for i in d["items"] if getattr(i, "mbid", None)), None)


def claves_item() -> list[str]:
    """N9.103-1.9: las claves de un Item (lo que leen los lectores), en orden de declaración."""
    return [f.name for f in dataclasses.fields(Item)]


def claves_candidato() -> list[str]:
    """N9.103-1.9: las claves con las que `_disco` crea un candidato (sin las opcionales que se añaden después, como `listas_anuales`)."""
    it = Item("x", "A", "T", dt.date(2000, 1, 1))
    d = _disco({"clave": "a|t", "items": [it]}, dt.date(2000, 1, 1), True, "fuente", None, set(),
               {"x": {"id": "x", "nombre": "X", "familia": "f"}}, dt.date(2000, 1, 2), {}, None)
    return list(d)


def huella_contrato(item: list[str], candidato: list[str]) -> str:
    """N9.103-1.9: huella corta de las claves de Item y candidato (la versión del contrato se fija a esta huella en data/contratos.yaml)."""
    return hashlib.sha256(json.dumps([list(item), list(candidato)]).encode()).hexdigest()[:16]


def indexar_discos(discos: list[dict], corto: str | None = None) -> dict:
    """Índice por primera palabra del artista normalizado: {palabra: [(artista, título, disco, posición)]}.
    Se normaliza cada disco una sola vez (antes, dos `normalizar` por disco y por mención: 1,3 millones de llamadas).
    Con `corto` (reglas.artista_corto) añade otro por la primera palabra del título, con el artista entero y sin lo que sobra: «Jesse Sykes», «Marcus King»."""
    indice: dict[str, list[tuple]] = defaultdict(list)
    for pos, d in enumerate(discos):
        na, nt = normalizar(d["artista"]), normalizar(d["titulo"])
        if len(na) >= 3 and len(nt) >= 3:
            indice[na.split(" ")[0]].append((na, nt, d, pos))
            if corto:
                nc = normalizar(re.sub(corto, "", d["artista"]))
                indice["titulo", nt.split(" ")[0]].append((na, nc if " " in nc else na, nt, d))
    return indice


_RX_COMILLAS = re.compile(r"[‘'“\"](.+?)(?:[,.]?[’'”\"](?=\W|$)|$)")


def _por_titulo_entre_comillas(texto: str, ta: str, indice: dict, fecha: str | None) -> dict | None:
    """N9.81-F2-17: el titular dice el título entre comillas y al artista por su nombre corto («Marcus King … ‘Darling Blue’», firmado The Marcus King Band),
    o el artista entero y el título abreviado («Murry Hammond … ‘Trail Songs’»: Trail Songs of the Deep). Solo con la reseña cerca de la salida."""
    for q in _RX_COMILLAS.findall(texto) if fecha else ():
        nq = normalizar(q)
        for na, nc, nt, d in indice.get(("titulo", nq.split(" ")[0]), ()):
            if len(d.get("fecha") or "") != 10:
                continue
            dias = abs((dt.date.fromisoformat(fecha) - dt.date.fromisoformat(d["fecha"])).days)
            breve, largo = sorted((nq, nt), key=len)
            abreviado = " " in breve and largo.startswith(breve + " ") and not re.search(r"\d{4}", largo[len(breve):])      # con un año detrás es otro disco (un concierto)
            if (nq == nt and dias <= 120 and f" {nc} " in ta) or (abreviado and dias <= 60 and f" {na} " in ta):
                return d
    return None


def _nombra_al_homonimo(t: str, nombre: str, disco: dict, fecha: str | None, dias: int = 60) -> bool:
    """N9.594: un disco que se llama como su grupo («TEN», «Nite», «The Rose») necesita más que el nombre suelto en el titular («Celebrates Ten Years»):
    que salga dos veces, que diga «self-titled» o que acabe en «on NOMBRE (album review)»; y la reseña, cerca de la salida."""
    if fecha and disco.get("fecha") and disco.get("fecha_exacta", True) \
            and abs((dt.date.fromisoformat(fecha) - dt.date.fromisoformat(disco["fecha"])).days) > dias:
        return False
    n = re.escape(nombre)
    return len(re.findall(rf"(?<= ){n}(?= )", t)) > 1 or re.search(rf" (self titled|eponymous) | on {n} (album review )?$", t) is not None


def emparejar_mencion(texto: str | None, indice: dict[str, list[tuple]], fecha: str | None = None) -> dict | None:
    """Disco cuyo artista y título normalizados aparecen enteros (como palabras) en el titular. Si encajan varios,
    el de nombre más largo (el más específico) y, a igualdad, el primero de la lista. El artista también vale en posesivo («Ghost Wolf’s Iron Gold»)."""
    t = f" {normalizar(texto)} "
    ta = t + normalizar(re.sub(r"['’`]s\b", "", texto or "")) + " "
    mejor = None
    for palabra in set(ta.split()):
        for na, nt, d, pos in indice.get(palabra, ()):
            if f" {na} " in ta and f" {nt} " in t and (na != nt or _nombra_al_homonimo(t, na, d, fecha)):
                clave = (-(len(na) + len(nt)), pos)
                if mejor is None or clave < mejor[0]:
                    mejor = (clave, d)
    return mejor[1] if mejor else _por_titulo_entre_comillas(texto or "", ta, indice, fecha)


def _escribir(p, datos):
    """Escritura atómica (R2): se escribe a un fichero temporal y se renombra; un corte no deja el JSON truncado."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    guardar_json(p, datos, ensure_ascii=False, indent=1, default=_iso)


if __name__ == "__main__":
    sys.exit(main() or 0)
