"""N9.103-1.10: los números que estaban fijos en recoger viven en data/config.yaml, y el rango de fechas por modo."""
import datetime as dt
import sys
from types import SimpleNamespace

import pytest

from scraper import datos_io, recoger
from scraper.config import cargar_config
from scraper.util import restar_meses

CLAVES = {"dias_mencion_antes_ventana": 60, "artistas_mb_por_disco": 2, "descripciones_max": 5, "log_cada_discos": 50,
          "guardar_mb_cada_seg": 120, "guardar_bandcamp_cada": 25}


def test_los_numeros_sacados_del_codigo_estan_en_config_con_su_valor_de_siempre():
    rec = cargar_config()["recogida"]
    assert {k: rec[k] for k in CLAVES} == CLAVES


def test_descripciones_max_cambia_el_resultado():
    from scraper.lectores import Item
    items = [Item("x", "A", "T", dt.date(2026, 1, 1), extra=f"descripcion {i}") for i in range(8)]
    d = {"clave": "a|t", "items": items}
    args = (dt.date(2026, 1, 1), True, "fuente", None, set(), {"x": {"id": "x", "nombre": "X", "familia": "f"}}, dt.date(2026, 1, 2), {}, None)
    assert len(recoger._disco(d, *args)["descripciones"]) == 5
    assert len(recoger._disco(d, *args, max_descripciones=2)["descripciones"]) == 2


def _preparar(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["recoger", *argv])
    monkeypatch.setattr(datos_io, "preparar", lambda *a, **k: None)
    monkeypatch.setattr(datos_io, "existe", lambda *a, **k: True)
    c = SimpleNamespace()
    recoger.fase_preparar(c)
    return c


@pytest.mark.parametrize("modo", ["completa", "incremental", "fechas"])
def test_rango_de_fechas_por_modo(monkeypatch, modo):
    cfg = cargar_config()
    hoy = dt.date.today()
    base = restar_meses(hoy, cfg["ventana"]["meses_atras"])
    desde_cfg = min([base] + [dt.date(int(a), 1, 1) for a in cfg["ventana"].get("anios_completos") or []])
    margen = dt.timedelta(days=int(cfg["reglas"].get("margen_dias", 14)))
    hasta_cfg = restar_meses(hoy, -cfg["ventana"]["meses_adelante"])
    if modo == "completa":
        c = _preparar(monkeypatch)
        assert (c.desde, c.hasta, c.lectura_desde, c.fusionar) == (desde_cfg, hasta_cfg, desde_cfg - margen, False)
    elif modo == "incremental":
        c = _preparar(monkeypatch, "--incremental")
        dias = int(cfg["recogida"].get("dias_relectura_incremental", 21))
        assert c.incremental and c.fusionar and c.desde == desde_cfg and c.hasta == hasta_cfg
        assert c.lectura_desde == hoy - dt.timedelta(days=dias)
    else:      # un tramo pedido: lo que se LEE es el tramo, pero lo próximo (hasta de la ventana) no se pierde
        c = _preparar(monkeypatch, "--incremental", "--fechas=2025-12-01:2025-12-31")
        assert c.incremental and c.fusionar and c.lectura_desde == dt.date(2025, 12, 1) - margen      # 27-dic: leía solo las tres últimas semanas
        c = _preparar(monkeypatch, "--fechas=2025-12-01:2025-12-31")
        assert c.desde == dt.date(2025, 12, 1) and c.hasta == max(dt.date(2025, 12, 31), hasta_cfg)
        assert c.lectura_desde == c.desde - margen


# ---- N9.300: --incremental sin candidatos falla con aviso; la primera carga sigue funcionando ----
def test_incremental_sin_candidatos_falla_con_aviso(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["recoger", "--incremental"])
    monkeypatch.setattr(datos_io, "preparar", lambda *a, **k: None)
    monkeypatch.setattr(datos_io, "existe", lambda *a, **k: False)
    with pytest.raises(SystemExit) as e:
        recoger.fase_preparar(SimpleNamespace())
    assert "no hay candidatos" in str(e.value)


def test_primera_carga_sin_candidatos_y_sin_incremental_funciona(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["recoger"])
    monkeypatch.setattr(datos_io, "preparar", lambda *a, **k: None)
    monkeypatch.setattr(datos_io, "existe", lambda *a, **k: False)
    c = SimpleNamespace()
    recoger.fase_preparar(c)
    assert c.incremental is False and c.fusionar is False
