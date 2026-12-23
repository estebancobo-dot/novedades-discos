"""N9.84 (infraestructura de la carga): cachés fuera de git (A1), estado verdadero y parada parcial (A4), punto de control y SIGTERM (A3),
caché HTTP con fecha interna (A2), tamaño de ficheros (A12), User-Agent con contacto (A15), constantes en la configuración (A21)
y pruebas de fallo (A17): TERM a mitad de fase y dos escritores sobre la misma rama."""
import datetime as dt
import json
import os
import signal
import subprocess
import sys
import textwrap
import time

import pytest

from scraper import pipeline, validar
from scraper.config import cargar_config
from scraper.http import Navegador, guardar_json

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ----------------------------------------------------------------------------------------------- git de verdad (A1, A17)
def _git(cwd, *a, check=True):
    return subprocess.run(["git", *a], cwd=cwd, check=check, capture_output=True, text=True)


def _repo(tmp_path, nombre="a", remoto=None):
    """Un clon con un remoto desnudo; la rama se llama `datos` como en producción."""
    if remoto is None:
        remoto = tmp_path / "remoto.git"
        _git(tmp_path, "init", "-q", "--bare", "-b", "datos", str(remoto))
    d = tmp_path / nombre
    _git(tmp_path, "clone", "-q", str(remoto), str(d))
    _git(d, "config", "user.email", "t@example.org")
    _git(d, "config", "user.name", "t")
    _git(d, "checkout", "-q", "-B", "datos")
    return d, remoto


def _config_pruebas():
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"])
    return cfg


def _escribir(base, rel, texto="x"):
    p = base / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texto, encoding="utf-8")


def test_git_guardar_no_sube_las_caches_de_paginas_y_saca_las_que_ya_estaban(tmp_path, monkeypatch):
    """A1: 127.000 páginas versionadas rompían el checkout y la caché de Actions. Se excluyen al guardar y, si ya estaban, se sacan del índice."""
    repo, _ = _repo(tmp_path)
    monkeypatch.setattr(pipeline, "RAIZ", str(repo))
    (repo / ".gitignore").write_text("/data/*.json\n/data/cache/\n")
    # herencia: la rama ya tenía páginas y lecturas versionadas a la fuerza (como hoy en `datos`)
    _escribir(repo, "data/cache/http/aa.json", "{}")
    _escribir(repo, "data/cache/lecturas/f.json", "{}")
    _escribir(repo, "data/cache/musicbrainz.json", "{}")
    _git(repo, "add", "-A", "-f", ".gitignore", "data")
    _git(repo, "commit", "-q", "-m", "antes")
    _git(repo, "push", "-q", "-u", "origin", "datos")
    assert "data/cache/http/aa.json" in _git(repo, "ls-files").stdout
    # una carga nueva: dato nuevo, página nueva y caché pequeña cambiada
    _escribir(repo, "data/discos.json", '{"d": 1}')
    _escribir(repo, "data/cache/http/bb.json", "{}")
    _escribir(repo, "data/cache/musicbrainz.json", '{"nuevo": 1}')
    pipeline.git_guardar("Datos: prueba", config=_config_pruebas())
    versionados = _git(repo, "ls-files").stdout.split()
    assert not [f for f in versionados if f.startswith(("data/cache/http", "data/cache/lecturas"))], "las cachés de páginas salen de git"
    assert "data/discos.json" in versionados, "el dato ignorado por .gitignore sí se guarda (-f)"
    assert "data/cache/musicbrainz.json" in versionados, "las cachés pequeñas se siguen versionando (punto de control)"
    assert (repo / "data/cache/http/aa.json").exists() and (repo / "data/cache/http/bb.json").exists(), "los ficheros siguen en disco"
    assert _git(repo, "status", "--porcelain").stdout.strip() == ""
    assert _git(repo, "rev-parse", "HEAD").stdout == _git(repo, "rev-parse", "origin/datos").stdout, "subido"
    # y una página nueva más no vuelve a entrar
    _escribir(repo, "data/cache/http/cc.json", "{}")
    pipeline.git_guardar("Datos: otra", config=_config_pruebas())
    assert "data/cache/http/cc.json" not in _git(repo, "ls-files").stdout


