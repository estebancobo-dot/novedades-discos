"""N9.81-H: la prueba de humo (scraper/humo.py) con red simulada: páginas sembradas en la caché, sin salir a internet."""
import json
import os
import sys

import pytest
import yaml

sys.path.insert(0, os.path.dirname(__file__))
from test_extremo_a_extremo import RAIZ, _montar                                  # noqa: E402

from scraper import candidatos_io, humo                                                          # noqa: E402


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
    assert {"rss", "texto", "wp_rest", "radar_deezer", "radar_listenbrainz", "radar_musicbrainz", "sonda", "titulares"} <= lectores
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
    _preparar(tmp_path, monkeypatch, fases)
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
    discos = candidatos_io.leer(str(tmp_path / "data/discos.json"))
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
    _preparar(tmp_path, monkeypatch, [("lenta", "fase_lenta", [])], {"max_segundos_fase": {"default": 2}})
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


# ------------------------------------------------------------------------------------------------ N9.626: roturas a propósito que ninguna prueba cazaba (23-dic)
import datetime as dt  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from types import SimpleNamespace  # noqa: E402


def test_ajustes_y_fuentes_de_humo():
    cfg = {"a": 1, "b": {"c": 2}, "humo": {"config": {"b": {"c": 3, "d": [4]}}}}
    assert humo.aplicar_a_config(cfg) == {"a": 1, "b": {"c": 3, "d": [4]}, "humo": cfg["humo"]} and humo.aplicar_a_config({"a": 1}) == {"a": 1}
    datos = {"macros": 1, "fuentes": [{"id": "x", "n": 1}, {"id": "y"}, {"id": "z", "activa": False}]}
    assert humo.aplicar_a_fuentes(datos, {"fuentes_ajustes": {"x": {"n": 2, "m": 3}}}) == {"macros": 1, "fuentes": [{"id": "x", "n": 2, "m": 3}, {"id": "y"}, {"id": "z", "activa": False}]}
    assert datos["fuentes"][0] == {"id": "x", "n": 1} and humo.aplicar_a_fuentes({}, {}) == {"fuentes": []}
    with pytest.raises(ValueError, match="fuentes que no existen: p, q$"):
        humo.aplicar_a_fuentes(datos, {"fuentes_ajustes": {"q": {}, "x": {}, "p": {}}})
    assert humo.validar_fuentes(datos, {"fuentes": ["y", "x"]}) == ["y", "x"]
    for pedidas, error in ((["y", "z", "w"], "inexistentes o desactivadas: z, w$"), ([], "vacío"), (None, "vacío")):
        with pytest.raises(ValueError, match=error):
            humo.validar_fuentes(datos, {"fuentes": pedidas})
    assert humo.ventana(dt.date(2026, 3, 5), 14) == "2026-02-19:2026-03-05"


def test_contadores_y_ritmo_de_una_fase():
    assert humo.resumir_metricas(None) == {"peticiones": 0, "red": 0, "cache": 0, "errores": 0, "pct_cache": None, "hosts": {}}
    vol = {"hosts": {"b": {"red": 2, "cache": 1, "errores": 1}, "a": {"red": 1, "404_cache": 2, "304": 3, "errores": 4}, "c": {"cache": 1}}}
    assert humo.resumir_metricas(vol) == {"peticiones": 10, "red": 3, "cache": 4, "errores": 5, "pct_cache": 40.0, "hosts": {"a": 1, "b": 2}}
    r = lambda n, seg, host="api.bandcamp.com", iv={"bandcamp.com": 4, "com": 100}, **k: humo.avisos_de_ritmo({host: n}, seg, iv, 2.0, **k)
    assert r(11, 37) == ["api.bandcamp.com: 11 peticiones en 37 s con intervalo de 4.0 s (hacen falta ≥ 38 s)"] and r(11, 37.2) == []
    assert r(1, 0) == [] and r(2, 0) != [] and r(11, 37, "mibandcamp.com", {"bandcamp.com": 4}) == [] and r(11, 5, "otra.org") == ["otra.org: 11 peticiones en 5 s con intervalo de 2.0 s (hacen falta ≥ 19 s)"]
    assert r(11, 0, "bandcamp.com") != [] and r(11, 36.9, tolerancia=1.5) == []


