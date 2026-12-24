"""Orquestador de fases, reanudable:  python -m scraper.pipeline [--incremental] [--nueva] [--git]

Ejecuta en orden recoger → enriquecer → criticas → clasificar → mapear → clasificar → informe → web.
Cada fase es un proceso aparte y su resultado queda en archivos (data/, docs/, site/), así
que si la ejecución se corta (reinicio de la máquina, límite de tiempo de la Action, error
de red), al relanzar este mismo comando se sigue por la primera fase que no terminó.

  --incremental  recogida semanal (solo relee las últimas semanas de cada fuente)
  --nueva        empieza de cero aunque haya una ejecución a medias
  --git          tras cada fase, guarda los cambios en git y los sube (para la Action)
  --solo-reanudar  si no hay una ejecución a medias, no hace nada (para un aviso diario)
  --fases=A,B    solo esas fases; con un menos delante (--fases=-recoger,-portadas), todas menos esas. Las demás se dan por hechas
  --desde=FASE   empieza una ejecución nueva por esa fase (las anteriores se dan por hechas)
  --humo         prueba de humo (N9.81-H): todas las fases con ventanas y límites pequeños; su estado, aparte (scraper/humo.py).
                 Con --subir-humo guarda los datos en la rama `datos-humo` (nunca en `datos` ni `main`) y no publica nada.

El estado está en data/estado_pipeline.json. Las ejecuciones manuales (--fases, --desde, --solo, --fechas) escriben el suyo en
data/estado_pipeline_manual.json: nunca pisan una ejecución completa a medias (N9.84/A4).

Códigos de salida: 0 terminado · 1 una fase falló · 2 parámetro no válido · 75 PARADA PARCIAL (por tiempo: TERM de `timeout`);
el estado queda `parcial` y la siguiente ejecución continúa. Cada fase se lanza con scraper.punto_control (vacía sus cachés al recibir
TERM) y, con --git, las cachés pequeñas se suben cada 30 min y al parar (A3)."""
from __future__ import annotations

import datetime as dt
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time

from . import candidatos_io, datos_io
from .config import RAIZ, cargar_config, ruta
from .fases import cargar_fases, modulo_existe
from .estado import desviacion_pct, estimado_inicial
from .http import guardar_json

# (nombre, módulo, argumentos), en orden topológico. N9.323: salen de data/fases.yaml (scraper/fases.py); si falta, la lista de siempre.
# "mapear" resuelve etiquetas nuevas sin LLM; después se vuelve a clasificar para aprovecharlas.
FASES = cargar_fases()
# Valores por defecto; los reales salen de data/config.yaml → persistencia (N9.84/A21)
CADUCIDAD_DIAS = 7          # una ejecución a medias más antigua no se reanuda: se empieza otra (cada reanudación renueva el plazo: «renovada»)
GIT_RUTAS = ["data", "docs", "site/img", "site/index.html"]   # index.html: la previa de la portada depende de los datos
CODIGO_PARCIAL = 75
FUERA_DE_GIT = {"cache_http": "data/cache/http", "cache_lecturas": "data/cache/lecturas", "indice_volcado_mb": "data/cache/volcado_mb.jsonl.gz",
                "indice_volcado_artistas": "data/cache/volcado_artistas.jsonl.gz", "indice_detalles_mb": "data/cache/volcado_detalles.db",
                "almacen_datos": "data/almacen_datos.db"}

_CANDADO_GIT = threading.Lock()      # el hilo de subida periódica y el hilo principal no usan git a la vez
_PARANDO = threading.Event()         # ha llegado SIGTERM (la parada por tiempo)
_hijo: subprocess.Popen | None = None
_t_term: float | None = None


def _pers(config: dict | None = None) -> dict:
    return ((config if config is not None else cargar_config()).get("persistencia") or {})


NADA = 3          # código de salida: no había nada que reanudar; semanal.yml no valida ni publica (N9.562)


def codigo_parcial(config: dict | None = None) -> int:
    return int(_pers(config).get("codigo_parcial", CODIGO_PARCIAL))


def _rel(p: str) -> str | None:
    """Ruta relativa a la raíz del repositorio (None si queda fuera de ella)."""
    r = os.path.relpath(p, RAIZ) if os.path.isabs(p) else p
    return None if r.startswith("..") else r.replace(os.sep, "/").rstrip("/")


def rutas_fuera_de_git(config: dict | None = None) -> list[str]:
    """A1: cachés que no van a git (viajan en la caché de Actions): 127.000 páginas rompían el checkout y la propia caché."""
    config = config if config is not None else cargar_config()
    claves = _pers(config).get("fuera_de_git") or list(FUERA_DE_GIT)
    rutas = config.get("rutas") or {}
    return [r for r in (_rel(rutas.get(k) or FUERA_DE_GIT.get(k, "")) for k in claves) if r]


NO_CRITICAS = ["informe", "referencias", "auditoria"]


