"""Orquestador de fases, reanudable:  python -m scraper.pipeline [--incremental] [--nueva] [--git]

Ejecuta en orden recoger → enriquecer → criticas → clasificar → mapear → clasificar → informe → web.
Cada fase es un proceso aparte y su resultado queda en archivos (data/, docs/, site/), así
que si la ejecución se corta (reinicio de la máquina, límite de tiempo de la Action, error
de red), al relanzar este mismo comando se sigue por la primera fase que no terminó.

  --incremental  recogida semanal (solo relee las últimas semanas de cada fuente)
  --nueva        empieza de cero aunque haya una ejecución a medias
  --git          tras cada fase, guarda los cambios en git y los sube (para la Action)
  --solo-reanudar  si no hay una ejecución a medias, no hace nada (para un aviso diario)
  --desde=FASE   empieza una ejecución nueva por esa fase (las anteriores se dan por hechas)

El estado está en data/estado_pipeline.json."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import time

from .config import RAIZ, cargar_config, ruta
from .http import guardar_json

# (nombre, módulo, argumentos). "mapear" resuelve etiquetas nuevas sin LLM; después se
# vuelve a clasificar para aprovecharlas.
FASES = [
    ("recoger", "scraper.recoger", []),
    ("enriquecer", "scraper.enriquecer", []),
    ("criticas", "scraper.criticas_wikipedia", []),   # tabla de críticas de Wikipedia de los discos conocidos
    ("busqueda_inversa", "scraper.busqueda_inversa", []),   # N0.30: pregunta a las revistas de su género por los discos sin reseña
    ("clasificar", "scraper.clasificar", []),
    ("mapear", "scraper.mapear", []),
    ("clasificar_2", "scraper.clasificar", []),
    ("artistas", "scraper.artistas", []),       # origen y discografía (MusicBrainz) y popularidad (ListenBrainz)
    ("informe", "scraper.informe", []),
    ("portadas", "scraper.portadas", []),       # copia a la web las portadas lentas de Cover Art Archive
    ("web", "scraper.web", []),
    ("referencias", "scraper.referencias", []),  # ¿perdemos discos? frente a referencias independientes
    ("validar", "scraper.validar", []),     # comprobación automática de todas las capas (docs/validacion.md)
    ("auditoria", "scraper.auditoria", []),  # N2.7: cruza cada petición con su prueba (docs/auditoria-mensajes.md)
]
CADUCIDAD_DIAS = 3          # una ejecución a medias más antigua no se reanuda: se empieza otra
GIT_RUTAS = ["data", "docs", "site/data", "site/rss", "site/cal", "site/img", "site/index.html"]   # index.html: la previa de la portada depende de los datos


def ahora() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def cargar_estado(p: str) -> dict | None:
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError):
        return None


def ejecucion_vigente(estado: dict | None, modo: str, hoy: dt.datetime) -> bool:
    """¿Hay una ejecución a medias del mismo modo y reciente que se pueda continuar?"""
    if not estado or estado.get("modo") != modo or estado.get("terminada"):
        return False
    try:
        inicio = dt.datetime.fromisoformat(estado["inicio"])
    except (KeyError, ValueError):
        return False
    return hoy - inicio < dt.timedelta(days=CADUCIDAD_DIAS)


def nueva_ejecucion(modo: str) -> dict:
    return {"modo": modo, "inicio": ahora(), "terminada": False, "fases": {}}


def pendientes(estado: dict) -> list[tuple[str, str, list[str]]]:
    return [f for f in FASES if estado["fases"].get(f[0], {}).get("estado") != "hecha"]


def git_guardar(mensaje: str) -> None:
    """Guarda y sube los datos. Si el remoto tiene commits nuevos, los integra y reintenta."""
    subprocess.run(["git", "add", "-A", "-f", *GIT_RUTAS], cwd=RAIZ, check=False)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=RAIZ).returncode == 0:
        return
    subprocess.run(["git", "commit", "-q", "-m", mensaje], cwd=RAIZ, check=True)
    for intento in range(4):
        if subprocess.run(["git", "push", "-q"], cwd=RAIZ).returncode == 0:
            return
        subprocess.run(["git", "pull", "-q", "--no-rebase", "--no-edit"], cwd=RAIZ, check=False)
        from .unir_main import resolver_union_en_curso      # conflictos en datos generados: gana lo recogido aquí
        resolver_union_en_curso()
        time.sleep(2 ** (intento + 1))
    raise RuntimeError("no se pudo subir a git tras 4 intentos")


def escribir_estado() -> None:
    """docs/estado.md al día (qué está hecho, en marcha y pendiente) sin que el usuario tenga que preguntar."""
    from .estado import escribir_sin_fallar
    escribir_sin_fallar()


def main(args: list[str] | None = None) -> int:
    args = sys.argv[1:] if args is None else args
    modo = "incremental" if "--incremental" in args else "completa"
    config = cargar_config()
    p_estado = ruta(config["rutas"].get("estado_pipeline", "data/estado_pipeline.json"))
    estado = cargar_estado(p_estado)
    if "--solo-reanudar" in args:
        if not estado or estado.get("terminada") or not ejecucion_vigente(estado, estado.get("modo"), dt.datetime.now(dt.timezone.utc)):
            # 5-dic: GitHub no lanzó la recogida del sábado. Si la última recogida completa tiene más de una semana,
            # la revisión diaria hace la semanal (incremental) en vez de no hacer nada.
            p_fu = ruta(config["rutas"].get("estado_fuentes", "data/estado_fuentes.json"))
            fecha = (json.load(open(p_fu, encoding="utf-8")).get("fecha") if os.path.exists(p_fu) else None) or "2000-01-01"
            dias = (dt.date.today() - dt.date.fromisoformat(fecha[:10])).days
            if dias <= int((config.get("validacion") or {}).get("datos_max_dias", 8)) - 1:
                print("No hay ninguna ejecución a medias: nada que reanudar.", flush=True)
                return 0
            print(f"La última recogida es de hace {dias} días (¿no se lanzó la del sábado?): hago la semanal.", flush=True)
            args = [a for a in args if a != "--solo-reanudar"] + ["--incremental", "--nueva"]
            return main(args)
        modo = estado["modo"]
    desde = next((a.split("=", 1)[1] for a in args if a.startswith("--desde=")), None)
    opcion = lambda n: next((a.split("=", 1)[1] for a in args if a.startswith(f"--{n}=")), None)
    solo_fases, solo_fuentes, fechas = opcion("fases"), opcion("solo"), opcion("fechas")
    if solo_fases:
        # Caso de uso «solo estas fases» (p. ej. --fases=mapear,clasificar_2,web): las demás se dan por hechas
        pedidas = solo_fases.split(",")
        nombres = [f[0] for f in FASES]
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
    elif "--nueva" in args or solo_fuentes or fechas or not ejecucion_vigente(estado, modo, dt.datetime.now(dt.timezone.utc)):
        estado = nueva_ejecucion(modo)
    else:
        hechas = [n for n, v in estado["fases"].items() if v.get("estado") == "hecha"]
        print(f"Se reanuda la ejecución del {estado['inicio']} (hechas: {', '.join(hechas) or 'ninguna'})", flush=True)
    guardar_json(p_estado, estado, ensure_ascii=False, indent=1)

    for nombre, modulo, extra in pendientes(estado):
        if not os.path.exists(os.path.join(RAIZ, *modulo.split(".")) + ".py"):
            estado["fases"][nombre] = {"estado": "hecha", "nota": "módulo no disponible", "fin": ahora()}
            continue
        argv = [sys.executable, "-u", "-m", modulo, *extra]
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
        estado["fases"][nombre] = {"estado": "en_curso", "inicio": ahora()}
        guardar_json(p_estado, estado, ensure_ascii=False, indent=1)
        escribir_estado()
        t0 = time.time()
        r = subprocess.run(argv, cwd=RAIZ)
        fase = estado["fases"][nombre]
        fase.update({"fin": ahora(), "segundos": round(time.time() - t0)})
        if r.returncode != 0:
            fase["estado"] = "fallida"
            fase["codigo"] = r.returncode
            guardar_json(p_estado, estado, ensure_ascii=False, indent=1)
            escribir_estado()
            print(f"!! La fase {nombre} ha fallado (código {r.returncode}). Al relanzar se seguirá desde aquí.", flush=True)
            return 1
        fase["estado"] = "hecha"
        guardar_json(p_estado, estado, ensure_ascii=False, indent=1)
        escribir_estado()
        if "--git" in args:
            git_guardar(f"Datos ({modo}): fase {nombre}")
    estado["terminada"] = True
    estado["fin"] = ahora()
    guardar_json(p_estado, estado, ensure_ascii=False, indent=1)
    escribir_estado()
    if "--git" in args:
        git_guardar(f"Datos ({modo}): ejecución terminada")
    print("== Terminado", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
