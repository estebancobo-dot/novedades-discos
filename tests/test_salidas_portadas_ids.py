"""N9.308 (portadas no crítica, topes, robots.txt y pausa por host, --seco, alarma de 1 GB de Pages) y N9.309 (ids únicos, ficheros < 100 MB).
Sin red: todo con datos sintéticos y carpetas temporales."""
import datetime as dt
import os

import yaml

from scraper import validar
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
    """N9.527: una de cada origen; las de Cover Art Archive y revistas cuentan como ajenas; las de Deezer no, porque prohíbe copiarlas (N9.503)."""
    c = _ctx(tmp_path, monkeypatch, {})
    c.web = {"discos": [{"artista": p, "titulo": "x", "portada": p} for p in ("pa:2026/a", "img/p/b.webp", "caa:c", "dz:d", "https://revista.example/e.jpg", None)]}
    r = validar.portadas_de_casa(c)
    assert r["estado"] == "aviso" and r["valor"] == 60.0 and "1 discos sin portada" in r["detalle"] and "Deezer 1" in r["detalle"] and "nuestra en el 20.0 %" in r["detalle"]
    c.web["discos"] = c.web["discos"][:2]
    assert validar.portadas_de_casa(c)["estado"] == "ok"
    c.web["discos"] = []
    assert validar.portadas_de_casa(c)["estado"] == "sin_datos"