def fases_no_criticas(config: dict | None = None) -> list[str]:
    """D.1.1/D.6.2: fases cuyo fallo no detiene la ejecución (data/config.yaml → persistencia.fases_no_criticas)."""
    return list(_pers(config).get("fases_no_criticas", NO_CRITICAS))


def rutas_de_git(config: dict | None = None) -> list[str]:
    return list(_pers(config).get("git_rutas") or GIT_RUTAS)


def ficheros_de_contratos(contratos: dict | None = None) -> list[str]:
    """N9.301: claves de `rutas` que cada fase declara en data/contratos.yaml → `escribe: [fichero:<clave>]` (sin repetir, en orden de fase)."""
    if contratos is None:
        from .almacen import _leer_contratos
        contratos = _leer_contratos()
    claves: list[str] = []
    for c in ((contratos or {}).get("fases") or {}).values():
        for e in (c or {}).get("escribe") or []:
            tipo, _, k = str(e).partition(":")
            if tipo == "fichero" and k and k not in claves:
                claves.append(k)
    return claves


def rutas_punto_control(config: dict | None = None, contratos: dict | None = None) -> list[str]:
    """Ficheros que se suben en cada punto de control: los que cada fase declara en data/contratos.yaml (`escribe: fichero:<clave>`, N9.301)
    más las cachés pequeñas de `persistencia.punto_control.caches` (MusicBrainz 24 MB, etiquetas extra 16 MB…). Nunca lo de `fuera_de_git`."""
    config = config if config is not None else cargar_config()
    claves = list((_pers(config).get("punto_control") or {}).get("caches") or [])
    claves += [k for k in ficheros_de_contratos(contratos) if k not in claves]
    fuera = set(rutas_fuera_de_git(config))
    rutas = config.get("rutas") or {}
    r = [_rel(rutas[k]) for k in claves if rutas.get(k)]
    return list(dict.fromkeys(x for x in r if x and x not in fuera))


def ahora() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def identidad_ejecucion(modo: str | None = None) -> dict:
    """N9.102-1d: quién escribió un estado, para poder comparar cargas. `id` es el de la Action (GITHUB_RUN_ID-intento) o, en local,
    el inicio de la ejecución del pipeline (NOVEDADES_EJECUCION) o la hora; `rama` la de la Action o la de git."""
    e = os.environ
    id_ = f"{e['GITHUB_RUN_ID']}-{e.get('GITHUB_RUN_ATTEMPT', '1')}" if e.get("GITHUB_RUN_ID") else f"local-{e.get('NOVEDADES_EJECUCION') or ahora()}"
    rama = e.get("GITHUB_REF_NAME") or e.get("GITHUB_HEAD_REF")
    if not rama:
        try:
            rama = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=RAIZ, capture_output=True, text=True, timeout=10).stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            rama = None
    out = {"id": id_, "rama": rama, "sha": (e.get("GITHUB_SHA") or "")[:10] or None, "fecha": ahora()}
    if modo:
        out["modo"] = modo
    return out


def sumar_servicios(volcados: list[dict]) -> dict[str, dict[str, int]]:
    """Suma los contadores por web (red, cache, 304, 404_cache, errores) de varios volcados de fase."""
    tot: dict[str, dict[str, int]] = {}
    for v in volcados:
        for host, c in (v or {}).items():
            t = tot.setdefault(host, {})
            for k, n in c.items():
                t[k] = t.get(k, 0) + int(n)
    return tot


def cargar_estado(p: str) -> dict | None:
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError):
        return None


def ejecucion_vigente(estado: dict | None, modo: str, hoy: dt.datetime, dias: int | None = None) -> bool:
    """¿Hay una ejecución a medias del mismo modo y reciente que se pueda continuar?"""
    if not estado or estado.get("modo") != modo or estado.get("terminada"):
        return False
    try:
        inicio = dt.datetime.fromisoformat(estado["inicio"])
        if estado.get("renovada"):                  # N9.302: el plazo cuenta desde la última reanudación, no desde el primer arranque
            inicio = max(inicio, dt.datetime.fromisoformat(estado["renovada"]))
    except (KeyError, ValueError):
        return False
    return hoy - inicio < dt.timedelta(days=CADUCIDAD_DIAS if dias is None else dias)


def a_medias_igual(estado: dict | None, modo: str, pedido: dict | None, hoy: dt.datetime, dias: int | None = None) -> bool:
    """N9.601: una carga «a la carta» cortada por tiempo se continúa si se vuelve a pedir lo mismo. El 23-dic la relectura de 31 fuentes se paró
    en la última fase y, al relanzarse sola, empezó otra vez por leer las revistas. Si terminó, falló o se pidió otra cosa, empieza de nuevo."""
    return bool(estado and estado.get("parcial") and estado.get("pedido") == pedido and ejecucion_vigente(estado, modo, hoy, dias))


