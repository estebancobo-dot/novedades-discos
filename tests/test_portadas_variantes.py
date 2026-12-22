"""N9.119 (variantes 200/1000 de las portadas propias) y N9.120 (portadas antiguas con reseñas también se copian). Sin red; muestras en tests/fixtures."""
import datetime as dt
import os


from scraper import portadas, web

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
HOY = dt.date(2026, 12, 20)
DZ = "https://cdn-images.dzcdn.net/images/cover/{}/250x250-000000-80-0-0.jpg"


def _disco(i, fecha, **kw):
    return {"id": f"d{i}", "fecha": fecha, "portada": None, "deezer": {"portada": DZ.format(f"{i:032x}")}, **kw}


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
