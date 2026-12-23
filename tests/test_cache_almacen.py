"""N9.102-P3: las cachés de HTTP y de MusicBrainz viven en el almacén SQLite (scraper/cache_almacen.py)."""
import datetime as dt
import http.server
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import textwrap
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from scraper import almacen, cache_almacen, punto_control
from scraper.config import RAIZ, cargar_config
from scraper.http import Navegador
from scraper.musicbrainz import MusicBrainz


@pytest.fixture(autouse=True)
def _cerrar_almacenes():
    yield
    almacen.cerrar_todos()


class _Servidor:
    """Servidor HTTP de verdad en 127.0.0.1 que cuenta las peticiones que le llegan."""

    def __init__(self, cuerpo="<p>hola</p>", estado=200):
        self.visitas, self.cuerpo, self.estado = [], cuerpo, estado
        serv = self

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                serv.visitas.append(self.path)
                self.send_response(serv.estado)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(serv.cuerpo.encode())

            def log_message(self, *a):
                pass

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.httpd.server_port}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def cerrar(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def servidor():
    s = _Servidor()
    yield s
    s.cerrar()


def _cfg(tmp_path, **extra):
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"), almacen=str(tmp_path / "n.db"))
    cfg["rutas"].pop("almacen_http", None)
    cfg["peticiones"] = dict(cfg["peticiones"], intervalo_por_defecto=0.0, intervalos={}, respetar_robots_txt=False)
    cfg.update(extra)
    return cfg


def _nav(tmp_path, **extra):
    return Navegador(_cfg(tmp_path, **extra), str(tmp_path))


# ---------------------------------------------------------------------------------------------------- HTTP
def test_la_segunda_llamada_no_sale_a_la_red_ni_con_otro_navegador(tmp_path, servidor):
    url = servidor.url + "/a"
    n1 = _nav(tmp_path)
    assert n1.get(url).texto == "<p>hola</p>" and len(servidor.visitas) == 1
    r = n1.get(url)
    assert r.desde_cache and len(servidor.visitas) == 1
    almacen.cerrar_todos()                                # «otra ejecución»: el almacén se reabre del disco
    n2 = _nav(tmp_path)
    assert n2.get(url).desde_cache and len(servidor.visitas) == 1
    assert n2.contadores["127.0.0.1"]["cache"] == 1 and n2.contadores["127.0.0.1"]["red"] == 0
    # una sola base de datos y ningún fichero por página
    assert os.listdir(tmp_path / "http") == ["almacen.db"] or sorted(os.listdir(tmp_path / "http"))[0] == "almacen.db"
    assert not [f for f in os.listdir(tmp_path / "http") if f.endswith(".json")]


def test_caducidad_http_viene_de_la_regla_caducidad(tmp_path, servidor):
    cfg = _cfg(tmp_path)
    cfg["caducidad"] = {"http": {"horas": 2, "horas_404": 1}}
    cfg["peticiones"].pop("cache_horas", None)
    n = Navegador(cfg, str(tmp_path))
    assert n.cache_seg == 2 * 3600 and n.cache_404_seg == 3600
    url = servidor.url + "/b"
    n.get(url)
    d = n.registro_guardado(url)
    d["fecha"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)).isoformat()
    n._guardar_registro(url, d)
    assert n.get(url).desde_cache and len(servidor.visitas) == 1          # 1 h < 2 h: vale
    d["fecha"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).isoformat()
    n._guardar_registro(url, d)
    r = n.get(url)
    assert not r.desde_cache and len(servidor.visitas) == 2                # 3 h > 2 h: caducada, se pide de nuevo
    assert n.get(url).desde_cache and len(servidor.visitas) == 2           # y la copia nueva vuelve a valer


def test_404_se_recuerda_el_tiempo_de_su_regla(tmp_path):
    s = _Servidor("no hay", 404)
    try:
        n = _nav(tmp_path)
        url = s.url + "/nada"
        assert n.get(url).estado == 404 and n.get(url).estado == 404
        assert len(s.visitas) == 1 and n.contadores["127.0.0.1"]["404_cache"] == 1
    finally:
        s.cerrar()