def test_punto_de_control_sube_solo_estado_y_caches_pequenas(tmp_path, monkeypatch):
    """A3: el commit de punto de control lleva el estado, docs/estado.md y las cachés pequeñas (MusicBrainz, etiquetas extra); nada más."""
    repo, _ = _repo(tmp_path)
    monkeypatch.setattr(pipeline, "RAIZ", str(repo))
    (repo / ".gitignore").write_text("/data/*.json\n/data/cache/\n/docs/estado.md\n")
    _escribir(repo, "README.md")
    _git(repo, "add", "-A", "-f", ".")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "push", "-q", "-u", "origin", "datos")
    _escribir(repo, "data/estado_pipeline.json", '{"parcial": true}')
    _escribir(repo, "docs/estado.md", "estado")
    _escribir(repo, "data/cache/musicbrainz.json", '{"mb": 1}')
    _escribir(repo, "data/cache/etiquetas_extra.json", '{"e": 1}')
    _escribir(repo, "data/cache/http/p.json", "{}")           # no
    _escribir(repo, "data/discos.json", "{}")                 # no: lo cierra la fase
    assert pipeline.punto_de_control("punto", str(repo / "data/estado_pipeline.json"), _config_pruebas()) is True
    subidos = set(_git(repo, "show", "--name-only", "--format=", "HEAD").stdout.split())
    assert subidos == {"data/estado_pipeline.json", "docs/estado.md", "data/cache/musicbrainz.json", "data/cache/etiquetas_extra.json"}
    assert _git(repo, "rev-parse", "HEAD").stdout == _git(repo, "rev-parse", "origin/datos").stdout


def test_la_web_que_se_rehace_sola_no_se_guarda_y_la_que_estaba_sale(tmp_path, monkeypatch):
    """N9.81-D-D.3.2: 50.801 ficheros de site/ que `scraper.web` rehace siempre; en `datos` solo hacían lentas las subidas."""
    repo, _ = _repo(tmp_path)
    monkeypatch.setattr(pipeline, "RAIZ", str(repo))
    viejos = ["site/data/discos.json", "site/d/x.html", "site/a/y.html", "site/rss/todo.xml", "site/cal/todo.ics"]
    for r in viejos:
        _escribir(repo, r)
    _escribir(repo, "site/index.html")
    _git(repo, "add", "-A", "-f", "site")
    _git(repo, "commit", "-q", "-m", "antes")
    _git(repo, "push", "-q", "-u", "origin", "datos")
    _escribir(repo, "data/discos.json", "{}")
    _escribir(repo, "site/data/discos.json", "nuevo")
    pipeline.git_guardar("Datos: prueba", config=_config_pruebas())
    versionados = set(_git(repo, "ls-files").stdout.split())
    assert not versionados & set(viejos) and {"data/discos.json", "site/index.html"} <= versionados
    assert all((repo / r).exists() for r in viejos), "siguen en disco para validarlos y publicarlos"


def test_punto_de_control_que_falla_no_para_el_trabajo(tmp_path, monkeypatch):
    repo, _ = _repo(tmp_path)
    monkeypatch.setattr(pipeline, "RAIZ", str(repo))
    monkeypatch.setattr(pipeline, "git_guardar", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("sin red")))
    assert pipeline.punto_de_control("x", str(repo / "data/estado_pipeline.json"), _config_pruebas()) is False


def test_dos_escritores_sobre_datos_se_unen_y_en_conflicto_gana_lo_propio(tmp_path, monkeypatch):
    """A17: la carga semanal y universo.yml empujan a `datos` a la vez; el segundo en subir integra lo del primero (no pierde ninguno)."""
    a, remoto = _repo(tmp_path, "a")
    (a / ".gitignore").write_text("/data/*.json\n")
    _escribir(a, "data/comun.json", '{"v": 0}')
    _git(a, "add", "-A", "-f", ".gitignore", "data")
    _git(a, "commit", "-q", "-m", "base")
    _git(a, "push", "-q", "-u", "origin", "datos")
    b, _ = _repo(tmp_path, "b", remoto)
    _git(b, "pull", "-q", "origin", "datos")
    # el escritor B (otra carga) sube primero: un fichero propio y un cambio en el común
    _escribir(b, "data/universo_mb.json", '{"u": 1}')
    _escribir(b, "data/comun.json", '{"v": "de B"}')
    _git(b, "add", "-A", "-f", "data")
    _git(b, "commit", "-q", "-m", "B")
    _git(b, "push", "-q", "origin", "datos")
    # el escritor A no lo sabe: guarda lo suyo con git_guardar
    monkeypatch.setattr(pipeline, "RAIZ", str(a))
    monkeypatch.chdir(a)                                   # unir_main resuelve conflictos en el directorio actual
    monkeypatch.setattr(pipeline.time, "sleep", lambda s: None)
    _escribir(a, "data/discos.json", '{"d": 1}')
    _escribir(a, "data/comun.json", '{"v": "de A"}')
    pipeline.git_guardar("A", config=_config_pruebas())
    _git(a, "fetch", "-q", "origin")
    assert _git(a, "rev-parse", "HEAD").stdout == _git(a, "rev-parse", "origin/datos").stdout
    ficheros = _git(a, "ls-files").stdout.split()
    assert "data/discos.json" in ficheros and "data/universo_mb.json" in ficheros, "ninguno de los dos pierde su trabajo"
    assert json.loads((a / "data/comun.json").read_text()) == {"v": "de A"}, "en el fichero común gana lo propio"