RES = {"ok": False, "segundos": 90, "max_minutos": 25, "fases": [{"fase": "recoger", "estado": "ok", "segundos": 61.4, "peticiones": 7, "pct_cache": 42.9, "errores": 2}, {"fase": "web", "estado": "raro", "segundos": 0}],
       "comprobaciones": [{"nombre": "c1", "ok": True, "detalle": "bien"}, {"nombre": "c2", "ok": False, "detalle": "mal"}], "problemas": ["p1"], "avisos": ["a1"]}


def test_resumen_en_tabla_y_en_markdown():
    assert humo.tabla(RES["fases"]) == """Fase              Estado        Tiempo  Peticiones  % caché  Errores
--------------------------------------------------------------------
recoger           ok              61 s           7     43 %        2
web               raro             0 s           0        —        0"""
    assert humo.markdown(RES) == """### Prueba de humo: 🔴 HA FALLADO · 1.5 min (máximo 25)

| Fase | Estado | Tiempo | Peticiones | % caché | Errores |
|---|---|---:|---:|---:|---:|
| recoger | 🟢 ok | 61 s | 7 | 43 % | 2 |
| web | ⚪ raro | 0 s | 0 | — | 0 |

| Comprobación de salida | Resultado |
|---|---|
| c1 | 🟢 bien |
| c2 | 🔴 mal |

- 🔴 p1

- 🟡 a1
"""
    bien = humo.markdown({"ok": True, "segundos": 60, "max_minutos": 1, "fases": [{"fase": "a", "estado": e, "segundos": 1} for e in ("fallo", "tiempo", "parcial")]})
    assert "🟢 TODO BIEN · 1.0 min" in bien and "| a | 🔴 fallo |" in bien and "| a | 🔴 tiempo |" in bien and "| a | 🟠 parcial |" in bien and "Comprobación" not in bien


