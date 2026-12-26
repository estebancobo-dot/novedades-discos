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

import argparse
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
from .estado import desviacion_pct, estimado_inicial, mas_larga
from .http import guardar_json

# (nombre, módulo, argumentos), en orden topológico. N9.323: salen de data/fases.yaml (scraper/fases.py); si falta, la lista de siempre.
# "mapear" resuelve etiquetas nuevas sin LLM; después se vuelve a clasificar para aprovecharlas.
FASES = cargar_fases()
# Valores por defecto; los reales salen de data/config.yaml → persistencia (N9.84/A21)
CADUCIDAD_DIAS = 7          # una ejecución a medias más antigua no se reanuda: se empieza otra (cada fase que avanza renueva el plazo: «renovada»)
GIT_RUTAS = ["data", "docs", "site/img", "site/index.html"]   # index.html: la previa de la portada depende de los datos
CODIGO_PARCIAL = 75
FUERA_DE_GIT = {"cache_http": "data/cache/http", "cache_lecturas": "data/cache/lecturas", "indice_volcado_mb": "data/cache/volcado_mb.jsonl.gz",
                "indice_volcado_artistas": "data/cache/volcado_artistas.jsonl.gz", "indice_detalles_mb": "data/cache/volcado_detalles.db",
                "almacen_datos": "data/almacen_datos.db", "almacen": "data/novedades.db"}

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


def leer_ejecucion(p: str) -> tuple[dict | None, bool]:
    """(estado de una ejecución, ¿estaba roto?). Uno cortado o vacío se aparta (`….roto`) y se dice: se tomaba por «no hay nada a medias» y la
    carga se perdía en silencio (N9.675)."""
    if not os.path.exists(p):
        return None, False
    try:
        with open(p, encoding="utf-8") as f:
            e = json.load(f)
        if isinstance(e, dict) and isinstance(e.get("fases"), dict):
            return e, False
        motivo = "no dice sus fases"
    except (ValueError, OSError) as err:
        motivo = f"{type(err).__name__}: {err}"
    os.replace(p, p + ".roto")
    print(f"::error title=Estado de la carga ilegible::{os.path.basename(p)} ({motivo}): se aparta como {os.path.basename(p)}.roto", flush=True)
    return None, True


def ejecucion_vigente(estado: dict | None, modo: str, hoy: dt.datetime, dias: int | None = None, max_fallos: int = 3) -> bool:
    """¿Hay una ejecución a medias del mismo modo y reciente que se pueda continuar? Si una fase ha fallado `max_fallos` veces, no: seguir por ella
    volvería a fallar y, mientras, la semanal hacía solo lo que faltaba, sin leer las revistas."""
    if not estado or estado.get("modo") != modo or estado.get("terminada") or any(f.get("fallos", 0) >= max_fallos for f in (estado.get("fases") or {}).values()):
        return False
    try:
        inicio = dt.datetime.fromisoformat(estado["inicio"])
        if estado.get("renovada"):                  # N9.302: el plazo cuenta desde la última fase que avanzó, no desde el primer arranque
            inicio = max(inicio, dt.datetime.fromisoformat(estado["renovada"]))
    except (KeyError, ValueError):
        return False
    return hoy - inicio < dt.timedelta(days=CADUCIDAD_DIAS if dias is None else dias)


def a_medias_igual(estado: dict | None, modo: str, pedido: dict | None, hoy: dt.datetime, dias: int | None = None) -> bool:
    """N9.601: una carga «a la carta» cortada (por tiempo o de golpe) se continúa si se vuelve a pedir lo mismo. El 23-dic la relectura de 31 fuentes
    se paró en la última fase y, al relanzarse sola, empezó otra vez por leer las revistas. Si terminó, falló o se pidió otra cosa, empieza de nuevo."""
    cortada = estado and (estado.get("parcial") or any(f.get("estado") == "en_curso" for f in estado["fases"].values()))
    return bool(cortada and estado.get("pedido") == pedido and ejecucion_vigente(estado, modo, hoy, dias))


def reanudar(estado: dict) -> None:
    hechas = [n for n, v in estado["fases"].items() if v.get("estado") == "hecha"]
    print(f"Se reanuda la ejecución del {estado['inicio']} (hechas: {', '.join(hechas) or 'ninguna'})", flush=True)
    estado.pop("parcial", None)
    estado.pop("motivo_parcial", None)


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