# ----------------------------------------------------------------------------------------------- estado (A4)
@pytest.fixture
def entorno(tmp_path, monkeypatch):
    estado, manual = tmp_path / "estado.json", tmp_path / "manual.json"
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {"rutas": {"estado_pipeline": str(estado), "estado_pipeline_manual": str(manual)},
                                                           "persistencia": {"codigo_parcial": 75}})
    monkeypatch.setattr(pipeline, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline, "escribir_estado", lambda: None)
    monkeypatch.setattr(pipeline.datos_io, "existe", lambda c, t: False)      # sin discos leídos antes: la completa no pide motivo (N9.477)
    monkeypatch.setattr(pipeline.os.path, "exists", lambda p: True if str(p).endswith(".py") else os.path.isfile(p))
    return estado, manual


def test_la_fase_figura_en_curso_en_el_estado_antes_de_empezar_y_en_git(entorno, monkeypatch):
    """A4: `en_curso` se escribe (y con --git se sube) ANTES de lanzar la fase, no solo al cerrarla."""
    estado, _ = entorno
    vistos, commits = [], []
    monkeypatch.setattr(pipeline, "punto_de_control", lambda msg, p, cfg=None: commits.append(msg) or True)
    monkeypatch.setattr(pipeline, "git_guardar", lambda msg, **k: commits.append(msg))

    def correr(argv, espera=90):
        e = json.loads(estado.read_text())
        vistos.append((argv[4], [v["estado"] for v in e["fases"].values()][-1], len(commits)))
        return 0

    monkeypatch.setattr(pipeline, "_correr", correr)
    assert pipeline.main(["--git"]) == 0
    assert all(est == "en_curso" for _, est, _ in vistos)
    assert commits[0].endswith("empieza la fase recoger"), "el primer commit es el de «empieza»"
    assert vistos[0][2] == 1, "al lanzar la primera fase ya había subido su `en_curso`"
    assert json.loads(estado.read_text())["terminada"] is True


def test_una_ejecucion_manual_no_pisa_la_carga_completa_a_medias(entorno, monkeypatch):
    """A4: #93 (`--fases=web`) sobrescribió el estado de una completa a medias y escribió `terminada: true`. Ahora lleva su propio fichero."""
    estado, manual = entorno
    previo = {"modo": "completa", "inicio": pipeline.ahora(), "terminada": False,
              "fases": {"recoger": {"estado": "hecha"}, "enriquecer": {"estado": "en_curso"}}}
    estado.write_text(json.dumps(previo))
    monkeypatch.setattr(pipeline, "_correr", lambda argv, espera=90: 0)
    for banderas in (["--fases=web"], ["--desde=web"], ["--solo=bpm_mejores"], ["--fechas=2026-01-01:2026-01-31"]):
        assert pipeline.main(banderas) == 0, banderas
        assert json.loads(estado.read_text()) == previo, f"{banderas} no debe tocar el estado de la completa"
        assert json.loads(manual.read_text())["manual"] is True
    # y la diaria sigue viendo la completa pendiente: reanuda por `enriquecer`
    llamadas = []
    monkeypatch.setattr(pipeline, "_correr", lambda argv, espera=90: llamadas.append(argv[4]) or 0)
    assert pipeline.main(["--solo-reanudar"]) == 0
    assert llamadas[0] == "scraper.enriquecer" and "scraper.recoger" not in llamadas


def test_una_carga_de_fuentes_sueltas_cortada_por_tiempo_sigue_donde_iba(entorno, monkeypatch):
    """N9.601: la relectura de 31 fuentes se paró en `portadas` y, al relanzarse sola, volvió a empezar por leer las revistas."""
    _, manual = entorno
    llamadas, pide = [], ["--solo=louder,tlobf", "--fechas=2025-01-01:2026-12-31"]
    monkeypatch.setattr(pipeline, "punto_de_control", lambda msg, p, cfg=None: True)
    correr = lambda corta: lambda argv, espera=90: llamadas.append(argv[4]) or (75 if corta and argv[4] == "scraper.portadas" else 0)
    monkeypatch.setattr(pipeline, "_correr", correr(True))
    assert pipeline.main(pide) == 75 and llamadas[0] == "scraper.recoger" and llamadas[-1] == "scraper.portadas"
    for otro in (["--solo=louder"], [*pide, "--nueva"]):                    # otra petición, o pedir empezar de nuevo: desde el principio
        antes = manual.read_text()
        llamadas.clear()
        pipeline.main(otro)
        assert llamadas[0] == "scraper.recoger", otro
        manual.write_text(antes)
    monkeypatch.setattr(pipeline, "_correr", correr(False))
    llamadas.clear()
    assert pipeline.main(pide) == 0 and llamadas[0] == "scraper.portadas" and "scraper.recoger" not in llamadas
    llamadas.clear()
    assert pipeline.main(pide) == 0 and llamadas[0] == "scraper.recoger", "si ya terminó, volver a pedirlo es una carga nueva"


