"""N9.675: qué hace el orquestador cuando algo se tuerce. Cada prueba es una situación reproducida el 26-dic en la que perdía datos, se quedaba parado o
acababa en verde sin haber guardado."""
import datetime as dt
import json
import os
import signal
import sys
import threading
import time

import pytest

from scraper import pipeline as P
from scraper.config import cargar_config
from scraper.estado import mas_larga
from scraper.fases import cargar_fases
from tests.test_persistencia import _config_pruebas, _escribir, _git, _repo

FASES = [n for n, *_ in cargar_fases()]
hace = lambda **k: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(**k)).isoformat()


@pytest.fixture
def carga(tmp_path, monkeypatch):
    """Lanza el orquestador con fases de mentira. `falla` = {fase: código}. → (código de salida, [(fase, argumentos)] que se han lanzado)."""
    pers = {"codigo_parcial": 75, "fases_no_criticas": ["informe"], "fases_recalculo": ["clasificar", "web"]}
    rutas = {k: str(tmp_path / f"{k}.json") for k in ("estado_pipeline", "estado_pipeline_manual", "estado_fuentes", "metricas_carga")}
    monkeypatch.setattr(P, "cargar_config", lambda: {"rutas": rutas, "persistencia": pers})
    monkeypatch.setattr(P, "ruta", lambda r: r)
    monkeypatch.setattr(P, "escribir_estado", lambda: None)
    monkeypatch.setattr(P.datos_io, "existe", lambda c, t: False)
    modulos = {m: n for n, m, _ in reversed(cargar_fases())}

    def f(*args, falla=None, al_lanzar=None):
        lanzadas = []

        def correr(argv, espera=90, tope=None):
            en_curso = next(n for n, v in json.loads(open(f.vivo()).read())["fases"].items() if v["estado"] == "en_curso")
            assert argv[4] == next(m for n, m, _ in P.FASES if n == en_curso)
            lanzadas.append((en_curso, argv[5:]))
            if al_lanzar:
                al_lanzar(en_curso)
            return (falla or {}).get(en_curso, 0)
        monkeypatch.setattr(P, "_correr", correr)
        return P.main(list(args)), lanzadas
    f.pers, f.rutas, f.modulos = pers, rutas, modulos
    f.vivo = lambda: max((p for p in (rutas["estado_pipeline"], rutas["estado_pipeline_manual"]) if os.path.exists(p)), key=os.path.getmtime)
    f.estado = lambda manual=False: json.loads(open(rutas["estado_pipeline_manual" if manual else "estado_pipeline"]).read())
    f.poner = lambda e, manual=False: open(rutas["estado_pipeline_manual" if manual else "estado_pipeline"], "w").write(e if isinstance(e, str) else json.dumps(e))
    return f


# ------------------------------------------------------------------------------------------------------------ git
def _con_datos(tmp_path, monkeypatch):
    repo, remoto = _repo(tmp_path)
    monkeypatch.setattr(P, "RAIZ", str(repo))
    monkeypatch.setattr(P.time, "sleep", lambda s: None)
    _escribir(repo, "data/discos.json", "1")
    _git(repo, "add", "-A", "-f", "data")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "push", "-q", "-u", "origin", "datos")
    _escribir(repo, "data/discos.json", "2")
    return repo


def test_el_cerrojo_de_un_git_muerto_no_deja_la_carga_sin_guardar(tmp_path, monkeypatch, capsys):
    repo = _con_datos(tmp_path, monkeypatch)
    (repo / ".git/index.lock").write_text("")
    P.git_guardar("Datos", config=_config_pruebas())
    assert _git(repo, "show", "origin/datos:data/discos.json").stdout == "2" and "Cerrojo de git" in capsys.readouterr().out


def test_si_git_no_puede_anadir_se_dice(tmp_path, monkeypatch):
    _con_datos(tmp_path, monkeypatch)
    monkeypatch.setattr(P, "_git", lambda orden, tope: 128 if orden[0] == "add" else 0)
    with pytest.raises(RuntimeError, match="git add ha fallado"):
        P.git_guardar("Datos", config=_config_pruebas())


def test_lo_que_no_se_pudo_subir_se_sube_la_vez_siguiente_aunque_no_haya_nada_nuevo(tmp_path, monkeypatch):
    repo = _con_datos(tmp_path, monkeypatch)
    _git(repo, "commit", "-qam", "sin subir")
    P.git_guardar("Datos", config=_config_pruebas())
    assert _git(repo, "rev-parse", "HEAD").stdout == _git(repo, "rev-parse", "origin/datos").stdout


