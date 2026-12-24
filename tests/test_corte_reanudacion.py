"""N9.304: prueba de corte y reanudación de las 14 fases (la puerta antes de cualquier carga larga).

Cada fase del pipeline se sustituye por una fase de juguete con el mismo nombre (trabajo en unidades, caché registrada en el punto de
control, «peticiones» apuntadas en un registro fuera del repositorio). El orquestador real (`scraper.pipeline`, con `--git`) corre sobre un
repositorio temporal con un remoto bare local. En cada fase se corta la ejecución en un punto (al empezar, a la mitad, al final) con
SIGTERM (la parada por tiempo de GitHub) o con SIGKILL (el contenedor muere): el directorio de trabajo se tira y se vuelve a clonar del
remoto, que es lo único que sobrevive en GitHub, y se reanuda. Debe cumplirse:
  1. el resultado final es idéntico (hash) al de una ejecución sin cortes;
  2. ninguna unidad ya recuperada del remoto se pide otra vez (nada de repetir trabajo);
  3. con SIGTERM no se pierde ninguna unidad hecha (el vaciado de la fase y el punto de control de la parada la guardan)."""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time

import pytest
import yaml

from scraper import pipeline
from scraper.config import RAIZ

FASES = [f[0] for f in pipeline.FASES]
UNIDADES = 6
PUNTOS = ("inicio", "medio", "final")
FASE_JUGUETE = '''
import json, os, sys, threading, time
from scraper.punto_control import registrar_guardado
from scraper.http import guardar_json
nombre = sys.argv[1]
ruta = f"data/cache_{nombre}.json"
cache = json.load(open(ruta)) if os.path.exists(ruta) else {}
candado = threading.Lock()
registrar_guardado(ruta, cache, candado)
for u in range(%(n)d):
    k = f"{nombre}:{u}"
    if k in cache:
        continue
    with open(os.environ["REGISTRO"], "a") as f:
        f.write(k + "\\n")                       # la «petición» (fuera del repositorio: sobrevive a los cortes)
    print(f"TICK {nombre} {u}", flush=True)
    time.sleep(0.08)
    with candado:
        cache[k] = u * 7
    with open(os.environ["REGISTRO"] + ".hechas", "a") as f:
        f.write(k + "\\n")                       # la que estaba a medias al cortar no está aquí
    if u %% 3 == 2:                               # guardado propio periódico, como las fases reales
        with candado:
            guardar_json(ruta, dict(cache), ensure_ascii=False, indent=0, sort_keys=True)
guardar_json(f"data/salida_{nombre}.json", {"total": sum(cache.values()), "n": len(cache)}, sort_keys=True)
'''
EJECUTOR = '''
import sys
from scraper import pipeline
pipeline.FASES = [(n, "toyfase", [n]) for n in %(fases)r]
sys.exit(pipeline.main(sys.argv[1:]))
'''


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def _preparar(base):
    """Repositorio de trabajo (con su remoto bare) y ficheros mínimos del proyecto."""
    remoto = base / "remoto.git"
    _git(base, "init", "-q", "--bare", "-b", "main", str(remoto))
    return remoto