def test_parada_por_tiempo_deja_estado_parcial_codigo_75_y_la_diaria_continua(entorno, monkeypatch):
    estado, _ = entorno
    puntos = []
    monkeypatch.setattr(pipeline, "punto_de_control", lambda msg, p, cfg=None: puntos.append(msg) or True)
    monkeypatch.setattr(pipeline, "git_guardar", lambda msg, **k: None)
    llamadas = []

    def correr(argv, espera=90):
        llamadas.append(argv[4])
        if argv[4] == "scraper.enriquecer":
            pipeline._PARANDO.set()                    # llega SIGTERM de `timeout` mientras trabaja esta fase
            return 75                                  # y la fase vació sus cachés y salió con el código de parcial
        return 0

    monkeypatch.setattr(pipeline, "_correr", correr)
    assert pipeline.main(["--git"]) == 75
    e = json.loads(estado.read_text())
    assert e["parcial"] is True and e["motivo_parcial"] == "tiempo" and e["terminada"] is False
    assert e["fases"]["recoger"]["estado"] == "hecha" and e["fases"]["enriquecer"]["estado"] == "parcial"
    assert any("punto de control" in m and "parada parcial" in m for m in puntos), "el estado y las cachés pequeñas se suben al parar"
    # la diaria (--solo-reanudar) la ve pendiente y sigue por la fase cortada, sin repetir las hechas
    llamadas.clear()
    monkeypatch.setattr(pipeline, "_correr", lambda argv, espera=90: llamadas.append(argv[4]) or 0)
    assert pipeline.main(["--solo-reanudar"]) == 0
    assert llamadas[0] == "scraper.enriquecer" and "scraper.recoger" not in llamadas
    e = json.loads(estado.read_text())
    assert e["terminada"] is True and "parcial" not in e


def test_term_entre_fases_tambien_es_parcial_y_no_arranca_otra_fase(entorno, monkeypatch):
    estado, _ = entorno
    llamadas = []

    def correr(argv, espera=90):
        llamadas.append(argv[4])
        pipeline._PARANDO.set()                        # TERM justo cuando acaba la primera fase (r == 0)
        return 0

    monkeypatch.setattr(pipeline, "_correr", correr)
    assert pipeline.main([]) == 75
    assert llamadas == ["scraper.recoger"]
    e = json.loads(estado.read_text())
    assert e["fases"]["recoger"]["estado"] == "hecha" and e["parcial"] is True and not e["terminada"]


def test_un_fallo_de_fase_sigue_siendo_codigo_1(entorno, monkeypatch):
    estado, _ = entorno
    monkeypatch.setattr(pipeline, "_correr", lambda argv, espera=90: 3)
    assert pipeline.main([]) == 1
    assert json.loads(estado.read_text())["fases"]["recoger"]["estado"] == "fallida"


def test_el_codigo_de_parcial_sale_de_la_configuracion():
    assert pipeline.codigo_parcial(cargar_config()) == 75
    assert pipeline.codigo_parcial({"persistencia": {"codigo_parcial": 77}}) == 77


# ----------------------------------------------------------------------------------------------- SIGTERM de verdad (A3, A17)
def test_sigterm_a_mitad_de_fase_vacia_las_caches_y_sale_con_75(tmp_path):
    """A17: un proceso de fase real recibe TERM (como con `timeout`), vacía lo registrado y sale con 75, sin esperar a sus hilos."""
    (tmp_path / "fase_de_prueba.py").write_text(textwrap.dedent(f"""
        import os, sys, time, threading, json
        from scraper.punto_control import registrar
        cache = {{"consultas": 0}}
        def vaciar():
            with open({str(tmp_path / 'cache_vaciada.json')!r}, "w") as f:
                json.dump(cache, f)
        registrar(vaciar)
        threading.Thread(target=lambda: time.sleep(600), daemon=False).start()      # un hilo que no acaba nunca
        cache["consultas"] = 42
        print("listo", flush=True)
        time.sleep(600)
    """))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(tmp_path), RAIZ]))
    p = subprocess.Popen([sys.executable, "-u", "-m", "scraper.punto_control", "fase_de_prueba"], cwd=tmp_path, env=env,
                         stdout=subprocess.PIPE, text=True)
    try:
        assert p.stdout.readline().strip() == "listo"
        t0 = time.time()
        p.send_signal(signal.SIGTERM)
        assert p.wait(timeout=30) == 75
        assert time.time() - t0 < 25, "no espera al hilo de 600 s"
    finally:
        if p.poll() is None:
            p.kill()
    assert json.loads((tmp_path / "cache_vaciada.json").read_text()) == {"consultas": 42}


