"""Estado del proyecto que se enseña al usuario."""


def test_estado_del_proyecto_suma_lo_que_falta():
    from scraper.estado import texto_estado
    val = {"fecha": "2026-12-05", "totales": {"ok": 9, "fallo": 1},
           "requisitos": {"A": {"estado": "ok"}, "B": {"estado": "fallo"}, "C": {"estado": "ok"}},
           "peticiones": {"total": 4, "cumplida": 2, "rechazada": 1, "pendiente": 1,
                          "lista": [{"id": "Q1", "mensaje": 3, "pide": "algo", "estado": "pendiente", "faltan": ["B"]}]},
           "fases": {"W1": {"ok": 2, "total": 2}, "W10": {"ok": 1, "total": 1}}}
    val["requisitos"]["B"].update(texto="algo roto", rojo_seguidas=3)
    plan = [{"bloque": "1. Fotos", "orden": 1, "estado": "en_curso"}, {"bloque": "1. Fotos", "orden": 2, "estado": "pendiente"},
            {"bloque": "2. Datos", "orden": 3, "estado": "pendiente"}]
    en_marcha = {"modo": "completa", "inicio": "2026-12-05T07:29", "terminada": False,
                 "fases": {"recoger": {"estado": "hecha"}, "web": {"estado": "en_curso"}}}
    t = texto_estado(val, en_marcha, plan, ["recoger", "web", "validar"], "ahora")
    assert "**90 %**" in t and "2 de 3 cumplidas" in t and "fase **web** (2 de 3)" in t and "Faltan: validar" in t
    assert "**3 tareas abiertas**" in t and "| 1. Fotos | 1 | 1 |" in t and "| 2. Datos | 1 | 0 |" in t and "días" not in t and "Q1 (mensaje 3)" in t      # N9.493
    assert "B: algo roto — **sin tarea que lo arregle** (lleva 3 validaciones" in t
    assert "W1 2/2 · W10 1/1" in t
    t2 = texto_estado(val, {**en_marcha, "terminada": True, "fin": "2026-12-05T09:00"}, plan, ["recoger"], "ahora")
    assert "- Nada." in t2


# N9.626: roturas a propósito que ninguna prueba cazaba (23-dic) ------------------------------------------------------------------
def test_ritmo_de_los_ultimos_minutos():
    from scraper.estado import ritmo_reciente as r
    assert r([]) is None and r([[0, 0]]) is None and r([[0, 5], [10, 5]]) is None and r([[10, 1], [10, 5]]) is None and r([[0, 5], [10, 4]]) is None
    assert r([[0, 0], [100, 50]]) == 0.5
    assert r([[0, 0], [1000, 10], [2200, 1210], [2300, 1250]]) == 0.4          # lo de hace más de 20 minutos no cuenta: 40 en 100 s
    assert r([[0, 0], [1000, 10], [2200, 1210]]) == 1.0                         # justo 20 minutos: sí cuenta
    assert r([[0, 0], [50, 10], [5000, 505]]) == 0.1                            # solo hay una reciente: se usa la anterior
    assert r([[0, 0], [90, 0], [100, 50]], ventana_seg=10) == 5.0


def test_estimado_y_desviacion():
    from scraper.estado import desviacion_pct, estimado_inicial
    ej = [{"fases": {"web": {"estado": "hecha", "segundos": 10}}}, {"fases": {"web": {"estado": "hecha", "segundos": 20}}}, {"fases": {"web": {"estado": "fallida", "segundos": 99}}},
          {"fases": {"web": {"estado": "hecha", "segundos": 0}}}, {}]
    assert estimado_inicial(ej, "web") == 20.0 and estimado_inicial(ej, "otra") is None and estimado_inicial(None, "web") is None
    assert desviacion_pct(80, 100) == 25.0 and desviacion_pct(300, 200) == -33.3 and desviacion_pct(0, 5) is None and desviacion_pct(5, None) is None and desviacion_pct(5, 0) == -100.0


def test_tabla_de_tiempos_por_fase():
    from scraper.estado import cache_de_fase, resumen_fases_md
    s = {"a": {"red": 1, "cache": 2, "304": 3, "404_cache": 4}, "b": {"red": 9}}
    assert cache_de_fase({"servicios": s}) == "9 / 10 (47 % guardadas)" and cache_de_fase({}) == "—" and cache_de_fase({"servicios": {"a": {}}}) == "0 / 0 (0 % guardadas)"
    fases = {"web": {"estado": "hecha", "segundos": 60, "unidades": {"hechas": 5, "total": 9, "muestras": [[0, 0], [100, 50]]}, "estimado_seg": 50, "desviacion_pct": 20.0, "servicios": s}, "validar": {}}
    assert resumen_fases_md({"fases": fases}) == """### Tiempo medido por fase

| Fase | Estado | Segundos | Unidades | Min por 1.000 | Estimado | Desvío | Guardadas / pedidas |
|---|---|---:|---:|---:|---:|---:|---:|
| web | hecha | 60 | 5/9 | 33.3 | 50 | +20 % | 9 / 10 (47 % guardadas) |
| validar | — | — | —/— | — | — | — | — |
"""