def test_una_orden_de_git_colgada_se_corta(tmp_path, monkeypatch, capsys):
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/git").write_text("#!/bin/sh\nsleep 30\n")
    (tmp_path / "bin/git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}:{os.environ['PATH']}")
    monkeypatch.setattr(P, "RAIZ", str(tmp_path))
    t0 = time.time()
    assert P._git(["push"], 0.3) == 124 and time.time() - t0 < 5 and "Git colgado" in capsys.readouterr().out


@pytest.mark.parametrize("cuelga", ["push", "pull"])
def test_si_la_subida_se_cuelga_no_se_repite(tmp_path, monkeypatch, cuelga):
    """Repetirla cuatro veces eran hasta 80 minutos, y desde que se pide parar hasta que GitHub corta la carga hay 45."""
    repo, _ = _repo(tmp_path)
    monkeypatch.setattr(P, "RAIZ", str(repo))
    ordenes = []
    monkeypatch.setattr(P, "_git", lambda o, tope: ordenes.append(o[0]) or {"push": 1, "diff": 1, cuelga: 124}.get(o[0], 0))
    with pytest.raises(RuntimeError, match="colgado"):
        P.git_guardar("x", rutas=[], config=_config_pruebas())
    assert [o for o in ordenes if o in ("push", "pull")] == ["push", "pull"][:1 if cuelga == "push" else 2]


# ------------------------------------------------------------------------------------------------------------ una fase
def test_una_fase_colgada_se_corta_a_su_tope_y_la_que_no_hace_caso_se_mata(monkeypatch):
    monkeypatch.setattr(P, "_t_term", None)
    t0 = time.time()
    assert P._correr([sys.executable, "-c", "import time; time.sleep(60)"], 5, 0.5) == P.FUERA_DE_TIEMPO
    sorda = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"
    assert P._correr([sys.executable, "-c", sorda], 0.5, 1.5) == P.FUERA_DE_TIEMPO and time.time() - t0 < 20
    assert P._correr([sys.executable, "-c", "raise SystemExit(3)"], 5, 30) == 3


def test_cada_fase_local_tiene_su_tope(carga, monkeypatch):
    carga.pers["tope_fase_min"] = {"web": 2}
    topes = {}
    monkeypatch.setattr(P, "_correr", lambda argv, espera=90, tope=None: topes.update({argv[4]: tope}) or 0)
    assert P.main(["--fases=clasificar,web"]) == 0 and topes == {"scraper.clasificar": None, "scraper.web": 120}
    de_verdad = cargar_config()["persistencia"]["tope_fase_min"]
    assert set(de_verdad) <= set(FASES) and not {"recoger", "enriquecer", "artistas"} & set(de_verdad)      # las largas ya tienen el límite de la carga


def test_si_la_parada_llega_antes_de_lanzar_la_fase_no_se_lanza(carga, monkeypatch):
    """Llegaba mientras se subía «empieza la fase X»: la fase arrancaba sin enterarse y se la mataba a los 90 s sin vaciar."""
    monkeypatch.setattr(P, "punto_de_control", lambda msg, p, cfg=None: P._PARANDO.set() or True)
    codigo, lanzadas = carga("--incremental", "--git")
    assert codigo == 75 and lanzadas == [] and carga.estado()["parcial"] is True


# ------------------------------------------------------------------------------------------------------------ qué se pide
def test_lo_que_se_pide_llega_a_la_recogida(carga):
    pide = lambda *a: dict(carga(*a)[1])["recoger"]
    assert pide("--incremental") == ["--incremental"] and pide("--nueva") == ["--fusionar"]                # la completa conserva lo ya recogido
    assert pide("--solo=louder", "--fechas=2026-01-01:2026-01-31") == ["--fusionar", "--solo=louder", "--fechas=2026-01-01:2026-01-31"]
    assert pide("--incremental", "--solo=louder") == ["--incremental", "--solo=louder"]


def test_una_opcion_mal_escrita_o_vacia_no_lanza_nada(carga, capsys):
    """`--incremenal` lanzaba una carga completa, y `--fases=` vacío, las 16 fases."""
    for mal in ("--incremenal", "--fases=", "--solo=", "suelto", "--fase=web"):
        assert carga(mal) == (2, []), mal
    assert not os.path.exists(carga.rutas["estado_pipeline"])