def test_punto_control_pasa_los_argumentos_y_el_codigo_de_salida_de_la_fase(tmp_path):
    (tmp_path / "fase_args.py").write_text("import sys\nprint('args', sys.argv[1:])\nsys.exit(3 if '--falla' in sys.argv else 0)\n")
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(tmp_path), RAIZ]))
    r = subprocess.run([sys.executable, "-m", "scraper.punto_control", "fase_args", "--fusionar", "--falla"], cwd=tmp_path, env=env,
                       capture_output=True, text=True)
    assert r.returncode == 3 and "['--fusionar', '--falla']" in r.stdout


def test_la_subida_periodica_se_repite_y_se_para(monkeypatch):
    n = []
    with pipeline.SubidaPeriodica(0.05, lambda: n.append(1)):
        time.sleep(0.4)
    antes = len(n)
    assert antes >= 3
    time.sleep(0.2)
    assert len(n) == antes, "al salir de la fase deja de subir"


def test_la_subida_periodica_no_para_el_trabajo_si_falla():
    def mal():
        raise RuntimeError("sin red")
    with pipeline.SubidaPeriodica(0.05, mal):
        time.sleep(0.2)                                # no explota


def test_los_puntos_de_control_suben_solo_el_estado_y_las_caches_pequenas():
    cfg = cargar_config()
    r = pipeline.rutas_punto_control(cfg)
    assert {"data/cache/musicbrainz.json", "data/cache/etiquetas_extra.json"} <= set(r)
    assert not any("http" in x or "lecturas" in x for x in r)
    assert float(cfg["persistencia"]["punto_control"]["cada_minutos"]) == 30


# ----------------------------------------------------------------------------------------------- caché HTTP con fecha interna (A2)
class _R:
    def __init__(self, estado, texto):
        self.status_code, self.text, self.headers, self.url = estado, texto, {}, "https://web.example/x"
        self.encoding = self.apparent_encoding = "utf-8"


class _Sesion:
    def __init__(self, textos):
        self.textos, self.llamadas = list(textos), 0

    def get(self, url, headers=None, timeout=None):
        self.llamadas += 1
        return _R(200, self.textos.pop(0))


@pytest.fixture
def nav(tmp_path, monkeypatch):
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalo_por_defecto=0.0, intervalos={}, respetar_robots_txt=False)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    return Navegador(cfg, str(tmp_path))


def _guardar_pagina(nav, url, fecha, texto="viejo"):
    p = nav._ruta_cache(url)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    d = {"url": url, "estado": 200, "texto": texto}
    if fecha is not None:
        d["fecha"] = fecha.isoformat()
    guardar_json(p, d)
    return p


def test_la_cache_http_caduca_por_su_fecha_interna_no_por_el_mtime(nav):
    """A2: `git checkout`/restaurar la caché ponen «ahora» a todos los ficheros; una página de hace 5 días no puede parecer de hoy."""
    url = "https://web.example/vieja"
    p = _guardar_pagina(nav, url, dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5))
    os.utime(p, None)                                  # mtime = ahora
    nav.sesion = _Sesion(["nuevo"])
    r = nav.get(url)
    assert r.texto == "nuevo" and not r.desde_cache and nav.sesion.llamadas == 1
    assert nav.registro_guardado(url)["fecha"] > (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)).isoformat(), "la copia nueva lleva fecha"


def test_una_pagina_reciente_se_sirve_aunque_el_fichero_parezca_antiguo(nav):
    url = "https://web.example/reciente"
    p = _guardar_pagina(nav, url, dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1), "guardado")
    viejo = time.time() - 30 * 86400
    os.utime(p, (viejo, viejo))                        # mtime de hace un mes
    nav.sesion = _Sesion([])
    r = nav.get(url)
    assert r.desde_cache and r.texto == "guardado" and nav.sesion.llamadas == 0


def test_una_pagina_sin_fecha_interna_se_considera_caducada_pero_sigue_ahi_para_quien_la_lee_sin_mirar_su_edad(nav):
    url = "https://web.example/sin-fecha"
    p = _guardar_pagina(nav, url, None, "antigua")
    assert not nav._vigente(json.load(open(p)))          # sin fichero que mirar: caducada
    # N9.81-H: con el fichero delante se usa SU fecha (una caché anterior a N9.84 no se tira entera): reciente vale, vieja caduca
    assert nav._vigente(json.load(open(p)), p)
    viejo = time.time() - 3 * 86400
    os.utime(p, (viejo, viejo))
    nav.sesion = _Sesion(["nueva"])
    assert nav.get(url).texto == "nueva"