def reanudar(estado: dict) -> None:
    hechas = [n for n, v in estado["fases"].items() if v.get("estado") == "hecha"]
    print(f"Se reanuda la ejecución del {estado['inicio']} (hechas: {', '.join(hechas) or 'ninguna'})", flush=True)
    estado.pop("parcial", None)
    estado.pop("motivo_parcial", None)
    estado["renovada"] = ahora()                # N9.302: una carga de varias pasadas no caduca mientras se siga reanudando


def sha_del_codigo() -> str | None:
    """N9.454: la versión del código con la que corre la carga. En la Action es la de `main` (se copia sobre `datos` con `ramas sincronizar`),
    no la de GITHUB_SHA ni la de HEAD, que es la de los datos."""
    for ref in (["origin/main"] if os.environ.get("GITHUB_ACTIONS") else []) + ["HEAD"]:
        try:
            r = subprocess.run(["git", "rev-parse", "--short=10", "--verify", "-q", ref], cwd=RAIZ, capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            return None
        if r.returncode == 0:
            return r.stdout.strip() or None
    return None


def apuntar_pasada(estado: dict) -> None:
    """Quién y con qué código hizo cada pasada de esta ejecución. No se fija el código entre pasadas: el 21-dic convino que una reanudación
    trajera los arreglos; así un resultado raro se puede explicar."""
    pasada = {"id": identidad_ejecucion()["id"], "codigo": sha_del_codigo(), "fecha": ahora()}
    previas = estado.setdefault("pasadas", [])
    if previas and previas[-1].get("codigo") != pasada["codigo"]:
        print(f"El código ha cambiado desde la pasada anterior: {previas[-1].get('codigo')} → {pasada['codigo']}", flush=True)
    estado["pasadas"] = (previas + [pasada])[-50:]


def nueva_ejecucion(modo: str) -> dict:
    inicio = ahora()
    os.environ["NOVEDADES_EJECUCION"] = inicio          # las fases (hijos) llevan la misma identidad
    return {"modo": modo, "inicio": inicio, "terminada": False, "fases": {}, "ejecucion": identidad_ejecucion(modo)}


def pendientes(estado: dict) -> list[tuple[str, str, list[str]]]:
    return [f for f in FASES if estado["fases"].get(f[0], {}).get("estado") != "hecha"]


def apartar_enormes(max_mb: float) -> list[str]:
    """N9.487: GitHub rechaza la subida ENTERA si un solo fichero pasa de 100 MB, y la carga dejaría de guardarse. El que se acerca se deja
    fuera de este guardado (se queda la versión anterior) con un error a la vista, y lo demás se sube."""
    r = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=d", "-z"], cwd=RAIZ, capture_output=True, text=True)
    enormes = [f for f in r.stdout.split("\0") if f and os.path.isfile(os.path.join(RAIZ, f)) and os.path.getsize(os.path.join(RAIZ, f)) > max_mb * 1048576]
    for f in enormes:
        print(f"::error title=Fichero demasiado grande para GitHub::{f} pesa {os.path.getsize(os.path.join(RAIZ, f)) / 1048576:.0f} MB (tope {max_mb:.0f}): "
              "no se sube y se queda la versión anterior; lo demás sí", flush=True)
        subprocess.run(["git", "reset", "-q", "--", f], cwd=RAIZ, check=False)
    return enormes


def git_guardar(mensaje: str, rutas: list[str] | None = None, config: dict | None = None) -> None:
    """Guarda y sube los datos. Si el remoto tiene commits nuevos, los integra y reintenta.

    A1 (N9.84): las cachés de páginas y lecturas NO se añaden (el `-f` fuerza lo ignorado, pero con esas rutas excluidas) y,
    si una rama las tenía ya versionadas, se sacan del índice con `git rm --cached` (los ficheros siguen en disco)."""
    config = config if config is not None else cargar_config()
    fuera = rutas_fuera_de_git(config) + list(_pers(config).get("se_rehace") or [])
    extra = []
    try:                                        # N9.81-H: el fichero único de candidatos (al 111 % de 50 MiB) se parte antes de subir, también en paradas parciales
        p_cand = os.path.join(RAIZ, (config.get("rutas") or {}).get("candidatos", "data/candidatos.json"))
        if candidatos_io.migrar(p_cand):
            extra = [_rel(p_cand), _rel(candidatos_io.carpeta(p_cand))]
    except Exception as e:                      # noqa: BLE001 — nunca impide guardar lo demás
        print(f"(candidatos sin trocear: {type(e).__name__}: {e})", flush=True)
    base = [r for r in (rutas or rutas_de_git(config)) if os.path.exists(os.path.join(RAIZ, r))]
    if rutas is not None:
        base += [r for r in extra if r and r not in base]
    # `….nuevo` y `….viejo` son temporales de candidatos_io.escribir: nunca van a git
    ignorar = [":(exclude,glob)**/*.nuevo/**", ":(exclude,glob)**/*.viejo/**", ":(exclude,glob)**/*.db-wal", ":(exclude,glob)**/*.db-shm"]
    with _CANDADO_GIT:
        if base:
            subprocess.run(["git", "add", "-A", "-f", "--", *base, *[f":(exclude){r}" for r in fuera], *ignorar], cwd=RAIZ, check=False)
        if fuera and rutas is None:
            subprocess.run(["git", "rm", "-r", "--cached", "-q", "--ignore-unmatch", "--", *fuera], cwd=RAIZ, check=False)
        apartar_enormes(float(_pers(config).get("git_max_mb", 95)))
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=RAIZ).returncode == 0:
            return
        subprocess.run(["git", "commit", "-q", "-m", mensaje], cwd=RAIZ, check=True)
        reintentos = int(_pers(config).get("git_reintentos", 4))
        for intento in range(reintentos):
            if subprocess.run(["git", "push", "-q"], cwd=RAIZ).returncode == 0:
                return
            subprocess.run(["git", "pull", "-q", "--no-rebase", "--no-edit"], cwd=RAIZ, check=False)
            from .unir_main import resolver_union_en_curso      # conflictos en datos generados: gana lo recogido aquí
            resolver_union_en_curso()
            time.sleep(2 ** (intento + 1))
        raise RuntimeError(f"no se pudo subir a git tras {reintentos} intentos")


