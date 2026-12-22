"""N9.119 (variantes 200/1000 de las portadas propias) y N9.120 (portadas antiguas con reseñas también se copian). Sin red; muestras en tests/fixtures."""
import datetime as dt
import os
import shutil
import urllib.error
from io import BytesIO

from PIL import Image

from scraper import portadas, web

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
HOY = dt.date(2026, 12, 20)
DZ = "https://cdn-images.dzcdn.net/images/cover/{}/250x250-000000-80-0-0.jpg"


def _disco(i, fecha, **kw):
    return {"id": f"d{i}", "fecha": fecha, "portada": None, "deezer": {"portada": DZ.format(f"{i:032x}")}, **kw}


def _entorno(tmp_path, monkeypatch, discos):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()
    carpeta = tmp_path / "site/img/p"
    carpeta.mkdir(parents=True)
    for d in discos:
        shutil.copy(os.path.join(FIX, "portada_400.webp"), carpeta / f"{portadas.nombre_propia(portadas.fuente_pequena(d['portada'], d['deezer']))}.webp")
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    return carpeta


def test_nombres_de_variantes_derivan_del_actual_sin_cambiarlo():
    r = portadas.ruta_propia(DZ.format("a" * 32))
    assert portadas.ruta_variante(r, 200) == r[:-5] + "-200.webp"
    assert portadas.ruta_variante(None, 200) is None
    assert portadas.es_base(portadas.nombre_propia("x")) and not portadas.es_base("0123456789abcdef-200")


def test_url_grande_de_cada_host():
    assert portadas.url_de_descarga_grande(DZ.format("b" * 32), 1000).endswith("/1000x1000-000000-80-0-0.jpg")
    assert portadas.url_de_descarga_grande("https://coverartarchive.org/release-group/" + "1" * 8 + "-" + "1" * 4 + "-" + "1" * 4 + "-" + "1" * 4 + "-" + "1" * 12 + "/front-250", 1000).endswith("front-1200")
    assert portadas.url_de_descarga_grande("https://f4.bcbits.com/img/a123_2.jpg", 1000) == "https://f4.bcbits.com/img/a123_16.jpg"


def test_variante_pequena_sale_de_la_copia_sin_red_y_respeta_el_tope(tmp_path, monkeypatch):
    ds = [_disco(i, "2026-12-10") for i in range(1, 4)]
    carpeta = _entorno(tmp_path, monkeypatch, ds)
    monkeypatch.setattr(portadas.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("sin red")))
    cfg = {"portadas": {"propias_variantes": [200], "variantes_max_por_ejecucion": 2}}
    assert portadas.copiar_variantes(ds, cfg, HOY) == 2
    peq = [f for f in os.listdir(carpeta) if f.endswith("-200.webp")]
    assert len(peq) == 2 and all(os.path.getsize(carpeta / f) <= 10000 for f in peq)
    assert max(Image.open(carpeta / peq[0]).size) == 200
    assert portadas.copiar_variantes(ds, cfg, HOY) == 1          # la siguiente ejecución acaba lo que falta
    assert len([f for f in os.listdir(carpeta) if f.endswith("-200.webp")]) == 3
    assert len([f for f in os.listdir(carpeta) if portadas.es_base(f[:-5])]) == 3        # las copias de 400 px siguen donde estaban


def test_sin_config_de_variantes_no_se_hace_nada(tmp_path, monkeypatch):
    ds = [_disco(1, "2026-12-10")]
    carpeta = _entorno(tmp_path, monkeypatch, ds)
    assert portadas.copiar_variantes(ds, {"portadas": {}}, HOY) == 0
    assert len(os.listdir(carpeta)) == 1


