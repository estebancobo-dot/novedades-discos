"""N9.301 / N9.302 (pipeline): el punto de control sube TODO lo que escribe cada fase y la ejecución a medias no caduca mientras se reanude.

Causa (21-dic-2026): la fase `artistas` no registraba vaciadores, `os._exit(75)` se
salta los `finally` y `persistencia.punto_control.caches` era una lista manual sin sus ficheros: cada parada por tiempo perdía horas de trabajo."""
import glob
import datetime as dt
import json
import os
import re
import signal
import subprocess
import sys
import textwrap
import time
from types import SimpleNamespace

import pytest
import yaml

from scraper import artistas, pipeline, punto_control
from scraper import artistas_fama, artistas_nombres, artistas_parecidos, artistas_textos
from scraper.config import RAIZ, cargar_config

FICHEROS_ARTISTAS = ["cache_artistas", "fama_artistas", "parecidos_artistas", "popularidad", "popularidad_estado",
                     "cache_artistas_busqueda", "cache_bio_artistas", "metricas_artistas"]
SOLO_LECTURA = {"discos", "taxonomia", "indice_detalles_mb", "indice_volcado_artistas"}                 # rutas que `artistas.py` lee y no escribe


@pytest.fixture(autouse=True)
def _registro_limpio(monkeypatch):
    """Otras pruebas registran vaciadores en el módulo (estado global): cada prueba de aquí empieza y acaba sin nada."""
    monkeypatch.setattr(punto_control, "_vaciadores", [])
    monkeypatch.setattr(punto_control, "_guardados", {})


