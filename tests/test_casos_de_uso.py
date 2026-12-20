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


def test_recoger_acepta_un_tramo_de_fechas():
    fuente = open("scraper/recoger.py", encoding="utf-8").read()
    assert '"--fechas="' in fuente or "--fechas=" in fuente


def test_un_tramo_de_fechas_no_descarta_los_discos_proximos():
    """8-dic: «--fechas=2025-01-01:2026-12-08» dejó la web sin discos próximos; el tramo solo limita lo que se lee."""
    import inspect
    from scraper import recoger
    src = inspect.getsource(recoger.fase_preparar)      # N9.103-1.3
    assert "hasta = max(hasta_pedida, hasta)" in src
