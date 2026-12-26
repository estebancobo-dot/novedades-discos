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


def test_un_volcado_de_mas_de_dos_semanas_avisa():
    s = _sano()
    for dias, avisa in ((14, []), (15, ["volcado_sin_construir"])):
        s["volcado_cache_dias"] = dias
        assert ids(s) == avisa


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


# N9.106-A11: caché de Actions (respuestas simuladas de `gh api repos/R/actions/cache/usage`)
GB = 1024 ** 3


def test_uso_cache_lee_la_respuesta_y_tolera_basura():
    assert vigilante.uso_cache({"active_caches_size_in_bytes": 5 * GB, "active_caches_count": 9}) == 5 * GB
    assert vigilante.uso_cache('{"active_caches_size_in_bytes": 123}') == 123
    for malo in (None, "", "no es json", {}, {"active_caches_size_in_bytes": None}, {"active_caches_size_in_bytes": "x"}, {"message": "Not Found"}, [1]):
        assert vigilante.uso_cache(malo) is None


def test_cache_de_actions_avisa_por_encima_del_70_por_ciento():
    cfg = dict(CFG, cache_actions_max_gb=10, cache_actions_aviso_pct=70)
    for usado, avisa in ((6 * GB, False), (7 * GB, False), (7.1 * GB, True), (9.9 * GB, True)):
        s = _sano()
        s["cache_actions_bytes"] = int(usado)
        assert ("cache_actions_llena" in [a["id"] for a in vigilante.evaluar(s, cfg, AHORA)]) is avisa, usado


def test_sin_dato_de_cache_no_avisa_ni_falla(tmp_path):
    assert ids(_sano()) == []                           # la clave no existe
    s = _sano()
    s["repositorios_mb"] = {"novedades-discos": 5200, "portadas-2025": 473}
    assert [a["texto"] for a in vigilante.evaluar(s, CFG, AHORA) if a["id"] == "repositorio_grande"] == [
        "«novedades-discos» ocupa 5.1 GB con su historia (GitHub aconseja no pasar de 10 GB)"]      # N9.675
    s["repositorios_mb"] = {"novedades-discos": 5100}
    assert "repositorio_grande" not in [a["id"] for a in vigilante.evaluar(s, CFG, AHORA)]
    s["cache_actions_bytes"] = None
    assert ids(s) == []
    d = tmp_path / "data"
    d.mkdir()
    (d / "estado_fuentes.json").write_text(json.dumps({"fecha": dt.datetime.now(dt.timezone.utc).isoformat()}), encoding="utf-8")
    (d / "estado_pipeline.json").write_text(json.dumps({"terminada": True}), encoding="utf-8")
    ej = tmp_path / "ej.json"
    ej.write_text(json.dumps({"pasos_fallidos": [], "volcado_cache_dias": 1, "cache_actions_bytes": None}), encoding="utf-8")
    assert vigilante.main(["--datos", str(d), "--ejecucion", str(ej)]) == 0
    ej.write_text(json.dumps({"pasos_fallidos": [], "volcado_cache_dias": 1, "cache_actions_bytes": 9 * GB}), encoding="utf-8")
    assert vigilante.main(["--datos", str(d), "--ejecucion", str(ej)]) == 1


def test_el_workflow_consulta_el_uso_de_cache_sin_fallar():
    w = open(os.path.join(RAIZ, ".github/workflows/vigilante.yml"), encoding="utf-8").read()
    assert "actions/cache/usage" in w and "cache_actions_bytes" in w
    assert "|| true" in w.split("actions/cache/usage")[1].split("\n")[0]
    cfg = yaml.safe_load(open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8"))["vigilante"]
    assert cfg["cache_actions_max_gb"] == 10 and cfg["cache_actions_aviso_pct"] == 70


def test_la_cache_se_mide_por_familia_y_no_se_borra_nada():
    """N9.466: antes de limpiar hay que ver qué ocupa los 10 GB."""
    r = vigilante.caches_por_familia([{"key": "cache-datos-50958663327", "size_in_bytes": 800, "last_accessed_at": "2026-12-22"},
                                      {"key": "cache-datos-50904414854", "size_in_bytes": 700, "last_accessed_at": "2026-12-21"},
                                      {"key": "volcado-mb-f2-20261219-001001", "size_in_bytes": 900, "last_accessed_at": "2026-12-22"}])
    assert [(g["familia"], g["n"], g["bytes"]) for g in r] == [("cache-datos", 2, 1500), ("volcado-mb-f2", 1, 900)]
    assert r[0]["ultimo_uso"] == "2026-12-22"
    txt = open(os.path.join(RAIZ, ".github/workflows/vigilante.yml"), encoding="utf-8").read()
    assert "caches_por_familia" in txt


def test_solo_sobran_las_copias_viejas_de_las_cargas(tmp_path, capsys):
    """N9.466: se conservan las dos últimas; nunca se tocan otras familias ni se borra nada si la última parece a medias."""
    def c(n, mb, clave="cache-datos-"):
        return {"id": n, "key": f"{clave}{1000000 + n}", "size_in_bytes": mb * 10**6, "created_at": f"2026-12-{n:02d}T00:00:00Z"}
    lista = [c(3, 800), c(1, 700), c(5, 810), c(4, 805), c(2, 100, "volcado-mb-f2-"), {"id": 9, "key": "cache-datos-no-existe", "created_at": "2026-01-01"}]
    assert [x["id"] for x in vigilante.copias_sobrantes(lista)] == [3, 1]
    assert [x["id"] for x in vigilante.copias_sobrantes(lista, 0)] == [3, 1]          # nunca menos de dos
    assert vigilante.copias_sobrantes(lista + [c(6, 300)]) == []                       # la última, a medias
    assert vigilante.copias_sobrantes(lista[:1]) == [] and vigilante.copias_sobrantes([]) == []
    f = tmp_path / "c.json"
    f.write_text(json.dumps(lista), encoding="utf-8")
    assert vigilante.main(["--sobrantes", str(f)]) == 0
    assert capsys.readouterr().out.split("\n")[:2] == ["3 cache-datos-1000003 800", "1 cache-datos-1000001 700"]
    for w in ("vigilante.yml", "semanal.yml"):
        assert "scripts/borrar_copias_viejas.sh" in open(os.path.join(RAIZ, ".github/workflows", w), encoding="utf-8").read()


def test_una_carga_que_sigue_avanzando_no_sale_como_abandonada():
    """Empezada hace 60 h y con una fase terminada hace 1 h: salía como «sin terminar»."""
    ahora = dt.datetime(2026, 12, 26, 12, tzinfo=dt.timezone.utc)
    h = lambda n: (ahora - dt.timedelta(hours=n)).isoformat()
    ids = lambda **k: {a["id"] for a in vigilante.evaluar({"estado_pipeline": {"modo": "completa", "inicio": h(60), "terminada": False, "fases": {}, **k}}, {}, ahora)}
    assert "ejecucion_a_medias" not in ids(renovada=h(1)) and "ejecucion_a_medias" in ids(renovada=h(40)) and "ejecucion_a_medias" in ids()