def _contratos():
    with open(os.path.join(RAIZ, "data/contratos.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_las_rutas_del_punto_de_control_salen_de_los_contratos():
    cfg = cargar_config()
    rutas = set(pipeline.rutas_punto_control(cfg))
    for k in FICHEROS_ARTISTAS:
        assert cfg["rutas"][k] in rutas, f"{k} no se sube en el punto de control"
    assert "data/cache/musicbrainz.json" in rutas                      # lo manual de config sigue valiendo
    assert not any("cache/http" in r or "cache/lecturas" in r for r in rutas)
    # una fase nueva con `fichero:` entra sola, sin tocar config.yaml
    c = {"fases": {"fase_x": {"lee": [], "escribe": ["fichero:fama_artistas", "tabla:disco"]}}}
    assert pipeline.rutas_punto_control({"rutas": {"fama_artistas": "data/f.json"}, "persistencia": {}}, c) == ["data/f.json"]


def test_toda_ruta_que_escribe_la_fase_artistas_esta_en_el_punto_de_control():
    """Estática: cada clave de `rutas` que usan scraper/artistas*.py (salvo las de solo lectura) está declarada en contratos → se sube."""
    cfg, contratos = cargar_config(), _contratos()
    declaradas = set(pipeline.ficheros_de_contratos(contratos))
    texto = "".join(open(p, encoding="utf-8").read() for p in sorted(glob.glob(os.path.join(RAIZ, "scraper/artistas*.py"))))
    usadas = set(re.findall(r'\bR(?:\.get\(|\[)"([a-z_]+)"', texto)) | set(re.findall(r'config\["rutas"\]\.get\("([a-z_]+)"', texto))
    escritas = usadas - SOLO_LECTURA
    assert set(FICHEROS_ARTISTAS) <= escritas
    assert escritas <= declaradas, f"la fase escribe y no se sube: {sorted(escritas - declaradas)}"
    assert set(artistas.FICHEROS_FASE) <= declaradas
    # y toda clave declarada existe en config y no es una caché fuera de git
    fuera = set(pipeline.rutas_fuera_de_git(cfg))
    for k in declaradas:
        assert cfg["rutas"].get(k), f"contratos.yaml: la clave {k} no existe en data/config.yaml → rutas"
        assert cfg["rutas"][k] not in fuera, k
    for fase, c in contratos["fases"].items():                       # el contrato dice quién la escribe
        assert all(not e.startswith("fichero:") or e.partition(":")[2] in cfg["rutas"] for e in c["escribe"]), fase


def test_artistas_registra_sus_ficheros_en_el_punto_de_control(tmp_path, monkeypatch):
    cfg = {"rutas": {"parecidos_artistas": str(tmp_path / "par.json"), "cache_artistas": str(tmp_path / "c.json"),
                     "popularidad": str(tmp_path / "p.json"), "popularidad_estado": str(tmp_path / "pe.json"),
                     "cache_artistas_busqueda": str(tmp_path / "b.json"), "cache_bio_artistas": str(tmp_path / "bio.json"),
                     "fama_artistas": str(tmp_path / "f.json"), "metricas_artistas": str(tmp_path / "m.json"),
                     "discos": str(tmp_path / "d.json"), "taxonomia": "data/taxonomia.yaml"},
           "artistas": {"parecidos": {"activo": False}, "popularidad": {"activo": True}, "biografia": {"activo": True},
                        "resolver_nombres": {"activo": False}}}
    artistas_parecidos.parecidos_artistas(cfg, [], None)
    artistas_fama._popularidad(cfg["artistas"], cfg["rutas"], [], None)
    artistas_nombres.resolver_nombres(cfg, [], None)
    artistas_textos.biografias(cfg, {}, None)
    registradas = set(punto_control._guardados)
    for k in ("par", "p", "pe", "b", "bio"):
        assert os.path.abspath(tmp_path / f"{k}.json") in registradas, k


def test_registrar_guardado_no_duplica_y_guarda_una_copia_valida(tmp_path):
    d = {"a": 1}
    punto_control.registrar_guardado(str(tmp_path / "x.json"), d)
    punto_control.registrar_guardado(str(tmp_path / "x.json"), d)
    assert len(punto_control._guardados) == 1
    d["b"] = 2
    assert punto_control.vaciar_todo(10) == 1
    assert json.loads((tmp_path / "x.json").read_text()) == {"a": 1, "b": 2}


def test_sigterm_a_una_fase_de_juguete_guarda_antes_del_finally_y_sale_con_75(tmp_path):
    """Una fase que escribe sus ficheros solo en un `finally` (como `artistas.main`) y recibe TERM de verdad: `os._exit` no corre el
    `finally`, así que lo guardado tiene que salir de lo registrado, y con un hilo que sigue modificando el diccionario."""
    (tmp_path / "fase_juguete.py").write_text(textwrap.dedent(f"""
        import threading, time
        from scraper.punto_control import registrar, registrar_guardado
        cache = {{}}
        candado = threading.Lock()
        registrar_guardado({str(tmp_path / 'cache.json')!r}, cache, candado)
        registrar(lambda: open({str(tmp_path / 'salida.txt')!r}, "w").write("compuesta:" + str(len(cache))))
        def trabaja():
            i = 0
            while True:
                with candado:
                    cache[f"k{{i}}"] = list(range(5))
                i += 1
                time.sleep(0.0005)   # sin pausa el diccionario crece sin límite y volcarlo tarda más que el tope
        threading.Thread(target=trabaja, daemon=True).start()
        try:
            time.sleep(0.3); print("listo", flush=True); time.sleep(600)
        finally:
            open({str(tmp_path / 'finally.txt')!r}, "w").write("el finally corrió")
    """))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(tmp_path), RAIZ]))
    p = subprocess.Popen([sys.executable, "-u", "-m", "scraper.punto_control", "fase_juguete"], cwd=tmp_path, env=env, stdout=subprocess.PIPE, text=True)
    try:
        assert p.stdout.readline().strip() == "listo"
        p.send_signal(signal.SIGTERM)
        assert p.wait(timeout=30) == 75
    finally:
        if p.poll() is None:
            p.kill()
    assert not (tmp_path / "finally.txt").exists(), "os._exit no corre los finally: por eso se registra el guardado antes"
    guardado = json.loads((tmp_path / "cache.json").read_text())
    assert len(guardado) > 10 and all(v == [0, 1, 2, 3, 4] for v in guardado.values())
    assert (tmp_path / "salida.txt").read_text().startswith("compuesta:")


