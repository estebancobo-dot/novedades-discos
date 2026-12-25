"""N9.81-F3-01 / F3-02: ninguna fuente ACTIVA puede apuntar a un dominio suspendido o en venta, y la caída se detecta y se anota."""
import json
import os
from urllib.parse import urlparse

import pytest

from scraper.config import cargar_config, cargar_fuentes, cargar_yaml
from scraper.http import Caida
from tests.conftest import RAIZ
from tests.red_falsa import Red, navegador

PATRONES = ("suspendedpage", "/cgi-sys/", "domain-for-sale", "parked")


def _motivo_suspension(detalle: str) -> bool:
    d = (detalle or "").lower()
    return any(p in d for p in PATRONES) or "suspendido" in d or "aparcado" in d or "redirigida a otro dominio" in d


def fuentes_activas_con_caida(estado: dict, fuentes: list[dict]) -> list[str]:
    """Ids de fuentes activas cuyo dominio está suspendido, en venta o redirigido a otro. Que una web no conteste una noche no es eso (25-dic: Country
    Standard Time tardó de más, volvió a las horas y nadie podía subir código): de eso avisa la validación («ha dejado de dar discos», «frescura»)."""
    activas = {f["id"] for f in fuentes if f.get("activa", True)}
    return sorted(i for i, v in (estado or {}).items()
                  if i in activas and _motivo_suspension(v.get("detalle", "")))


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
    assert fuentes_activas_con_caida({"a": {"estado": "caida", "detalle": "sin respuesta: a.com: dominio suspendido o aparcado (parked)"}}, fuentes) == ["a"]
    assert fuentes_activas_con_caida({"a": {"estado": "caida", "detalle": "sin respuesta: a.com: ConnectTimeout"}}, fuentes) == []


def test_estado_guardado_local_no_tiene_fuentes_activas_suspendidas():
    """Si hay datos locales (rama datos superpuesta) se comprueban de verdad; sin ellos la prueba de arriba cubre la lógica."""
    cfg = cargar_config()
    p = os.path.join(RAIZ, cfg["rutas"]["estado_fuentes"])
    if not os.path.exists(p):
        pytest.skip("sin estado_fuentes local (vive en la rama datos)")
    est = json.load(open(p, encoding="utf-8")).get("fuentes", {})
    assert fuentes_activas_con_caida(est, cargar_fuentes(cfg)) == []


def test_302_a_suspendedpage_en_cada_fuente_activa_es_caida(tmp_path):
    """F3-01 sin red: para el dominio de cada fuente activa, una respuesta simulada tras redirección a suspendedpage es `Caida`."""
    hosts = sorted({urlparse(u).hostname for f in cargar_fuentes(cargar_config()) for u in (f.get("urls") or [])
                    if urlparse(u).scheme == "https"})[:15]
    assert hosts
    nav = navegador(tmp_path)
    Red(nav, lambda p: "suspendida" if "suspendedpage" in p.url else (302, "", {"Location": "/cgi-sys/suspendedpage.cgi"}))
    for h in hosts:
        with pytest.raises(Caida):
            nav.get(f"https://{h}/prueba-caida")


def test_una_web_que_no_responde_se_apunta_como_caida_en_todos_los_lectores():
    """F3-02: antes daba «error» o «vacía» (cada lector se tragaba la caída), se la volvía a esperar y «varias webs caídas» no podía saltar."""
    import datetime as dt
    from scraper.lectores import LECTORES, leer_fuente

    class Red:
        n = 0

        def get(self, url, **k):
            self.n += 1
            raise Caida("web.example: sin respuesta")
    vistos = set()
    for f in cargar_fuentes(cargar_config()):
        if f["lector"] in LECTORES and f["lector"] != "sonda" and f["lector"] not in vistos and f.get("urls"):
            red = Red()
            r = leer_fuente(red, f, dt.date(2026, 12, 22), None)
            assert (r.estado, red.n) == ("caida", 1), (f["id"], f["lector"], r.estado, r.detalle, red.n)
            vistos.add(f["lector"])
    assert {"rss", "texto", "wp_rest"} <= vistos
