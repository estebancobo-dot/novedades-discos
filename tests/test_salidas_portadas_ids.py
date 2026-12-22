"""N9.308 (portadas no crítica, topes, robots.txt y pausa por host, --seco, alarma de 1 GB de Pages) y N9.309 (ids únicos, ficheros < 100 MB).
Sin red: todo con datos sintéticos y carpetas temporales."""
import datetime as dt
import os
import shutil

import pytest
import yaml

from scraper import portadas, validar
from scraper.consolidar import ids_unicos
from scraper.config import cargar_config

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(RAIZ, "tests", "fixtures")
HOY = dt.date(2026, 12, 20)
DZ = "https://cdn-images.dzcdn.net/images/cover/{}/250x250-000000-80-0-0.jpg"


def _cfg():
    return yaml.safe_load(open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8"))


# ------------------------------------------------------------------ N9.308: configuración
def test_config_portadas_no_critica_y_topes_altos():
    cfg = _cfg()
    assert "portadas" in cfg["persistencia"]["fases_no_criticas"]
    assert "artistas" in cfg["persistencia"]["fases_no_criticas"]        # N9.81-C-T-A7: un corte de Wikidata o Deezer no deja la carga sin web
    pc = cfg["portadas"]
    assert pc["propias_variantes"] == [200]                       # sin -1000: la ficha lo pide a Deezer (site/js/01-base.js)
    assert pc["propias_max_por_ejecucion"] >= 6000 and pc["propias_max_seg"] >= 3000
    assert pc["variantes_max_por_ejecucion"] >= 12000 and pc["variantes_max_seg"] >= 1800


def test_copiar_variantes_no_baja_la_grande_de_deezer(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()
    carpeta = tmp_path / "site/img/p"
    carpeta.mkdir(parents=True)
    d = {"id": "d1", "fecha": "2026-12-10", "portada": None, "deezer": {"portada": DZ.format("a" * 32)}}
    n = portadas.nombre_propia(portadas.fuente_pequena(None, d["deezer"]))
    shutil.copy(os.path.join(FIX, "portada_400.webp"), carpeta / f"{n}.webp")
    pedidas = []
    monkeypatch.setattr(portadas.urllib.request, "urlopen", lambda req, timeout=0: pedidas.append(req.full_url) or (_ for _ in ()).throw(OSError("sin red")))
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    cfg = {"portadas": {"propia_lado": 400, "propias_variantes": [200, 1000], "variantes_grandes_sin_hosts": ["dzcdn.net"]}}
    portadas.copiar_variantes([d], cfg, HOY)
    assert pedidas == [] and (carpeta / f"{n}-200.webp").exists()    # la pequeña sale de la copia; la grande de Deezer no se pide


# ------------------------------------------------------------------ N9.308: robots.txt y pausa por host
class _Resp:
    def __init__(self, datos):
        self._d = datos

    def read(self, n=-1):
        return self._d


def test_copiar_propias_respeta_robots_y_no_pide_lo_vetado(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()
    discos = [{"id": "a", "fecha": "2026-12-10", "portada": "https://revista.test/img/a.jpg"},
              {"id": "b", "fecha": "2026-12-10", "portada": "https://libre.test/img/b.jpg"}]
    pedidas = []

    def falso(req, timeout=0):
        pedidas.append(req.full_url)
        if req.full_url == "https://revista.test/robots.txt":
            return _Resp(b"User-agent: *\nDisallow: /img/\n")
        if req.full_url.endswith("/robots.txt"):
            return _Resp(b"User-agent: *\nDisallow:\n")
        raise OSError("sin red")
    monkeypatch.setattr(portadas.urllib.request, "urlopen", falso)
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    portadas.copiar_propias(discos, {"portadas": {}}, HOY)
    imagenes = [u for u in pedidas if not u.endswith("/robots.txt")]
    assert imagenes == ["https://libre.test/img/b.jpg"]
    assert "https://revista.test/robots.txt" in pedidas


def test_pausa_por_host_espera_entre_peticiones_al_mismo_sitio(monkeypatch):
    esperas = []
    t = iter([100.0, 100.0, 100.2, 100.2])
    monkeypatch.setattr(portadas.time, "sleep", lambda s: esperas.append(round(s, 2)))
    p = portadas.PausaHost(1.0, reloj=lambda: next(t))
    p.esperar("revista.test")
    p.esperar("revista.test")                                      # 0,2 s después: debe esperar 0,8 s
    assert esperas == [0.8]


# ------------------------------------------------------------------ N9.308: --seco
def test_seco_cuenta_portadas_y_bytes_sin_red(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()
    discos = [{"id": f"d{i}", "fecha": "2026-12-10", "portada": None, "deezer": {"portada": DZ.format(f"{i:032x}")}} for i in range(5)]
    cfg = {"portadas": {"propias_max_por_ejecucion": 2, "propias_variantes": [200], "estimacion_bytes": {"propia": 1000, "variante_200": 100}}}
    monkeypatch.setattr(portadas.urllib.request, "urlopen", lambda *a, **k: pytest.fail("--seco no usa la red"))
    r = portadas.calcular_seco(discos, cfg, HOY)
    assert r["propias"]["pendientes"] == 5 and r["propias"]["por_ejecucion"] == 2
    assert r["propias"]["ejecuciones"] == 3
    assert r["bytes_total"] >= 5 * 1000 + 5 * 100


# ------------------------------------------------------------------ N9.308: alarma de tamaño de site/
def _ctx(tmp_path, monkeypatch, umb):
    monkeypatch.setattr(validar, "RAIZ", str(tmp_path))
    monkeypatch.setattr(validar, "ruta", lambda r: str(tmp_path / r))
    c = type("C", (), {})()
    c.config = cargar_config()
    c.umb = umb
    c.discos = []
    return c


def test_tamano_sitio_avisa_y_falla_segun_umbrales(tmp_path, monkeypatch):
    c = _ctx(tmp_path, monkeypatch, {"tamano_sitio": {"limite_mib": 1, "aviso_pct": 85, "fallo_pct": 95}})
    (tmp_path / "site/img").mkdir(parents=True)
    f = tmp_path / "site/img/x.bin"
    f.write_bytes(b"0" * int(1024 * 1024 * 0.5))
    assert validar.tamano_sitio(c)["estado"] == "ok"
    f.write_bytes(b"0" * int(1024 * 1024 * 0.9))
    assert validar.tamano_sitio(c)["estado"] == "aviso"
    f.write_bytes(b"0" * int(1024 * 1024 * 0.97))
    assert validar.tamano_sitio(c)["estado"] == "fallo"


# ------------------------------------------------------------------ N9.309
def test_config_tamano_ficheros_100_mib_aviso_85():
    u = _cfg()["validacion"]["tamano_ficheros"]
    assert u["limite_mib"] == 100 and u["aviso_pct"] == 85


def test_ids_unicos_no_pierde_discos_y_es_estable():
    def d(t, fecha, mbid=None):
        return {"id": "mismo-id", "artista": "Banda", "titulo": t, "fecha": fecha, "mbid": mbid}
    discos = [d("Vol. 2", "2025-11-26", "m2"), d("Vol. 1", "2025-11-03", "m1"), {"id": "otro", "artista": "X", "titulo": "Y", "fecha": "2026-01-01"}]
    r = ids_unicos(discos)
    assert len(r) == 3 and len({x["id"] for x in r}) == 3
    assert [x["id"] for x in r if x["titulo"] == "Vol. 1"] == ["mismo-id"]      # se queda el id el primero por fecha
    assert [x["id"] for x in ids_unicos(list(reversed(discos)))] != []
    r2 = {x["titulo"]: x["id"] for x in ids_unicos(list(reversed(discos)))}
    assert r2 == {x["titulo"]: x["id"] for x in r}                               # el orden de entrada no cambia los ids


def test_ids_unicos_validar_detecta_repetidos(tmp_path, monkeypatch):
    c = _ctx(tmp_path, monkeypatch, {})
    c.discos = [{"id": "a"}, {"id": "a"}, {"id": "b"}]
    assert validar.ids_unicos(c)["estado"] == "fallo"
    c.discos = [{"id": "a"}, {"id": "b"}]
    assert validar.ids_unicos(c)["estado"] == "ok"


def test_portadas_de_casa_cuenta_cada_origen(tmp_path, monkeypatch):
    """N9.527: una de cada origen; las de Deezer, Cover Art Archive y revistas no son nuestras."""
    c = _ctx(tmp_path, monkeypatch, {})
    c.web = {"discos": [{"artista": p, "titulo": "x", "portada": p} for p in ("pa:2026/a", "img/p/b.webp", "caa:c", "dz:d", "https://revista.example/e.jpg", None)]}
    r = validar.portadas_de_casa(c)
    assert r["estado"] == "aviso" and r["valor"] == 40.0 and "1 discos sin portada" in r["detalle"] and "Deezer 1" in r["detalle"]
    c.web["discos"] = c.web["discos"][:2]
    assert validar.portadas_de_casa(c)["estado"] == "ok"
    c.web["discos"] = []
    assert validar.portadas_de_casa(c)["estado"] == "sin_datos"
