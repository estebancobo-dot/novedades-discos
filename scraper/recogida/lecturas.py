"""Lo que se guarda de cada lectura de una fuente (para no repetirla) y su salud: caídas, aportación y bloqueos nuevos."""
from __future__ import annotations

import dataclasses
import datetime as dt
import glob
import hashlib
import json
import os
from collections import Counter, defaultdict

from .. import origenes
from ..http import guardar_json
from ..lectores import Item, ResultadoFuente
from ..util import clave_nombre


def log(*a):
    print(*a, flush=True)


def _iso(d):
    return d.isoformat() if isinstance(d, dt.date) else d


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


def leer_desde(previa: dict | None, normal: dt.date, completa: dt.date, margen_dias: int) -> dt.date:
    """N9.675: desde qué día se relee UNA fuente en la carga semanal. Eran siempre 21 días: con la fuente caída o sin cargas más tiempo, lo de en medio no se
    leía nunca. Ahora, desde su última lectura buena menos un margen; una fuente que no se ha leído nunca, la ventana entera."""
    if not previa:
        return completa
    if bien := previa.get("leida_bien"):
        return max(completa, min(normal, dt.date.fromisoformat(bien) - dt.timedelta(days=margen_dias)))
    desde = previa.get("lectura_desde")          # estado escrito antes de que existiera `leida_bien`: lo que se intentó leer la última vez
    return max(completa, min(normal, dt.date.fromisoformat(desde))) if desde else normal


def leida_bien(previa: dict | None, res: ResultadoFuente, desde: dt.date, hoy: dt.date) -> str | None:
    """Hasta qué día está leída una fuente sin huecos. Una lectura caída, bloqueada, vacía o cortada por un error no cuenta; tampoco la que empieza después
    de donde se quedó la última buena (`--fechas`). `fin`: «cortada» = la web bloqueó o dejó de contestar a media paginación (estado «aviso»)."""
    antes = (previa or {}).get("leida_bien")
    cortada = res.fin in ("error_http", "cortada") and not (res.fecha_min and res.fecha_min <= desde)
    if res.estado not in ("ok", "aviso", "sin_novedades") or cortada or (antes and desde.isoformat() > antes):
        return antes
    return max(antes or "", (res.leida or hoy.isoformat())[:10])


def _huella(cfg: dict, ventana) -> str:
    """Cambia si cambia la definición de la fuente o el tramo a leer (`ventana`: ver `ventana_huella`; una fecha también vale)."""
    from ..lectores import VERSION_LECTURA     # y si cambia lo que sacan los lectores (VERSION_LECTURA)
    return hashlib.sha1(json.dumps([cfg, ventana.isoformat() if hasattr(ventana, 'isoformat') else ventana, VERSION_LECTURA], sort_keys=True, default=str).encode()).hexdigest()


def guardar_lectura(carpeta: str, res: ResultadoFuente, huella: str, desde: dt.date | None = None) -> None:
    os.makedirs(carpeta, exist_ok=True)
    res.leida = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    items = [{k: _iso(v) for k, v in dataclasses.asdict(it).items()} for it in res.items]
    guardar_json(os.path.join(carpeta, f"{res.id}.json"),
                 {"leida": res.leida, "huella": huella, "desde": _iso(desde),
                  "estado": res.estado, "detalle": res.detalle, "paginas": res.paginas, "items": items,
                  "fin": res.fin, "fecha_min": _iso(res.fecha_min), "leidas": res.leidas, "duplicados": res.duplicados,
                  "anteriores": res.anteriores, "aviso": res.aviso, "muestra": res.muestra},
                 ensure_ascii=False)


def cargar_lectura(carpeta: str, id_: str, huella: str, horas: float, horas_aviso: float = 0, desde: dt.date | None = None) -> ResultadoFuente | None:
    """La lectura guardada, si es de la misma definición, reciente y correcta ("ok"); si no, None. La que leyó pero con un aviso vale `horas_aviso`
    (N9.655: al reanudar se volvía a leer entera; en Deezer son miles de peticiones).
    Una lectura vacía, bloqueada o con error se vuelve a hacer (puede ser algo pasajero). Con `desde`, tiene que haber empezado ese día o antes: va aquí y no
    en la huella, porque ese día cambia al pasar la medianoche y una carga reanudada releía todas las fuentes."""
    p = os.path.join(carpeta, f"{id_}.json")
    if horas <= 0 or not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        edad = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(d["leida"])
        validez = {"ok": horas, "aviso": min(horas, horas_aviso)}.get(d["estado"], 0)
        if d.get("huella") != huella or edad > dt.timedelta(hours=validez) or validez <= 0 or (desde and (d.get("desde") or "9999") > desde.isoformat()):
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