NO_PEDIDA, DADA_POR_HECHA = "no pedida (--fases)", "dada por hecha (--desde)"


def pendientes(estado: dict) -> list[tuple[str, str, list[str]]]:
    """Desde la primera sin hacer, todas: cada fase usa lo que deja la anterior, así que una fase nueva puesta a mitad de una carga obliga a repetir
    las de detrás. Las que no se pidieron, no."""
    r = []
    for f in FASES:
        v = estado["fases"].get(f[0], {})
        if v.get("estado") != "hecha" or (r and v.get("nota") not in (NO_PEDIDA, DADA_POR_HECHA)):
            r.append(f)
    return r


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


def _git(orden: list[str], tope: float) -> int:
    """Una orden de git que se corta a los `tope` segundos con todos sus hijos (código 124): una subida colgada dejaba la carga parada sin decir nada."""
    p = subprocess.Popen(["git", *orden], cwd=RAIZ, start_new_session=True)
    try:
        return p.wait(tope)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        print(f"::warning title=Git colgado::«git {orden[0]}» no terminó en {tope:.0f} s y se ha cortado", flush=True)
        return 124


def _anadir(rutas: list[str], pers: dict, tope: float) -> None:
    """`git add`, con el fallo a la vista: con el cerrojo que deja un git muerto no se añadía nada, la carga decía «sin cambios» y acababa en verde
    sin guardar (N9.675). El cerrojo se quita si nadie lo ha soltado en `git_cerrojo_seg`: aquí git solo lo usa esta carga."""
    cerrojo = os.path.join(RAIZ, ".git", "index.lock")
    for _ in range(2):
        if (codigo := _git(["add", "-A", "-f", "--", *rutas], tope)) == 0:
            return
        if not os.path.exists(cerrojo):
            break
        time.sleep(max(0.0, float(pers.get("git_cerrojo_seg", 60)) - (time.time() - os.path.getmtime(cerrojo))))
        if os.path.exists(cerrojo):
            os.remove(cerrojo)
            print("::warning title=Cerrojo de git::Lo dejó un git que murió a medias: se ha quitado", flush=True)
    raise RuntimeError(f"git add ha fallado (código {codigo}): no se ha guardado nada")


def git_guardar(mensaje: str, rutas: list[str] | None = None, config: dict | None = None) -> None:
    """Guarda y sube los datos. Si el remoto tiene commits nuevos, los integra y reintenta. Si no puede, lanza RuntimeError: nunca en silencio.

    A1 (N9.84): las cachés de páginas y lecturas NO se añaden (el `-f` fuerza lo ignorado, pero con esas rutas excluidas) y,
    si una rama las tenía ya versionadas, se sacan del índice con `git rm --cached` (los ficheros siguen en disco)."""
    config = config if config is not None else cargar_config()
    pers = _pers(config)
    tope = float(pers.get("git_tope_seg", 600))
    fuera = rutas_fuera_de_git(config) + list(pers.get("se_rehace") or [])
    extra = []
    try:                                        # N9.81-H: el fichero único de candidatos (al 111 % de 50 MiB) se parte antes de subir, también en paradas parciales
        p_cand = os.path.join(RAIZ, (config.get("rutas") or {}).get("candidatos", "data/candidatos.json"))
        if candidatos_io.migrar(p_cand):
            extra = [_rel(p_cand), _rel(candidatos_io.carpeta(p_cand))]
    except Exception as e:                      # noqa: BLE001 — nunca impide guardar lo demás
        print(f"(candidatos sin trocear: {type(e).__name__}: {e})", flush=True)
    from .punto_control import preparar_copia
    if not preparar_copia(config) and os.path.exists(os.path.join(RAIZ, (config.get("rutas") or {}).get("almacen") or "data/novedades.db")):
        print("::warning title=Lo consultado a MusicBrainz::no se ha podido pasar a sus ficheros; lo lleva la subida siguiente", flush=True)
    base = [r for r in (rutas or rutas_de_git(config)) if os.path.exists(os.path.join(RAIZ, r))]
    if rutas is not None:
        base += [r for r in extra if r and r not in base]
    # `….nuevo` y `….viejo` son temporales de candidatos_io.escribir: nunca van a git
    ignorar = [":(exclude,glob)**/*.nuevo/**", ":(exclude,glob)**/*.viejo/**", ":(exclude,glob)**/*.db-wal", ":(exclude,glob)**/*.db-shm", ":(exclude,glob)**/*.db.trozos"]
    with _CANDADO_GIT:
        if base:
            _anadir([*base, *[f":(exclude){r}" for r in fuera], *ignorar], pers, tope)
        if fuera and rutas is None:
            _git(["rm", "-r", "--cached", "-q", "--ignore-unmatch", "--", *fuera], tope)
        apartar_enormes(float(pers.get("git_max_mb", 95)))
        if _git(["diff", "--cached", "--quiet"], tope) != 0:
            if codigo := _git(["commit", "-q", "-m", mensaje], tope):
                raise RuntimeError(f"git commit ha fallado (código {codigo})")
        else:                                   # nada nuevo, pero puede quedar sin subir lo de una vez anterior en que falló la red
            r = subprocess.run(["git", "rev-list", "--count", "@{u}..HEAD"], cwd=RAIZ, capture_output=True, text=True)
            if r.returncode or r.stdout.strip() == "0":
                return
        reintentos = int(pers.get("git_reintentos", 4))
        for intento in range(reintentos):
            if (codigo := _git(["push", "-q"], tope)) == 0:
                return
            if codigo == 124 or _git(["pull", "-q", "--no-rebase", "--no-edit"], tope) == 124:
                raise RuntimeError("git se ha quedado colgado al subir: el envío queda hecho aquí y lo sube el guardado siguiente")      # repetir gastaba el tiempo de cerrar la carga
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
        git_guardar(mensaje, rutas=rutas, config=config)
        return True
    except Exception as e:                       # noqa: BLE001
        print(f"(punto de control no subido: {type(e).__name__}: {e})", flush=True)
        return False