def test_las_esperas_y_reintentos_de_red_salen_de_la_configuracion(tmp_path, monkeypatch):
    """A21: reintentos y esperas de http.py ya no están escritos en el código."""
    import requests
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalo_por_defecto=0.0, intervalos={}, respetar_robots_txt=False,
                             reintentos_red=1, espera_red_seg=7)
    n = Navegador(cfg, str(tmp_path))
    esperas = []
    monkeypatch.setattr(time, "sleep", lambda s: esperas.append(s))

    class Caida:
        llamadas = 0

        def get(self, *a, **k):
            Caida.llamadas += 1
            raise requests.ConnectionError("sin red")

    n.sesion = Caida()
    with pytest.raises(ConnectionError):
        n.get("https://web.example/caida")
    assert Caida.llamadas == 2 and len(esperas) == 1 and 7.0 <= esperas[0] <= 7.0 * 1.25 + 1e-9   # E5: con aleatoriedad


def test_la_configuracion_trae_todas_las_constantes_de_http_y_pipeline():
    c = cargar_config()
    for k in ("reintentos_red", "espera_red_seg", "espera_503_seg", "espera_429_seg", "retry_after_max_seg"):
        assert k in c["peticiones"], k
    for k in ("fuera_de_git", "se_rehace", "git_rutas", "git_reintentos", "caducidad_ejecucion_dias", "codigo_parcial", "punto_control"):
        assert k in c["persistencia"], k
    fuente = open(os.path.join(RAIZ, "scraper/http.py"), encoding="utf-8").read()
    assert "time.sleep(5 *" not in fuente and "time.sleep(3 *" not in fuente and "Retry-After\")), 120)" not in fuente


# ----------------------------------------------------------------------------------------------- User-Agent con contacto (A15)
def test_el_user_agent_lleva_la_url_publica_como_contacto_y_nunca_un_correo():
    ident = cargar_config()["identificacion"]
    url = "https://github.com/estebancobo-dot/novedades-discos"
    assert ident["contacto_url"] == url
    for k in ("user_agent", "user_agent_musicbrainz"):
        assert url in ident[k], f"{k} debe llevar el contacto"
        assert "@" not in ident[k], f"{k}: nunca un correo (decisión del usuario)"
        assert "generic research client" not in ident[k]
        assert "bot" in ident[k].lower(), f"{k}: lleva la palabra «bot» (R8: se identifica como robot, política de Wikimedia/MusicBrainz)"


# ----------------------------------------------------------------------------------------------- tamaño de ficheros (A12) y comprobaciones nuevas
def _contexto_en(tmp_path, monkeypatch):
    monkeypatch.setattr(validar, "RAIZ", str(tmp_path))
    monkeypatch.setattr(validar, "ruta", lambda r: os.path.join(str(tmp_path), r))
    c = type("C", (), {})()
    c.config = cargar_config()
    c.umb = {"tamano_ficheros": {"limite_mib": 1, "aviso_pct": 70, "fallo_pct": 95}}
    c.rutas = c.config["rutas"]
    return c


def _fichero(tmp_path, rel, bytes_):
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"x" * bytes_)


def test_tamano_ficheros_avisa_al_70_y_falla_al_95(tmp_path, monkeypatch):
    c = _contexto_en(tmp_path, monkeypatch)
    _fichero(tmp_path, "data/pequeno.json", 1000)
    assert validar.tamano_ficheros(c)["estado"] == "ok"
    _fichero(tmp_path, "data/mediano.json", int(1024 * 1024 * 0.75))
    r = validar.tamano_ficheros(c)
    assert r["estado"] == "aviso" and "data/mediano.json" in r["ejemplos"][0]
    _fichero(tmp_path, "data/candidatos.json", int(1024 * 1024 * 0.96))
    r = validar.tamano_ficheros(c)
    assert r["estado"] == "fallo" and "data/candidatos.json" in r["ejemplos"][0]


def test_tamano_ficheros_no_mira_las_caches(tmp_path, monkeypatch):
    c = _contexto_en(tmp_path, monkeypatch)
    _fichero(tmp_path, "data/ok.json", 10)
    _fichero(tmp_path, "data/cache/http/enorme.json", 5 * 1024 * 1024)
    assert validar.tamano_ficheros(c)["estado"] == "ok"


def test_cache_fuera_de_git_detecta_paginas_versionadas(tmp_path, monkeypatch):
    c = _contexto_en(tmp_path, monkeypatch)
    repo, _ = _repo(tmp_path, "r")
    monkeypatch.setattr(validar, "RAIZ", str(repo))
    _escribir(repo, "data/cache/http/a.json")
    assert validar.cache_fuera_de_git(c)["estado"] == "ok"
    _git(repo, "add", "-f", "data/cache/http/a.json")
    r = validar.cache_fuera_de_git(c)
    assert r["estado"] == "fallo" and r["valor"] == 1