def test_recalcular_hace_solo_sus_fases(carga):
    assert [n for n, _ in carga("--recalcular")[1]] == ["clasificar", "web"]


# ------------------------------------------------------------------------------------------------------------ seguir o empezar
def test_la_diaria_sigue_la_carga_a_la_carta_que_se_corto(carga):
    """El aviso decía «lo sigue la ejecución diaria» y no era verdad: solo miraba la carga normal."""
    assert carga("--incremental", "--solo=louder", falla={"enriquecer": 75})[0] == 75
    codigo, lanzadas = carga("--solo-reanudar")
    assert codigo == 0 and lanzadas[0][0] == "enriquecer" and carga.estado(manual=True)["terminada"]
    assert carga("--solo-reanudar") == (P.NADA, [])                                                        # ya no queda nada
    e = {**carga.estado(manual=True), "terminada": False}
    e["fases"]["recoger"]["estado"] = "en_curso"                                                           # muerta de golpe leyendo las revistas
    carga.poner(e, manual=True)
    assert carga("--solo-reanudar")[1][0] == ("recoger", ["--incremental", "--solo=louder"])


def test_una_fase_que_falla_siempre_no_impide_volver_a_recoger(carga):
    """Cada intento renovaba el plazo: no caducaba nunca, y la semanal hacía solo `validar` sin leer las revistas."""
    for _ in range(3):
        codigo, lanzadas = carga("--incremental", falla={"validar": 1})
        assert codigo == 1 and lanzadas[-1][0] == "validar"
    assert carga.estado()["fases"]["validar"]["fallos"] == 3 and len(lanzadas) == 1
    assert carga("--solo-reanudar") == (P.NADA, [])
    codigo, lanzadas = carga("--incremental")
    assert codigo == 0 and "recoger" in dict(lanzadas)


def test_el_plazo_se_renueva_solo_si_la_carga_avanza(carga):
    vieja = {"modo": "incremental", "inicio": hace(days=20), "renovada": hace(days=6), "terminada": False,
             "fases": {n: {"estado": "hecha"} for n in FASES if n not in ("validar", "auditoria")}}
    carga.poner(vieja)
    assert carga("--incremental", falla={"validar": 1})[0] == 1 and carga.estado()["renovada"] == vieja["renovada"]
    assert carga("--incremental", falla={"auditoria": 1})[0] == 1 and carga.estado()["renovada"] > hace(minutes=5)


def test_la_semanal_no_pisa_una_completa_a_medias(carga):
    assert carga(falla={"enriquecer": 75})[0] == 75
    codigo, lanzadas = carga("--incremental")
    assert codigo == 0 and "recoger" in dict(lanzadas) and carga.estado()["modo"] == "incremental"
    codigo, lanzadas = carga("--solo-reanudar")
    assert codigo == 0 and lanzadas[0][0] == "enriquecer" and carga.estado()["modo"] == "completa" and carga.estado()["terminada"]
    assert carga(falla={"enriquecer": 75})[0] == 75 and carga("--incremental")[0] == 0                      # y también si se vuelve a pedir la completa
    assert carga()[1][0][0] == "enriquecer"


@pytest.mark.parametrize("roto", ['{"modo": "comp', "", "[]", '{"modo": "completa"}'])
def test_un_estado_ilegible_se_dice_y_se_aparta(carga, capsys, roto):
    carga.poner(roto)
    assert carga("--solo-reanudar") == (1, []) and "Estado de la carga ilegible" in capsys.readouterr().out
    assert open(carga.rutas["estado_pipeline"] + ".roto").read() == roto
    codigo, lanzadas = carga("--incremental")
    assert codigo == 0 and "recoger" in dict(lanzadas)


def test_una_fase_nueva_a_mitad_obliga_a_repetir_las_de_detras(carga):
    e = {"modo": "incremental", "inicio": hace(hours=2), "terminada": False, "fases": {n: {"estado": "hecha"} for n in FASES if n not in ("mapear", "auditoria")}}
    carga.poner(e)
    assert [n for n, _ in carga("--incremental")[1]] == FASES[FASES.index("mapear"):]
    assert [n for n, _ in carga("--fases=mapear,auditoria")[1]] == ["mapear", "auditoria"]                 # las que no se piden, no


