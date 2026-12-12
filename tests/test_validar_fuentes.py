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
