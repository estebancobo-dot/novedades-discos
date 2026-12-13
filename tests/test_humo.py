"""N9.81-H: la prueba de humo (scraper/humo.py) con red simulada: páginas sembradas en la caché, sin salir a internet."""
import datetime as dt
import json
import os
import shutil
import sys

import pytest
import yaml

sys.path.insert(0, os.path.dirname(__file__))
from test_extremo_a_extremo import RAIZ, _montar                                  # noqa: E402

from scraper import humo                                                          # noqa: E402


# ------------------------------------------------------------------------------------------------ piezas sueltas
def test_mezclar_es_profunda_y_no_toca_el_original():
    base = {"a": {"b": 1, "c": [1, 2]}, "d": 4}
    out = humo.mezclar(base, {"a": {"b": 9, "c": [7]}, "e": {"f": 1}})
    assert out == {"a": {"b": 9, "c": [7]}, "d": 4, "e": {"f": 1}} and base == {"a": {"b": 1, "c": [1, 2]}, "d": 4}


def test_fuentes_de_humo_inexistentes_o_desactivadas_son_un_error_claro():
    datos = {"fuentes": [{"id": "uno"}, {"id": "dos", "activa": False}]}
    assert humo.validar_fuentes(datos, {"fuentes": ["uno"]}) == ["uno"]
    with pytest.raises(ValueError, match="dos, tres"):
        humo.validar_fuentes(datos, {"fuentes": ["uno", "dos", "tres"]})
    with pytest.raises(ValueError, match="no existen"):
        humo.aplicar_a_fuentes(datos, {"fuentes_ajustes": {"fantasma": {"x": 1}}})
    ajustado = humo.aplicar_a_fuentes({"fuentes": [{"id": "k", "wp_rest": {"max_paginas": 60, "per_page": 100}}]},
                                      {"fuentes_ajustes": {"k": {"wp_rest": {"max_paginas": 1}}}})
    assert ajustado["fuentes"][0]["wp_rest"] == {"max_paginas": 1, "per_page": 100}


