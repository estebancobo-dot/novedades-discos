"""N9.103-7.1: el vigilante diario avisa de datos viejos, ejecución a medias, caché sin guardar, volcado sin construir y rojo nuevo."""
import datetime as dt
import json
import os

import yaml

from scraper import vigilante

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AHORA = dt.datetime(2026, 12, 13, 12, 0, tzinfo=dt.timezone.utc)
CFG = {"datos_max_dias": 8, "ejecucion_a_medias_horas": 36, "volcado_max_dias": 14, "pasos_cache": ["caché"]}


def _sano():
    return {"estado_fuentes": {"fecha": "2026-12-12"}, "estado_pipeline": {"terminada": True},
            "validacion": {"comprobaciones": {"a": {"estado": "ok"}}}, "rojos_previos": [], "pasos_fallidos": [], "volcado_cache_dias": 3}


def ids(snap):
    return [a["id"] for a in vigilante.evaluar(snap, CFG, AHORA)]


def test_estado_sano_no_avisa():
    assert ids(_sano()) == []


def test_datos_de_9_dias_avisan():
    s = _sano()
    s["estado_fuentes"]["fecha"] = "2026-12-04"
    assert ids(s) == ["datos_viejos"]


def test_ejecucion_a_medias_cache_sin_guardar_y_volcado():
    s = _sano()
    s["estado_pipeline"] = {"terminada": False, "modo": "completa", "inicio": "2026-12-10T02:00:00+00:00", "fases": {"recoger": {"estado": "en_curso"}}}
    s["pasos_fallidos"] = ["Comprobar que la caché se guardó"]
    s["volcado_cache_dias"] = None
    assert ids(s) == ["ejecucion_a_medias", "cache_sin_guardar", "volcado_sin_construir"]


def test_rojo_nuevo_solo_si_no_estaba_en_la_pasada_anterior():
    s = _sano()
    s["validacion"] = {"comprobaciones": {"a": {"estado": "fallo"}, "b": {"estado": "fallo"}, "c": {"estado": "aviso"}}}
    s["rojos_previos"] = ["a"]
    a = vigilante.evaluar(s, CFG, AHORA)
    assert [x["id"] for x in a] == ["rojo_nuevo"] and "b" in a[0]["texto"] and "a," not in a[0]["texto"]
    s["rojos_previos"] = None            # primera pasada: sin referencia, no se alarma
    assert ids(s) == []


def test_main_devuelve_1_y_deja_aviso(tmp_path, monkeypatch):
    d = tmp_path / "data"
    d.mkdir()
    (d / "estado_fuentes.json").write_text(json.dumps({"fecha": "2020-01-01"}))
    ej = tmp_path / "ej.json"
    ej.write_text(json.dumps({"pasos_fallidos": [], "volcado_cache_dias": 1}))
    av = tmp_path / "aviso.txt"
    assert vigilante.main(["--datos", str(d), "--ejecucion", str(ej), "--aviso", str(av), "--salida", str(tmp_path / "s.json")]) == 1
    assert "datos_viejos" in av.read_text()


def test_el_workflow_comenta_en_30_y_respeta_las_reglas_de_workflow():
    txt = open(os.path.join(RAIZ, ".github/workflows/vigilante.yml"), encoding="utf-8").read()
    wf = yaml.safe_load(txt)
    assert "schedule" in wf[True] and "issues/30/comments" in txt and "scraper.vigilante" in txt
    assert "${{ github.event." not in txt and "${{ inputs." not in txt
    for job in wf["jobs"].values():
        for p in job["steps"]:
            if str(p.get("uses", "")).startswith("actions/setup-python") and (p.get("with") or {}).get("cache"):
                assert p["with"].get("cache-dependency-path")


def test_con_carga_en_curso_no_avisa_de_rojos_que_dependen_de_datos():
    """HOY: `paginas_de_disco` salió en rojo mientras la carga estaba en marcha (se mide contra la web vieja). Con carga viva calla; sin ella avisa."""
    s = _sano()
    s["validacion"] = {"comprobaciones": {"paginas_de_disco": {"estado": "fallo"}}}
    assert ids(s) == ["rojo_nuevo"]
    s["carga_en_curso"] = True                                   # dicho por el workflow (semanal.yml en marcha o en cola)
    assert ids(s) == []
    s["carga_en_curso"] = False
    s["estado_pipeline"] = {"terminada": False, "inicio": "2026-12-13T02:00:00+00:00"}      # latido de hace 10 h: viva
    assert ids(s) == []
    s["estado_pipeline"] = {"terminada": False, "inicio": "2026-12-10T02:00:00+00:00"}      # de hace 3 días: muerta, no se esconde
    assert ids(s) == ["ejecucion_a_medias", "rojo_nuevo"]


def test_con_carga_en_curso_las_otras_vigilancias_siguen(tmp_path):
    s = _sano()
    s["carga_en_curso"] = True
    s["estado_fuentes"]["fecha"] = "2026-12-01"
    s["volcado_cache_dias"] = None
    assert ids(s) == ["datos_viejos", "volcado_sin_construir"]


def test_main_no_mueve_la_base_de_rojos_con_carga_en_curso(tmp_path):
    d = tmp_path / "data"
    d.mkdir()
    ahora = dt.datetime.now(dt.timezone.utc).isoformat()
    (d / "estado_fuentes.json").write_text(json.dumps({"fecha": ahora}))
    (d / "validacion.json").write_text(json.dumps({"comprobaciones": {"paginas_de_disco": {"estado": "fallo"}}}))
    ej, prev, sal = tmp_path / "ej.json", tmp_path / "prev.json", tmp_path / "s.json"
    ej.write_text(json.dumps({"pasos_fallidos": [], "volcado_cache_dias": 1, "carga_en_curso": True}))
    prev.write_text(json.dumps({"rojos": []}))
    assert vigilante.main(["--datos", str(d), "--ejecucion", str(ej), "--previo", str(prev), "--salida", str(sal)]) == 0
    assert json.load(open(sal))["rojos"] == []                   # sigue la base anterior: al acabar la carga se comparará bien
    ej.write_text(json.dumps({"pasos_fallidos": [], "volcado_cache_dias": 1, "carga_en_curso": False}))
    assert vigilante.main(["--datos", str(d), "--ejecucion", str(ej), "--previo", str(prev), "--salida", str(sal)]) == 1


def test_el_workflow_pregunta_si_la_carga_esta_viva():
    txt = open(os.path.join(RAIZ, ".github/workflows/vigilante.yml"), encoding="utf-8").read()
    assert "carga_en_curso" in txt and "workflows/semanal.yml/runs" in txt and "in_progress" in txt and "queued" in txt
