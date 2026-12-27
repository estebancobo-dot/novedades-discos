"""Parada ordenada de una fase (N9.84/A3): una fase se lanza con  python -m scraper.punto_control <módulo> [args…]

Hace lo mismo que `python -m <módulo>`, pero con un manejador de SIGTERM (la señal con la que `timeout` para la
carga a los 320 min). Al recibirla:
  1. llama a las funciones que la fase registró con `registrar(...)` para vaciar a disco sus cachés pequeñas
     (MusicBrainz, etiquetas extra…), con un tope de tiempo (`persistencia.punto_control.vaciado_seg`);
  2. sale con el código `persistencia.codigo_parcial` (75), que el orquestador entiende como «parada por tiempo, no es un fallo».
Sin este manejador la fase moría sin vaciar nada (#96, 7-dic: 5,3 h de trabajo perdidas).

Una fase que guarde cachés en memoria solo tiene que hacer, una vez:
    from scraper.punto_control import registrar
    registrar(lambda: guardar_json(ruta, cache))
o, más corto y seguro con hilos (N9.301):
    registrar_guardado(ruta, cache)          # guarda una copia de `cache` en esa ruta; volver a registrar la misma ruta no duplica

IMPORTANTE: el vaciado ocurre en el manejador de SIGTERM y luego se sale con `os._exit`, que NO ejecuta los `finally` ni `atexit`.
Todo lo que una fase escribe en un `finally` hay que registrarlo también aquí. Y cada fichero que se vacíe debe estar en el punto de
control del orquestador: se declara como `fichero:<clave de rutas>` en `escribe` de la fase en data/contratos.yaml (pipeline.rutas_punto_control)."""
from __future__ import annotations

import atexit
import json
import os
import runpy
import signal
import sys
import threading
import time
from .ficheros import escribir

CODIGO_PARCIAL_DEFECTO = 75          # EX_TEMPFAIL; el valor real sale de data/config.yaml → persistencia.codigo_parcial
_vaciadores: list = []
_guardados: dict = {}                # ruta → (qué guardar, candado, opciones de json): una entrada por fichero (N9.301)


def registrar(funcion) -> None:
    """La fase dice qué hay que vaciar a disco si la paran a mitad."""
    _vaciadores.append(funcion)


def registrar_guardado(ruta: str, datos, candado=None, **kw) -> None:
    """N9.301: la fase dice «este objeto (dict/lista, o una función sin argumentos que lo devuelva) va a esta ruta» y, si la paran a mitad,
    se guarda una copia atómica. Registrar dos veces la misma ruta sustituye la anterior (la fase puede llamar a su función varias veces).
    Se guarda con las mismas opciones que usan las fases (`ensure_ascii=False, indent=0, sort_keys=True`) salvo que se indiquen otras."""
    kw = kw or {"ensure_ascii": False, "indent": 0, "sort_keys": True}
    _guardados[os.path.abspath(ruta)] = (ruta, datos, candado, kw)


def _guardar_registrado(ruta: str, datos, candado, kw: dict) -> None:
    from .http import guardar_json
    cogido = bool(candado) and candado.acquire(timeout=5)       # si el hilo principal lo tiene cogido, no esperamos más de 5 s
    try:
        for intento in range(5):
            try:
                obj = datos() if callable(datos) else datos
                guardar_json(ruta, obj, **kw)
                return
            except RuntimeError:                                 # «el diccionario cambió de tamaño» mientras se guardaba: otra copia
                if intento == 4:
                    raise
    finally:
        if cogido:
            candado.release()


def vaciar_todo(tope_seg: float) -> int:
    """Ejecuta los vaciadores en un hilo con tope de tiempo (si la señal llegó con un candado cogido, no se cuelga).
    Devuelve cuántos terminaron."""
    hechos = []

    def tarea():
        for ruta_, datos, candado, kw in list(_guardados.values()):
            try:
                _guardar_registrado(ruta_, datos, candado, kw)
                hechos.append(ruta_)
            except Exception as e:                      # noqa: BLE001
                print(f"(punto de control: no se pudo guardar {ruta_}: {type(e).__name__}: {e})", flush=True)
        for f in list(_vaciadores):
            try:
                f()
                hechos.append(f)
            except Exception as e:                      # noqa: BLE001  (parar bien importa más que un vaciado fallido)
                print(f"(punto de control: un vaciado falló: {type(e).__name__}: {e})", flush=True)
        try:                                            # N9.102-P3: el fichero del almacén (SQLite WAL) queda completo por sí solo
            from . import almacen
            almacen.checkpoint_todos()
        except Exception as e:                          # noqa: BLE001
            print(f"(punto de control: checkpoint del almacén falló: {type(e).__name__}: {e})", flush=True)

    hilo = threading.Thread(target=tarea, daemon=True)
    hilo.start()
    hilo.join(tope_seg)
    return len(hechos)


def preparar_copia(config: dict | None = None) -> bool:
    """N9.102-P3: antes de que el orquestador suba los datos: pasa lo consultado a MusicBrainz del almacén (SQLite, no va a git) a sus trozos de
    texto, sin parar a la fase que lo tiene abierto. Devuelve si había fichero y se pudo."""
    import sqlite3

    from . import cache_almacen
    from .config import cargar_config, ruta
    config = config if config is not None else cargar_config()
    p = ruta((config.get("rutas") or {}).get("almacen") or "data/novedades.db")
    if not os.path.exists(p):
        return False
    try:
        cache_almacen.partir(p, **((config.get("almacen") or {}).get("trozos") or {}))
        return True
    except (sqlite3.Error, OSError) as e:
        print(f"(almacén de MusicBrainz sin pasar a sus trozos: {type(e).__name__}: {e})", flush=True)
        return False