def test_variante_grande_se_baja_de_la_fuente_y_no_se_amplia(tmp_path, monkeypatch):
    ds = [_disco(1, "2026-12-10"), _disco(2, "2026-12-11")]
    carpeta = _entorno(tmp_path, monkeypatch, ds)
    pedidas = []
    pequena = BytesIO()
    Image.new("RGB", (300, 300), "red").save(pequena, "JPEG")

    class R:
        def __init__(s, b): s.b = b
        def read(s, n=-1): return s.b

    def abrir(req, timeout=0):
        pedidas.append(req.full_url)
        return R(open(os.path.join(FIX, "portada_1000.jpg"), "rb").read() if "0000000000000000000000000000001" in req.full_url else pequena.getvalue())
    monkeypatch.setattr(portadas.urllib.request, "urlopen", abrir)
    cfg = {"portadas": {"propias_respetar_robots": False, "propias_variantes": [1000], "propias_variante_max_bytes": {"1000": 100000}, "intervalo": 0, "propias_intervalo": 0}}
    assert portadas.copiar_variantes(ds, cfg, HOY) == 1
    assert all("/1000x1000-" in u for u in pedidas) and len(pedidas) == 2
    grandes = [f for f in os.listdir(carpeta) if f.endswith("-1000.webp")]
    assert len(grandes) == 1 and 800 <= max(Image.open(carpeta / grandes[0]).size) <= 1000 and os.path.getsize(carpeta / grandes[0]) <= 100000
    sin = __import__("json").load(open(tmp_path / "data/portadas_propias_sin.json"))
    assert len(sin) == 1 and next(iter(sin)).endswith("-1000")        # la fuente de 300 px no se amplía y no se vuelve a pedir
    pedidas.clear()
    assert portadas.copiar_variantes(ds, cfg, HOY) == 0 and not pedidas


def test_variante_grande_para_en_429(tmp_path, monkeypatch):
    ds = [_disco(i, "2026-12-10") for i in range(1, 5)]
    _entorno(tmp_path, monkeypatch, ds)
    n = []
    def abrir(req, timeout=0):
        n.append(1)
        raise urllib.error.HTTPError(req.full_url, 429, "x", {}, None)
    monkeypatch.setattr(portadas.urllib.request, "urlopen", abrir)
    cfg = {"portadas": {"propias_respetar_robots": False, "propias_variantes": [1000], "intervalo": 0, "propias_intervalo": 0}}
    assert portadas.copiar_variantes(ds, cfg, HOY) == 0 and len(n) == 1


def test_la_cola_incluye_los_antiguos_con_resenas_solo_si_se_pide_y_tras_la_ventana():
    desde = portadas.ventana_desde(HOY, 5)
    nuevos = [_disco(1, "2026-12-01"), _disco(2, "2026-11-01")]
    viejos = [_disco(3, "2019-05-01", resenas=[{}] * 3), _disco(4, "2020-05-01", resenas=[{}]), _disco(5, "2018-01-01")]
    ds = viejos + nuevos
    sin_fuera = portadas.pendientes_propias(ds, set(), {}, HOY, 60, desde)
    assert len(sin_fuera) == 2
    con = portadas.pendientes_propias(ds, set(), {}, HOY, 60, desde, fuera=True)
    ids = [n for _, n in con]
    nom = lambda d: portadas.nombre_propia(portadas.fuente_pequena(d["portada"], d["deezer"]))
    assert ids == [nom(nuevos[0]), nom(nuevos[1]), nom(viejos[0]), nom(viejos[1])]      # sin reseñas ni listas (d5) no entra; más reseñas primero
    assert len(portadas.pendientes_propias(ds, set(), {}, HOY, 60, desde, limite=3, fuera=True)) == 3      # el tope por ejecución manda


def test_srcset_y_portada_grande_de_la_web_solo_si_las_variantes_existen(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "ruta", lambda r: str(tmp_path / r))
    d = _disco(7, "2026-12-01")
    base = portadas.ruta_propia(portadas.fuente_pequena(None, d["deezer"]))
    os.makedirs(tmp_path / "site/img/p")
    (tmp_path / "site" / base).write_bytes(b"x")
    assert web._portadas(None, d["deezer"])[0] == base
    assert web.srcset_portada(base) is None                                   # aún sin variante pequeña: nada que pueda dar 404
    assert web._portadas(None, d["deezer"])[1].startswith("https://cdn-images.dzcdn.net/")      # y la grande sigue siendo la remota
    (tmp_path / "site" / portadas.ruta_variante(base, 200)).write_bytes(b"x")
    assert web.srcset_portada(base) == f"{portadas.ruta_variante(base, 200)} 200w, {base} 400w"
    (tmp_path / "site" / portadas.ruta_variante(base, 1000)).write_bytes(b"x")
    assert web._portadas(None, d["deezer"]) == (base, portadas.ruta_variante(base, 1000))


def test_las_constantes_de_js_coinciden_con_python():
    js = open(os.path.join(os.path.dirname(FIX), "..", "site/js/01-base.js"), encoding="utf-8").read()
    assert f"COPIA_PEQUENA = {web.portadas.LADO_PEQUENO}" in js and f"COPIA_BASE = {web.portadas.LADO_BASE}" in js
