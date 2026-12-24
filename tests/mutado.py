"""Solo para scripts/mutacion.py, que lo copia como `sitecustomize.py` en la copia de trabajo: Python lo carga al arrancar cada programa que lanza una prueba.
Sin él, las pruebas que arrancan la carga como un programa aparte no contaban y recoger.py salía al 12 % sin serlo (23-dic), por dos motivos:
1. Las funciones por las que pasa el programa se apuntan en su memoria y se pierden al cerrarse: aquí van a `pasos.txt`, que lee `tests/conftest.py`.
2. Con `python -m scraper.recoger` el módulo se llama `__main__` y la rotura, que va por nombre, no se activa: aquí se arranca con el suyo."""
import atexit
import importlib
import importlib.util
import os
import sys
import traceback

AQUI = os.path.dirname(os.path.abspath(__file__))
PASOS = os.path.join(AQUI, "pasos.txt")


class Apunta(set):
    def add(self, x):
        if x not in self:
            with open(PASOS, "a", encoding="utf-8") as f:       # en el momento: el programa puede morir de golpe (os._exit)
                f.write(x + "\n")
        super().add(x)


def apuntar_pasos():
    from mutmut.configuration import config
    from mutmut.state import state
    antes = os.getcwd()
    os.chdir(AQUI)                                              # la configuración se busca en la carpeta actual, y algunas pruebas usan otra
    config()
    os.chdir(antes)
    state()._stats = Apunta()


def leer_pasos():
    """En el proceso de las pruebas, al acabar cada una: suma los pasos de los programas que haya arrancado."""
    if os.path.exists(PASOS):
        from mutmut.state import state
        with open(PASOS, encoding="utf-8") as f:
            state()._stats.update(f.read().split())
        os.remove(PASOS)


def con_su_nombre(modulo, args):
    paquete = importlib.util.find_spec(modulo).submodule_search_locations
    sys.argv, codigo = [modulo, *args], 0
    try:
        codigo = importlib.import_module(f"{modulo}.__main__" if paquete else modulo).main() or 0
    except SystemExit as e:
        codigo = e.code if isinstance(e.code, int) else int(e.code is not None)
    except BaseException:                                       # noqa: BLE001  (lo que haría Python: enseñarlo y salir con 1)
        traceback.print_exc()
        codigo = 1
    atexit._run_exitfuncs()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(codigo)


if __name__ == "sitecustomize" and os.environ.get("MUTANT_UNDER_TEST"):
    if os.environ["MUTANT_UNDER_TEST"] == "stats":
        apuntar_pasos()
    o = sys.orig_argv
    if "-m" in o[:-1] and o[o.index("-m") + 1].startswith("scraper.") and o[o.index("-m") + 1] != "scraper.punto_control":      # ese ya se llama a sí mismo por su nombre
        con_su_nombre(o[o.index("-m") + 1], o[o.index("-m") + 2:])