def test_ejecucion_sin_parar_avisa_si_la_carga_quedo_parcial(tmp_path, monkeypatch):
    c = _contexto_en(tmp_path, monkeypatch)
    c.rutas = dict(c.rutas, estado_pipeline="data/estado_pipeline.json")
    assert validar.ejecucion_sin_parar(c)["estado"] == "sin_datos"
    _escribir(tmp_path, "data/estado_pipeline.json", json.dumps({"modo": "completa", "inicio": "2026-12-12T00:00:00+00:00", "terminada": False,
                                                                 "parcial": True, "motivo_parcial": "tiempo", "fases": {"recoger": {"estado": "parcial"}}}))
    r = validar.ejecucion_sin_parar(c)
    assert r["estado"] == "aviso" and r["valor"] == "parcial" and "tiempo" in r["detalle"]
    _escribir(tmp_path, "data/estado_pipeline.json", json.dumps({"modo": "completa", "inicio": "2026-12-12T00:00:00+00:00", "terminada": True, "fases": {}}))
    assert validar.ejecucion_sin_parar(c)["estado"] == "ok"


def test_los_modulos_de_infraestructura_no_llevan_direcciones_de_servicios_escritas():
    """A21: las direcciones de servicios y los contactos viven en data/config.yaml, no en el código de http, pipeline ni punto_control."""
    for f in ("http.py", "pipeline.py", "punto_control.py"):
        codigo = [l for l in open(os.path.join(RAIZ, "scraper", f), encoding="utf-8").read().splitlines() if not l.strip().startswith("#")]
        assert not [l for l in codigo if "http://" in l or "https://" in l], f


def test_a7_metricas_de_carga_guardan_historico_y_cuentan_ficheros_nuevos(tmp_path, monkeypatch):
    """N9.81-A7: cada ejecución terminada añade segundos y llamadas nuevas por fase a metricas_carga.json (últimas N)."""
    import time as _t
    from scraper import pipeline
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "viejo").write_text("x")
    os.utime(cache / "viejo", (1, 1))
    t0 = _t.time() - 5
    (cache / "nuevo1").write_text("x")
    (cache / "nuevo2").write_text("x")
    assert pipeline.contar_ficheros_nuevos(str(cache), t0) == 2
    destino = tmp_path / "m.json"
    cfg = {"rutas": {"metricas_carga": str(destino)}}
    est = {"inicio": "2026-12-12T00:00:00+00:00", "modo": "completa", "terminada": True,
           "fases": {"recoger": {"segundos": 60, "cache_nuevos": 10, "estado": "hecha"}, "web": {"segundos": 5, "estado": "hecha"}}}
    r = pipeline.registrar_metricas(est, cfg, maximo=2)
    assert r["segundos"] == 65 and r["llamadas_nuevas"] == 10
    pipeline.registrar_metricas(est, cfg, maximo=2)          # la misma ejecución no se duplica
    est2 = dict(est, inicio="2026-12-13T00:00:00+00:00")
    pipeline.registrar_metricas(est2, cfg, maximo=2)
    pipeline.registrar_metricas(dict(est, inicio="2026-12-14T00:00:00+00:00"), cfg, maximo=2)
    ej = json.load(open(destino))["ejecuciones"]
    assert len(ej) == 2 and ej[-1]["inicio"].startswith("2026-12-14")


def test_metricas_por_servicio_e_identidad_de_ejecucion(tmp_path, monkeypatch):
    """N9.102-1a/1d: las métricas llevan red y caché por web, y cada estado dice qué carga (id y rama) lo escribió."""
    from scraper import pipeline
    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2")
    monkeypatch.setenv("GITHUB_REF_NAME", "datos")
    ident = pipeline.identidad_ejecucion("completa")
    assert (ident["id"], ident["rama"], ident["modo"]) == ("123-2", "datos", "completa")
    estado = {"modo": "completa", "inicio": "2026-12-13T00:00:00+00:00", "terminada": True, "ejecucion": ident, "fases": {
        "recoger": {"estado": "hecha", "segundos": 10, "servicios": {"a.com": {"red": 5, "cache": 1}}},
        "enriquecer": {"estado": "hecha", "segundos": 4, "servicios": {"a.com": {"red": 2, "304": 3}, "b.org": {"cache": 7}}}}}
    reg = pipeline.registrar_metricas(estado, {"rutas": {"metricas_carga": str(tmp_path / "m.json")}})
    assert reg["servicios"]["a.com"] == {"red": 7, "cache": 1, "304": 3}
    assert (reg["llamadas_red"], reg["llamadas_cache"]) == (7, 11)
    assert reg["ejecucion"]["id"] == "123-2" and reg["fases"]["recoger"]["servicios"]["a.com"]["red"] == 5