def test_solo_se_avisa_de_lenta_si_pasa_de_lo_que_ha_tardado_ultimamente():
    ej = [{"fases": {"recoger": {"estado": e, "segundos": s}}} for e, s in (("hecha", 90000), ("hecha", 16679), ("fallida", 50000), ("hecha", 678))]
    assert mas_larga(ej, "recoger", 2) == 16679 and mas_larga(ej, "recoger") == 90000 and mas_larga(ej, "web") is None and mas_larga(None, "web") is None
    assert P.aviso_lentitud("recoger", 16000, mas_larga(ej, "recoger", 2)) is None and "4 min" not in P.aviso_lentitud("recoger", 40000, 16679)


# ------------------------------------------------------------------------------------------------------------ averías puestas a propósito (26-dic)
# Con cada una de estas líneas rota, las 75 pruebas del orquestador seguían en verde.
def test_al_pedir_parar_se_avisa_enseguida_a_la_fase_en_marcha(monkeypatch):
    """Sin el aviso, la fase seguía hasta que se la mataba a los 90 s, sin vaciar sus cachés."""
    monkeypatch.setattr(P, "_t_term", None)
    antes = signal.signal(signal.SIGTERM, P._al_recibir_term)
    ordenada = "import signal, sys, time; signal.signal(signal.SIGTERM, lambda *a: sys.exit(75)); time.sleep(60)"
    try:
        aviso = threading.Timer(1.5, os.kill, (os.getpid(), signal.SIGTERM))
        aviso.start()
        assert P._correr([sys.executable, "-c", ordenada], 30) == 75 and P._PARANDO.is_set()
    finally:
        signal.signal(signal.SIGTERM, antes)


def test_si_no_hay_manera_de_subir_no_se_calla(tmp_path, monkeypatch):
    _con_datos(tmp_path, monkeypatch)
    monkeypatch.setattr(P, "_git", lambda o, tope: {"diff": 1, "push": 1, "pull": 1}.get(o[0], 0))
    with pytest.raises(RuntimeError, match="no se pudo subir a git tras"):
        P.git_guardar("Datos", config=_config_pruebas())


def test_los_temporales_de_la_base_no_van_a_git(tmp_path, monkeypatch):
    repo = _con_datos(tmp_path, monkeypatch)
    for f in ("data/x.db-wal", "data/x.db-shm", "data/x.db.trozos", "data/candidatos.nuevo/a.gz"):
        _escribir(repo, f, "z")
    P.git_guardar("Datos", config=_config_pruebas())
    assert _git(repo, "ls-tree", "-r", "--name-only", "origin/datos", "data").stdout.split() == ["data/discos.json"]


def test_solo_un_hilo_usa_git_a_la_vez(tmp_path, monkeypatch):
    """La subida de cada media hora va en otro hilo: dos `git add` a la vez dejan el cerrojo puesto."""
    _con_datos(tmp_path, monkeypatch)
    ordenes = []
    monkeypatch.setattr(P, "_git", lambda o, tope: ordenes.append(o[0]) or (1 if o[0] == "diff" else 0))
    hilo = threading.Thread(target=P.git_guardar, args=("Datos",), kwargs={"config": _config_pruebas()})
    with P._CANDADO_GIT:
        hilo.start()
        hilo.join(0.5)
        assert hilo.is_alive() and not ordenes
    hilo.join(10)
    assert "push" in ordenes


def test_antes_de_subir_se_vuelca_lo_consultado_a_musicbrainz(tmp_path, monkeypatch, capsys):
    repo = _con_datos(tmp_path, monkeypatch)
    _escribir(repo, "data/novedades.db", "x")
    monkeypatch.setattr("scraper.punto_control.preparar_copia", lambda c: False)
    P.git_guardar("Datos", config=_config_pruebas())
    assert "no se ha podido pasar a sus ficheros" in capsys.readouterr().out


def test_una_fase_de_control_que_falla_no_para_la_carga_y_queda_apuntada(carga):
    codigo, lanzadas = carga("--incremental", falla={"informe": 7})
    assert codigo == 0 and lanzadas[-1][0] == FASES[-1] and carga.estado()["avisos"] == ["informe: falló (código 7); no es crítica y la ejecución siguió"]


def test_la_fase_que_falla_se_sube_y_la_ultima_subida_no_se_calla(carga, monkeypatch):
    subidas = []
    monkeypatch.setattr(P, "git_guardar", lambda msg, rutas=None, config=None: subidas.append(msg))
    assert carga("--incremental", "--git", falla={"validar": 1})[0] == 1 and subidas[-1] == "Datos (incremental): la fase validar ha fallado (código 1)"

    def sin_red(msg, rutas=None, config=None):
        if "terminada" in msg:
            raise RuntimeError("sin red")
    monkeypatch.setattr(P, "git_guardar", sin_red)
    with pytest.raises(RuntimeError, match="sin red"):
        carga("--incremental", "--git")