def test_una_sola_regla_de_caducidad_en_el_config():
    c = cargar_config()
    assert "cache_horas" not in c["peticiones"] and "cache_404_horas" not in c["peticiones"]
    mb = c["caducidad"]["musicbrainz"]
    assert (c["recogida"]["dias_reintento_musicbrainz"], c["recogida"]["dispersion_reintento_musicbrainz"],
            c["recogida"]["factor_reintento_musicbrainz_max"]) == (mb["no_encontrado_dias"], mb["dispersion_dias"], mb["factor_max"])
    assert c["almacen"]["activo"] is True and set(c["almacen"]["caches"]) == {"http", "musicbrainz"}
    assert c["rutas"]["almacen"] and c["persistencia"]["punto_control"]["caches"][0] == "almacen"


def test_migracion_de_la_cache_antigua_se_importa_una_vez_y_luego_se_ignora(tmp_path, servidor):
    n0 = _nav(tmp_path, almacen={"activo": False})                         # la caché antigua: un fichero por página
    url = servidor.url + "/vieja"
    assert n0.get(url).texto == "<p>hola</p>" and len(servidor.visitas) == 1
    fichero = n0._ruta_cache(url)
    assert os.path.exists(fichero)
    n1 = _nav(tmp_path)                                                    # con el almacén: la lee del fichero e importa
    assert n1.get(url).desde_cache and len(servidor.visitas) == 1
    assert n1._alm().cache_contar("http") == 1
    # luego se ignora: aunque el fichero cambie o desaparezca, manda el almacén
    antiguo = json.load(open(fichero))
    antiguo["texto"] = "<p>otro</p>"
    json.dump(antiguo, open(fichero, "w"))
    assert n1.get(url).texto == "<p>hola</p>"
    os.remove(fichero)
    assert n1.get(url).texto == "<p>hola</p>" and len(servidor.visitas) == 1


def test_importar_http_pasa_todas_las_paginas_antiguas(tmp_path):
    n0 = _nav(tmp_path, almacen={"activo": False})
    for i in range(5):
        n0.sesion = type("S", (), {"get": lambda s, u, headers=None, timeout=None, stream=False, i=i: type(
            "R", (), {"status_code": 200, "text": f"pag{i}", "headers": {}, "url": u, "encoding": "utf-8", "apparent_encoding": "utf-8"})()})()
        n0.get(f"https://web.example/{i}")
    destino = str(tmp_path / "x.db")
    assert cache_almacen.importar_http(str(tmp_path / "http"), destino) == 5
    assert almacen.compartido(destino).cache_contar("http") == 5


def test_interruptor_apagado_usa_ficheros_y_no_crea_base_de_datos(tmp_path, servidor):
    n = _nav(tmp_path, almacen={"activo": False})
    n.get(servidor.url + "/f")
    assert n.almacen_ruta_http is None and n.almacen_ruta_mb is None
    assert [f for f in os.listdir(tmp_path / "http") if f.endswith(".json")] and not os.path.exists(tmp_path / "http" / "almacen.db")
    n2 = _nav(tmp_path, almacen={"activo": True, "caches": ["musicbrainz"]})     # solo MusicBrainz: páginas siguen en ficheros
    assert n2.almacen_ruta_http is None and n2.almacen_ruta_mb


def test_cortar_a_mitad_de_una_escritura_no_corrompe(tmp_path):
    db = str(tmp_path / "corte.db")
    guion = textwrap.dedent(f"""
        import os, sys
        sys.path.insert(0, {RAIZ!r})
        from scraper import almacen
        a = almacen.compartido({db!r})
        a.cache_poner("http", "bueno", {{"v": 1}})
        def filas():
            for i in range(20000):
                if i == 15000:
                    os._exit(9)                    # corte en seco con la transacción abierta
                yield (f"k{{i}}", {{"i": i, "t": "x" * 200}})
        a.cache_poner_muchos("http", filas())
    """)
    r = subprocess.run([sys.executable, "-c", guion], capture_output=True)
    assert r.returncode == 9
    a = almacen.compartido(db)
    assert a.c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert a.cache_contar("http") == 1 and a.cache_leer("http", "bueno") == {"v": 1}      # lo confirmado sigue; lo a medias no existe
    a.cache_poner("http", "despues", 2)                                                   # y se puede seguir escribiendo
    assert a.cache_contar("http") == 2