def test_las_tareas_salen_por_bloques_en_su_orden():
    from scraper.estado import lineas_tareas
    t = lambda o, b, e="pendiente": {"orden": o, "bloque": b, "estado": e}
    assert lineas_tareas([]) == ["No queda ninguna tarea abierta."]
    L = lineas_tareas([t(3, "B"), t(1, "Z", "en_curso"), t(2, "B", "en_curso"), t(4, "B")])
    assert L[0].startswith("**4 tareas abiertas**") and L[1:] == ["", "| Bloque | Sin empezar | A medias |", "|---|---:|---:|", "| Z | 0 | 1 |", "| B | 2 | 1 |"]


def _texto(*a, **k):
    from scraper.estado import texto_estado
    return texto_estado(*a, **k)


def test_el_estado_entero_sin_ningun_dato(monkeypatch):
    from scraper import artistas_metricas
    monkeypatch.setattr(artistas_metricas, "lineas_fuentes", lambda f: [f"fuentes: {f}"])
    assert _texto({}, None, [], [], "hoy") == """# Estado del proyecto

Escrito solo el hoy (proceso y validación: `python -m scraper.estado`). Última validación: —.

## Cuánto está hecho

- **Requisitos**: 0 de 1 en verde (**0 %**) · \n- **Tus peticiones del chat**: 0 de 0 cumplidas (**0 %**); 0 pendientes, 0 sin nada que las compruebe y 0 rechazada por una regla tuya
- **Fases de la web**: \n
## En marcha

- Nada. Último proceso de datos terminado el — UTC. El siguiente se lanza a mano (cada día se retoma solo lo que quede a medias).

## Qué falta para terminar

No queda ninguna tarea abierta.

## Qué está mal ahora mismo

- Nada en rojo.

## Fuentes de artistas

Qué aporta cada una y cuánto acierta (🟡 = `aviso_aportacion`: no aporta o casi nunca acierta).

fuentes: None

## Tus peticiones pendientes

- Ninguna.
"""


def test_el_estado_entero_con_un_proceso_en_marcha(monkeypatch):
    from scraper import artistas_metricas
    monkeypatch.setattr(artistas_metricas, "lineas_fuentes", lambda f: [f"fuentes: {f}"])
    val = {"fecha": "2026-12-23", "totales": {"fallo": 1, "ok": 6, "sin_datos": 1, "raro": 0},
           "requisitos": {"A": {"estado": "ok"}, "B": {"estado": "fallo", "texto": "roto", "tarea": "N1", "rojo_seguidas": 1}, "C": {"estado": "fallo", "rojo_seguidas": 2}},
           "peticiones": {"total": 5, "rechazada": 1, "cumplida": 3, "pendiente": 1, "sin_comprobar": 2, "lista": [{"id": "Q1", "pide": "algo", "estado": "pendiente"}, {"id": "Q2", "estado": "cumplida"}]},
           "fases": {"W10": {"ok": 1, "total": 2}, "W2": {"ok": 2, "total": 2}}}
    pipe = {"modo": "completa", "inicio": "2026-12-23T07:29:11", "fases": {"a": {"estado": "hecha"}, "b": {"estado": "fallida"}, "c": {"estado": "en_curso"}}}
    larga = "palabra " * 30
    cuentas = {"hechas": 9, "con_prueba": 7, "aceptadas": 1, "por_revisar": 3, "cerradas": 11, "esperan": [{"id": "N3", "publicada": "2026-12-20", "que": larga}],
               "sin_preguntar": [{"id": "N4", "que": "corta", "motivo": larga}]}
    t = _texto(val, pipe, [], ["a", "b", "c", "d"], "hoy", {"x": 1}, cuentas, (["f1", "f2"], 40))
    trozo = lambda desde, hasta: t[t.index(desde):t.index(hasta)]
    assert "> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados hasta que termine.\n" in t
    assert trozo("- **Requisitos", "## En marcha") == """- **Requisitos**: 6 de 8 en verde (**75 %**) · 🔴 fallo 1 · ⚪ sin datos 1 ·  raro 0
- **Tus peticiones del chat**: 3 de 4 cumplidas (**75 %**); 1 pendientes, 2 sin nada que las compruebe y 1 rechazada por una regla tuya
- **Fases de la web**: W2 2/2 · W10 1/2
- **Tareas cerradas**: 9 hechas · 7 citan una prueba (que esa prueba sea buena está por medir) · **1 aceptadas por ti**

## Publicado, a la espera de que digas si vale

- N3 (en la web desde el 2026-12-20): """ + ("palabra " * 20).strip() + """…

## Fase siguiente: revisarlo todo, uno a uno

- 3 de las 11 tareas cerradas, por volver a comprobar (`data/tareas_cerradas.yaml`).
- 2 de los 40 ficheros han cambiado desde que se leyeron enteros (la lista: `python -m scraper.repaso`).

"""
    assert trozo("## En marcha", "## Qué falta") == """## En marcha

- Proceso de datos (completa), empezado el 2026-12-23 07:29 UTC: fase **c** (2 de 4). Faltan: b, d.
- 🔴 Fase fallida: b (al relanzar sigue desde ahí).

"""
    assert trozo("- 🔴 B:", "## Fuentes") == "- 🔴 B: roto — lo arregla N1\n- 🔴 C:  — **sin tarea que lo arregle** (lleva 2 validaciones seguidas en rojo)\n\n"
    assert "\nfuentes: {'x': 1}\n" in t and "- Q1 (mensaje —): algo — falta \n" in t and "Q2" not in t
    assert t.endswith("## Lo que Claude descartó sin preguntarte\n\n1 tareas. Si alguna te interesa, dilo y se reabre.\n\n- N4: corta — *" + ("palabra " * 20).strip() + "…*\n")
    assert "- Nada.\n" in _texto({}, None, [], [], "hoy", cuentas={**cuentas, "esperan": []}) and "cerradas, por volver" not in _texto({}, None, [], [], "hoy", repaso=([], 3))
    fin = _texto({}, {"terminada": True, "fin": "2026-12-05T09:00:59"}, [], [], "hoy")
    assert "terminado el 2026-12-05 09:00 UTC" in fin and "Hay un proceso en marcha" not in fin
    parado = _texto({}, {**pipe, "fases": {}}, [], [], "hoy")
    assert "fase **—** (0 de 0). Faltan: nada." in parado


