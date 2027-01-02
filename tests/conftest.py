"""Utilidades comunes de las pruebas: un navegador falso que sirve páginas de ejemplo."""
from __future__ import annotations

import datetime as dt
import os
import sys

import pytest

# El bloqueo de red deja pasar 127.0.0.1; si la máquina sale por un intermediario local, todo pasaría y la prueba solo fallaría en GitHub (22-dic)
for _v in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
    os.environ.pop(_v, None), os.environ.pop(_v.lower(), None)


RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from scraper.http import Bloqueado, Prohibido, Respuesta  # noqa: E402

HOY = dt.date(2026, 11, 22)


@pytest.fixture(autouse=True)
def _nada_pendiente_de_otra_prueba():
    """El aviso de «parar» (SIGTERM) y los almacenes abiertos viven en el módulo: con otro orden, una prueba se los dejaba a la siguiente (23-dic)."""
    from scraper import almacen, pipeline
    pipeline._PARANDO.clear()
    pipeline._t_term = pipeline._hijo = None
    yield
    almacen.cerrar_todos()


@pytest.fixture(autouse=True)
def _el_almacen_de_verdad_no_se_toca(monkeypatch):
    """Una prueba que cambia de sitio los discos y se olvida del almacén escribía en el de verdad, y otra que leyera a la vez veía sus discos de mentira (26-dic: tres)."""
    from scraper import datos_io, migrar
    from scraper.config import ruta
    real, de_siempre = os.path.join(RAIZ, "data"), datos_io.ruta_db

    def aparte(config):
        p, d = de_siempre(config), os.path.dirname(os.path.abspath(ruta((config.get("rutas") or {}).get("discos") or "data/discos.json")))
        return os.path.join(d, "almacen_datos.db") if os.path.dirname(os.path.abspath(p)) == real != d else p
    monkeypatch.setattr(datos_io, "ruta_db", aparte)
    suya = lambda c: os.path.dirname(os.path.abspath(ruta((c.get("rutas") or {}).get("candidatos") or "data/candidatos.json"))) != real
    de_verdad = migrar.main
    monkeypatch.setattr(migrar, "main", lambda argv=None, config=None: de_verdad(argv, config) if config and suya(config) else 0)      # probar la carga no cambia los datos de verdad


@pytest.fixture(scope="session")
def discos_reales() -> list[dict]:
    """Los discos de la rama `datos` (Pruebas los superpone antes). En GitHub tienen que estar: hasta el 26-dic tres pruebas buscaban un fichero que ya no
    existía y se saltaban siempre sin que se notara."""
    from scraper import candidatos_io
    p = os.path.join(RAIZ, "data", "discos.json")
    if not candidatos_io.existe(p) and not os.environ.get("GITHUB_ACTIONS"):
        pytest.skip("sin los datos reales: git fetch origin datos && python -m scraper.ramas superponer")
    return candidatos_io.leer(p)          # si no están, falla aquí


if os.environ.get("MUTANT_UNDER_TEST") is not None and os.path.exists(os.path.join(RAIZ, "sitecustomize.py")):      # solo en la copia de scripts/mutacion.py
    from tests.mutado import leer_pasos  # noqa: E402

    @pytest.hookimpl(tryfirst=True)
    def pytest_runtest_teardown():
        leer_pasos()


class NavegadorFalso:
    """Sustituye a scraper.http.Navegador: devuelve el contenido fijado para cada URL.
    Un valor puede ser texto (HTTP 200), (estado, texto) o una excepción que se lanza."""

    def __init__(self, paginas: dict):
        self.paginas = paginas
        self.pedidas: list[str] = []

    def get(self, url, usar_cache=True, acepta=None, cache_horas=None, guardar=True):
        self.pedidas.append(url)
        v = self.paginas.get(url)
        if v is None:
            return Respuesta(url, 404, "")
        if isinstance(v, Exception):
            raise v
        if isinstance(v, tuple):
            return Respuesta(url, v[0], v[1])
        return Respuesta(url, 200, v)


@pytest.fixture
def en_validar(monkeypatch):
    """Cambia una función o un dato de scraper.validar en todos los temas que lo usan (el paquete son diez ficheros; N9.599)."""
    from scraper import validar

    def poner(nombre, valor):
        temas = [m for m in (validar, *(getattr(validar, x) for x in ("comun", "reglas", "clasificacion", "fuentes", "discos", "modelo", "artistas", "web", "procesos", "motor"))) if hasattr(m, nombre)]
        assert temas, nombre
        for m in temas:
            monkeypatch.setattr(m, nombre, valor)
    return poner


@pytest.fixture
def hoy():
    return HOY


@pytest.fixture
def nav_falso():
    return NavegadorFalso


@pytest.fixture
def excepciones():
    return {"bloqueado": Bloqueado("web.example: verificación anti-bots"),
            "prohibido": Prohibido("robots.txt no permite"),
            "conexion": ConnectionError("web.example: Timeout")}


# --- N9.305: ninguna prueba escribe en data/, site/ ni docs/ reales -------------------------------------------------
_FOTO: dict = {}


def pytest_sessionstart(session):
    if hasattr(session.config, "workerinput"):          # con xdist solo vigila el proceso principal
        return
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import guardia_datos
    _FOTO.update(guardia_datos.foto(RAIZ))


def pytest_sessionfinish(session, exitstatus):
    if hasattr(session.config, "workerinput") or not _FOTO:
        return
    import guardia_datos
    cambiados = guardia_datos.diferencias(_FOTO, guardia_datos.foto(RAIZ))
    if cambiados:
        print("\nN9.305: las pruebas han modificado ficheros versionados (usa tmp_path y rutas temporales):\n  " + "\n  ".join(cambiados[:30]))
        session.exitstatus = 1


@pytest.fixture
def raiz_temporal(tmp_path, monkeypatch):
    """Opcional: carpeta raíz vacía para pruebas que escriben (scraper.config.ruta apunta a ella)."""
    from scraper import config
    monkeypatch.setattr(config, "RAIZ", str(tmp_path))
    from scraper.web import comun
    monkeypatch.setattr(comun, "_ATOMICO", comun._ATOMICO)      # generar la web lo activa: sin devolverlo, la prueba siguiente del mismo proceso no encontraba sus ficheros
    from scraper import fotos
    monkeypatch.setattr(fotos, "_ABIERTAS", {})                 # se queda con lo que lee de la configuración: la prueba siguiente usaba la de esta
    return tmp_path