def guardar_cierre(estado: dict, mensaje: str, config: dict | None = None) -> bool:
    """N9.537: guarda al cerrar una fase. Si la red falla, el commit queda hecho en local, se apunta el aviso y lo sube la fase siguiente;
    la última subida («ejecución terminada») sí falla a la vista si tampoco puede."""
    try:
        git_guardar(mensaje, config=config)
        return True
    except (RuntimeError, OSError, subprocess.CalledProcessError) as e:
        estado.setdefault("avisos", []).append(f"no se pudo subir «{mensaje}»: {e}")
        print(f"::warning title=Subida pendiente::{mensaje}: {e}. Se vuelve a intentar al acabar la fase siguiente.", flush=True)
        return False


def punto_de_control(mensaje: str, p_estado: str, config: dict | None = None) -> bool:
    """A3: commit ligero con el estado de la ejecución y las cachés pequeñas. Nunca para el trabajo: devuelve False si falla."""
    config = config if config is not None else cargar_config()
    rutas = [r for r in [_rel(p_estado), "docs/estado.md", *rutas_punto_control(config)] if r]
    try:
        from .punto_control import preparar_copia
        if not preparar_copia(config) and os.path.exists(os.path.join(RAIZ, (config.get("rutas") or {}).get("almacen") or "data/novedades.db")):
            print("!! El almacén estaba ocupado: este punto de control va sin lo último que se ha escrito; lo lleva el siguiente", flush=True)      # N9.102-P3: el fichero del almacén (WAL) se copia completo
        git_guardar(mensaje, rutas=rutas, config=config)
        return True
    except Exception as e:                       # noqa: BLE001
        print(f"(punto de control no subido: {type(e).__name__}: {e})", flush=True)
        return False


def aviso_lentitud(fase: str, segundos: float, estimado: float | None, veces: float = 2) -> str | None:
    if not estimado or segundos < 600 or segundos <= estimado * veces:
        return None
    return f"{fase} lleva {segundos / 60:.0f} min y la última vez tardó {estimado / 60:.0f}"


class SubidaPeriodica:
    """A3: mientras una fase sigue en marcha, sube las cachés pequeñas cada N minutos (una carga que muere de golpe pierde como mucho ese rato)."""

    def __init__(self, cada_seg: float, accion):
        self._fin, self._accion, self._cada = threading.Event(), accion, cada_seg
        self._hilo = threading.Thread(target=self._bucle, daemon=True)

    def _bucle(self) -> None:
        while not self._fin.wait(self._cada):
            try:
                self._accion()
            except Exception as e:               # noqa: BLE001
                print(f"(subida periódica fallida: {type(e).__name__}: {e})", flush=True)

    def __enter__(self):
        if self._cada > 0:
            self._hilo.start()
        return self

    def __exit__(self, *a):
        self._fin.set()
        if self._hilo.is_alive():
            self._hilo.join(120)


def _al_recibir_term(signum, frame) -> None:
    """Parada por tiempo: se avisa a la fase en marcha (vaciará sus cachés) y no se arrancan más fases."""
    global _t_term
    _PARANDO.set()
    _t_term = _t_term or time.time()
    h = _hijo
    if h is not None and h.poll() is None:
        try:
            h.send_signal(signal.SIGTERM)
        except OSError:
            pass


def _correr(argv: list[str], espera_parada: float = 90) -> int:
    """Ejecuta una fase como proceso aparte. Tras SIGTERM le da `espera_parada` s para vaciar sus cachés y luego la mata."""
    global _hijo
    _hijo = subprocess.Popen(argv, cwd=RAIZ)
    try:
        while True:
            try:
                return _hijo.wait(timeout=1)
            except subprocess.TimeoutExpired:
                if _t_term and time.time() - _t_term > espera_parada:
                    _hijo.kill()
    finally:
        _hijo = None