def test_la_configuracion_real_de_humo_es_coherente():
    """Las fuentes de humo existen y están activas, hay una de cada lector y la rama es aparte de `datos`/`main`."""
    cfg = yaml.safe_load(open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8"))
    fuentes = yaml.safe_load(open(os.path.join(RAIZ, "data/fuentes.yaml"), encoding="utf-8"))
    h = cfg["humo"]
    pedidas = humo.validar_fuentes(fuentes, h)
    lectores = {f["lector"] for f in fuentes["fuentes"] if f["id"] in pedidas}
    assert {"rss", "texto", "wp_rest", "radar_deezer", "radar_listenbrainz", "radar_musicbrainz", "sonda"} <= lectores
    humo.aplicar_a_fuentes(fuentes, h)                                              # los ajustes apuntan a fuentes reales
    assert h["rama"].startswith("datos-humo") and h["rama"] not in humo.RAMAS_PROHIBIDAS
    assert cfg["recogida"].get("max_discos_musicbrainz", 0) == 0, "el límite de MusicBrainz es solo de humo"
    assert h["config"]["recogida"]["max_discos_musicbrainz"] == 150 and h["config"]["artistas"]["max_consultas"] == 40
    assert h["config"]["enriquecimiento"]["bandcamp"]["max_paginas_por_ejecucion"] == 5
    assert h["ventana_dias"] == 14 and h["max_minutos"] <= 25
    assert "indice_volcado_mb" in cfg["persistencia"]["fuera_de_git"]
    assert cfg["enriquecimiento"]["musicbrainz_indice"] == cfg["rutas"]["indice_volcado_mb"], "recoger y git hablan del mismo fichero"


def test_metricas_por_fase_y_aviso_de_ritmo():
    m = humo.resumir_metricas({"hosts": {"musicbrainz.org": {"red": 30, "cache": 10, "304": 0, "404_cache": 0, "errores": 2},
                                         "bandcamp.com": {"red": 0, "cache": 10, "errores": 0}}})
    assert m["peticiones"] == 50 and m["red"] == 30 and m["cache"] == 20 and m["pct_cache"] == 40.0 and m["errores"] == 2
    assert m["hosts"] == {"musicbrainz.org": 30}
    assert humo.resumir_metricas(None)["pct_cache"] is None
    # 30 peticiones a 1,1 s necesitan ~28 s: en 10 s es sospechoso; en 40 s no
    iv = {"musicbrainz.org": 1.1}
    assert humo.avisos_de_ritmo({"musicbrainz.org": 30}, 10, iv, 2.0)
    assert not humo.avisos_de_ritmo({"musicbrainz.org": 30}, 40, iv, 2.0)
    assert "Fase" in humo.tabla([{"fase": "recoger", "estado": "ok", "segundos": 3.2, "peticiones": 5, "pct_cache": None, "errores": 0}])


def test_la_superposicion_restaura_config_y_fuentes_aunque_falle(tmp_path):
    _montar(str(tmp_path))
    cfg = yaml.safe_load(open(tmp_path / "data/config.yaml", encoding="utf-8"))
    cfg["humo"] = {"fuentes": ["lista"], "config": {"ventana": {"meses_atras": 1}}, "fuentes_ajustes": {"lista": {"nombre": "Cambiada"}}}
    (tmp_path / "data/config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    antes = {r: (tmp_path / r).read_bytes() for r in humo.ORIGINALES}
    with pytest.raises(RuntimeError):
        with humo.Superposicion(str(tmp_path)):
            assert yaml.safe_load(open(tmp_path / "data/config.yaml", encoding="utf-8"))["ventana"]["meses_atras"] == 1
            assert yaml.safe_load(open(tmp_path / "data/fuentes.yaml", encoding="utf-8"))["fuentes"][0]["nombre"] == "Cambiada"
            raise RuntimeError("fallo a medias")
    assert {r: (tmp_path / r).read_bytes() for r in humo.ORIGINALES} == antes
    assert not [f for f in os.listdir(tmp_path / "data") if f.startswith(".humo_original")]
    # y si el proceso murió sin restaurar (copias presentes), la siguiente ejecución las recupera
    s = humo.Superposicion(str(tmp_path))
    s.__enter__()
    s.copias.clear()                                           # simula la muerte: nadie restaura
    assert (tmp_path / "data/.humo_original_config.yaml").exists()
    humo.Superposicion(str(tmp_path)).recuperar_si_quedo_a_medias()
    assert {r: (tmp_path / r).read_bytes() for r in humo.ORIGINALES} == antes


def test_no_se_guarda_en_datos_ni_en_main(monkeypatch, capsys):
    monkeypatch.setattr(humo, "cargar_config", lambda: {"humo": {"rama": "datos"}})
    assert humo.ejecutar(["--humo", "--subir-humo"]) == 2
    assert humo.guardar_en_rama({"rutas": {}}, {"rama": "main"}) is False
    assert humo.guardar_en_rama({"rutas": {}}, {"rama": "otra"}) is False


# ------------------------------------------------------------------------------------------------ de extremo a extremo (red simulada)
def _preparar(tmp_path, monkeypatch, fases, humo_extra=None):
    from scraper import config as C, pipeline as P
    tmp = _montar(str(tmp_path))
    for f in ("artistas", "popularidad", "fama_artistas"):        # entradas de la web que en la carga real deja la fase `artistas`
        (tmp_path / "data" / f"{f}.json").write_text("{}", encoding="utf-8")
    (tmp_path / "fase_lenta.py").write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
    cfg = yaml.safe_load(open(tmp_path / "data/config.yaml", encoding="utf-8"))
    cfg["humo"] = {"rama": "datos-humo", "ventana_dias": 14, "max_minutos": 25, "max_segundos_fase": {"default": 120},
                   "fuentes": ["lista", "resenas"], "minimo_fuentes_ok": 2, "minimos": {"candidatos": 1, "discos": 1},
                   "limpiar": ["candidatos", "discos", "descartados", "estado_fuentes"],
                   "config": {"enriquecimiento": {"musicbrainz": False, "bandcamp": {"activo": False}}, "recogida": {"max_discos_musicbrainz": 5}},
                   "fuentes_ajustes": {"lista": {"nombre": "Lista (humo)"}}, **(humo_extra or {})}
    (tmp_path / "data/config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    for m in (C, humo, P):
        monkeypatch.setattr(m, "RAIZ", tmp)
    monkeypatch.setenv("NOVEDADES_RAIZ", tmp)
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([tmp, RAIZ]))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr(P, "FASES", fases)
    return tmp


def test_humo_recorre_las_fases_mide_cada_una_y_restaura_la_configuracion(tmp_path, monkeypatch, capsys):
    fases = [("recoger", "scraper.recoger", []), ("clasificar", "scraper.clasificar", []), ("informe", "scraper.informe", []), ("web", "scraper.web", [])]
    tmp = _preparar(tmp_path, monkeypatch, fases)
    # una salida antigua que debe quitarse al empezar de cero
    os.makedirs(tmp_path / "data", exist_ok=True)
    (tmp_path / "data/discos.json").write_text(json.dumps([{"id": "viejo"}]), encoding="utf-8")
    antes = {r: (tmp_path / r).read_bytes() for r in humo.ORIGINALES}
    from scraper import pipeline as P
    codigo = P.main(["--humo"])
    salida = capsys.readouterr().out
    assert codigo == 0, salida[-3000:]
    res = json.load(open(tmp_path / "data/resumen_humo.json", encoding="utf-8"))
    assert res["ok"] and [f["fase"] for f in res["fases"]] == ["recoger", "clasificar", "informe", "web"]
    assert all(f["estado"] == "ok" for f in res["fases"])
    rec = res["fases"][0]
    assert rec["peticiones"] >= 2 and rec["cache"] >= 2 and rec["pct_cache"] > 0       # las dos páginas salieron de la caché sembrada (red simulada); el resto, robots.txt
    assert {c["nombre"] for c in res["comprobaciones"]} >= {"recoger → candidatos", "clasificar → discos", "web → site/data"}
    discos = json.load(open(tmp_path / "data/discos.json", encoding="utf-8"))
    assert [d["titulo"] for d in discos] == ["Long Gone Daddy"]                         # el «viejo» se quitó y se rehízo
    assert "Fase" in salida and "HUMO TERMINADO SIN FALLOS" in salida
    assert {r: (tmp_path / r).read_bytes() for r in humo.ORIGINALES} == antes           # config y fuentes como antes
    estado = json.load(open(tmp_path / "data/estado_pipeline_humo.json", encoding="utf-8"))
    assert estado["terminada"] and not os.path.exists(tmp_path / "data/estado_pipeline.json")   # no pisa el de la carga real


def test_humo_falla_con_claridad_si_una_fase_falla_pero_sigue_con_las_demas(tmp_path, monkeypatch, capsys):
    fases = [("recoger", "scraper.recoger", []), ("rota", "modulo_que_no_existe_xyz", []), ("clasificar", "scraper.clasificar", [])]
    _preparar(tmp_path, monkeypatch, fases)
    from scraper import pipeline as P
    assert P.main(["--humo"]) == 1
    salida = capsys.readouterr().out
    res = json.load(open(tmp_path / "data/resumen_humo.json", encoding="utf-8"))
    estados = {f["fase"]: f["estado"] for f in res["fases"]}
    assert estados == {"recoger": "ok", "rota": "fallo", "clasificar": "ok"} and not res["ok"]
    assert "la fase rota FALLÓ" in salida and "HUMO FALLIDO" in salida


def test_humo_para_una_fase_que_pasa_de_su_tope(tmp_path, monkeypatch, capsys):
    tmp = _preparar(tmp_path, monkeypatch, [("lenta", "fase_lenta", [])], {"max_segundos_fase": {"default": 2}})
    import time
    from scraper import pipeline as P
    t0 = time.time()
    assert P.main(["--humo"]) == 1
    assert time.time() - t0 < 40
    res = json.load(open(tmp_path / "data/resumen_humo.json", encoding="utf-8"))
    assert res["fases"][0]["estado"] == "tiempo" and any("pasó de su tope" in p for p in res["problemas"])


def test_humo_falla_si_faltan_salidas_minimas(tmp_path, monkeypatch, capsys):
    _preparar(tmp_path, monkeypatch, [("recoger", "scraper.recoger", [])], {"minimos": {"candidatos": 1, "discos": 1}})
    from scraper import pipeline as P
    assert P.main(["--humo"]) == 1                                                       # no hay clasificar: faltan discos y web
    res = json.load(open(tmp_path / "data/resumen_humo.json", encoding="utf-8"))
    assert any("clasificar → discos" in p for p in res["problemas"])


# ------------------------------------------------------------------------------------------------ guarda del código probado (13-dic-2026)
def _git(raiz, *a):
    import subprocess
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=raiz, check=True, capture_output=True, text=True).stdout.strip()


def test_la_guarda_de_codigo_detecta_el_codigo_viejo_y_la_config_sin_humo(tmp_path):
    (tmp_path / "scraper").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "scraper/humo.py").write_text("v1\n")
    (tmp_path / "data/config.yaml").write_text("humo: {rama: datos-humo}\n")
    (tmp_path / "data/fuentes.yaml").write_text("fuentes: []\n")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "a")
    sha = _git(tmp_path, "rev-parse", "HEAD")
    con_humo = {"humo": {"rama": "datos-humo"}}
    assert humo.comprobar_codigo(con_humo, sha, str(tmp_path)) == []                       # el árbol es el del SHA
    assert humo.comprobar_codigo(con_humo, None, str(tmp_path)) == []                      # sin SHA (ejecución local) solo mira la config
    (tmp_path / "scraper/humo.py").write_text("copia vieja\n")                              # el código en disco no es el de la rama
    assert "NO es el de la rama" in humo.comprobar_codigo(con_humo, sha, str(tmp_path))[0]
    assert "falta la sección `humo`" in humo.comprobar_codigo({}, None, str(tmp_path))[0]
    assert "no se pudo comparar" in humo.comprobar_codigo(con_humo, "0" * 40, str(tmp_path))[0]