def test_el_tiempo_y_las_peticiones_de_una_fase_cortada_se_suman(entorno, monkeypatch):
    """N9.447: la carga del 21-dic duró 13 h 20 min y constaba como 5 h 19 min, porque cada reanudación pisaba lo anterior."""
    estado, _ = entorno

    def pasada(codigo, red):
        def correr(argv, espera=90):
            if argv[4] == "scraper.enriquecer":
                with open(os.environ["NOVEDADES_METRICAS_FASE"], "w") as f:
                    json.dump({"hosts": {"mb": {"red": red, "cache": 1}}, "peticiones": red}, f)
                return codigo
            return 0
        return correr
    monkeypatch.setattr(pipeline, "_correr", pasada(75, 40))
    assert pipeline.main([]) == 75
    e = json.loads(estado.read_text())
    e["fases"]["enriquecer"]["segundos"] = 1000
    estado.write_text(json.dumps(e))
    monkeypatch.setattr(pipeline, "_correr", pasada(0, 2))
    assert pipeline.main(["--solo-reanudar"]) == 0
    f = json.loads(estado.read_text())["fases"]["enriquecer"]
    assert f["segundos"] >= 1000 and f["servicios"]["mb"] == {"red": 42, "cache": 2} and f["peticiones"] == 42
    from scraper.estado import cache_de_fase
    assert cache_de_fase(f).startswith("2 / 42")


def test_si_falta_un_modulo_la_carga_no_acaba_en_verde(entorno, monkeypatch):
    estado, _ = entorno
    monkeypatch.setattr(pipeline, "_correr", lambda argv, espera=90: 0)
    monkeypatch.setattr(pipeline, "modulo_existe", lambda m: m != "scraper.clasificar")
    assert pipeline.main([]) == 1
    assert json.loads(estado.read_text())["fases"]["clasificar"]["estado"] == "fallida"


def test_un_corte_de_red_al_cerrar_una_fase_no_mata_la_carga(entorno, monkeypatch):
    estado, _ = entorno
    monkeypatch.setattr(pipeline, "_correr", lambda argv, espera=90: 0)
    subidas = []

    def git(mensaje, rutas=None, config=None):
        subidas.append(mensaje)
        if mensaje.endswith(": fase recoger"):
            raise RuntimeError("no se pudo subir a git tras 4 intentos")
    monkeypatch.setattr(pipeline, "git_guardar", git)
    assert pipeline.main(["--git"]) == 0
    e = json.loads(estado.read_text())
    assert e["terminada"] and any("no se pudo subir" in a for a in e["avisos"]) and subidas[-1].endswith("ejecución terminada")


def test_recalcular_aplica_reglas_nuevas_sin_volver_a_las_revistas(entorno, monkeypatch):
    """N9.477: un cambio de regla no obliga a otra carga: solo corren las fases que trabajan con lo ya leído, y la carga a medias no se toca."""
    estado, manual = entorno
    from scraper.config import cargar_config
    fases = cargar_config()["persistencia"]["fases_recalculo"]          # las de verdad, de data/config.yaml
    actual = pipeline.cargar_config()
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {**actual, "persistencia": {**(actual.get("persistencia") or {}), "fases_recalculo": fases}})
    llamadas = []
    monkeypatch.setattr(pipeline, "_correr", lambda argv, espera=90: llamadas.append(argv[4]) or 0)
    assert pipeline.main(["--recalcular"]) == 0
    assert llamadas == ["scraper.clasificar", "scraper.mapear", "scraper.clasificar", "scraper.informe", "scraper.web", "scraper.validar", "scraper.auditoria"]
    assert not {"scraper.recoger", "scraper.enriquecer", "scraper.criticas_wikipedia", "scraper.busqueda_inversa", "scraper.artistas"} & set(llamadas)
    assert not estado.exists() and json.loads(manual.read_text())["terminada"] is True


def test_la_carga_completa_pide_motivo_si_ya_hay_discos_leidos(entorno, monkeypatch, capsys):
    """N9.477: la completa del 21-dic duró unas 13 horas; lanzarla sin querer cuesta un día."""
    monkeypatch.setattr(pipeline, "punto_de_control", lambda msg, p, cfg=None: True)
    monkeypatch.setattr(pipeline, "git_guardar", lambda msg, **k: None)
    llamadas = []
    monkeypatch.setattr(pipeline, "_correr", lambda argv, espera=90: llamadas.append(argv[4]) or 0)
    monkeypatch.setattr(pipeline.datos_io, "existe", lambda c, t: True)
    assert pipeline.main(["--git"]) == 2 and not llamadas and "modo=recalcular" in capsys.readouterr().out
    assert pipeline.main(["--incremental", "--git"]) == 0 and llamadas
    assert pipeline.main(["--git", "--con-motivo"]) == 0
    monkeypatch.setattr(pipeline.datos_io, "existe", lambda c, t: False)
    assert pipeline.main(["--git"]) == 0
