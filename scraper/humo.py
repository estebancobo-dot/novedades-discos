"""N9.81-H: modo humo (prueba rápida de punta a punta):  python -m scraper.pipeline --humo [--subir-humo]

Recorre TODAS las fases del pipeline (recoger → … → validar → auditoría) con ventanas y límites pequeños, para comprobar en pocos
minutos que la arquitectura funciona entera antes de lanzar una carga completa. Lo que hace de más respecto a una carga normal:

  1. Mezcla `humo.config` y `humo.fuentes_ajustes` (data/config.yaml) SOLO mientras dura la ejecución sobre data/config.yaml y
     data/fuentes.yaml, y los restaura al acabar (también si algo falla o si el proceso se corta: copia en data/.humo_original_*).
  2. Quita las salidas anteriores (candidatos, discos…) para empezar de cero con un volumen pequeño.
  3. Recoge solo las fuentes de `humo.fuentes` (una de cada lector), los últimos `humo.ventana_dias` días.
  4. Lanza cada fase con `scraper.punto_control` y un tope de tiempo por fase (`humo.max_segundos_fase`); mide segundos, peticiones,
     % de caché y errores por fase (los `Navegador` vuelcan sus contadores al acabar la fase: `punto_control.instalar_metricas`).
  5. Sigue aunque una fase falle (para ver el panorama completo) y al final imprime el resumen, lo escribe en
     `rutas.resumen_humo` y en el resumen de la Action, y sale con 1 si alguna fase falló, si faltan salidas mínimas o si pasó de
     `humo.max_minutos`.
  6. Con --subir-humo guarda los datos SOLO en la rama `humo.rama` (nunca en `datos` ni en `main`) con push forzado. No publica nada.

El ritmo por web (MusicBrainz ≤ 1/s, Bandcamp ≤ 1/4 s, robots.txt y Crawl-delay) lo impone la capa HTTP (`Navegador`) igual que en
la carga real; aquí además se comprueba que las peticiones de red de cada web caben en el tiempo de la fase a su intervalo (aviso)."""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import yaml

from . import almacen, candidatos_io, datos_io
from .config import RAIZ, cargar_config, ruta
from .http import guardar_json

RAMAS_PROHIBIDAS = {"main", "master", "datos"}
ORIGINALES = ("data/config.yaml", "data/fuentes.yaml")


def mezclar(base, extra):
    """Mezcla profunda: los diccionarios se fusionan; cualquier otro valor de `extra` sustituye al de `base`. No toca los originales."""
    if isinstance(base, dict) and isinstance(extra, dict):
        out = dict(base)
        for k, v in extra.items():
            out[k] = mezclar(base[k], v) if k in base else copy.deepcopy(v)
        return out
    return copy.deepcopy(extra)


def config_humo(config: dict) -> dict:
    return config.get("humo") or {}


def aplicar_a_config(config: dict) -> dict:
    """data/config.yaml con los ajustes de `humo.config` encima (sin la propia sección `humo`: así no se anida)."""
    h = config_humo(config)
    return mezclar(config, h.get("config") or {})


def aplicar_a_fuentes(datos: dict, h: dict) -> dict:
    """data/fuentes.yaml con `humo.fuentes_ajustes` mezclados en cada fuente (por id). Un id que no existe es un error claro."""
    ajustes = h.get("fuentes_ajustes") or {}
    ids = {f["id"] for f in datos.get("fuentes", [])}
    faltan = sorted(set(ajustes) - ids)
    if faltan:
        raise ValueError(f"humo.fuentes_ajustes menciona fuentes que no existen: {', '.join(faltan)}")
    out = dict(datos)
    out["fuentes"] = [mezclar(f, ajustes[f["id"]]) if f["id"] in ajustes else f for f in datos.get("fuentes", [])]
    return out


def validar_fuentes(datos: dict, h: dict) -> list[str]:
    """Las fuentes de `humo.fuentes` deben existir y estar activas; devuelve la lista (error claro si no)."""
    activas = {f["id"] for f in datos.get("fuentes", []) if f.get("activa", True)}
    pedidas = list(h.get("fuentes") or [])
    if not pedidas:
        raise ValueError("humo.fuentes está vacío en data/config.yaml")
    malas = [x for x in pedidas if x not in activas]
    if malas:
        raise ValueError(f"humo.fuentes menciona fuentes inexistentes o desactivadas: {', '.join(malas)}")
    return pedidas