def contar_ficheros_nuevos(carpeta: str, desde: float) -> int:
    """A7: páginas/lecturas escritas en la caché desde `desde` (cada fichero nuevo es una llamada real; lo ya guardado no cuenta)."""
    n = 0
    for _raiz, _dirs, ficheros in os.walk(carpeta):
        for f in ficheros:
            try:
                if os.stat(os.path.join(_raiz, f)).st_mtime >= desde:
                    n += 1
            except OSError:
                pass
    return n


def metricas_por_fuente(servicios: dict, config: dict) -> dict:
    """N9.103-1.1: por fuente de recogida, sus peticiones (red/caché/304/hallados/no hallados, ms, bytes: las de su web) junto a lo que
    aportó (items leídos, páginas). Las fuentes que comparten web repiten los números de la web."""
    from urllib.parse import urlparse
    from .http import _sin_www
    est = cargar_estado(ruta(config["rutas"]["estado_fuentes"])) or {}
    out = {}
    for fid, f in (est.get("fuentes") or {}).items():
        host = _sin_www(urlparse(f.get("web") or "").netloc)
        out[fid] = {"web": host, "items": f.get("items", 0), "paginas": f.get("paginas", 0), **(servicios.get(host) or {})}
    return out


def registrar_metricas(estado: dict, config: dict | None = None, maximo: int = 52) -> dict:
    """A7: añade esta ejecución al histórico data/metricas_carga.json (segundos y llamadas reales por fase). Devuelve el registro."""
    config = config if config is not None else cargar_config()
    fases = {n: {"segundos": v.get("segundos", 0), "llamadas_nuevas": v.get("cache_nuevos", 0), "estado": v.get("estado"),
                 **({"servicios": v["servicios"]} if v.get("servicios") else {})}      # N9.102-1a: red y caché por web en cada fase
             for n, v in (estado.get("fases") or {}).items() if v.get("segundos") is not None}
    servicios = sumar_servicios([f.get("servicios") for f in fases.values()])
    reg = {"inicio": estado.get("inicio"), "fin": ahora(), "modo": estado.get("modo"), "terminada": bool(estado.get("terminada")),
           "ejecucion": estado.get("ejecucion"), "segundos": sum(f["segundos"] for f in fases.values()),
           "llamadas_nuevas": sum(f["llamadas_nuevas"] for f in fases.values()),
           "llamadas_red": sum(c.get("red", 0) for c in servicios.values()),
           "llamadas_cache": sum(c.get("cache", 0) + c.get("304", 0) + c.get("404_cache", 0) for c in servicios.values()),
           "servicios": servicios, "fases": fases}
    try:
        reg["por_fuente"] = metricas_por_fuente(servicios, config)
    except Exception:                                       # noqa: BLE001 — una métrica nunca para la carga
        reg["por_fuente"] = {}
    p = ruta((config.get("rutas") or {}).get("metricas_carga", "data/metricas_carga.json"))
    hist = cargar_estado(p)
    hist = hist if isinstance(hist, dict) and isinstance(hist.get("ejecuciones"), list) else {"ejecuciones": []}
    hist["ejecuciones"] = [e for e in hist["ejecuciones"] if e.get("inicio") != reg["inicio"]] + [reg]
    hist["ejecuciones"] = hist["ejecuciones"][-maximo:]
    guardar_json(p, hist, ensure_ascii=False, indent=1)
    return reg


def resumen_en_action(estado: dict) -> None:
    """N9.317: métricas por fase en el resumen de la Action (GITHUB_STEP_SUMMARY); sin Action no hace nada y nunca falla."""
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if not destino:
        return
    try:
        from .estado import resumen_fases_md
        with open(destino, "a", encoding="utf-8") as f:
            f.write(resumen_fases_md(estado))
    except Exception:                                       # noqa: BLE001
        pass


def escribir_estado() -> None:
    """docs/estado.md al día (qué está hecho, en marcha y pendiente) sin que el usuario tenga que preguntar."""
    from .estado import escribir_sin_fallar
    escribir_sin_fallar()


def _guardar(p_estado: str, estado: dict) -> None:
    guardar_json(p_estado, estado, ensure_ascii=False, indent=1)


def _cerrar_parcial(p_estado: str, estado: dict, config: dict, git: bool, nombre: str | None, motivo: str) -> int:
    """A4: parada por tiempo (o parada parcial de una fase). El estado queda `parcial` (no `terminada`), se sube con las cachés
    pequeñas y el código de salida es el de «parcial» para que el workflow no lo muestre como un éxito silencioso."""
    if nombre:
        estado["fases"].setdefault(nombre, {}).update({"estado": "parcial", "fin": ahora()})
    estado.update({"parcial": True, "motivo_parcial": motivo, "parada": ahora(), "terminada": False})
    _guardar(p_estado, estado)
    try:                                                    # N9.447: las cifras también se escriben al parar, no solo al terminar
        registrar_metricas(estado, config)
        resumen_en_action(estado)
    except Exception as e:                                  # noqa: BLE001
        print(f"(métricas no guardadas: {type(e).__name__}: {e})", flush=True)
    escribir_estado()
    if git:
        punto_de_control(f"Datos ({estado.get('modo')}): punto de control, parada parcial en {nombre or 'entre fases'}", p_estado, config)
    print(f"!! PARADA PARCIAL ({motivo}) en {nombre or 'entre fases'}: la siguiente ejecución continuará desde aquí.", flush=True)
    return codigo_parcial(config)