def aviso_lentitud(fase: str, segundos: float, estimado: float | None, veces: float = 2) -> str | None:
    if not estimado or segundos < 600 or segundos <= estimado * veces:
        return None
    return f"{fase} lleva {segundos / 60:.0f} min y lo más que ha tardado en las últimas cargas son {estimado / 60:.0f}"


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


FUERA_DE_TIEMPO = 124          # como `timeout`: la fase pasó de su tope


def _correr(argv: list[str], espera_parada: float = 90, tope: float | None = None) -> int:
    """Ejecuta una fase como proceso aparte. Tras SIGTERM, o si pasa de `tope` segundos, se le avisa, se le dan `espera_parada` s para vaciar sus
    cachés y luego se la mata."""
    global _hijo
    t0, avisada = time.time(), None
    _hijo = subprocess.Popen(argv, cwd=RAIZ)
    try:
        while True:
            try:
                r = _hijo.wait(timeout=1)
                return FUERA_DE_TIEMPO if avisada and not _t_term else r
            except subprocess.TimeoutExpired:
                if tope and not avisada and time.time() - t0 > tope:
                    print(f"::error title=Fase colgada::pasa de su tope de {tope / 60:.0f} min y se para", flush=True)
                    avisada = time.time()
                    _hijo.terminate()
                if (desde := _t_term or avisada) and time.time() - desde > espera_parada:
                    _hijo.kill()
    finally:
        _hijo = None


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
    fases = {n: {"segundos": v.get("segundos", 0), "estado": v.get("estado"),
                 **({"servicios": v["servicios"]} if v.get("servicios") else {})}      # N9.102-1a: red y caché por web en cada fase
             for n, v in (estado.get("fases") or {}).items() if v.get("segundos") is not None}
    servicios = sumar_servicios([f.get("servicios") for f in fases.values()])
    reg = {"inicio": estado.get("inicio"), "fin": ahora(), "modo": estado.get("modo"), "terminada": bool(estado.get("terminada")),
           "ejecucion": estado.get("ejecucion"), "segundos": sum(f["segundos"] for f in fases.values()),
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
    except SystemExit as e:                                 # argparse: una opción mal escrita (o su ayuda)
        return int(e.code or 0)
    finally:
        if anterior is not None:
            signal.signal(signal.SIGTERM, anterior)


def _opciones(args: list[str]) -> argparse.Namespace:
    """Una opción mal escrita o vacía es un error: `--incremenal` lanzaba una carga completa y `--fases=` vacío, las 16 fases."""
    def con_valor(v: str) -> str:
        if not v.strip():
            raise argparse.ArgumentTypeError("vacío")
        return v
    a = argparse.ArgumentParser(prog="python -m scraper.pipeline", allow_abbrev=False, formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__)
    for n in ("incremental", "nueva", "git", "solo-reanudar", "recalcular", "con-motivo"):
        a.add_argument(f"--{n}", action="store_true")
    for n in PEDIDO:
        a.add_argument(f"--{n}", type=con_valor)
    return a.parse_args(args)


PEDIDO = ("fases", "desde", "solo", "fechas")          # lo que distingue una carga «a la carta» de otra


def _apartada(p_estado: str, modo: str) -> str:
    raiz, ext = os.path.splitext(p_estado)
    return f"{raiz}_{modo}{ext}"


def _que_reanudar(config: dict, vigente) -> tuple[dict, str] | int:
    """La revisión diaria (`--solo-reanudar`): sigue la carga a medias; si no la hay, la «a la carta» que se cortó (el workflow decía «lo sigue la
    ejecución diaria» y no era verdad) o la completa que apartó la semanal. → (estado, su fichero) o el código con el que salir."""
    p, p_manual = _p_estado(config), _p_estado(config, manual=True)
    estado, roto = leer_ejecucion(p)
    if estado and vigente(estado, estado.get("modo")):
        return estado, p
    manual, roto_m = leer_ejecucion(p_manual)
    if manual and a_medias_igual(manual, manual.get("modo"), manual.get("pedido"), _utc(), _dias(config)):
        return manual, p_manual
    apartada, _ = leer_ejecucion(_apartada(p, "completa"))
    if apartada and vigente(apartada, "completa"):
        os.replace(_apartada(p, "completa"), p)
        return apartada, p
    if roto or roto_m:
        return 1
    if estado and not estado.get("terminada"):
        print(f"::warning title=Carga abandonada::La carga {estado.get('modo')} del {estado.get('inicio')} no se sigue: caducó o la misma fase ha fallado varias veces", flush=True)
    # 5-dic: GitHub no lanzó la recogida del sábado. Si la última recogida completa tiene más de una semana, la revisión diaria hace la semanal.
    # N9.517: solo con persistencia.semanal_automatica.
    if not _pers(config).get("semanal_automatica"):
        print("No hay ninguna ejecución a medias: nada que reanudar (la recogida semanal automática está quitada).", flush=True)
        return NADA
    fecha = (cargar_estado(ruta(config["rutas"].get("estado_fuentes", "data/estado_fuentes.json"))) or {}).get("fecha") or "2000-01-01"
    dias_sin = (dt.date.today() - dt.date.fromisoformat(fecha[:10])).days
    if dias_sin <= int((config.get("validacion") or {}).get("datos_max_dias", 8)) - 1:
        print("No hay ninguna ejecución a medias: nada que reanudar.", flush=True)
        return NADA
    print(f"La última recogida es de hace {dias_sin} días (¿no se lanzó la del sábado?): hago la semanal.", flush=True)
    return nueva_ejecucion("incremental"), p


def _utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _dias(config: dict) -> int:
    return int(_pers(config).get("caducidad_ejecucion_dias", CADUCIDAD_DIAS))


def _p_estado(config: dict, manual: bool = False) -> str:
    clave = "estado_pipeline_manual" if manual else "estado_pipeline"
    return ruta(config["rutas"].get(clave, f"data/{clave}.json"))


def _a_la_carta(o: argparse.Namespace, modo: str) -> dict | int:
    """Ejecución nueva de `--fases`, `--desde`, `--solo` o `--fechas`: las fases que no se piden se dan por hechas."""
    nombres = [f[0] for f in FASES]
    pedidas, nota = nombres, ""
    if o.fases:                                         # p. ej. --fases=mapear,clasificar_2,web
        pedidas, nota = o.fases.split(","), NO_PEDIDA
        if all(x.startswith("-") for x in pedidas):      # N9.655: «--fases=-recoger,-portadas» = todas menos esas
            fuera = [x[1:] for x in pedidas]
            pedidas = [n for n in nombres if n not in fuera] + [x for x in fuera if x not in nombres]
    elif o.desde:
        pedidas, nota = nombres[nombres.index(o.desde):] if o.desde in nombres else [o.desde], DADA_POR_HECHA
    if malas := [x for x in pedidas if x not in nombres]:
        print(f"Fases desconocidas: {', '.join(malas)}. Fases: {', '.join(nombres)}", flush=True)
        return 2
    estado = nueva_ejecucion(modo)
    estado["fases"] = {n: {"estado": "hecha", "nota": nota, "fin": ahora()} for n in nombres if n not in pedidas}
    return estado


def elegir_ejecucion(o: argparse.Namespace, config: dict) -> tuple[dict, str] | int:
    """Qué carga toca: seguir una a medias o empezar otra. → (su estado, su fichero) o el código con el que salir."""
    modo = "incremental" if o.incremental else "completa"
    vigente = lambda e, m: ejecucion_vigente(e, m, _utc(), _dias(config), int(_pers(config).get("fallos_seguidos_max", 3)))
    if o.solo_reanudar:
        r = _que_reanudar(config, vigente)
        if not isinstance(r, int) and r[0]["fases"]:
            reanudar(r[0])
        return r
    if o.recalcular and not o.fases:                    # N9.477: aplicar reglas nuevas a lo ya leído, sin volver a las revistas
        o.fases = ",".join(_pers(config).get("fases_recalculo") or [])
    pedido = {k: getattr(o, k) for k in PEDIDO}
    if any(pedido.values()):                            # A4: lleva su propio estado y no pisa el de la carga completa a medias
        p = _p_estado(config, manual=True)
        estado, _ = leer_ejecucion(p)
        if not o.nueva and a_medias_igual(estado, modo, pedido, _utc(), _dias(config)):
            reanudar(estado)
        elif isinstance(estado := _a_la_carta(o, modo), int):
            return estado
        estado["manual"], estado["pedido"] = True, pedido
        print(f"Ejecución a la carta: su estado va a {os.path.basename(p)} (el de {os.path.basename(_p_estado(config))} no se toca).", flush=True)
        return estado, p
    p = _p_estado(config)
    estado, _ = leer_ejecucion(p)
    if modo == "completa" and not vigente(estado, modo):         # la que apartó una semanal que llegó a mitad
        guardada, _ = leer_ejecucion(_apartada(p, modo))
        if guardada and vigente(guardada, modo):
            os.replace(_apartada(p, modo), p)
            estado = guardada
    if not o.nueva and vigente(estado, modo):
        reanudar(estado)
        return estado, p
    if modo == "completa" and o.git and not o.con_motivo and datos_io.existe(config, "candidato"):
        print("Ya hay discos leídos: una carga completa son unas 13 horas y casi nunca hace falta. Para ponerse al día, modo=incremental; para aplicar "
              "reglas nuevas, modo=recalcular; para releer un tramo o unas fuentes, `fechas` y `solo`. Si de verdad hace falta, escribe el `motivo`.", flush=True)
        return 2
    if modo != "completa" and vigente(estado, "completa"):       # la semanal pisaba la completa a medias, y esa empezaba de cero
        os.replace(p, _apartada(p, "completa"))
        print("Hay una carga completa a medias: se aparta y sigue cuando acabe esta.", flush=True)
    return nueva_ejecucion(modo), p


def argumentos(nombre: str, modulo: str, extra: list[str], estado: dict) -> list[str]:
    argv = [sys.executable, "-u", "-m", "scraper.punto_control", modulo, *extra]
    if nombre == "recoger":
        # la completa también conserva lo recogido antes (--fusionar): fuentes como Heavy Harmonies solo enseñan lo
        # añadido hace poco y, al releer de cero, los discos de meses atrás desaparecían (153 el 6-dic)
        argv.append("--incremental" if estado["modo"] == "incremental" else "--fusionar")
        # unas pocas fuentes y/o un tramo de fechas (un mes, un año, la semana que viene)
        argv += [f"--{k}={v}" for k in ("solo", "fechas") if (v := (estado.get("pedido") or {}).get(k))]
    return argv


class Carga:
    """Las fases de una ejecución, una detrás de otra."""

    def __init__(self, estado: dict, p_estado: str, config: dict, git: bool):
        self.estado, self.p, self.config, self.git, self.modo = estado, p_estado, config, git, estado["modo"]
        pc = _pers(config).get("punto_control") or {}
        self.espera_parada, self.cada = float(pc.get("espera_parada_seg", 90)), float(pc.get("cada_minutos", 30)) * 60 if git else 0
        self.veces_lenta = float(pc.get("aviso_veces_estimado", 2))
        self.topes = _pers(config).get("tope_fase_min") or {}
        self.metricas_dadas = bool(os.environ.get("NOVEDADES_METRICAS_FASE"))      # si ya viene dado, no se pisa
        self.carpeta_metricas = tempfile.mkdtemp(prefix="metricas_fases_")         # fuera del repositorio: no se guarda en git

    def apuntar(self) -> None:
        _guardar(self.p, self.estado)
        escribir_estado()

    def parcial(self, nombre: str | None, motivo: str = "tiempo") -> int:
        return _cerrar_parcial(self.p, self.estado, self.config, self.git, nombre, motivo)

    def fase(self, nombre: str, modulo: str, extra: list[str]) -> int | None:
        """Hace una fase. → None si se sigue con la siguiente, o el código con el que acaba la ejecución."""
        if _PARANDO.is_set():
            return self.parcial(None)
        if nombre == "validar" and _pers(self.config).get("se_rehace") and not os.path.exists(os.path.join(RAIZ, "site/data/discos.json")):
            print("La web no está hecha en esta máquina (no se guarda en `datos`): se genera antes de validar.", flush=True)
            if r := _correr([sys.executable, "-u", "-m", "scraper.punto_control", "scraper.web"], self.espera_parada):
                print(f"::warning title=Web sin rehacer::falló (código {r}); la validación mira lo que haya", flush=True)
        if not modulo_existe(modulo):                       # N9.537: antes se daba por hecha y la carga acababa en verde sin esa fase
            self.estado["fases"][nombre] = {"estado": "fallida", "nota": f"no existe el módulo {modulo}", "fin": ahora()}
            _guardar(self.p, self.estado)
            print(f"!! La fase {nombre} no se puede hacer: no existe el módulo {modulo}.", flush=True)
            return 1
        print(f"== {nombre} ({ahora()})", flush=True)
        previa = self.estado["fases"].get(nombre) or {}          # N9.447: si ya se había empezado en otra pasada, su tiempo y sus peticiones se suman
        previa = previa if previa.get("estado") in ("parcial", "fallida", "en_curso") else {}
        historial = (cargar_estado(ruta((self.config.get("rutas") or {}).get("metricas_carga", "data/metricas_carga.json"))) or {}).get("ejecuciones")
        fase = self.estado["fases"][nombre] = {"estado": "en_curso", "inicio": ahora(), "segundos": previa.get("segundos", 0),
                                               **{k: previa[k] for k in ("servicios", "fallos") if previa.get(k)}}
        if estimado := estimado_inicial(historial, nombre):       # N9.317: estimado al empezar = lo que tardó la última vez
            fase["estimado_seg"] = round(estimado)
        self.apuntar()
        if self.git:
            # A4: el estado `en_curso` llega a git ANTES de empezar la fase (si la carga muere, la diaria sabe dónde estaba)
            punto_de_control(f"Datos ({self.modo}): empieza la fase {nombre}", self.p, self.config)
        if _PARANDO.is_set():                               # la parada puede llegar mientras se sube ese estado: la fase arrancaba sin enterarse
            return self.parcial(nombre)
        r = self.correr(nombre, argumentos(nombre, modulo, extra, self.estado), previa, mas_larga(historial, nombre))
        if r == codigo_parcial(self.config) or (_PARANDO.is_set() and r != 0):
            self.estado["renovada"] = ahora()
            return self.parcial(nombre, "tiempo" if _PARANDO.is_set() else "parcial")
        if r != 0 and nombre not in fases_no_criticas(self.config):
            fase.update({"estado": "fallida", "codigo": r, "fallos": fase.get("fallos", 0) + 1})
            resumen_en_action(self.estado)
            self.apuntar()
            if self.git:
                punto_de_control(f"Datos ({self.modo}): la fase {nombre} ha fallado (código {r})", self.p, self.config)
            print(f"!! La fase {nombre} ha fallado (código {r}). Al relanzar se seguirá desde aquí.", flush=True)
            return 1
        fase["estado"], self.estado["renovada"] = "hecha", ahora()
        fase.pop("fallos", None)
        que = f"fase {nombre}"
        if r != 0:
            # D.1.1/D.6.2: informe, referencias y auditoría son de control: si fallan, se apunta el aviso y la ejecución sigue
            # (antes un fallo de `informe` impedía `validar`, `auditoria` y el aviso). No se reintentan en la reanudación.
            fase.update({"aviso": f"fase no crítica: falló (código {r})", "codigo": r})
            self.estado.setdefault("avisos", []).append(f"{nombre}: falló (código {r}); no es crítica y la ejecución siguió")
            print(f"!! La fase {nombre} ha fallado (código {r}) pero no es crítica: sigo.", flush=True)
            que += " fallida (no crítica)"
        self.apuntar()
        if self.git:
            guardar_cierre(self.estado, f"Datos ({self.modo}): {que}", self.config)
        return None

    def correr(self, nombre: str, argv: list[str], previa: dict, normal: float | None) -> int:
        """Lanza la fase, sube lo suyo cada rato y apunta lo que ha tardado y pedido."""
        t0, lento = time.time(), {"avisado": False}
        volcado = os.path.join(self.carpeta_metricas, f"{nombre}.json")           # N9.102-1a: contadores de red/caché que vuelca la fase al acabar
        if not self.metricas_dadas:
            os.environ["NOVEDADES_METRICAS_FASE"] = volcado

        def cada_rato():
            if not lento["avisado"] and (aviso := aviso_lentitud(nombre, time.time() - t0 + previa.get("segundos", 0), normal, self.veces_lenta)):
                lento["avisado"] = True                      # N9.476: el 21-dic se estimaron 49 min y pasaron 5 h sin un aviso
                print(f"::warning title=Fase más lenta de lo normal::{aviso}", flush=True)
            punto_de_control(f"Datos ({self.modo}): punto de control en la fase {nombre}", self.p, self.config)
        try:
            with SubidaPeriodica(self.cada, cada_rato):
                r = _correr(argv, self.espera_parada, **({"tope": float(self.topes[nombre]) * 60} if self.topes.get(nombre) else {}))
        finally:
            if not self.metricas_dadas:
                os.environ.pop("NOVEDADES_METRICAS_FASE", None)
        fase = self.estado["fases"][nombre]
        fase.update({"fin": ahora(), "segundos": previa.get("segundos", 0) + round(time.time() - t0), "pasadas": previa.get("pasadas", 0) + 1})
        fase["desviacion_pct"] = desviacion_pct(fase.get("estimado_seg"), fase["segundos"])      # N9.317: estimado frente a real
        vol = {} if self.metricas_dadas else cargar_estado(volcado) or {}
        if vol.get("unidades"):                         # N9.317: unidades hechas y totales que la fase vuelca (si las sabe)
            fase["unidades"] = vol["unidades"]
        if vol.get("hosts"):
            fase["servicios"] = sumar_servicios([previa.get("servicios"), vol["hosts"]])
            fase["peticiones"] = previa.get("peticiones", 0) + vol.get("peticiones", 0)
            self.estado["contadores"] = sumar_servicios([f.get("servicios") for f in self.estado["fases"].values()])
        return r

    def terminar(self) -> int:
        self.estado.update({"terminada": True, "fin": ahora()})
        self.estado.pop("parcial", None)
        _guardar(self.p, self.estado)
        try:
            registrar_metricas(self.estado, self.config)
        except Exception as e:                                  # noqa: BLE001 — una métrica nunca para la carga
            print(f"(métricas no guardadas: {type(e).__name__}: {e})", flush=True)
        resumen_en_action(self.estado)
        escribir_estado()
        if self.git:
            git_guardar(f"Datos ({self.modo}): ejecución terminada", config=self.config)
        print("== Terminado", flush=True)
        return 0


def _main(args: list[str]) -> int:
    global _t_term
    _t_term = None
    if "--humo" in args:                                    # N9.81-H: prueba rápida de punta a punta (scraper/humo.py)
        from .humo import ejecutar
        return ejecutar(args)
    o, config = _opciones(args), cargar_config()
    elegida = elegir_ejecucion(o, config)
    if isinstance(elegida, int):
        return elegida
    estado, p_estado = elegida
    apuntar_pasada(estado)
    _guardar(p_estado, estado)
    os.environ["NOVEDADES_EJECUCION"] = estado.get("inicio") or ahora()
    estado.setdefault("ejecucion", identidad_ejecucion(estado["modo"]))
    carga = Carga(estado, p_estado, config, o.git)
    for f in pendientes(estado):
        if (codigo := carga.fase(*f)) is not None:
            return codigo
    if _PARANDO.is_set():                                   # TERM durante la última fase, ya terminada
        return carga.parcial(None)
    return carga.terminar()


if __name__ == "__main__":
    sys.exit(main())