class Superposicion:
    """Escribe en disco la config y las fuentes de humo y las restaura siempre al salir (copia en data/.humo_original_* por si el proceso muere)."""

    def __init__(self, raiz: str | None = None):
        self.raiz = raiz or RAIZ          # se lee al crear (no al definir la clase): las pruebas cambian RAIZ y no deben tocar la config real
        self.copias: dict[str, str] = {}

    def _copia(self, rel: str) -> str:
        d, f = os.path.split(rel)
        return os.path.join(self.raiz, d, ".humo_original_" + f)

    def recuperar_si_quedo_a_medias(self) -> None:
        """Si una ejecución anterior murió sin restaurar, las copias mandan."""
        for rel in ORIGINALES:
            c = self._copia(rel)
            if os.path.exists(c):
                shutil.move(c, os.path.join(self.raiz, rel))

    def __enter__(self):
        self.recuperar_si_quedo_a_medias()
        config = yaml.safe_load(open(os.path.join(self.raiz, "data/config.yaml"), encoding="utf-8"))
        h = config_humo(config)
        fuentes = yaml.safe_load(open(os.path.join(self.raiz, "data/fuentes.yaml"), encoding="utf-8"))
        validar_fuentes(fuentes, h)
        nuevos = {"data/config.yaml": aplicar_a_config(config), "data/fuentes.yaml": aplicar_a_fuentes(fuentes, h)}
        for rel in ORIGINALES:
            shutil.copy2(os.path.join(self.raiz, rel), self._copia(rel))
            self.copias[rel] = self._copia(rel)
        for rel, datos in nuevos.items():
            with open(os.path.join(self.raiz, rel), "w", encoding="utf-8") as f:
                yaml.safe_dump(datos, f, allow_unicode=True, sort_keys=False, width=1000)
        return self

    def __exit__(self, *a):
        for rel, c in self.copias.items():
            if os.path.exists(c):
                shutil.move(c, os.path.join(self.raiz, rel))
        self.copias.clear()


def limpiar_salidas(config: dict, claves: list[str]) -> list[str]:
    """Quita las salidas de una carga anterior (`humo.limpiar`: claves de `rutas`). Devuelve lo que quitó."""
    quitadas = []
    for k in claves:
        rel = (config.get("rutas") or {}).get(k)
        if not rel:
            continue
        p = ruta(rel)
        if k == "almacen_datos":                       # N9.102-P4: las tablas del almacén también se vacían (el JSON ya no está, pero el almacén lo recordaría)
            if os.path.isfile(p):
                almacen.cerrar_todos()
                for sufijo in ("", "-wal", "-shm"):
                    if os.path.exists(p + sufijo):
                        os.remove(p + sufijo)
                quitadas.append(os.path.relpath(p, RAIZ))
            continue
        if k == "candidatos":
            d = candidatos_io.carpeta(p)
            if os.path.isdir(d):
                shutil.rmtree(d)
                quitadas.append(os.path.relpath(d, RAIZ))
        if os.path.isfile(p):
            os.remove(p)
            quitadas.append(os.path.relpath(p, RAIZ))
    return quitadas


def ventana(hoy: dt.date, dias: int) -> str:
    return f"{hoy - dt.timedelta(days=dias)}:{hoy}"


# ----------------------------------------------------------------------------------------------- métricas por fase
def resumir_metricas(vol: dict | None) -> dict:
    """Del volcado de contadores de una fase: peticiones, red, caché, errores y % de caché."""
    hosts = (vol or {}).get("hosts") or {}
    red = sum(c.get("red", 0) for c in hosts.values())
    cache = sum(c.get("cache", 0) + c.get("404_cache", 0) for c in hosts.values())
    revalidadas = sum(c.get("304", 0) for c in hosts.values())
    errores = sum(c.get("errores", 0) for c in hosts.values())
    total = red + cache + revalidadas
    return {"peticiones": total, "red": red, "cache": cache, "errores": errores,
            "pct_cache": round(100 * cache / total, 1) if total else None,
            "hosts": {h: c.get("red", 0) for h, c in sorted(hosts.items()) if c.get("red")}}