def test_la_ejecucion_a_medias_no_caduca_mientras_se_reanuda():
    assert cargar_config()["persistencia"]["caducidad_ejecucion_dias"] == 7 and pipeline.CADUCIDAD_DIAS == 7
    inicio = dt.datetime(2026, 12, 20, 12, 47, tzinfo=dt.timezone.utc)
    est = {"modo": "completa", "inicio": inicio.isoformat(), "terminada": False}
    assert pipeline.ejecucion_vigente(est, "completa", inicio + dt.timedelta(days=6, hours=23), 7)
    assert not pipeline.ejecucion_vigente(est, "completa", inicio + dt.timedelta(days=8), 7)
    est["renovada"] = (inicio + dt.timedelta(days=6)).isoformat()      # una reanudación renueva el plazo
    assert pipeline.ejecucion_vigente(est, "completa", inicio + dt.timedelta(days=8), 7)
    assert not pipeline.ejecucion_vigente(est, "completa", inicio + dt.timedelta(days=14), 7)


def test_reanudar_deja_apuntada_la_renovacion(tmp_path, monkeypatch):
    """_main: al reanudar, `renovada` queda en el estado guardado (se mira en el fuente: reanudar de verdad necesita todas las fases)."""
    fuente = open(os.path.join(RAIZ, "scraper/pipeline.py"), encoding="utf-8").read()
    assert re.search(r'Se reanuda la ejecución.*?estado\["renovada"\] = ahora\(\)', fuente, re.S)


def test_cortar_portadas_de_verdad_no_pierde_lo_hecho(tmp_path):
    """N9.536: se para la fase con SIGTERM a mitad de las descargas: las imágenes y la lista de «no tiene» quedan guardadas y se suben."""
    import json
    import signal
    import subprocess
    import sys
    guion = tmp_path / "fase.py"
    guion.write_text(f"""
import io, json, os, sys, time
sys.path.insert(0, {RAIZ!r})
from PIL import Image
from scraper import portadas, portadas_anio, punto_control
from scraper.config import cargar_config
from scraper.http import EstadoHTTP
base = {str(tmp_path)!r}
cfg = cargar_config(); cfg["portadas_anio"] = {{}}
portadas.cargar_config = lambda: cfg
portadas.ruta = lambda p: base + "/" + p
os.makedirs(base + "/data")
json.dump([{{"artista": "A", "titulo": str(i), "fecha": "2026-12-01", "portada": f"https://revista.example/{{i}}.jpg"}} for i in range(400)], open(base + "/data/discos.json", "w"))
b = io.BytesIO(); Image.new("RGB", (300, 300), "red").save(b, "JPEG")
class Nav:
    n = 0
    def flujo(self, url):
        time.sleep(0.02); Nav.n += 1
        if Nav.n == 12: print("LISTO", flush=True)
        if Nav.n % 3 == 0: raise EstadoHTTP("revista.example", 404)
        return type("R", (), {{"content": b.getvalue(), "close": lambda s: None}})()
portadas_anio.navegador = lambda cfg: Nav()
punto_control.instalar_manejador()
portadas.main()
""")
    p = subprocess.Popen([sys.executable, str(guion)], stdout=subprocess.PIPE, text=True, cwd=RAIZ)
    fin = time.time() + 60
    while time.time() < fin and "LISTO" not in (p.stdout.readline() or "LISTO"):
        pass
    time.sleep(0.3)
    p.send_signal(signal.SIGTERM)
    assert p.wait(timeout=40) == 75
    fotos = [f for f in os.listdir(tmp_path / "site/img/p") if f.endswith(".webp")]
    sin = json.load(open(tmp_path / "data/portadas_propias_sin.json"))
    assert len(fotos) >= 7 and len(sin) >= 3 and len(fotos) + len(sin) < 400
    rutas = set(pipeline.rutas_punto_control(cargar_config()))
    assert {"site/img", "data/portadas_propias_sin.json", "data/mapeo_etiquetas.csv", "data/cache/criticas_wikipedia.json"} <= rutas


