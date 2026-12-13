"""validar: aporte único, Crawl-delay y alcance de la lectura (comprobaciones nuevas)."""
import datetime as dt
from types import SimpleNamespace

from scraper import validar


def _c(discos, fuentes, cfg=None, ventana=("2026-01-01", "2027-06-01")):
    return SimpleNamespace(
        hoy=dt.date(2026, 12, 12), umb={}, discos=discos, fuentes=fuentes,
        estado_fuentes={"ventana": list(ventana)},
        config=cfg or {"peticiones": {"intervalo_por_defecto": 2, "crawl_delay_maximo": 30}})


def test_aporte_unico():
    f = {"a": {"activa": True, "rol": "listado"}, "b": {"activa": True, "rol": "resena"}}
    d = [{"fecha": "2026-12-01", "fuentes": [{"id": "a"}, {"id": "b"}]}, {"fecha": "2026-12-02", "fuentes": [{"id": "a"}]}]
    r = validar.COMPROBACIONES["fuente_con_aporte_unico"](_c(d, f))
    assert r["estado"] == "aviso" and any(e.startswith("b:") for e in r["ejemplos"])


def test_crawl_delay():
    cfg = {"peticiones": {"intervalo_por_defecto": 2, "crawl_delay_maximo": 5, "crawl_delay_conocido": {"x.com": 10}}}
    assert validar.COMPROBACIONES["intervalo_y_crawl_delay"](_c([], {}, cfg))["estado"] == "fallo"
    cfg["peticiones"]["crawl_delay_maximo"] = 30
    assert validar.COMPROBACIONES["intervalo_y_crawl_delay"](_c([], {}, cfg))["estado"] == "ok"


def test_lectura_llega_a_ventana():
    cfg = {"peticiones": {}, "recogida": {}}
    f = {"a": {"activa": True, "rol": "listado"}}
    corto = [{"fecha": "2026-12-01", "fuentes": [{"id": "a", "fecha": "2026-11-01"}]}]
    largo = [{"fecha": "2026-12-01", "fuentes": [{"id": "a", "fecha": "2026-01-10"}]}]
    assert validar.COMPROBACIONES["lectura_llega_al_inicio_de_ventana"](_c(corto, f, cfg))["estado"] == "aviso"
    assert validar.COMPROBACIONES["lectura_llega_al_inicio_de_ventana"](_c(largo, f, cfg))["estado"] == "ok"


def test_reglas_y_cache_al_dia(monkeypatch):
    """N9.99: aviso con discos de versión de reglas vieja; ok con la actual."""
    from scraper import clasificar
    monkeypatch.setattr(clasificar, "version_reglas", lambda *a, **k: "actual123456")
    monkeypatch.setattr(validar, "_leer", lambda rel, defecto=None: {"modo": "diaria", "contadores": {"x.com": {"red": 90, "cache": 10}}})
    base = dict(tax_datos={}, mapeo={}, rutas={}, umb={})
    c = _c([{"artista": "A", "titulo": "T", "version_reglas": "vieja0000000"}], {})
    c.__dict__.update(base)
    r = validar.COMPROBACIONES["reglas_y_cache_al_dia"](c)
    assert r["estado"] == "aviso" and "reglas de otra versión" in r["detalle"] and "10.0 % " in r["detalle"]
    c = _c([{"artista": "A", "titulo": "T", "version_reglas": "actual123456"}], {})
    c.__dict__.update(base, umb={"reglas_y_cache_al_dia": {"cache_minimo_pct": 5}})
    assert validar.COMPROBACIONES["reglas_y_cache_al_dia"](c)["estado"] == "ok"


def test_fuente_apagada_con_nota():
    f = {"a": {"activa": False, "nota": "sin discos"}, "b": {"activa": False}, "c": {"activa": True}}
    r = validar.COMPROBACIONES["fuente_apagada_con_nota"](_c([], f))
    assert r["estado"] == "fallo" and r["ejemplos"] == ["b"]
    f["b"]["nota"] = "x"
    assert validar.COMPROBACIONES["fuente_apagada_con_nota"](_c([], f))["estado"] == "ok"
    from scraper.config import cargar_yaml
    real = {x["id"]: x for x in cargar_yaml("data/fuentes.yaml")["fuentes"]}
    assert validar.COMPROBACIONES["fuente_apagada_con_nota"](_c([], real))["estado"] == "ok"


def test_disco_solo_de_fuente_prohibida():
    c = _c([{"artista": "A", "titulo": "T", "fuentes": [{"id": "hh"}]}, {"artista": "B", "titulo": "U", "fuentes": [{"id": "hh"}, {"id": "ok"}]}], {})
    c.estado_fuentes = {"fuentes": {"hh": {"estado": "prohibida"}, "ok": {"estado": "ok"}}}
    r = validar.COMPROBACIONES["disco_solo_de_fuente_prohibida"](c)
    assert r["estado"] == "fallo" and r["valor"] == 1
    c.estado_fuentes = {"fuentes": {"hh": {"estado": "ok"}}}
    assert validar.COMPROBACIONES["disco_solo_de_fuente_prohibida"](c)["estado"] == "ok"