def avisos_de_ritmo(hosts_red: dict[str, int], segundos: float, intervalos: dict[str, float], defecto: float, tolerancia: float = 1.05) -> list[str]:
    """Comprobación barata del ritmo: N peticiones de red a una web con intervalo I necesitan al menos (N-1)·I segundos.
    Si la fase duró menos, la capa HTTP no estaría respetando el ritmo (aviso; no falla la prueba)."""
    avisos = []
    for host, n in hosts_red.items():
        mejor = None
        for k in intervalos:
            if (host == k or host.endswith("." + k)) and (mejor is None or len(k) > len(mejor)):
                mejor = k
        iv = float(intervalos[mejor]) if mejor else float(defecto)
        minimo = (n - 1) * iv / tolerancia
        if n > 1 and segundos + 1 < minimo:
            avisos.append(f"{host}: {n} peticiones en {segundos:.0f} s con intervalo de {iv} s (hacen falta ≥ {minimo:.0f} s)")
    return avisos


def tabla(fases: list[dict]) -> str:
    cab = f"{'Fase':<18}{'Estado':<12}{'Tiempo':>8}{'Peticiones':>12}{'% caché':>9}{'Errores':>9}"
    filas = [cab, "-" * len(cab)]
    for f in fases:
        pc = "—" if f.get("pct_cache") is None else f"{f['pct_cache']:.0f} %"
        filas.append(f"{f['fase']:<18}{f['estado']:<12}{f['segundos']:>6.0f} s{f.get('peticiones', 0):>12}{pc:>9}{f.get('errores', 0):>9}")
    return "\n".join(filas)


def markdown(res: dict) -> str:
    ic = {"ok": "🟢", "fallo": "🔴", "tiempo": "🔴", "parcial": "🟠"}
    out = [f"### Prueba de humo: {'🟢 TODO BIEN' if res['ok'] else '🔴 HA FALLADO'} · {res['segundos'] / 60:.1f} min (máximo {res['max_minutos']})\n",
           "| Fase | Estado | Tiempo | Peticiones | % caché | Errores |", "|---|---|---:|---:|---:|---:|"]
    for f in res["fases"]:
        pc = "—" if f.get("pct_cache") is None else f"{f['pct_cache']:.0f} %"
        out.append(f"| {f['fase']} | {ic.get(f['estado'], '⚪')} {f['estado']} | {f['segundos']:.0f} s | {f.get('peticiones', 0)} | {pc} | {f.get('errores', 0)} |")
    if res.get("comprobaciones"):
        out += ["", "| Comprobación de salida | Resultado |", "|---|---|"]
        out += [f"| {c['nombre']} | {'🟢' if c['ok'] else '🔴'} {c['detalle']} |" for c in res["comprobaciones"]]
    for t in res.get("problemas", []):
        out.append(f"\n- 🔴 {t}")
    for t in res.get("avisos", []):
        out.append(f"\n- 🟡 {t}")
    return "\n".join(out) + "\n"


# ----------------------------------------------------------------------------------------------- comprobaciones de salida
def _n_json(p: str) -> int | None:
    try:
        d = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return len(d["discos"]) if isinstance(d, dict) and isinstance(d.get("discos"), list) else (len(d) if isinstance(d, list) else None)


def comprobar_salidas(config: dict, h: dict, pedidas: list[str], fases: set[str] | None = None) -> list[dict]:
    """Lo que tiene que haber al final de la tubería para dar la arquitectura por buena (si no, el humo falla con el motivo)."""
    r = config["rutas"]
    mins = h.get("minimos") or {}
    out = []

    def anota(nombre, ok, detalle):
        out.append({"nombre": nombre, "ok": bool(ok), "detalle": detalle})

    nc = len(datos_io.leer(config, "candidato", [])) if datos_io.existe(config, "candidato") else 0
    anota("recoger → candidatos", nc >= int(mins.get("candidatos", 1)), f"{nc} candidatos (mínimo {mins.get('candidatos', 1)})")
    nd = len(datos_io.leer(config, "disco")) if datos_io.existe(config, "disco") else _n_json(ruta(r["discos"]))
    anota("clasificar → discos", (nd or 0) >= int(mins.get("discos", 1)), f"{nd if nd is not None else 'sin fichero'} discos (mínimo {mins.get('discos', 1)})")
    try:
        est = json.load(open(ruta(r["estado_fuentes"]), encoding="utf-8")).get("fuentes", {})
    except (OSError, ValueError):
        est = {}
    ok_f = [i for i in pedidas if (est.get(i) or {}).get("estado") == "ok"]
    minimo_f = int(h.get("minimo_fuentes_ok", len(pedidas)))
    malas = [f"{i}: {(est.get(i) or {}).get('estado', 'sin leer')}" for i in pedidas if i not in ok_f]
    anota("fuentes de humo en «ok»", len(ok_f) >= minimo_f, f"{len(ok_f)} de {len(pedidas)} (mínimo {minimo_f})" + (f"; no ok: {', '.join(malas)}" if malas else ""))
    if fases is None or "web" in fases:
        site = ruta("site/data")
        n_site = sum(len(fs) for _, _, fs in os.walk(site)) if os.path.isdir(site) else 0
        anota("web → site/data", n_site > 0, f"{n_site} ficheros")
    if fases is None or "validar" in fases:
        val = ruta("data/validacion.json")
        anota("validar → data/validacion.json", os.path.exists(val) and time.time() - os.path.getmtime(val) < 6 * 3600,
              "escrito en esta ejecución" if os.path.exists(val) else "falta")
    return out


