"""N9.301 / N9.302 (pipeline): el punto de control sube TODO lo que escribe cada fase y la ejecución a medias no caduca mientras se reanude.

Causa (docs/pipeline/carga-2026-12-21, 04-artistas §1 y 06-infra H4/H5): la fase `artistas` no registraba vaciadores, `os._exit(75)` se
salta los `finally` y `persistencia.punto_control.caches` era una lista manual sin sus ficheros: cada parada por tiempo perdía horas de trabajo."""
import datetime as dt
import json
import os
import re
import signal
import subprocess
import sys
import textwrap
import time

import pytest
import yaml

from scraper import artistas, pipeline, punto_control
from scraper.config import RAIZ, cargar_config

FICHEROS_ARTISTAS = ["cache_artistas", "fama_artistas", "parecidos_artistas", "popularidad", "popularidad_estado",
                     "cache_artistas_busqueda", "cache_bio_artistas", "metricas_artistas"]
SOLO_LECTURA = {"discos", "taxonomia", "indice_volcado_artistas"}                 # rutas que `artistas.py` lee y no escribe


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
    """Estática: cada clave de `rutas` que usa scraper/artistas.py (salvo las de solo lectura) está declarada en contratos → se sube."""
    cfg, contratos = cargar_config(), _contratos()
    declaradas = set(pipeline.ficheros_de_contratos(contratos))
    texto = open(os.path.join(RAIZ, "scraper/artistas.py"), encoding="utf-8").read()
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
    artistas.parecidos_artistas(cfg, [], None)
    artistas._popularidad(cfg["artistas"], cfg["rutas"], [], None)
    artistas.resolver_nombres(cfg, [], None)
    artistas.biografias(cfg, {}, None)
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