def test_varios_hilos_escriben_y_leen_a_la_vez(tmp_path):
    a = almacen.compartido(str(tmp_path / "h.db"))

    def tarea(i):
        for j in range(60):
            a.cache_poner("http", f"{i}-{j}", {"i": i, "j": j})
            assert a.cache_leer("http", f"{i}-{j}") == {"i": i, "j": j}
        return True

    with ThreadPoolExecutor(8) as ex:
        assert all(ex.map(tarea, range(8)))
    assert a.cache_contar("http") == 480


def test_punto_de_control_el_fichero_principal_queda_completo(tmp_path):
    db = str(tmp_path / "wal.db")
    a = almacen.compartido(db, autocheckpoint=False)
    a.cache_poner_muchos("musicbrainz", {f"k{i}": {"i": i} for i in range(300)})
    assert os.path.getsize(db + "-wal") > 0
    copia_antes = str(tmp_path / "antes.db")
    shutil.copy(db, copia_antes)                                         # copia «a secas» con el WAL sin pasar: le falta lo último
    assert almacen.checkpoint_fichero(db)                                # lo que hace el orquestador antes del commit (otro proceso)
    copia = str(tmp_path / "copia.db")
    shutil.copy(db, copia)
    c = sqlite3.connect(copia)
    assert c.execute("SELECT COUNT(*) FROM cache").fetchone()[0] == 300
    c.close()
    c = sqlite3.connect(copia_antes)
    try:
        n = c.execute("SELECT COUNT(*) FROM cache").fetchone()[0]
    except sqlite3.DatabaseError:
        n = 0
    c.close()
    assert n < 300                                                       # sin checkpoint la copia estaba incompleta: por eso se hace
    assert almacen.checkpoint_todos() == 1
    assert punto_control.preparar_copia({"rutas": {"almacen": str(tmp_path / "no_existe.db")}}) is False


# ---------------------------------------------------------------------------------------------------- MusicBrainz
class _NavMB:
    def __init__(self, ruta_db, respuestas=None):
        self.almacen_ruta_mb = ruta_db
        self.llamadas = []
        self.respuestas = respuestas or {}

    def get(self, url, usar_cache=True, acepta=None, guardar=True):
        from scraper.http import Respuesta
        self.llamadas.append(url)
        cuerpo = {"release-groups": []}
        return Respuesta(url, 200, json.dumps(cuerpo), False)


def _mb(tmp_path, nav=None, **kw):
    nav = nav or _NavMB(str(tmp_path / "n.db"))
    return MusicBrainz(nav, str(tmp_path / "musicbrainz.json"), 0.86, 10, 10, factor_reintento_max=4, **kw), nav


def test_musicbrainz_segunda_consulta_no_sale_y_sobrevive_al_reinicio(tmp_path):
    m, nav = _mb(tmp_path)
    assert m.buscar("Nadie", "Nada", completar=False) is None
    n1 = len(nav.llamadas)
    assert n1 >= 1
    assert m.buscar("Nadie", "Nada", completar=False) is None and len(nav.llamadas) == n1     # «no encontrado» vale: no llama
    m.guardar()
    almacen.cerrar_todos()
    m2, nav2 = _mb(tmp_path)
    assert m2.buscar("Nadie", "Nada", completar=False) is None and not nav2.llamadas
    assert not os.path.exists(tmp_path / "musicbrainz.json")             # ya no se escribe el JSON de 26 MB


def test_guardar_escribe_solo_lo_que_cambio(tmp_path):
    m, _ = _mb(tmp_path)
    m.cache.update({f"rg:{i}": {"rg": str(i)} for i in range(500)})
    assert m._guardar_almacen() == 500
    assert m._guardar_almacen() == 0                                     # nada cambió: no reescribe nada
    m.cache["rg:7"]["release"] = "r7"                                    # completar() cambia una entrada ya guardada
    assert m._guardar_almacen() == 1
    a = almacen.compartido(str(tmp_path / "n.db"))
    assert a.cache_leer("musicbrainz", "rg:7") == {"rg": "7", "release": "r7"} and a.cache_contar("musicbrainz") == 500