# ----------------------------------------------------------------------------------------------- git: solo la rama de humo
def guardar_en_rama(config: dict, h: dict) -> bool:
    """Guarda lo escrito (sin cachés de páginas) en la rama de humo con push forzado. Nunca `datos` ni `main`."""
    from .pipeline import rutas_fuera_de_git
    rama = h.get("rama") or "datos-humo"
    if rama in RAMAS_PROHIBIDAS or not rama.startswith("datos-humo"):
        print(f"!! humo.rama={rama!r} no es una rama de humo (debe empezar por «datos-humo»): no se guarda nada.", flush=True)
        return False
    rutas = [r for r in (h.get("git_rutas") or ["data", "docs", "site/data"]) if os.path.exists(os.path.join(RAIZ, r))]
    fuera = rutas_fuera_de_git(config)

    def git(*a, comprobar=True):
        return subprocess.run(["git", *a], cwd=RAIZ, check=comprobar)

    git("checkout", "-q", "-B", rama)
    git("add", "-A", "-f", "--", *rutas, *[f":(exclude){r}" for r in fuera], comprobar=False)
    git("rm", "-r", "--cached", "-q", "--ignore-unmatch", "--", *fuera, comprobar=False)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=RAIZ).returncode != 0:
        git("commit", "-q", "-m", f"Prueba de humo {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC (datos de prueba, no publicar)")
    r = subprocess.run(["git", "push", "-q", "-f", "origin", f"HEAD:refs/heads/{rama}"], cwd=RAIZ)
    print(f"{'Guardado en la rama ' + rama if r.returncode == 0 else '!! No se pudo subir a la rama ' + rama}", flush=True)
    return r.returncode == 0


# ----------------------------------------------------------------------------------------------- guarda del código probado
CODIGO_PROBADO = ("scraper", "data/config.yaml", "data/fuentes.yaml")      # lo que tiene que ser EXACTAMENTE el de la rama que se prueba


def comprobar_codigo(config: dict, sha: str | None, raiz: str = RAIZ) -> list[str]:
    """Guarda de arranque (13-dic-2026: la prueba corrió con el código viejo de `datos` y leyó ~80 fuentes durante 32 min sin que nadie lo notara).
    Devuelve los problemas (vacía = bien): falta `humo` en la config, o, si el workflow da el SHA de la rama que se prueba
    (HUMO_CODIGO_SHA), el árbol de scraper/ y de la config no es idéntico al de ese SHA."""
    problemas = []
    if not config_humo(config):
        problemas.append("falta la sección `humo` en data/config.yaml: no es la configuración de la rama que se prueba")
    if sha:
        r = subprocess.run(["git", "diff", "--quiet", sha, "--", *CODIGO_PROBADO], cwd=raiz, capture_output=True, text=True)
        if r.returncode == 1:
            problemas.append(f"el código en disco (scraper/, data/config.yaml, data/fuentes.yaml) NO es el de la rama probada ({sha[:10]})")
        elif r.returncode != 0:
            problemas.append(f"no se pudo comparar el código con {sha[:10]}: {(r.stderr or '').strip()[:200]}")
    return problemas


