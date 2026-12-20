"""N9.81-F3-01 / F3-02: ninguna fuente ACTIVA puede apuntar a un dominio suspendido o en venta, y la caída se detecta y se anota."""
import json
import os
from urllib.parse import urlparse

import pytest

from scraper.config import cargar_config, cargar_fuentes, cargar_yaml
from scraper.http import Caida, Navegador
from tests.conftest import RAIZ
from tests.test_http import RespuestaConHistorial, SesionFalsa

PATRONES = ("suspendedpage", "/cgi-sys/", "domain-for-sale", "parked")


def _motivo_suspension(detalle: str) -> bool:
    d = (detalle or "").lower()
    return any(p in d for p in PATRONES) or "suspendido" in d or "aparcado" in d or "redirigida a otro dominio" in d


def fuentes_activas_con_caida(estado: dict, fuentes: list[dict]) -> list[str]:
    """Ids de fuentes activas cuyo estado guardado es «caida» (o su detalle habla de dominio suspendido/redirigido)."""
    activas = {f["id"] for f in fuentes if f.get("activa", True)}
    return sorted(i for i, v in (estado or {}).items()
                  if i in activas and (v.get("estado") == "caida" or _motivo_suspension(v.get("detalle", ""))))


def test_folkandtumble_esta_apagada_y_con_nota():
    datos = cargar_yaml("data/fuentes.yaml")
    f = next(x for x in datos["fuentes"] if x["id"] == "folkandtumble")
    assert f.get("activa") is False and "suspendido" in f.get("nota", "")
    assert "folkandtumble" not in {x["id"] for x in cargar_fuentes(cargar_config())}


def test_la_prueba_detecta_una_fuente_activa_con_dominio_suspendido():
    fuentes = [{"id": "a"}, {"id": "b", "activa": False}, {"id": "c"}]
    estado = {"a": {"estado": "ok"}, "b": {"estado": "caida", "detalle": "dominio suspendido o aparcado (suspendedpage.cgi)"},
              "c": {"estado": "error", "detalle": "302 a suspendedpage.cgi"}}
    assert fuentes_activas_con_caida(estado, fuentes) == ["c"]          # b está apagada: no cuenta
    assert fuentes_activas_con_caida({"a": {"estado": "caida"}}, fuentes) == ["a"]


def test_estado_guardado_local_no_tiene_fuentes_activas_suspendidas():
    """Si hay datos locales (rama datos superpuesta) se comprueban de verdad; sin ellos la prueba de arriba cubre la lógica."""
    cfg = cargar_config()
    p = os.path.join(RAIZ, cfg["rutas"]["estado_fuentes"])
    if not os.path.exists(p):
        pytest.skip("sin estado_fuentes local (vive en la rama datos)")
    est = json.load(open(p, encoding="utf-8")).get("fuentes", {})
    assert fuentes_activas_con_caida(est, cargar_fuentes(cfg)) == []


@pytest.fixture
def nav(tmp_path):
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalo_por_defecto=0, intervalos={}, respetar_robots_txt=False)
    return Navegador(cfg, str(tmp_path))


def test_302_a_suspendedpage_en_cada_fuente_activa_es_caida(nav):
    """F3-01 sin red: para el dominio de cada fuente activa, una respuesta simulada tras redirección a suspendedpage es `Caida`."""
    hosts = sorted({urlparse(u).hostname for f in cargar_fuentes(cargar_config()) for u in (f.get("urls") or [])
                    if urlparse(u).scheme == "https"})[:15]
    assert hosts
    for h in hosts:
        nav.sesion = SesionFalsa([RespuestaConHistorial(200, "suspendida", url=f"https://{h}/cgi-sys/suspendedpage.cgi")])
        with pytest.raises(Caida):
            nav.get(f"https://{h}/prueba-caida")


def test_caida_se_anota_como_estado_caida_en_la_fuente():
    """F3-02: recoger convierte `Caida` en estado «caida» (no «error» ni datos); lo comprueba el código fuente de leer_una."""
    src = open(os.path.join(RAIZ, "scraper/recoger.py"), encoding="utf-8").read()
    assert "except Caida" in src and 'ResultadoFuente(f["id"], "caida"' in src
    assert issubclass(Caida, ConnectionError)