def test_toda_fase_que_registra_un_fichero_lo_declara_en_su_contrato():
    """N9.536: si una fase guarda algo al pararla y no está en data/contratos.yaml, se guarda en el disco de una máquina que desaparece."""
    declaradas = {cargar_config()["rutas"][k] for k in pipeline.ficheros_de_contratos(_contratos())}
    for f in ("portadas", "criticas_wikipedia", "mapear"):
        t = open(os.path.join(RAIZ, f"scraper/{f}.py"), encoding="utf-8").read()
        assert "registrar" in t
        for fichero in set(re.findall(r'ruta\("(data/portadas[a-z_]*\.json)"\)', t)):
            assert fichero in declaradas, fichero


# N9.626: roturas a propósito que ninguna prueba cazaba (23-dic) ------------------------------------------------------------------
class Candado:
    def __init__(self, libre=True):
        self.libre, self.pasos = libre, []

    def acquire(self, timeout):
        self.pasos.append(timeout)
        return self.libre

    def release(self):
        self.pasos.append("suelto")


@pytest.fixture
def sin_almacen(monkeypatch):
    from scraper import almacen
    hechos = []
    monkeypatch.setattr(almacen, "checkpoint_todos", lambda: hechos.append("checkpoint"))
    return hechos


def test_vaciar_todo_sigue_aunque_uno_falle_y_cuenta_solo_los_hechos(tmp_path, sin_almacen, capsys):
    punto_control.registrar_guardado(str(tmp_path / "bien.json"), {"b": 1, "a": "ñ"})
    punto_control.registrar_guardado(str(tmp_path / "mal.json"), lambda: 1 / 0)
    punto_control.registrar_guardado(str(tmp_path / "f.json"), lambda: [1, 2], indent=None)
    punto_control.registrar(lambda: sin_almacen.append("f1"))
    punto_control.registrar(lambda: int("x"))
    assert punto_control.vaciar_todo(10) == 3 and sin_almacen == ["f1", "checkpoint"]
    assert (tmp_path / "bien.json").read_text(encoding="utf-8") == '{\n"a": "ñ",\n"b": 1\n}' and (tmp_path / "f.json").read_text() == "[1, 2]" and not (tmp_path / "mal.json").exists()
    salida = capsys.readouterr().out
    assert f"(punto de control: no se pudo guardar {tmp_path}/mal.json: ZeroDivisionError: division by zero)" in salida and "(punto de control: un vaciado falló: ValueError:" in salida


def test_un_almacen_que_falla_no_impide_contar_lo_vaciado(monkeypatch, capsys):
    from scraper import almacen
    monkeypatch.setattr(almacen, "checkpoint_todos", lambda: 1 / 0)
    punto_control.registrar(lambda: None)
    assert punto_control.vaciar_todo(10) == 1 and "checkpoint del almacén falló: ZeroDivisionError" in capsys.readouterr().out


def test_un_vaciado_que_se_cuelga_no_pasa_del_tope(sin_almacen):
    punto_control.registrar(lambda: None)
    punto_control.registrar(lambda: time.sleep(5))
    t = time.monotonic()
    assert punto_control.vaciar_todo(0.1) == 1 and time.monotonic() - t < 2


def test_lo_registrado_se_guarda_con_su_candado_y_se_repite_si_cambia_mientras_se_copia(tmp_path):
    p, libre, cogido = str(tmp_path / "x.json"), Candado(), Candado(False)
    punto_control._guardar_registrado(p, {"a": 1}, libre, {})
    punto_control._guardar_registrado(p, {"a": 2}, cogido, {})                    # otro lo tiene: a los 5 s se guarda igual y no se suelta lo que no se cogió
    assert libre.pasos == [5, "suelto"] and cogido.pasos == [5] and json.loads((tmp_path / "x.json").read_text()) == {"a": 2}

    def cambia(veces):
        intentos = []

        def datos():
            intentos.append(1)
            if len(intentos) <= veces:
                raise RuntimeError("dictionary changed size during iteration")
            return {"n": len(intentos)}
        return datos, intentos
    punto_control._guardar_registrado(p, cambia(4)[0], None, {})
    assert json.loads((tmp_path / "x.json").read_text()) == {"n": 5}
    datos, intentos = cambia(99)
    with pytest.raises(RuntimeError):
        punto_control._guardar_registrado(p, datos, libre, {})
    assert len(intentos) == 5 and libre.pasos == [5, "suelto"] * 2                # aunque falle, el candado se suelta