def humo_vigente(resumen: dict | None, sha: str | None, ahora: dt.datetime, horas: float = 24) -> tuple[bool, str]:
    """N9.317: ¿vale la última prueba de humo para lanzar una carga larga? Tiene que haber salido bien, con el MISMO SHA de código que
    se va a cargar y hace menos de `horas` (config `humo.vigencia_horas`). Devuelve (vale, motivo)."""
    if not resumen:
        return False, "no hay prueba de humo guardada"
    if not resumen.get("ok"):
        return False, "la última prueba de humo falló"
    if not sha or resumen.get("codigo_sha") != sha:
        return False, "la prueba de humo se hizo con otro código (SHA distinto)"
    try:
        fin = dt.datetime.fromisoformat(str(resumen.get("fin")).replace("Z", "+00:00"))
    except ValueError:
        return False, "la prueba de humo no trae fecha"
    if fin.tzinfo is None:
        fin = fin.replace(tzinfo=dt.timezone.utc)
    if (ahora - fin).total_seconds() > horas * 3600:
        return False, f"la prueba de humo tiene más de {horas:g} h"
    return True, "ok"


# ----------------------------------------------------------------------------------------------- ejecución
def ejecutar(args: list[str]) -> int:
    from . import pipeline as P
    config0 = cargar_config()
    h = config_humo(config0)
    sha = os.environ.get("HUMO_CODIGO_SHA") or None
    print(f"== HUMO: código {sha[:10] if sha else 'local (sin SHA dado)'} · sección humo en la config: {'sí' if h else 'NO'}", flush=True)
    problemas_codigo = comprobar_codigo(config0, sha)
    if problemas_codigo:
        for t in problemas_codigo:
            print(f"!! {t}", flush=True)
        print("!! Se para antes de leer nada: la prueba de humo tiene que usar el código y la config de la rama que se prueba.", flush=True)
        return 2
    rama = h.get("rama") or "datos-humo"
    if "--subir-humo" in args and (rama in RAMAS_PROHIBIDAS or not rama.startswith("datos-humo")):
        print(f"humo.rama={rama!r} no vale: tiene que ser una rama aparte que empiece por «datos-humo».", flush=True)
        return 2
    hoy = dt.date.today()
    t_ini = time.time()
    carpeta_m = None
    res = {"modo": "humo", "inicio": P.ahora(), "codigo_sha": sha, "ok": False, "max_minutos": h.get("max_minutos", 25), "fases": [], "problemas": [], "avisos": []}
    try:
        sup = Superposicion()
        sup.__enter__()
    except (ValueError, OSError) as e:
        print(f"!! {e}", flush=True)
        return 2
    try:
        config = cargar_config()                      # ya con los ajustes de humo
        pedidas = list(h.get("fuentes") or [])
        quitadas = limpiar_salidas(config, list(h.get("limpiar") or []))
        print(f"== HUMO: ventana {ventana(hoy, int(h.get('ventana_dias', 14)))} · fuentes {', '.join(pedidas)} · "
              f"salidas anteriores quitadas: {len(quitadas)} · rama de datos: {rama}", flush=True)
        topes = h.get("max_segundos_fase") or {}
        intervalos = (config.get("peticiones") or {}).get("intervalos") or {}
        # N9.307: con DISCOGS_TOKEN el lector baja el intervalo de Discogs; el aviso de ritmo compara con el que de verdad se usa
        _d = (((config.get("enriquecimiento") or {}).get("etiquetas_extra")) or {}).get("discogs") or {}
        if _d.get("intervalo_con_token") and os.environ.get(_d.get("variable_token", "DISCOGS_TOKEN"), ""):
            intervalos = {**intervalos, "api.discogs.com": float(_d["intervalo_con_token"])}
        iv_def = float((config.get("peticiones") or {}).get("intervalo_por_defecto", 2.0))
        p_estado = ruta(config["rutas"].get("estado_pipeline_humo", "data/estado_pipeline_humo.json"))
        estado = P.nueva_ejecucion("humo")
        estado["humo"] = True
        P._guardar(p_estado, estado)
        carpeta_m = tempfile.mkdtemp(prefix="humo_metricas_")          # fuera del repositorio: no se guarda en la rama
        for nombre, modulo, extra in P.FASES:
            if P._PARANDO.is_set():
                res["problemas"].append("la ejecución recibió TERM (tiempo del trabajo agotado) antes de acabar todas las fases")
                break
            m_ruta = os.path.join(carpeta_m, f"{nombre}.json")
            if os.path.exists(m_ruta):
                os.remove(m_ruta)
            argv = [sys.executable, "-u", "-m", "scraper.punto_control", modulo, *extra]
            if nombre == "recoger":
                argv += [f"--fechas={ventana(hoy, int(h.get('ventana_dias', 14)))}", f"--solo={','.join(pedidas)}"]
            tope = float(topes.get(nombre, topes.get("default", 240)))
            print(f"== {nombre} ({P.ahora()}) · tope {tope:.0f} s", flush=True)
            os.environ["NOVEDADES_METRICAS_FASE"] = m_ruta
            vencido = threading.Event()

            def parar():
                vencido.set()
                hijo = P._hijo
                if hijo is not None and hijo.poll() is None:
                    try:
                        hijo.send_signal(15)
                    except OSError:
                        pass

            reloj = threading.Timer(tope, parar)
            reloj.daemon = True
            reloj.start()
            t0 = time.time()
            try:
                codigo = P._correr(argv, float(((config.get("persistencia") or {}).get("punto_control") or {}).get("espera_parada_seg", 90)))
            finally:
                reloj.cancel()
            seg = time.time() - t0
            try:
                vol = json.load(open(m_ruta, encoding="utf-8"))
            except (OSError, ValueError):
                vol = None
            met = resumir_metricas(vol)
            if vencido.is_set():
                est_f = "tiempo"
                res["problemas"].append(f"la fase {nombre} pasó de su tope de {tope:.0f} s y se paró")
            elif codigo == 0:
                est_f = "ok"
            elif codigo == P.codigo_parcial(config):
                est_f = "parcial"
                res["problemas"].append(f"la fase {nombre} terminó PARCIAL (código {codigo})")
            else:
                est_f = "fallo"
                res["problemas"].append(f"la fase {nombre} FALLÓ (código {codigo})")
            if vol is None:
                res["avisos"].append(f"{nombre}: no dejó contadores de peticiones (no usa la capa HTTP o terminó sin vaciarlos)")
            for a in avisos_de_ritmo(met["hosts"], seg, intervalos, iv_def):
                res["avisos"].append(f"{nombre}: ritmo sospechoso · {a}")
            fila = {"fase": nombre, "estado": est_f, "codigo": codigo, "segundos": round(seg, 1), **{k: v for k, v in met.items() if k != "hosts"}, "red_por_web": met["hosts"]}
            res["fases"].append(fila)
            estado["fases"][nombre] = {"estado": "hecha" if est_f == "ok" else "fallida", "segundos": round(seg), "codigo": codigo, "fin": P.ahora()}
            P._guardar(p_estado, estado)
            print(f"== {nombre}: {est_f} · {seg:.0f} s · {met['peticiones']} peticiones ({met['red']} de red) · "
                  f"caché {'—' if met['pct_cache'] is None else str(met['pct_cache']) + ' %'} · errores {met['errores']}", flush=True)
        os.environ.pop("NOVEDADES_METRICAS_FASE", None)
        res["comprobaciones"] = comprobar_salidas(config, h, pedidas, {f[0] for f in P.FASES})
        for c in res["comprobaciones"]:
            if not c["ok"]:
                res["problemas"].append(f"salida insuficiente · {c['nombre']}: {c['detalle']}")
        res["segundos"] = round(time.time() - t_ini, 1)
        if res["segundos"] > float(res["max_minutos"]) * 60:
            res["problemas"].append(f"tardó {res['segundos'] / 60:.1f} min (máximo {res['max_minutos']})")
        res["ok"] = not res["problemas"]
        res["fin"] = P.ahora()
        estado["terminada"] = res["ok"]
        estado["fin"] = res["fin"]
        P._guardar(p_estado, estado)
        guardar_json(ruta(config["rutas"].get("resumen_humo", "data/resumen_humo.json")), res, ensure_ascii=False, indent=1)
        print("\n" + tabla(res["fases"]), flush=True)
        for c in res["comprobaciones"]:
            print(f"  {'OK ' if c['ok'] else 'MAL'} {c['nombre']}: {c['detalle']}", flush=True)
        for a in res["avisos"]:
            print(f"  aviso: {a}", flush=True)
        for pr in res["problemas"]:
            print(f"  !! {pr}", flush=True)
        print(f"\n== HUMO {'TERMINADO SIN FALLOS' if res['ok'] else 'FALLIDO'} en {res['segundos'] / 60:.1f} min", flush=True)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write(markdown(res))
    finally:
        sup.__exit__()
        if carpeta_m:
            shutil.rmtree(carpeta_m, ignore_errors=True)
    if "--subir-humo" in args:
        guardar_en_rama(cargar_config(), h)
    return 0 if res["ok"] else 1