def _clonar(remoto, trabajo):
    if trabajo.exists():
        shutil.rmtree(trabajo)
    if (remoto / "refs/heads/main").exists():
        _git(remoto.parent, "clone", "-q", str(remoto), str(trabajo))
    else:
        trabajo.mkdir()
        _git(trabajo, "init", "-q", "-b", "main")
        _git(trabajo, "remote", "add", "origin", str(remoto))
        os.makedirs(trabajo / "data")
        with open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        claves = {}
        for n in FASES:
            claves[f"cache_{n}"], claves[f"salida_{n}"] = f"data/cache_{n}.json", f"data/salida_{n}.json"
        cfg["rutas"].update(claves)
        cfg["persistencia"]["punto_control"].update({"cada_minutos": 0.02, "caches": []})     # subida periódica cada ~2 s
        (trabajo / "data/config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False))
        contratos = {"fases": {n: {"lee": [], "escribe": [f"fichero:cache_{n}", f"fichero:salida_{n}"]} for n in FASES}}
        (trabajo / "data/contratos.yaml").write_text(yaml.safe_dump(contratos))
        shutil.copy(os.path.join(RAIZ, "data/fases.yaml"), trabajo / "data/fases.yaml")
        (trabajo / ".gitignore").write_text("*.pyc\n__pycache__/\n")
        (trabajo / "toyfase.py").write_text(FASE_JUGUETE % {"n": UNIDADES})
        (trabajo / "ejecutor.py").write_text(EJECUTOR % {"fases": FASES})
        _git(trabajo, "add", "-A")
    for k, v in (("user.email", "t@t"), ("user.name", "t")):
        _git(trabajo, "config", k, v)
    if not (remoto / "refs/heads/main").exists():
        _git(trabajo, "commit", "-q", "-m", "base")
        _git(trabajo, "push", "-q", "-u", "origin", "main")
    return trabajo


def _entorno(trabajo, registro):
    return dict(os.environ, NOVEDADES_RAIZ=str(trabajo), REGISTRO=str(registro), PYTHONPATH=os.pathsep.join([str(trabajo), RAIZ]),
                GIT_TERMINAL_PROMPT="0")


def _lanzar(trabajo, registro, args):
    salida = open(trabajo.parent / "salida.log", "w")
    p = subprocess.Popen([sys.executable, "-u", "ejecutor.py", "--git", *args], cwd=trabajo, env=_entorno(trabajo, registro),
                         stdout=salida, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    p.log = trabajo.parent / "salida.log"
    return p


def _hash_final(trabajo):
    h = hashlib.sha256()
    for f in sorted(os.listdir(trabajo / "data")):
        if f.startswith(("cache_", "salida_")):
            h.update(f.encode() + (trabajo / "data" / f).read_bytes())
    return h.hexdigest()


def _recuperadas(trabajo):
    out = set()
    for f in os.listdir(trabajo / "data"):
        if f.startswith("cache_"):
            out |= set(json.loads((trabajo / "data" / f).read_text()))
    return out


def _punto(fase, u):
    return {"inicio": 0, "medio": UNIDADES // 2, "final": UNIDADES - 1}[fase], u


def _correr_hasta_el_final(trabajo, registro, remoto):
    for _ in range(40):
        p = _lanzar(trabajo, registro, [])
        p.communicate(timeout=120)
        if p.returncode == 0:
            return
        assert p.returncode in (75, 1), p.returncode
        trabajo = _clonar(remoto, trabajo)
    raise AssertionError("no termina")


@pytest.fixture(scope="module")
def referencia(tmp_path_factory):
    base = tmp_path_factory.mktemp("ref")
    remoto = _preparar(base)
    trabajo = _clonar(remoto, base / "w")
    registro = base / "registro.txt"
    _correr_hasta_el_final(trabajo, registro, remoto)
    return _hash_final(trabajo), len(registro.read_text().split())


@pytest.mark.parametrize("senal", ["SIGTERM", "SIGKILL"])
def test_cortar_en_cada_fase_y_reanudar_da_lo_mismo_sin_repetir_trabajo(tmp_path, referencia, senal):
    hash_ref, n_ref = referencia
    assert n_ref == UNIDADES * len(FASES)
    remoto = _preparar(tmp_path)
    trabajo = _clonar(remoto, tmp_path / "w")
    registro = tmp_path / "registro.txt"
    registro.write_text("")
    hechas = tmp_path / "registro.txt.hechas"
    hechas.write_text("")
    repetidas, perdidas, cortes = [], [], 0
    for i, fase in enumerate(FASES):
        punto = PUNTOS[(i + (senal == "SIGKILL")) % 3]
        objetivo = f"TICK {fase} {_punto(punto, 0)[0]}"
        recuperado = _recuperadas(trabajo)               # lo que esta ejecución encuentra ya hecho en git
        antes = len(registro.read_text().split())
        p = _lanzar(trabajo, registro, [])
        visto, limite = False, time.time() + 60
        while p.poll() is None and time.time() < limite:
            if objetivo in p.log.read_text():
                visto = True
                time.sleep(0.05)
                if senal == "SIGTERM":
                    os.kill(p.pid, signal.SIGTERM)
                else:
                    os.killpg(p.pid, signal.SIGKILL)
                break
            time.sleep(0.02)
        p.wait(timeout=120)
        pedidas = registro.read_text().split()
        repetidas += [k for k in pedidas[antes:] if k in recuperado]
        if not visto:
            continue
        cortes += 1
        if senal == "SIGTERM":                           # con la parada ordenada, lo hecho hasta la señal queda en git
            subidas = _recuperadas(_clonar(remoto, tmp_path / "comprobar"))
            # 24-dic: se perdonaba solo la unidad del corte; con la máquina lenta el corte caía en la siguiente, a medias, y salía como perdida
            perdidas += [k for k in hechas.read_text().split() if k.startswith(f"{fase}:") and k not in subidas]
        trabajo = _clonar(remoto, trabajo)               # el contenedor «muere»: solo queda lo subido a git
    _correr_hasta_el_final(trabajo, registro, remoto)
    assert cortes >= len(FASES) - 1, f"solo se cortó {cortes} veces"
    assert not repetidas, f"unidades ya recuperadas que se piden otra vez: {repetidas[:10]}"
    assert len(hechas.read_text().split()) >= UNIDADES * len(FASES)
    assert not perdidas, f"con SIGTERM se perdió trabajo hecho: {perdidas[:10]}"
    assert _hash_final(trabajo) == hash_ref