def test_musicbrainz_importa_el_json_antiguo_una_vez(tmp_path):
    antiguo = {"rg:a|b": {"rg": "x", "titulo": "B"}, "art:1": {"nombre": "A"}, "rg:z|z": {"no_encontrado": dt.date.today().isoformat(), "intentos": 1}}
    (tmp_path / "musicbrainz.json").write_text(json.dumps(antiguo))
    m, nav = _mb(tmp_path)
    assert m.cache == antiguo
    assert m.buscar("z", "z", completar=False) is None and not nav.llamadas      # el «no encontrado» antiguo sigue valiendo
    m.cache["rg:nuevo"] = {"rg": "n"}
    m.guardar()
    almacen.cerrar_todos()
    (tmp_path / "musicbrainz.json").write_text("{}")                      # luego se ignora: aunque el JSON cambie
    m2, _ = _mb(tmp_path)
    assert set(m2.cache) == set(antiguo) | {"rg:nuevo"}
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_musicbrainz=str(tmp_path / "musicbrainz.json"), almacen=str(tmp_path / "n.db"))
    assert "rg:nuevo" in cache_almacen.musicbrainz(cfg)                   # radar y etiquetas extra leen del almacén


def test_el_json_antiguo_se_quita_solo_si_el_almacen_lo_tiene_entero(tmp_path):
    """N9.102-1h: 26 MB repetidos en la rama `datos`."""
    p = tmp_path / "musicbrainz.json"
    p.write_text(json.dumps({"art:1": {"nombre": "A"}}))
    _mb(tmp_path)
    assert p.exists()                                                      # la primera vez se importa y se conserva
    almacen.cerrar_todos()
    p.write_text(json.dumps({"art:1": {"nombre": "A"}, "art:2": {"nombre": "B"}}))
    _mb(tmp_path)
    assert p.exists()                                                      # le falta una entrada al almacén: no se toca
    almacen.cerrar_todos()
    p.write_text(json.dumps({"art:1": {"nombre": "A"}}))
    m, _ = _mb(tmp_path)
    assert not p.exists() and m.cache["art:1"] == {"nombre": "A"}


def test_no_encontrado_frente_al_volcado_no_caduca_hasta_el_volcado_siguiente(tmp_path):
    class Vol:
        def __init__(self, v):
            self.version = v

        def candidatos(self, *a):
            return []

    vieja = (dt.date.today() - dt.timedelta(days=400)).isoformat()
    m, nav = _mb(tmp_path, local=Vol("v1"))
    m.cache["rg:nadie|nada"] = {"no_encontrado": vieja, "intentos": 1, "volcado": "v1"}
    assert m.buscar("Nadie", "Nada", completar=False) is None and not nav.llamadas      # 400 días, pero el volcado es el mismo
    m2, nav2 = _mb(tmp_path, local=Vol("v2"))
    m2.cache["rg:nadie|nada"] = {"no_encontrado": vieja, "intentos": 1, "volcado": "v1"}
    assert m2.buscar("Nadie", "Nada", completar=False) is None and nav2.llamadas        # volcado nuevo: se vuelve a buscar
    assert m2.cache["rg:nadie|nada"]["volcado"] == "v2" and m2.cache["rg:nadie|nada"]["intentos"] == 2
    # sin volcado, la regla de días de siempre
    m3, nav3 = _mb(tmp_path)
    m3.cache["rg:otro|disco"] = {"no_encontrado": vieja, "intentos": 1}
    m3.buscar("Otro", "Disco", completar=False)
    assert nav3.llamadas


def test_el_indice_del_volcado_lleva_version(tmp_path):
    from scraper.volcado_mb import Indice, escribir_reducido
    p = str(tmp_path / "i.json.gz")
    escribir_reducido(iter([]), p)
    assert Indice.cargar(p).version and Indice().version is None


def test_punto_de_control_con_el_almacen_ocupado_lo_dice(tmp_path, monkeypatch):
    """N9.452: SQLite no da error si otro está leyendo: lo dice en la respuesta. Antes se daba por hecha una copia sin lo último."""
    db = str(tmp_path / "ocupado.db")
    a = almacen.compartido(db, autocheckpoint=False)
    a.cache_poner("musicbrainz", "k0", {"i": 0})
    otro = sqlite3.connect(db, isolation_level=None)
    otro.execute("BEGIN")
    otro.execute("SELECT COUNT(*) FROM cache").fetchone()                # una lectura abierta: el WAL no se puede vaciar
    a.cache_poner("musicbrainz", "k1", {"i": 1})
    real = sqlite3.connect
    monkeypatch.setattr(almacen.sqlite3, "connect", lambda *x, **k: real(*x, **{**k, "timeout": 0.1}))
    assert almacen.checkpoint_fichero(db) is False
    otro.close()
    assert almacen.checkpoint_fichero(db) is True