def test_codigo_y_tope_de_la_parada_salen_de_la_configuracion(monkeypatch):
    from scraper import config
    f = lambda c: (monkeypatch.setattr(config, "cargar_config", c), punto_control._config_parada())[1]
    assert f(lambda: {"persistencia": {"codigo_parcial": "9", "punto_control": {"vaciado_seg": 3}}}) == (9, 3.0)
    assert f(lambda: {}) == f(lambda: {"persistencia": {"punto_control": None}}) == f(lambda: 1 / 0) == (75, 20.0)


def test_al_recibir_term_vacia_y_sale_con_el_codigo_parcial(monkeypatch, sin_almacen, capsys):
    puestos, salidas = {}, []
    monkeypatch.setattr(punto_control.signal, "signal", puestos.__setitem__)
    monkeypatch.setattr(punto_control.os, "_exit", salidas.append)
    monkeypatch.setattr(punto_control, "_config_parada", lambda: (9, 10.0))
    punto_control.instalar_manejador()
    punto_control.registrar(lambda: sin_almacen.append("cache"))
    punto_control.registrar(lambda: 1 / 0)
    punto_control.registrar_guardado("/no/existe/x.json", lambda: 1 / 0)
    assert list(puestos) == [signal.SIGTERM] and salidas == []
    puestos[signal.SIGTERM](signal.SIGTERM, None)
    salida = capsys.readouterr().out
    assert salidas == [9] and sin_almacen == ["cache", "checkpoint"] and "vacío las cachés de la fase y paro (código 9)" in salida and "== 1 de 3 vaciados hechos" in salida


def test_preparar_copia_pasa_el_almacen_de_la_configuracion_a_sus_trozos(tmp_path, monkeypatch, capsys):
    from scraper import cache_almacen, config
    vistos = []
    monkeypatch.setattr(cache_almacen, "partir", lambda p, **k: vistos.append((p, k)))
    monkeypatch.setattr(config, "ruta", lambda r: str(tmp_path / r))
    monkeypatch.setattr(config, "cargar_config", lambda: {"rutas": {"almacen": "de_config.db"}, "almacen": {"trozos": {"max_mb": 3}}})
    assert punto_control.preparar_copia({"rutas": {"almacen": "x.db"}}) is False and vistos == []            # no hay fichero
    for f in ("x.db", "de_config.db"):
        (tmp_path / f).write_text("")
    assert punto_control.preparar_copia({"rutas": {"almacen": "x.db"}}) is True and punto_control.preparar_copia() is True
    assert vistos == [(str(tmp_path / "x.db"), {}), (str(tmp_path / "de_config.db"), {"max_mb": 3})]
    monkeypatch.undo()
    (tmp_path / "x.db").write_text("esto no es una base de datos")
    assert punto_control.preparar_copia({"rutas": {"almacen": str(tmp_path / "x.db")}}) is False and "sin pasar a sus trozos" in capsys.readouterr().out


@pytest.fixture
def unidades(tmp_path, monkeypatch):
    p, reloj = tmp_path / "m.json", [100.0]
    monkeypatch.setenv("NOVEDADES_METRICAS_FASE", str(p))
    monkeypatch.setattr(punto_control, "_UNIDADES", {})
    monkeypatch.setattr(punto_control, "_MUESTRAS", [])
    monkeypatch.setattr(punto_control, "_UNID_ULTIMA", [0.0])
    monkeypatch.setattr(punto_control, "_INICIO", 90.04)
    monkeypatch.setattr(punto_control.time, "time", lambda: reloj[0])
    return SimpleNamespace(ruta=p, reloj=reloj, lee=lambda: json.loads(p.read_text()))


