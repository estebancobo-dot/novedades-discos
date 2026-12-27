"""El orquestador reanuda, no mezcla modos y empieza por la fase que se le pide."""
import datetime as dt
import json
import os
from scraper import pipeline


def test_pipeline_reanuda_tras_un_fallo(tmp_path, monkeypatch):
    p_estado = tmp_path / "estado.json"
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {"rutas": {"estado_pipeline": str(p_estado)}})
    monkeypatch.setattr(pipeline, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline.os.path, "exists", lambda p: True if p.endswith(".py") else os.path.isfile(p))
    llamadas = []

    fallar = {"clasificar"}

    def run(argv, espera=90):
        llamadas.append(argv[4])                     # python -u -m scraper.punto_control <módulo>
        return 1 if argv[4] == "scraper.clasificar" and "clasificar" in fallar else 0

    monkeypatch.setattr(pipeline, "_correr", run)
    assert pipeline.main([]) == 1
    assert llamadas == ["scraper.busqueda_inversa", "scraper.recoger", "scraper.enriquecer", "scraper.criticas_wikipedia", "scraper.busqueda_inversa", "scraper.clasificar"]
    estado = json.loads(p_estado.read_text())
    assert estado["fases"]["recoger"]["estado"] == "hecha" and estado["fases"]["clasificar"]["estado"] == "fallida"
    # se relanza: no repite recoger ni enriquecer
    fallar.clear()
    llamadas.clear()
    assert pipeline.main([]) == 0
    assert llamadas[0] == "scraper.clasificar" and "scraper.recoger" not in llamadas
    assert json.loads(p_estado.read_text())["terminada"]


def test_pipeline_no_reanuda_otro_modo_ni_lo_caducado():
    ahora = dt.datetime.now(dt.timezone.utc)
    viejo = {"modo": "completa", "inicio": (ahora - dt.timedelta(days=8)).isoformat(), "fases": {}}
    assert not pipeline.ejecucion_vigente(viejo, "completa", ahora)
    reciente = dict(viejo, inicio=ahora.isoformat())
    assert pipeline.ejecucion_vigente(reciente, "completa", ahora)
    assert not pipeline.ejecucion_vigente(reciente, "incremental", ahora)
    assert not pipeline.ejecucion_vigente(dict(reciente, terminada=True), "completa", ahora)
    assert not pipeline.ejecucion_vigente(None, "completa", ahora)


def test_pipeline_solo_reanudar_sin_nada_pendiente(tmp_path, monkeypatch):
    import datetime as dt
    import pytest
    p_estado, p_fu, pers = tmp_path / "estado.json", tmp_path / "fuentes.json", {}
    p_fu.write_text(json.dumps({"fecha": dt.date.today().isoformat()}))
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {"rutas": {"estado_pipeline": str(p_estado), "estado_pipeline_manual": str(tmp_path / "manual.json"), "estado_fuentes": str(p_fu)}, "persistencia": pers})
    monkeypatch.setattr(pipeline, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline, "_correr", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debía ejecutar")))
    assert pipeline.main(["--solo-reanudar"]) == pipeline.NADA
    p_estado.write_text(json.dumps({"modo": "completa", "inicio": "2020-01-01T00:00:00+00:00", "fases": {}}))
    assert pipeline.main(["--solo-reanudar"]) == pipeline.NADA        # caducada: tampoco
    # N9.517: con datos de hace 8 días no se lanza nada solo, salvo que la semanal automática esté puesta (5-dic)
    p_fu.write_text(json.dumps({"fecha": (dt.date.today() - dt.timedelta(days=8)).isoformat()}))
    assert pipeline.main(["--solo-reanudar"]) == pipeline.NADA
    pers["semanal_automatica"] = True
    with pytest.raises(AssertionError, match="no debía ejecutar"):
        pipeline.main(["--solo-reanudar"])


def test_pipeline_desde_una_fase(tmp_path, monkeypatch):
    p_estado = tmp_path / "estado.json"
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {"rutas": {"estado_pipeline": str(p_estado), "estado_pipeline_manual": str(tmp_path / "manual.json")}})
    monkeypatch.setattr(pipeline, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline.os.path, "exists", lambda p: True if p.endswith(".py") else os.path.isfile(p))
    llamadas = []

    monkeypatch.setattr(pipeline, "_correr", lambda argv, *a, **k: llamadas.append(argv[4]) or 0)
    assert pipeline.main(["--desde=enriquecer"]) == 0
    assert llamadas[0] == "scraper.enriquecer" and "scraper.recoger" not in llamadas
    assert pipeline.main(["--desde=no-existe"]) == 2