def main(args: list[str] | None = None) -> int:
    args = sys.argv[1:] if args is None else args
    anterior = None
    if threading.current_thread() is threading.main_thread():
        anterior = signal.signal(signal.SIGTERM, _al_recibir_term)
    _PARANDO.clear()
    try:
        return _main(args)
    finally:
        if anterior is not None:
            signal.signal(signal.SIGTERM, anterior)


def _main(args: list[str]) -> int:
    global _t_term
    _t_term = None
    if "--humo" in args:                                    # N9.81-H: prueba rápida de punta a punta (scraper/humo.py)
        from .humo import ejecutar
        return ejecutar(args)
    modo = "incremental" if "--incremental" in args else "completa"
    config = cargar_config()
    rutas = config["rutas"]
    p_estado = ruta(rutas.get("estado_pipeline", "data/estado_pipeline.json"))
    p_principal = p_estado
    estado = cargar_estado(p_estado)
    dias = int(_pers(config).get("caducidad_ejecucion_dias", CADUCIDAD_DIAS))
    utc = lambda: dt.datetime.now(dt.timezone.utc)
    if "--solo-reanudar" in args:
        if not estado or estado.get("terminada") or not ejecucion_vigente(estado, estado.get("modo"), utc(), dias):
            # 5-dic: GitHub no lanzó la recogida del sábado. Si la última recogida completa tiene más de una semana,
            # la revisión diaria hace la semanal (incremental) en vez de no hacer nada.
            # N9.517: el usuario quitó la semanal el 19-dic, pero esto la volvía a lanzar sola a los 8 días: ahora solo con persistencia.semanal_automatica.
            if not _pers(config).get("semanal_automatica"):
                print("No hay ninguna ejecución a medias: nada que reanudar (la recogida semanal automática está quitada).", flush=True)
                return NADA
            p_fu = ruta(rutas.get("estado_fuentes", "data/estado_fuentes.json"))
            fecha = (json.load(open(p_fu, encoding="utf-8")).get("fecha") if os.path.exists(p_fu) else None) or "2000-01-01"
            dias_sin = (dt.date.today() - dt.date.fromisoformat(fecha[:10])).days
            if dias_sin <= int((config.get("validacion") or {}).get("datos_max_dias", 8)) - 1:
                print("No hay ninguna ejecución a medias: nada que reanudar.", flush=True)
                return NADA
            print(f"La última recogida es de hace {dias_sin} días (¿no se lanzó la del sábado?): hago la semanal.", flush=True)
            args = [a for a in args if a != "--solo-reanudar"] + ["--incremental", "--nueva"]
            return _main(args)
        modo = estado["modo"]
    desde = next((a.split("=", 1)[1] for a in args if a.startswith("--desde=")), None)
    opcion = lambda n: next((a.split("=", 1)[1] for a in args if a.startswith(f"--{n}=")), None)
    solo_fases, solo_fuentes, fechas = opcion("fases"), opcion("solo"), opcion("fechas")
    if "--recalcular" in args and not solo_fases:           # N9.477: aplicar reglas nuevas a lo ya leído, sin volver a las revistas
        solo_fases = ",".join(_pers(config).get("fases_recalculo") or [])
    # A4: una ejecución «a la carta» (--fases/--desde/--solo/--fechas) lleva su propio estado y no pisa el de la carga completa a medias
    manual = bool(solo_fases or desde or solo_fuentes or fechas)
    pedido = {"fases": solo_fases, "desde": desde, "solo": solo_fuentes, "fechas": fechas} if manual else None
    previa = None
    if manual:
        p_estado = ruta(rutas.get("estado_pipeline_manual", "data/estado_pipeline_manual.json"))
        previa = cargar_estado(p_estado)
    if manual and "--nueva" not in args and a_medias_igual(previa, modo, pedido, utc(), dias):
        estado = previa
        reanudar(estado)
    elif solo_fases:
        # Caso de uso «solo estas fases» (p. ej. --fases=mapear,clasificar_2,web): las demás se dan por hechas
        pedidas = solo_fases.split(",")
        nombres = [f[0] for f in FASES]
        if all(x.startswith("-") for x in pedidas):      # N9.655: «--fases=-recoger,-portadas» = todas menos esas
            fuera = [x[1:] for x in pedidas]
            pedidas = [n for n in nombres if n not in fuera] + [x for x in fuera if x not in nombres]
        malas = [x for x in pedidas if x not in nombres]
        if malas:
            print(f"Fases desconocidas: {', '.join(malas)}. Fases: {', '.join(nombres)}", flush=True)
            return 2
        estado = nueva_ejecucion(modo)
        for n in nombres:
            if n not in pedidas:
                estado["fases"][n] = {"estado": "hecha", "nota": "no pedida (--fases)", "fin": ahora()}
    elif desde:
        nombres = [f[0] for f in FASES]
        if desde not in nombres:
            print(f"Fase desconocida: {desde}. Fases: {', '.join(nombres)}", flush=True)
            return 2
        estado = nueva_ejecucion(modo)
        for n in nombres[:nombres.index(desde)]:
            estado["fases"][n] = {"estado": "hecha", "nota": "dada por hecha (--desde)", "fin": ahora()}
    elif manual:
        estado = nueva_ejecucion(modo)                      # --solo / --fechas sueltos: toda la tubería, pero con estado propio
    elif "--nueva" in args or not ejecucion_vigente(estado, modo, utc(), dias):
        if modo == "completa" and "--git" in args and "--con-motivo" not in args and datos_io.existe(config, "candidato"):
            print("Ya hay discos leídos: una carga completa son unas 13 horas y casi nunca hace falta. Para ponerse al día, modo=incremental; para aplicar "
                  "reglas nuevas, modo=recalcular; para releer un tramo o unas fuentes, `fechas` y `solo`. Si de verdad hace falta, escribe el `motivo`.", flush=True)
            return 2
        estado = nueva_ejecucion(modo)
    else:
        reanudar(estado)
    if manual:
        estado["manual"], estado["pedido"] = True, pedido
        print(f"Ejecución a la carta: su estado va a {os.path.basename(p_estado)} (el de {os.path.basename(p_principal)} no se toca).", flush=True)
    apuntar_pasada(estado)
    _guardar(p_estado, estado)
    git = "--git" in args
    os.environ["NOVEDADES_EJECUCION"] = estado.get("inicio") or ahora()
    estado.setdefault("ejecucion", identidad_ejecucion(modo))
    env_previo = dict(os.environ) if os.environ.get("NOVEDADES_METRICAS_FASE") else {}      # si ya viene dado (modo humo), no se pisa
    carpeta_metricas = tempfile.mkdtemp(prefix="metricas_fases_")           # fuera del repositorio: no se guarda en git
    pc = _pers(config).get("punto_control") or {}
    espera_parada = float(pc.get("espera_parada_seg", 90))
    cada = float(pc.get("cada_minutos", 30)) * 60 if git else 0

    for nombre, modulo, extra in pendientes(estado):
        if _PARANDO.is_set():
            return _cerrar_parcial(p_estado, estado, config, git, None, "tiempo")
        if nombre == "validar" and _pers(config).get("se_rehace") and not os.path.exists(os.path.join(RAIZ, "site/data/discos.json")):
            print("La web no está hecha en esta máquina (no se guarda en `datos`): se genera antes de validar.", flush=True)
            _correr([sys.executable, "-u", "-m", "scraper.punto_control", "scraper.web"], espera_parada)
        if not modulo_existe(modulo):                       # N9.537: antes se daba por hecha y la carga acababa en verde sin esa fase
            estado["fases"][nombre] = {"estado": "fallida", "nota": f"no existe el módulo {modulo}", "fin": ahora()}
            _guardar(p_estado, estado)
            print(f"!! La fase {nombre} no se puede hacer: no existe el módulo {modulo}.", flush=True)
            return 1
        argv = [sys.executable, "-u", "-m", "scraper.punto_control", modulo, *extra]
        if nombre == "recoger":
            # la completa también conserva lo recogido antes (--fusionar): fuentes como Heavy Harmonies solo enseñan lo
            # añadido hace poco y, al releer de cero, los discos de meses atrás desaparecían (153 el 6-dic)
            argv.append("--incremental" if modo == "incremental" else "--fusionar")
            # casos de uso: unas pocas fuentes y/o un tramo de fechas (un mes, un año, la semana que viene)
            if solo_fuentes:
                argv.append(f"--solo={solo_fuentes}")
            if fechas:
                argv.append(f"--fechas={fechas}")
        print(f"== {nombre} ({ahora()})", flush=True)
        previa = estado["fases"].get(nombre) or {}          # N9.447: si ya se había empezado en otra pasada, su tiempo y sus peticiones se suman
        previa = previa if previa.get("estado") in ("parcial", "fallida", "en_curso") else {}
        estado["fases"][nombre] = {"estado": "en_curso", "inicio": ahora(), "segundos": previa.get("segundos", 0),
                                   **({"servicios": previa["servicios"]} if previa.get("servicios") else {})}
        est0 = None
        try:                                                # N9.317: estimado al empezar = lo que tardó la última vez
            est0 = estimado_inicial((cargar_estado(ruta((config.get("rutas") or {}).get("metricas_carga", "data/metricas_carga.json"))) or {}).get("ejecuciones"), nombre)
            if est0:
                estado["fases"][nombre]["estimado_seg"] = round(est0)
        except Exception:                                   # noqa: BLE001 — una métrica nunca para la carga
            pass
        _guardar(p_estado, estado)
        escribir_estado()
        if git:
            # A4: el estado `en_curso` llega a git ANTES de empezar la fase (si la carga muere, la diaria sabe dónde estaba)
            punto_de_control(f"Datos ({modo}): empieza la fase {nombre}", p_estado, config)
        t0 = time.time()
        vol_fase = os.path.join(carpeta_metricas, f"{nombre}.json")           # N9.102-1a: contadores de red/caché que vuelca la fase al acabar
        if "NOVEDADES_METRICAS_FASE" not in env_previo:
            os.environ["NOVEDADES_METRICAS_FASE"] = vol_fase
        lento = {"avisado": False}

        def cada_rato():
            if not lento["avisado"] and (aviso := aviso_lentitud(nombre, time.time() - t0 + previa.get("segundos", 0), est0, float(pc.get("aviso_veces_estimado", 2)))):
                lento["avisado"] = True                      # N9.476: el 21-dic se estimaron 49 min y pasaron 5 h sin un aviso
                print(f"::warning title=Fase más lenta de lo normal::{aviso}", flush=True)
            punto_de_control(f"Datos ({modo}): punto de control en la fase {nombre}", p_estado, config)
        with SubidaPeriodica(cada, cada_rato):
            r = _correr(argv, espera_parada)
        fase = estado["fases"][nombre]
        fase.update({"fin": ahora(), "segundos": previa.get("segundos", 0) + round(time.time() - t0), "pasadas": previa.get("pasadas", 0) + 1})
        fase["desviacion_pct"] = desviacion_pct(fase.get("estimado_seg"), fase["segundos"])      # N9.317: estimado frente a real
        if "NOVEDADES_METRICAS_FASE" not in env_previo:
            os.environ.pop("NOVEDADES_METRICAS_FASE", None)
            vol = cargar_estado(vol_fase) or {}
            if vol.get("unidades"):                         # N9.317: unidades hechas y totales que la fase vuelca (si las sabe)
                fase["unidades"] = vol["unidades"]
            if vol.get("hosts"):
                fase["servicios"] = sumar_servicios([previa.get("servicios"), vol["hosts"]])
                fase["peticiones"] = previa.get("peticiones", 0) + vol.get("peticiones", 0)
                estado["contadores"] = sumar_servicios([f.get("servicios") for f in estado["fases"].values()])
        try:
            fase["cache_nuevos"] = previa.get("cache_nuevos", 0) + sum(contar_ficheros_nuevos(os.path.join(RAIZ, r), t0) for r in rutas_fuera_de_git(config))
        except Exception:                                   # noqa: BLE001 — una métrica nunca para la carga
            pass
        if r == codigo_parcial(config) or (_PARANDO.is_set() and r != 0):
            return _cerrar_parcial(p_estado, estado, config, git, nombre, "tiempo" if _PARANDO.is_set() else "parcial")
        if r != 0 and nombre in fases_no_criticas(config):
            # D.1.1/D.6.2: informe, referencias y auditoría son de control: si fallan, se apunta el aviso y la ejecución sigue
            # (antes un fallo de `informe` impedía `validar`, `auditoria` y el aviso). No se reintentan en la reanudación.
            fase.update({"estado": "hecha", "aviso": f"fase no crítica: falló (código {r})", "codigo": r})
            estado.setdefault("avisos", []).append(f"{nombre}: falló (código {r}); no es crítica y la ejecución siguió")
            print(f"!! La fase {nombre} ha fallado (código {r}) pero no es crítica: sigo.", flush=True)
            _guardar(p_estado, estado)
            escribir_estado()
            if git:
                guardar_cierre(estado, f"Datos ({modo}): fase {nombre} fallida (no crítica)", config)
            continue
        if r != 0:
            fase["estado"] = "fallida"
            fase["codigo"] = r
            _guardar(p_estado, estado)
            escribir_estado()
            if git:
                punto_de_control(f"Datos ({modo}): la fase {nombre} ha fallado (código {r})", p_estado, config)
            print(f"!! La fase {nombre} ha fallado (código {r}). Al relanzar se seguirá desde aquí.", flush=True)
            return 1
        fase["estado"] = "hecha"
        resumen_en_action(estado)
        _guardar(p_estado, estado)
        escribir_estado()
        if git:
            guardar_cierre(estado, f"Datos ({modo}): fase {nombre}", config)
    if _PARANDO.is_set():                                   # TERM durante la última fase, ya terminada
        return _cerrar_parcial(p_estado, estado, config, git, None, "tiempo")
    estado["terminada"] = True
    estado["fin"] = ahora()
    estado.pop("parcial", None)
    _guardar(p_estado, estado)
    try:
        registrar_metricas(estado, config)
    except Exception as e:                                  # noqa: BLE001
        print(f"(métricas no guardadas: {type(e).__name__}: {e})", flush=True)
    escribir_estado()
    if git:
        git_guardar(f"Datos ({modo}): ejecución terminada", config=config)
    print("== Terminado", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