def _en(tmp_path, monkeypatch):
    monkeypatch.setattr(humo, "RAIZ", str(tmp_path))
    monkeypatch.setattr(humo, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()


def test_se_quitan_las_salidas_anteriores_y_nada_mas(tmp_path, monkeypatch):
    _en(tmp_path, monkeypatch)
    cerrados = []
    monkeypatch.setattr(humo.almacen, "cerrar_todos", lambda: cerrados.append(1))
    for f in ("a.db", "a.db-wal", "a.db-shm", "discos.json", "candidatos.json", "otra.json"):
        (tmp_path / "data" / f).write_text("x")
    (tmp_path / "data/candidatos").mkdir()
    (tmp_path / "data/candidatos/2026-01.jsonl.gz").write_text("x")
    cfg = {"rutas": {"almacen_datos": "data/a.db", "candidatos": "data/candidatos.json", "discos": "data/discos.json", "falta": "data/falta.json", "otra": "data/otra.json"}}
    claves = ["almacen_datos", "sin_ruta", "falta", "candidatos", "discos"]
    assert humo.limpiar_salidas(cfg, claves) == ["data/a.db", "data/candidatos", "data/candidatos.json", "data/discos.json"]
    assert os.listdir(tmp_path / "data") == ["otra.json"] and cerrados == [1] and humo.limpiar_salidas(cfg, claves) == [] and humo.limpiar_salidas({}, claves) == [] and cerrados == [1]


def test_que_salidas_dan_la_arquitectura_por_buena(tmp_path, monkeypatch):
    _en(tmp_path, monkeypatch)
    datos = {}
    monkeypatch.setattr(humo.datos_io, "existe", lambda c, t: t in datos)
    monkeypatch.setattr(humo.datos_io, "leer", lambda c, t, d=None: datos[t])
    cfg = {"rutas": {"discos": "data/discos.json", "estado_fuentes": "data/estado.json"}}
    f = lambda h=None, pedidas=("a", "b"), fases=None: [(c["nombre"], c["ok"], c["detalle"]) for c in humo.comprobar_salidas(cfg, h or {}, list(pedidas), fases)]
    assert f() == [("recoger → candidatos", False, "0 candidatos (mínimo 1)"), ("clasificar → discos", False, "sin fichero discos (mínimo 1)"),
                   ("fuentes de humo en «ok»", False, "0 de 2 (mínimo 2); no ok: a: sin leer, b: sin leer"), ("web → site/data", False, "0 ficheros"), ("validar → data/validacion.json", False, "falta")]
    datos.update(candidato=[1, 2], disco=[1, 2, 3])
    (tmp_path / "data/estado.json").write_text(json.dumps({"fuentes": {"a": {"estado": "ok"}, "b": {"estado": "error"}}}))
    (tmp_path / "site/data/x").mkdir(parents=True)
    for n in ("site/data/1", "site/data/x/2", "data/validacion.json"):
        (tmp_path / n).write_text("x")
    r = f({"minimos": {"candidatos": 2, "discos": 4}, "minimo_fuentes_ok": 1})
    assert r == [("recoger → candidatos", True, "2 candidatos (mínimo 2)"), ("clasificar → discos", False, "3 discos (mínimo 4)"),
                 ("fuentes de humo en «ok»", True, "1 de 2 (mínimo 1); no ok: b: error"), ("web → site/data", True, "2 ficheros"), ("validar → data/validacion.json", True, "escrito en esta ejecución")]
    assert f(pedidas=("a",))[2] == ("fuentes de humo en «ok»", True, "1 de 1 (mínimo 1)") and len(f(fases={"recoger"})) == 3 and [c[0][:3] for c in f(fases={"web", "validar"})[3:]] == ["web", "val"]
    os.utime(tmp_path / "data/validacion.json", (0, time.time() - 6 * 3600 - 5))
    assert f()[-1][1] is False                                                               # la de otra ejecución no vale
    del datos["disco"]
    for contenido, n in (('[1, 2]', "2 discos"), ('{"discos": [1]}', "1 discos"), ('{"discos": 1}', "sin fichero discos"), ("{roto", "sin fichero discos")):
        (tmp_path / "data/discos.json").write_text(contenido)
        assert f()[1][2] == f"{n} (mínimo 1)"


def test_se_guarda_solo_en_la_rama_de_humo_y_sin_las_caches(tmp_path, monkeypatch, capsys):
    from scraper import pipeline
    _en(tmp_path, monkeypatch)
    monkeypatch.setattr(pipeline, "rutas_fuera_de_git", lambda c: ["data/cache/http"])
    ordenes, codigos = [], {}

    def run(argv, cwd, check=False):
        assert cwd == str(tmp_path) and argv[0] == "git"
        ordenes.append((" ".join(argv[1:]), check))
        return SimpleNamespace(returncode=codigos.get(argv[1], 0))
    monkeypatch.setattr(humo.subprocess, "run", run)
    codigos["diff"] = 1
    assert humo.guardar_en_rama({}, {"rama": "datos-humo-2"}) is True and "Guardado en la rama datos-humo-2" in capsys.readouterr().out
    assert ordenes[:4] == [("checkout -q -B datos-humo-2", True), ("add -A -f -- data :(exclude)data/cache/http", False),
                           ("rm -r --cached -q --ignore-unmatch -- data/cache/http", False), ("diff --cached --quiet", False)]
    assert ordenes[4][0].startswith("commit -q -m Prueba de humo 20") and ordenes[5] == ("push -q -f origin HEAD:refs/heads/datos-humo-2", False) and len(ordenes) == 6
    codigos.update(diff=0, push=1)
    ordenes.clear()
    assert humo.guardar_en_rama({}, {"git_rutas": ["data", "falta"]}) is False and "!! No se pudo subir a la rama datos-humo\n" in capsys.readouterr().out
    assert [o.split()[0] for o, _ in ordenes] == ["checkout", "add", "rm", "diff", "push"]          # sin cambios no hay commit


@pytest.fixture
def correr(tmp_path, monkeypatch):
    """Ejecuta el modo humo con fases de mentira: `respuestas` es {fase: (código, contadores o None)}; devuelve (código, resumen guardado, órdenes lanzadas)."""
    from scraper import pipeline as P
    _en(tmp_path, monkeypatch)
    for v in ("HUMO_CODIGO_SHA", "GITHUB_STEP_SUMMARY", "NOVEDADES_METRICAS_FASE", "DISCOGS_TOKEN"):
        monkeypatch.delenv(v, raising=False)
    salidas = [{"nombre": "todo", "ok": True, "detalle": "d"}]
    monkeypatch.setattr(humo, "comprobar_salidas", lambda config, h, pedidas, fases: [{**s, "vio": [pedidas, sorted(fases)]} for s in salidas])
    subidas = []
    monkeypatch.setattr(humo, "guardar_en_rama", lambda c, h: subidas.append(h["fuentes"]))

    def f(respuestas, args=(), h=None, cfg=None, lenta=None):
        cfg = {"rutas": {}, "humo": {"fuentes": ["a", "b"], "ventana_dias": 7, **(h or {})}, **(cfg or {})}
        (tmp_path / "data/fuentes.yaml").write_text("fuentes: [{id: a}, {id: b}]")
        (tmp_path / "data/config.yaml").write_text(json.dumps(cfg))
        monkeypatch.setattr(humo, "cargar_config", lambda: json.loads((tmp_path / "data/config.yaml").read_text()) if (tmp_path / "data/config.yaml").read_text()[0] == "{" else yaml.safe_load(
            (tmp_path / "data/config.yaml").read_text()))
        monkeypatch.setattr(P, "FASES", [(n, f"scraper.{n}", ["--x"] if n == "web" else []) for n in respuestas])
        ordenes = []

        def _correr(argv, espera):
            codigo, vol = respuestas[argv[4].split(".")[1]]
            ordenes.append((argv, espera))
            assert not os.path.exists(os.environ["NOVEDADES_METRICAS_FASE"])
            if vol is not None:
                with open(os.environ["NOVEDADES_METRICAS_FASE"], "w") as g:
                    json.dump({"hosts": vol}, g)
            if lenta:
                lenta()
            return codigo
        monkeypatch.setattr(P, "_correr", _correr)
        codigo = humo.ejecutar(["--humo", *args])
        assert "NOVEDADES_METRICAS_FASE" not in os.environ
        res = tmp_path / "data/resumen_humo.json"
        return codigo, json.loads(res.read_text()) if res.exists() else None, ordenes
    f.salidas, f.subidas, f.carpeta = salidas, subidas, tmp_path
    return f


def test_la_prueba_rapida_mide_cada_fase_y_acaba_bien(correr, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(correr.carpeta / "resumen.md"))
    codigo, res, ordenes = correr({"recoger": (0, {"w": {"red": 1, "cache": 3, "errores": 2}}), "web": (0, {})}, cfg={"persistencia": {"punto_control": {"espera_parada_seg": 5}}})
    hoy = dt.date.today()
    assert codigo == 0 and correr.subidas == []
    assert ordenes == [([sys.executable, "-u", "-m", "scraper.punto_control", "scraper.recoger", f"--fechas={hoy - dt.timedelta(days=7)}:{hoy}", "--solo=a,b"], 5.0),
                       ([sys.executable, "-u", "-m", "scraper.punto_control", "scraper.web", "--x"], 5.0)]
    f1, f2 = res["fases"]
    assert {**f1, "segundos": 0} == {"fase": "recoger", "estado": "ok", "codigo": 0, "segundos": 0, "peticiones": 4, "red": 1, "cache": 3, "errores": 2, "pct_cache": 75.0, "red_por_web": {"w": 1}}
    assert (f2["fase"], f2["peticiones"], f2["pct_cache"]) == ("web", 0, None)
    assert (res["modo"], res["ok"], res["max_minutos"], res["codigo_sha"], res["problemas"], res["avisos"]) == ("humo", True, 25, None, [], []) and res["inicio"] <= res["fin"]
    assert res["comprobaciones"][0]["vio"] == [["a", "b"], ["recoger", "web"]]
    estado = json.loads((correr.carpeta / "data/estado_pipeline_humo.json").read_text())
    assert estado["humo"] is estado["terminada"] is True and estado["fin"] == res["fin"] and estado["modo"] == "humo"
    assert {k: (v["estado"], v["codigo"]) for k, v in estado["fases"].items()} == {"recoger": ("hecha", 0), "web": ("hecha", 0)}
    salida = capsys.readouterr().out
    assert "== recoger: ok · 0 s · 4 peticiones (1 de red) · caché 75.0 % · errores 2" in salida and "== web: ok · 0 s · 0 peticiones (0 de red) · caché — · errores 0" in salida
    assert "  OK  todo: d" in salida and "== HUMO TERMINADO SIN FALLOS en 0.0 min" in salida and "fuentes a, b · salidas anteriores quitadas: 0 · rama de datos: datos-humo" in salida
    assert "· tope 240 s" in salida and (correr.carpeta / "resumen.md").read_text() == humo.markdown(res)
    assert sorted(os.listdir(correr.carpeta / "data")) == ["config.yaml", "estado_pipeline_humo.json", "fuentes.yaml", "resumen_humo.json"]          # la configuración queda como estaba


def test_la_prueba_rapida_dice_todo_lo_que_falla(correr, capsys):
    correr.salidas.append({"nombre": "web", "ok": False, "detalle": "0 ficheros"})
    codigo, res, ordenes = correr({"recoger": (3, None), "informe": (75, {}), "web": (0, {"api.discogs.com": {"red": 100}})}, args=["--subir-humo"], h={"max_minutos": -1})
    assert codigo == 1 and len(ordenes) == 3 and [f["estado"] for f in res["fases"]] == ["fallo", "parcial", "ok"] and not res["ok"]
    assert res["problemas"][:3] == ["la fase recoger FALLÓ (código 3)", "la fase informe terminó PARCIAL (código 75)", "salida insuficiente · web: 0 ficheros"]
    assert res["problemas"][3].startswith("tardó 0.0 min (máximo -1)") and len(res["problemas"]) == 4
    assert res["avisos"] == ["recoger: no dejó contadores de peticiones (no usa la capa HTTP o terminó sin vaciarlos)",
                             "web: ritmo sospechoso · api.discogs.com: 100 peticiones en 0 s con intervalo de 2.0 s (hacen falta ≥ 189 s)"]
    estado = json.loads((correr.carpeta / "data/estado_pipeline_humo.json").read_text())
    assert [v["estado"] for v in estado["fases"].values()] == ["fallida", "fallida", "hecha"] and estado["terminada"] is False and correr.subidas == [["a", "b"]]
    salida = capsys.readouterr().out
    assert "  MAL web: 0 ficheros" in salida and "  !! la fase recoger FALLÓ (código 3)" in salida and "  aviso: recoger: no dejó" in salida and "== HUMO FALLIDO en" in salida


def test_una_fase_que_pasa_de_su_tope_recibe_la_senal_de_parar(correr, monkeypatch):
    from scraper import pipeline as P
    senales = []
    monkeypatch.setattr(P, "_hijo", SimpleNamespace(poll=lambda: None, send_signal=senales.append))
    codigo, res, _ = correr({"web": (75, {})}, h={"max_segundos_fase": {"default": 9, "web": 0.02}}, lenta=lambda: time.sleep(0.15))
    assert codigo == 1 and senales == [15] and res["fases"][0]["estado"] == "tiempo" and res["problemas"] == ["la fase web pasó de su tope de 0 s y se paró"]


def test_si_se_acaba_el_tiempo_del_trabajo_no_empieza_mas_fases(correr):
    from scraper import pipeline as P
    codigo, res, ordenes = correr({"recoger": (0, {}), "web": (0, {})}, lenta=P._PARANDO.set)
    assert codigo == 1 and len(ordenes) == 1 and res["problemas"] == ["la ejecución recibió TERM (tiempo del trabajo agotado) antes de acabar todas las fases"]


def test_el_ritmo_se_mide_con_el_intervalo_que_de_verdad_se_usa(correr, monkeypatch):
    cfg = {"peticiones": {"intervalos": {"api.discogs.com": 2.5}, "intervalo_por_defecto": 1}, "enriquecimiento": {"etiquetas_extra": {"discogs": {"intervalo_con_token": 1.1, "variable_token": "MI_CLAVE"}}}}
    aviso = lambda host="api.discogs.com": correr({"web": (0, {host: {"red": 11}})}, cfg=cfg)[1]["avisos"][0].split("intervalo de ")[1]
    assert aviso() == "2.5 s (hacen falta ≥ 24 s)" and aviso("otra.org") == "1.0 s (hacen falta ≥ 10 s)"
    monkeypatch.setenv("MI_CLAVE", "x")
    assert aviso() == "1.1 s (hacen falta ≥ 10 s)"


def test_una_configuracion_de_humo_mala_no_lanza_nada(correr, capsys):
    codigo, res, ordenes = correr({"web": (0, {})}, h={"fuentes": ["zz"]})
    assert (codigo, res, ordenes) == (2, None, []) and "!! humo.fuentes menciona fuentes inexistentes o desactivadas: zz" in capsys.readouterr().out
    assert correr({"web": (0, {})}, args=["--subir-humo"], h={"rama": "otra"})[0] == 2 and "humo.rama='otra' no vale" in capsys.readouterr().out
    assert correr({"web": (0, {})}, h={"rama": "otra"})[0] == 0                                  # sin subir nada, la rama da igual
