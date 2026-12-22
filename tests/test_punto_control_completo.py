"""N9.301 / N9.302 (pipeline): el punto de control sube TODO lo que escribe cada fase y la ejecución a medias no caduca mientras se reanude.

Causa (21-dic-2026): la fase `artistas` no registraba vaciadores, `os._exit(75)` se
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


def test_cortar_portadas_de_verdad_no_pierde_lo_hecho(tmp_path):
    """N9.536: se para la fase con SIGTERM a mitad de las descargas: las imágenes y la lista de «no tiene» quedan guardadas y se suben."""
    import json
    import signal
    import subprocess
    import sys
    import time
    guion = tmp_path / "fase.py"
    guion.write_text(f"""
import io, json, sys, time, urllib.error, urllib.request
sys.path.insert(0, {RAIZ!r})
from scraper import portadas, punto_control
from scraper.config import cargar_config
base = {str(tmp_path)!r}
cfg = cargar_config(); cfg["portadas_anio"] = {{}}; cfg["portadas"] = dict(cfg["portadas"], intervalo=0.02, retina=False)
portadas.cargar_config = lambda: cfg
portadas.ruta = lambda p: base + "/" + p
import os; os.makedirs(base + "/data"); os.makedirs(base + "/site")
ids = [f"{{n:08x}}-2222-3333-4444-555555555555" for n in range(400)]
json.dump([{{"artista": "A", "titulo": i, "fecha": "2026-12-01", "portada": f"https://coverartarchive.org/release-group/{{i}}/front-250"}} for i in ids], open(base + "/data/discos.json", "w"))
from PIL import Image
b = io.BytesIO(); Image.new("RGB", (300, 300), "red").save(b, "JPEG"); foto = b.getvalue()
n = [0]
class R:
    headers = type("H", (), {{"get_content_type": staticmethod(lambda: "image/jpeg")}})
    def read(self, *a): return foto
def abrir(req, timeout=0):
    n[0] += 1
    if n[0] == 12: print("LISTO", flush=True)
    if n[0] % 3 == 0: raise urllib.error.HTTPError(req.full_url, 404, "no", None, None)
    return R()
urllib.request.urlopen = abrir
sys.argv = ["portadas"]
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
    fotos = [f for f in os.listdir(tmp_path / "site/img/caa") if f.endswith(".jpg")]
    sin = json.load(open(tmp_path / "data/portadas_sin.json"))
    assert len(fotos) >= 7 and len(sin) >= 3 and len(fotos) + len(sin) < 400
    rutas = set(pipeline.rutas_punto_control(cargar_config()))
    assert {"site/img", "data/portadas_sin.json", "data/mapeo_etiquetas.csv", "data/cache/criticas_wikipedia.json"} <= rutas


def test_toda_fase_que_registra_un_fichero_lo_declara_en_su_contrato():
    """N9.536: si una fase guarda algo al pararla y no está en data/contratos.yaml, se guarda en el disco de una máquina que desaparece."""
    declaradas = {cargar_config()["rutas"][k] for k in pipeline.ficheros_de_contratos(_contratos())}
    for f in ("portadas", "criticas_wikipedia", "mapear"):
        t = open(os.path.join(RAIZ, f"scraper/{f}.py"), encoding="utf-8").read()
        assert "registrar" in t
        for fichero in set(re.findall(r'ruta\("(data/portadas[a-z_]*\.json)"\)', t)):
            assert fichero in declaradas, fichero
