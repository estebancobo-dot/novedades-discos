"""Casos de uso = la misma tubería con otros parámetros (8-dic-2026): fases, fuentes y tramo de fechas."""
import yaml

from scraper import pipeline


def test_fase_desconocida_se_rechaza_sin_tocar_nada(capsys):
    assert pipeline.main(["--fases=nada"]) == 2
    assert "Fases desconocidas" in capsys.readouterr().out


def test_la_accion_ofrece_los_parametros_de_cada_caso():
    w = yaml.safe_load(open(".github/workflows/semanal.yml", encoding="utf-8"))
    entradas = (w.get("on") or w.get(True))["workflow_dispatch"]["inputs"]
    assert {"modo", "fases", "solo", "fechas"} <= set(entradas)


def test_un_tramo_de_fechas_limita_lo_que_se_lee_pero_no_descarta_los_proximos(monkeypatch):
    """8-dic: «--fechas=2025-01-01:2026-12-08» dejó la web sin discos próximos; el tramo solo limita lo que se lee."""
    import datetime as dt
    import sys
    from types import SimpleNamespace
    from scraper import recoger
    monkeypatch.setattr(recoger.datos_io, "preparar", lambda c, f: None)
    monkeypatch.setattr(recoger.datos_io, "existe", lambda c, t: False)

    def ventana(*args):
        monkeypatch.setattr(sys, "argv", ["recoger", *args])
        c = SimpleNamespace(); recoger.fase_preparar(c)
        return c.desde, c.hasta
    normal, lejos = ventana()[1], dt.date.today() + dt.timedelta(days=3000)
    assert ventana("--fechas=2025-03-01:2025-03-31") == (dt.date(2025, 3, 1), normal)
    assert ventana(f"--fechas=2025-03-01:{lejos}") == (dt.date(2025, 3, 1), lejos)