def test_las_unidades_hechas_se_suman_por_clave_y_se_escriben_cada_cinco_segundos(unidades, monkeypatch):
    v = punto_control.volcar_unidades
    unidades.ruta.write_text('{"otra": 1}')
    v(1, 10)
    assert unidades.lee() == {"otra": 1, "unidades": {"hechas": 1, "total": 10, "muestras": [[10.0, 1]]}}
    unidades.reloj[0] = 104.9
    v(2, 10)
    assert unidades.lee()["unidades"]["hechas"] == 1                                # aún no han pasado 5 segundos
    v(3, 5, "fuentes", forzar=True)
    assert unidades.lee()["unidades"] == {"hechas": 5, "total": 15, "muestras": [[10.0, 1], [14.9, 5]]}
    unidades.reloj[0] = 109.9
    v(4, 10)
    assert unidades.lee()["unidades"]["muestras"][-1] == [19.9, 7]
    for i in range(70):
        v(i, 100, forzar=True)
    m = unidades.lee()["unidades"]["muestras"]
    assert len(m) == 60 and m[-1][1] == 72 and m[0][1] == 13                        # solo las 60 últimas
    monkeypatch.delenv("NOVEDADES_METRICAS_FASE")
    v(1000, 1000, forzar=True)
    assert unidades.lee()["unidades"]["muestras"] == m


def test_unas_metricas_danadas_no_paran_la_fase(unidades):
    unidades.ruta.write_text("{roto")
    punto_control._escribir_metricas(str(unidades.ruta), {"a": 1})
    assert unidades.ruta.read_text() == "{roto"
    punto_control._escribir_metricas(str(unidades.ruta.parent / "no" / "existe.json"), {"a": 1})


def test_las_metricas_de_red_suman_todas_las_webs_de_todos_los_navegadores(tmp_path, monkeypatch):
    from scraper import http

    class Nav:
        def __init__(self, contadores, peticiones, extra=None):
            self.contadores, self.peticiones, self.extra = contadores, peticiones, extra
    al_salir, p = [], tmp_path / "m.json"
    monkeypatch.setattr(http, "Navegador", Nav)
    monkeypatch.setattr(punto_control.atexit, "register", al_salir.append)
    punto_control.instalar_metricas(str(p))
    p.write_text('{"unidades": {"hechas": 1}}')
    assert http.Navegador({"a": {"red": 1, "cache": 2}}, 3, extra="e").extra == "e"
    http.Navegador({"a": {"red": 4}, "b": {"304": 1}}, 5)
    assert al_salir == punto_control._vaciadores and len(al_salir) == 1              # al acabar la fase y al pararla
    al_salir[0]()
    assert json.loads(p.read_text()) == {"unidades": {"hechas": 1}, "hosts": {"a": {"red": 5, "cache": 2}, "b": {"304": 1}}, "peticiones": 8}


def test_ejecutar_prepara_la_parada_antes_de_arrancar_la_fase(monkeypatch):
    from scraper import almacen
    pasos = []
    monkeypatch.setattr(sys, "argv", ["punto_control"])
    monkeypatch.setattr(punto_control, "instalar_manejador", lambda: pasos.append("manejador"))
    monkeypatch.setattr(punto_control, "instalar_metricas", lambda p: pasos.append(p))
    monkeypatch.setattr(almacen, "registrar_atexit", lambda: pasos.append("atexit"))
    monkeypatch.setattr(punto_control.runpy, "run_module", lambda m, **k: pasos.append((m, k, list(sys.argv))))
    monkeypatch.delenv("NOVEDADES_METRICAS_FASE", raising=False)
    punto_control.ejecutar("scraper.recoger", ["--solo=a"])
    corre = ("scraper.recoger", {"run_name": "__main__", "alter_sys": True}, ["scraper/recoger.py", "--solo=a"])
    assert pasos == ["manejador", "atexit", corre]
    monkeypatch.setenv("NOVEDADES_METRICAS_FASE", "m.json")
    pasos.clear()
    punto_control.ejecutar("scraper.recoger", ["--solo=a"])
    assert pasos == ["manejador", "atexit", "m.json", corre]