def test_al_terminar_quedan_las_cifras_el_resumen_y_con_que_codigo_corrio(carga, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "resumen.md"))
    assert carga("--incremental", falla={"clasificar": 75})[0] == 75 and carga("--incremental")[0] == 0
    cifras = json.loads(open(carga.rutas["metricas_carga"]).read())["ejecuciones"]
    assert len(cifras) == 1 and cifras[0]["terminada"] and set(cifras[0]["fases"]) == set(FASES)
    assert "clasificar" in (tmp_path / "resumen.md").read_text() and [p["codigo"] for p in carga.estado()["pasadas"]] == [P.sha_del_codigo()] * 2


def test_el_tiempo_de_una_fase_cortada_de_golpe_se_suma(carga):
    carga.poner({"modo": "incremental", "inicio": hace(hours=3), "terminada": False, "fases": {"titulares": {"estado": "hecha"}, "recoger": {"estado": "en_curso", "segundos": 900, "pasadas": 1}}})
    carga("--incremental")
    assert carga.estado()["fases"]["recoger"]["segundos"] >= 900 and carga.estado()["fases"]["recoger"]["pasadas"] == 2


def test_sin_la_web_hecha_se_genera_antes_de_validar(carga, tmp_path, monkeypatch):
    modulos = []
    monkeypatch.setattr(P, "_correr", lambda argv, espera=90, tope=None: modulos.append(argv[4]) or 0)
    monkeypatch.setattr(P, "RAIZ", str(tmp_path))
    carga.pers["se_rehace"] = ["site/data"]
    assert P.main(["--fases=validar"]) == 0 and modulos == ["scraper.web", "scraper.validar"]


@pytest.mark.parametrize("dias, hace_la_semanal", [(7, False), (8, True)])
def test_si_github_no_lanza_la_del_sabado_la_hace_la_diaria(carga, dias, hace_la_semanal):
    carga.pers["semanal_automatica"] = True
    with open(carga.rutas["estado_fuentes"], "w") as f:
        json.dump({"fecha": (dt.date.today() - dt.timedelta(days=dias)).isoformat()}, f)
    codigo, lanzadas = carga("--solo-reanudar")
    assert (codigo, bool(lanzadas)) == ((0, True) if hace_la_semanal else (P.NADA, False))
    assert not lanzadas or dict(lanzadas)["recoger"] == ["--incremental"]


def test_con_git_se_sube_cada_media_hora_y_sin_git_nunca():
    cfg = {"persistencia": {"punto_control": {"cada_minutos": 30}}}
    assert P.Carga({"modo": "x"}, "p", cfg, True).cada == 1800 and P.Carga({"modo": "x"}, "p", cfg, False).cada == 0


def test_si_se_pide_parar_mientras_acaba_una_fase_la_siguiente_ni_se_apunta(carga):
    codigo, lanzadas = carga("--incremental", al_lanzar=lambda n: n == "clasificar" and P._PARANDO.set())
    fases = carga.estado()["fases"]
    assert codigo == 75 and lanzadas[-1][0] == "clasificar" and fases["clasificar"]["estado"] == "hecha" and FASES[len(lanzadas)] not in fases


def test_si_ya_se_ha_pedido_parar_no_se_empieza_ni_se_sube_nada_de_la_siguiente(tmp_path, monkeypatch):
    """Quedan segundos para que GitHub corte: ni rehacer la web para validar ni subir a git que empieza una fase que no va a empezar."""
    hecho = []
    monkeypatch.setattr(P, "_correr", lambda *a, **k: hecho.append("programa") or 0)
    monkeypatch.setattr(P, "punto_de_control", lambda *a, **k: hecho.append("subida"))
    monkeypatch.setattr(P, "RAIZ", str(tmp_path))
    monkeypatch.setattr(P.Carga, "parcial", lambda self, nombre, *a: (nombre, "para"))
    carga = P.Carga({"modo": "x", "fases": {}}, str(tmp_path / "e.json"), {**_config_pruebas(), "persistencia": {"se_rehace": ["site/data"]}}, True)
    P._PARANDO.set()
    assert carga.fase("validar", "scraper.validar", []) == (None, "para") and hecho == [] and carga.estado["fases"] == {}