def cuenta_en_historial(res: ResultadoFuente, contada: str | None, tramo: bool = False) -> bool:
    """N9.535: una lectura hecha antes de un corte y reutilizada al reanudar cuenta igual, una sola vez (se conoce por su momento).
    Con `--fechas` (`tramo`) se lee un trozo a propósito: ni se compara con una lectura entera ni entra en su media (23-dic: 335 frente a 2.991)."""
    if res.estado == "caida" or tramo:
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


def semanas_cortas(items: list[Item], conocidos: list[dict], fuente: str, desde: dt.date, hoy: dt.date, cfg: dict | None = None) -> str | None:
    """N9.679: semanas de estreno de las que esta fuente ya había dado muchos discos y ahora trae menos de `fraccion_minima`. El total no lo ve: en diciembre de 2026
    Pause & Play cambió de formato, la semana del 21 de agosto pasó de 61 discos a 1 y la fuente seguía dando miles. Cuenta con la fecha que dio la propia fuente (`salida`)."""
    cfg = cfg or {}
    lunes = lambda f: f - dt.timedelta(days=f.weekday())
    ahora = Counter(lunes(i.fecha) for i in items if i.fecha and i.fecha_tipo == "lanzamiento")
    antes = Counter(lunes(dt.date.fromisoformat(f["salida"])) for d in conocidos for f in d.get("fuentes") or [] if f["id"] == fuente and f.get("salida"))
    mal = [f"{s} ({ahora[s]} de {n})" for s, n in sorted(antes.items())
           if lunes(desde) < s <= hoy and n >= float(cfg.get("minimo_semana", 10)) and ahora[s] < n * float(cfg.get("fraccion_minima", 0.5))]
    return f"semanas con muchos menos discos que antes: {', '.join(mal[:6])}" if mal else None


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


def lo_mas_nuevo(f: dict, res, hoy: dt.date) -> str:
    """N9.608 (mensaje 513): «ok · 432 items» no decía que lo último era de hace un mes. Fecha de lo más nuevo ya salido y, si es viejo, cómo empieza la página."""
    fechas = [x for i in res.items if (x := i.fecha_publicacion or i.fecha) and x <= hoy]
    if f.get("rol") not in ("resena", "listado", "noticia") or not (fechas or res.muestra):
        return ""
    dias = (hoy - max(fechas)).days if fechas else None
    texto = f"lo más nuevo: {max(fechas)}" if fechas else "nada ya salido"
    return texto + (f" · ¿ha cambiado? {res.muestra}" if res.muestra and (dias is None or dias > int(f.get("frescura_dias") or 21)) else "")


def bloqueadas_nuevas(ahora: dict, antes: dict) -> dict[str, str]:
    """{nombre: motivo} de las fuentes que hoy no se dejan leer (bloqueada o prohibida) y en la recogida anterior sí."""
    mal = ("bloqueada", "prohibida")
    return {v.get("nombre") or k: f"{v['estado']}: {(v.get('detalle') or '').strip()[:120]}" for k, v in ahora.items()
            if v.get("estado") in mal and (antes.get(k) or {}).get("estado") not in mal}


def caidas_para_parcial(n: int, config: dict) -> bool:
    """A18: ¿hay tantas fuentes sin respuesta (red caída) que la recogida debe acabar parcial?"""
    tope = int((config.get("recogida") or {}).get("fuentes_caidas_para_parcial", 3))
    return tope > 0 and n >= tope


def sellos_de_lo_leido(discos: list[dict], carpeta: str) -> int:
    """N9.692: el sello que se guardó antes de apuntar de dónde salía es de una fuente si está, igual y para ese disco, en lo que leímos de alguna. → cuántos."""
    clave = lambda x: (clave_nombre(x.get("artista") or ""), clave_nombre(x.get("titulo") or ""))
    faltan = {clave(d): d for d in discos if origenes.sin_dueno(d, "sello")}
    for p in sorted(glob.glob(os.path.join(glob.escape(carpeta), "*.json"))) if faltan else []:
        for i in (_leer(p) or {}).get("items") or []:
            d = i.get("sello") and faltan.get(clave(i))
            if d and d["sello"] == i["sello"]:
                d["sello_origen"] = "fuente"
    return sum(bool(d.get("sello_origen")) for d in faltan.values())


def _leer(p: str):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _escribir(p, datos):
    """Escritura atómica (R2): se escribe a un fichero temporal y se renombra; un corte no deja el JSON truncado."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    guardar_json(p, datos, ensure_ascii=False, indent=1, default=_iso)