def _config_parada() -> tuple[int, float]:
    try:
        from .config import cargar_config
        p = (cargar_config().get("persistencia") or {})
        return int(p.get("codigo_parcial", CODIGO_PARCIAL_DEFECTO)), float((p.get("punto_control") or {}).get("vaciado_seg", 20))
    except Exception:                                    # noqa: BLE001
        return CODIGO_PARCIAL_DEFECTO, 20.0


def instalar_manejador() -> None:
    codigo, tope = _config_parada()

    def al_recibir_term(signum, frame):
        print(f"== SIGTERM: vacío las cachés de la fase y paro (código {codigo})", flush=True)
        n = vaciar_todo(tope)
        print(f"== {n} de {len(_vaciadores) + len(_guardados)} vaciados hechos", flush=True)
        sys.stdout.flush()
        os._exit(codigo)                                 # no espera a hilos ni a `finally`: ya se vació lo registrado

    signal.signal(signal.SIGTERM, al_recibir_term)


# N9.317: unidades (discos, artistas, fuentes…) hechas y totales de la fase en marcha, para que el orquestador estime el tiempo restante.
_UNIDADES: dict[str, list[int]] = {}               # clave → [hechas, total] (una fase con varios hilos o subpasos suma las claves)
_MUESTRAS: list[list[float]] = []
_UNID_ULTIMA = [0.0]
_INICIO = time.time()
_UNID_CANDADO = threading.Lock()


def _escribir_metricas(destino: str, campos: dict) -> None:
    """Escribe `campos` en el fichero de métricas de la fase sin perder lo que ya hubiera (atómico)."""
    try:
        actual = {}
        if os.path.exists(destino):
            with open(destino, encoding="utf-8") as f:
                actual = json.load(f)
        actual.update(campos)
        with escribir(destino) as f:
            f.write(json.dumps(actual))
    except (OSError, ValueError):
        pass


def volcar_unidades(hechas: int, total: int, clave: str = "fase", forzar: bool = False, cada_seg: float = 5.0) -> None:
    """La fase dice cuántas unidades lleva hechas y cuántas son en total. No hace nada si no hay fichero de métricas
    (`NOVEDADES_METRICAS_FASE`). Con varias `clave` se suman. Escribe como mucho cada `cada_seg` segundos (salvo `forzar`)."""
    destino = os.environ.get("NOVEDADES_METRICAS_FASE")
    if not destino:
        return
    with _UNID_CANDADO:
        _UNIDADES[clave] = [int(hechas), int(total)]
        ahora = time.time()
        if not forzar and ahora - _UNID_ULTIMA[0] < cada_seg:
            return
        _UNID_ULTIMA[0] = ahora
        h, t = sum(v[0] for v in _UNIDADES.values()), sum(v[1] for v in _UNIDADES.values())
        _MUESTRAS[:] = (_MUESTRAS + [[round(ahora - _INICIO, 1), h]])[-60:]
        _escribir_metricas(destino, {"unidades": {"hechas": h, "total": t, "muestras": list(_MUESTRAS)}})


def instalar_metricas(destino: str) -> None:
    """Modo humo: al acabar la fase (o al pararla) deja en `destino` las peticiones de cada web que hicieron sus `Navegador`
    (red / caché / 304 / errores). No cambia nada del comportamiento: solo recuerda las instancias y suma sus contadores."""
    from . import http
    instancias: list = []
    original = http.Navegador.__init__

    def con_registro(self, *a, **k):
        original(self, *a, **k)
        instancias.append(self)

    http.Navegador.__init__ = con_registro

    def volcar() -> None:
        hosts: dict[str, dict[str, int]] = {}
        for nav in instancias:
            for host, c in list(getattr(nav, "contadores", {}).items()):
                h = hosts.setdefault(host, {})
                for k, v in c.items():
                    h[k] = h.get(k, 0) + v
        _escribir_metricas(destino, {"hosts": hosts, "peticiones": sum(getattr(n, "peticiones", 0) for n in instancias)})   # conserva las unidades

    atexit.register(volcar)
    registrar(volcar)


def ejecutar(modulo: str, args: list[str]) -> None:
    instalar_manejador()
    from . import almacen
    almacen.registrar_atexit()                           # al terminar la fase: checkpoint y cierre de los almacenes abiertos
    if os.environ.get("NOVEDADES_METRICAS_FASE"):
        instalar_metricas(os.environ["NOVEDADES_METRICAS_FASE"])
    sys.argv = [modulo.replace(".", "/") + ".py", *args]
    runpy.run_module(modulo, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("uso: python -m scraper.punto_control <módulo> [args…]")
        sys.exit(2)
    # Con `python -m` este fichero es `__main__`; las fases hacen `from scraper.punto_control import registrar` y obtendrían OTRA copia
    # de la lista de vaciadores. Se ejecuta siempre la copia importada con su nombre real.
    from scraper import punto_control as _pc
    _pc.ejecutar(sys.argv[1], sys.argv[2:])