def test_ejecutar_se_para_antes_de_leer_nada_si_el_codigo_no_es_el_de_la_rama(monkeypatch, capsys):
    monkeypatch.setenv("HUMO_CODIGO_SHA", "0" * 40)
    llamado = []
    monkeypatch.setattr(humo, "Superposicion", lambda *a, **k: llamado.append(1))
    assert humo.ejecutar(["--humo"]) == 2 and not llamado
    out = capsys.readouterr().out
    assert "código 0000000000" in out and "Se para antes de leer nada" in out
    monkeypatch.delenv("HUMO_CODIGO_SHA")
    monkeypatch.setattr(humo, "cargar_config", lambda: {})
    assert humo.ejecutar(["--humo"]) == 2 and "sección humo en la config: NO" in capsys.readouterr().out


def test_sincronizar_con_base_trae_el_codigo_de_esa_rama_y_no_el_de_main(tmp_path):
    """La rama `datos` + `--base=<sha de la rama probada>`: aparece scraper/humo.py (que main aún no tenía) y lo generado no se toca."""
    from scraper import ramas
    r = str(tmp_path)
    _git(r, "init", "-q", "-b", "datos")
    os.makedirs(tmp_path / "scraper")
    os.makedirs(tmp_path / "data")
    (tmp_path / "scraper/pipeline.py").write_text("viejo\n")
    (tmp_path / "data/a.json").write_text("{\"datos\": 1}")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "datos")
    _git(r, "checkout", "-q", "-b", "rama")
    (tmp_path / "scraper/pipeline.py").write_text("con --humo\n")
    (tmp_path / "scraper/humo.py").write_text("humo\n")
    (tmp_path / "data/a.json").write_text("{\"rama\": 1}")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "rama")
    sha = _git(r, "rev-parse", "HEAD")
    _git(r, "checkout", "-q", "datos")
    res = ramas.sincronizar(r, ["data/*.json"], base=sha)
    assert res["ok"] and (tmp_path / "scraper/humo.py").read_text() == "humo\n"
    assert (tmp_path / "scraper/pipeline.py").read_text() == "con --humo\n"
    assert (tmp_path / "data/a.json").read_text() == '{"datos": 1}'