def test_se_escribe_con_los_datos_de_disco_y_un_fallo_no_para_el_proceso(tmp_path, monkeypatch, capsys):
    import json
    from scraper import artistas_metricas, estado, repaso, tareas
    monkeypatch.setattr(estado, "ruta", lambda r: str(tmp_path / r))
    monkeypatch.setattr(repaso, "cambiados", lambda: (["x"], 7))
    monkeypatch.setattr(tareas, "cargar", lambda: ["todas"])
    monkeypatch.setattr(tareas, "abiertas", lambda t: ["abiertas", t])
    monkeypatch.setattr(tareas, "cuentas", lambda t: ["cuentas", t])
    monkeypatch.setattr(artistas_metricas, "cargar_aportacion", lambda leer, rutas: (leer("data/nada.json", "defecto"), leer("data/validacion.json"), rutas))
    vistos = []
    monkeypatch.setattr(estado, "texto_estado", lambda *a: vistos.append(a) or "TEXTO ñ")
    estado.escribir_sin_fallar()
    assert "(docs/estado.md no se pudo escribir:" in capsys.readouterr().out          # no hay carpeta docs
    (tmp_path / "docs").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "data/validacion.json").write_text(json.dumps({"fecha": "f"}))
    (tmp_path / "data/estado_pipeline.json").write_text(json.dumps({"modo": "m"}))
    (tmp_path / "data/config.yaml").write_text("rutas: {a: b}")
    (tmp_path / "data/respuestas.yaml").write_text("sin_jerga: {en_claro: {json: datos}}")
    assert estado.escribir() == "TEXTO ñ" and (tmp_path / "docs/estado.md").read_text(encoding="utf-8") == "TEXTO ñ"
    val, pipe, abiertas, fases, ahora, fuentes, cuentas, cambiados = vistos[-1]
    assert (val, pipe, abiertas, cuentas, cambiados) == ({"fecha": "f"}, {"modo": "m"}, ["abiertas", ["todas"]], ["cuentas", ["todas"]], (["x"], 7))
    assert "recoger" in fases and ahora.endswith(" UTC") and len(ahora) == 20 and fuentes == ("defecto", {"fecha": "f"}, {"a": "b"})
    (tmp_path / "data/config.yaml").write_text("rutas: {a: b")
    estado.escribir()
    assert vistos[-1][5] is None and vistos[0][:2] == ({}, None)
    estado.escribir_sin_fallar()
    assert capsys.readouterr().out == ""


def test_los_titulos_de_tareas_se_citan_sin_palabras_tecnicas():
    """M5 llevaba cuatro validaciones en rojo: docs/estado.md copia títulos de tareas con «workflow», «json»…"""
    import re

    import yaml

    from scraper import estado
    r = yaml.safe_load(open("data/respuestas.yaml", encoding="utf-8"))["sin_jerga"]
    assert set(r["prohibidas"]) == set(r["en_claro"])
    t = estado.en_claro("- N1: Workflow y JSON (`data/tareas.yaml`), subworkflows\n- Q001: quiero un workflow", r["en_claro"]).split("\n")
    assert t[1] == "- Q001: quiero un workflow" and "`data/tareas`" in t[0] and "subworkflows" in t[0]
    assert not [w for w in r["prohibidas"] if re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", t[0].lower())]
