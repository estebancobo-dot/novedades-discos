"""Validación automática: cada requisito tiene comprobaciones que existen, y el motor corre sobre los datos."""
import json

import yaml

from scraper import validar
from tests.conftest import RAIZ


def test_cada_comprobacion_nombrada_existe():
    reqs = yaml.safe_load(open(f"{RAIZ}/data/requisitos.yaml", encoding="utf-8"))["requisitos"]
    assert len(reqs) >= 140 and len({r["id"] for r in reqs}) == len(reqs)
    faltan = [(r["id"], n) for r in reqs for n in r["comprobaciones"]
              if not n.startswith(("web:", "prueba:")) and n not in validar.COMPROBACIONES]
    assert not faltan, faltan


def test_el_motor_da_estado_a_todos_los_requisitos():
    salida, _ = validar.ejecutar()
    assert set(salida["requisitos"]) and all(v["estado"] in validar.ORDEN for v in salida["requisitos"].values())
    assert sum(salida["totales"].values()) == len(salida["requisitos"])
    assert all("estado" in r for r in salida["comprobaciones"].values())


def test_una_comprobacion_rota_no_tumba_las_demas(monkeypatch):
    monkeypatch.setitem(validar.COMPROBACIONES, "rota", lambda c: 1 / 0)
    salida, _ = validar.ejecutar()
    assert salida["comprobaciones"]["rota"]["estado"] == "fallo" and "ZeroDivisionError" in salida["comprobaciones"]["rota"]["detalle"]
    assert salida["comprobaciones"]["taxonomia_valida"]["estado"] in validar.ORDEN


def test_clave_de_referencias_iguala_grafias():
    from scraper.referencias import clave
    assert clave("THE ROLLING STONES") == clave("the-rolling-stones")
    assert clave("o\\i") == clave("oi") and clave("Echo & the Bunnymen") == clave("echo-the-bunnymen")
    assert clave("Trentemøller") != ""


def test_descubrimiento_cuenta_perdidos_frente_a_la_referencia(en_validar, tmp_path):
    ref = {"referencias": {"m": {"nombre": "M", "estado": "ok", "items":
           [{"artista": "a", "titulo": "t", "resultado": "en_web"}] * 9 + [{"artista": "b", "titulo": "u", "resultado": "perdido", "generos": ["folk"]}]}}}
    real = validar._leer
    en_validar("_leer", lambda rel, d=None: ref if rel == "data/referencias.json" else real(rel, d))
    c = validar.Contexto()
    r = validar.descubrimiento_referencias(c)
    assert r["estado"] == "ok" and "perdidos 1 (10.0 %)" in r["detalle"] and r["ejemplos"][0].startswith("perdido: b")
    ref["referencias"]["m"]["items"] += [{"artista": "c", "titulo": "v", "resultado": "perdido"}]
    assert validar.descubrimiento_referencias(c)["estado"] == "fallo"


def test_puerta_de_publicacion():
    """La puerta abre solo si todas las fases cumplen, salvo los requisitos aceptados como pendientes."""
    salida = {"fases": {"W1": {"faltan": []}, "W7": {"faltan": ["F8"]}, "W9": {"faltan": ["X3"]}}}
    cfg = {"fases": ["W1", "W7"], "aceptados": ["F8"]}
    ok, lineas = validar.puerta(salida, cfg)
    assert ok and lineas[-1].startswith("PUERTA: abierta")
    ok, lineas = validar.puerta(salida, {"fases": ["W1", "W7", "W9"], "aceptados": ["F8"]})
    assert not ok and any("X3" in l for l in lineas)
    ok, _ = validar.puerta(salida, {"fases": ["W1", "W99"]})        # una fase que no existe cierra la puerta
    assert not ok
    ok, _ = validar.puerta(salida, {"fases": ["W7"], "aceptados": []})   # sin aceptados, F8 cierra la puerta
    assert not ok


def test_la_puerta_de_publicacion_usa_fases_que_existen():
    fases = yaml.safe_load(open(RAIZ + "/data/requisitos.yaml", encoding="utf-8"))["fases"]
    cfg = yaml.safe_load(open(RAIZ + "/data/config.yaml", encoding="utf-8"))["publicacion"]
    assert set(cfg["fases"]) <= set(fases)


def test_unir_main_resuelve_solo_datos_generados():
    from scraper.unir_main import clasificar_conflictos
    pat = yaml.safe_load(open(RAIZ + "/data/config.yaml", encoding="utf-8"))["publicacion"]["datos_de_la_rama"]
    sol, reales = clasificar_conflictos(["data/validacion.json", "docs/estado.md", "site/data/anio/2026.json", "data/cache/musicbrainz.json",
                                         "scraper/web.py", "site/app.js", "data/config.yaml", "data/requisitos.yaml"], pat)
    assert "data/validacion.json" in sol and "site/data/anio/2026.json" in sol and "docs/estado.md" in sol
    assert set(reales) == {"scraper/web.py", "site/app.js", "data/config.yaml", "data/requisitos.yaml"}   # configuración y código: a mano


def test_sin_jerga_ignora_citas_del_usuario(tmp_path, en_validar):
    from scraper import validar
    en_validar("ruta", lambda rel: str(tmp_path / rel))
    (tmp_path / "data").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "data/respuestas.yaml").write_text("sin_jerga: {docs: [docs/e.md], prohibidas: [commit]}\n")
    (tmp_path / "docs/e.md").write_text("- Q016: un commit por fase\nTodo bien\n")
    assert validar.sin_jerga(None)["estado"] == "ok"
    (tmp_path / "docs/e.md").write_text("Hice un commit\n")
    assert validar.sin_jerga(None)["estado"] == "fallo"


def test_confianza_de_la_fecha():
    from scraper.web import confianza_fecha
    base = {"fecha": "2026-05-01", "fecha_origen": "musicbrainz", "fecha_exacta": True}
    lista = lambda *f: {"id": f[0], "rol": f[1], "fecha": f[2]}
    # MusicBrainz + una fuente de lanzamientos que coincide → alta
    assert confianza_fecha({**base, "fuentes": [lista("a", "listado", "2026-05-01")]}) == ("alta", 2)
    # una reseña da la fecha de publicación: no cuenta como prueba de la salida
    assert confianza_fecha({**base, "fuentes": [lista("b", "resena", "2026-05-01")]}) == ("media", 1)
    # sin MusicBrainz ni coincidencias → baja
    assert confianza_fecha({"fecha": "2026-05-01", "fecha_origen": "fuente", "fuentes": [lista("a", "listado", "2026-05-02")]}) == ("baja", 0)


def test_titular_mal_partido_se_une_al_disco_real():
    from scraper.consolidar import unir_duplicados
    a = {"artista": "Robin Trower", "titulo": "One Moment in Time: Live in the USA", "fecha": "2026-01-30", "mbid": "m1", "fuentes": [{"id": "w"}]}
    b = {"artista": "Robin Trower – One Moment In Time", "titulo": "Live In The USA", "fecha": "2026-01-27", "fuentes": [{"id": "b"}]}
    salida, n = unir_duplicados([a, b])
    assert len(salida) == 1 and n == 1 and salida[0]["artista"] == "Robin Trower"


def test_cobertura_universo_cuenta_solo_albumes_alcanzables():
    from scraper.validar import cobertura_universo_pct
    from scraper.clasificar import Taxonomia
    from scraper.config import cargar_yaml
    from scraper.validar import _clave_titulo
    from scraper.util import clave_nombre
    tax = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
    u = [{"artista": "A", "titulo": "Uno", "etiquetas": ["punk", "rock"]},      # alcanzable, en la web
         {"artista": "B", "titulo": "Dos", "etiquetas": ["punk", "rock"]},      # alcanzable, descartado
         {"artista": "C", "titulo": "Tres", "etiquetas": ["punk", "rock"]},     # alcanzable, falta
         {"artista": "D", "titulo": "Cuatro", "etiquetas": ["punk"]},           # una sola etiqueta: no cuenta
         {"artista": "E", "titulo": "Cinco", "etiquetas": ["k-pop", "trap"]}]   # géneros ajenos: no cuenta
    k = lambda a, t: (clave_nombre(a), _clave_titulo(t))
    assert cobertura_universo_pct(u, tax, {k("A", "Uno")}, {k("B", "Dos")}) == (3, 1, 1)


def test_titulos_casi_iguales_no_une_volumenes():
    from scraper.validar import titulos_casi_iguales
    d = [{"artista": "A", "titulo": "Pocketry, Vol. 3"}, {"artista": "A", "titulo": "Pocketry, Vol. 4"},
         {"artista": "B", "titulo": "Cursum perficio"}, {"artista": "B", "titulo": "Cursom Perficio"},
         {"artista": "C", "titulo": "Otra cosa"}, {"artista": "D", "titulo": "Cursum perficio"}]
    p = titulos_casi_iguales(d)
    assert len(p) == 1 and p[0][0]["artista"] == "B"


def test_titulos_casi_iguales_da_los_dos_discos_y_su_parecido():
    """N9.626: con otro mínimo, con cifras romanas y con más de dos discos del mismo artista."""
    from scraper.validar import titulos_casi_iguales
    d = [{"artista": a, "titulo": t} for a, t in (("The Band", "Midnight Trains"), ("band", "Otra cosa"), ("Band", "Midnight Train"), ("Band", "MIDNIGHT TRAIN"), ("Band", "Part II"), ("Band", "Part III"))]
    assert titulos_casi_iguales(d) == [(d[0], d[2], 97), (d[0], d[3], 97)]                # el mismo título (con otras mayúsculas) no es «casi igual»
    assert titulos_casi_iguales(d, 98) == [] and len(titulos_casi_iguales(d, 97)) == 0 and len(titulos_casi_iguales(d, 96)) == 2      # 96,55 de parecido


def test_fallos_del_modelo_dicen_disco_campo_y_motivo():
    from scraper.validar.modelo import fallos_de_modelo
    esquema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}, "l": {"type": "array", "items": {"type": "object", "properties": {"n": {"type": "integer"}}}}}}
    assert fallos_de_modelo(esquema, [("d1", {"a": "x"}), ("d2", {}), ("d3", {"a": "x" * 5, "l": [{"n": 1}, {"n": "y" * 200}]})]) == (3, [
        "d2: entero: 'a' is a required property", "d3: l.1.n: '" + "y" * 119])
    assert fallos_de_modelo(esquema, [(i, {}) for i in range(9)], tope=2)[1] == ["0: entero: 'a' is a required property", "1: entero: 'a' is a required property"]


def test_cobertura_del_universo_sin_etiquetas_o_con_generos_ajenos():
    from types import SimpleNamespace
    from scraper.validar import cobertura_universo_pct
    tax = SimpleNamespace(alias={"honky tonk": 1, "trap": 1}, ajenos={"trap"})
    x = lambda *e: {"artista": "A", "titulo": "T", "etiquetas": list(e)}
    k = {("a", "t")}
    assert cobertura_universo_pct([x("Honky Tonk", "z"), x("z", "honky-tonk"), x("honky tonk"), x("trap", "z"), {"artista": "A"}], tax, k, k) == (2, 2, 0)
    assert cobertura_universo_pct([x("Honky Tonk", "z")], tax, set(), k) == (1, 0, 1) and cobertura_universo_pct([x("honky tonk", "z")], tax, set(), set()) == (1, 0, 0)


# ---------------------------------------------------------------- N9.103-7.3 / 7.4: reglas con id, severidad y puerta
def test_cada_regla_tiene_su_requisito_y_cada_requisito_su_regla():
    """Id sin regla (nombre que no existe) y regla sin id (función que ningún requisito usa) fallan aquí, no como un ⚫ silencioso."""
    datos = validar.cargar_requisitos()
    assert validar.problemas_de_forma(datos) == []
    assert validar.reglas_sin_requisito(datos) == []
    roto = {"requisitos": [{"id": "Z1", "texto": "t", "capa": "datos", "comprobaciones": ["no_existe"]}]}
    assert any("no existe" in p for p in validar.problemas_de_forma(roto))
    assert validar.reglas_sin_requisito(roto, {"suelta": lambda c: None}) == ["suelta"]
    sin_motivo = {"requisitos": [{"id": "Z2", "texto": "t", "capa": "datos", "comprobaciones": []}]}
    assert any("sin_comprobacion" in p for p in validar.problemas_de_forma(sin_motivo))
    mala_sev = {"requisitos": [{"id": "Z3", "texto": "t", "capa": "datos", "comprobaciones": ["web:X1"]}], "severidad": {"Z3": "grave"}}
    assert validar.problemas_de_forma(mala_sev)


def test_las_falsas_seguridades_ya_no_existen():
    for n in ("validacion_automatica", "pruebas_existentes", "action_semanal", "reanudacion", "fases_definidas", "informe_secciones",
              "doc_taxonomia", "doc_proceso_datos", "estado_al_dia", "plan_y_commits_de_fase", "robots_activo"):
        assert n not in validar.COMPROBACIONES, n


def test_severidad_por_defecto_y_fase_duena():
    datos = {"fases": {"W1": ["A"], "W13": ["B", "C"]}, "severidad": {"C": "info"},
             "requisitos": [{"id": i, "texto": "t", "capa": capa, "comprobaciones": comp}
                            for i, capa, comp in (("A", "web", ["web:X1"]), ("B", "web", ["web:X2"]), ("C", "web", ["web:X3"]),
                                                  ("D", "reglas", ["solo_ingles"]), ("E", "datos", []))]}
    sev = validar.severidades(datos, {"fases": ["W1", "W2"]}, {"fase_duena_por_capa": {"reglas": "clasificar"}})
    assert [sev[i]["severidad"] for i in "ABCDE"] == ["bloquea", "vigila", "info", "vigila", "info"]   # W13+ vigila; sin fase vigila
    assert sev["D"]["fase_duena"] == "clasificar" and sev["A"]["fase_duena"] == "web"


def test_la_puerta_cierra_solo_con_bloquea():
    salida = {"fases": {"W1": {"faltan": ["A", "B"]}},
              "requisitos": {"A": {"severidad": "vigila", "estado": "fallo"}, "B": {"severidad": "info", "estado": "sin_comprobar"}}}
    ok, lineas = validar.puerta(salida, {"fases": ["W1"]})
    assert ok and "no cierran" in lineas[0]
    salida["requisitos"]["A"]["severidad"] = "bloquea"
    ok, lineas = validar.puerta(salida, {"fases": ["W1"]})
    assert not ok and "faltan A" in lineas[0]
    assert validar.puerta(salida, {"fases": ["W1"], "aceptados": ["A"]})[0]
    salida["requisitos"]["Z"] = {"severidad": "bloquea", "estado": "fallo"}       # promesa al usuario fuera de toda fase
    ok, lineas = validar.puerta(salida, {"fases": ["W1"], "aceptados": ["A"]})
    assert not ok and any("fuera de las fases: Z" in l for l in lineas)


def test_el_motor_da_severidad_a_todos_y_tabla_por_severidad():
    salida, _ = validar.ejecutar()
    assert all(r["severidad"] in validar.SEVERIDADES and r["fase_duena"] for r in salida["requisitos"].values())
    assert set(salida["por_severidad"]) == set(validar.SEVERIDADES)
    assert salida["requisitos"]["R51"]["severidad"] == "bloquea"                   # fuente prohibida: promesa al usuario
    assert salida["requisitos"]["C1"]["severidad"] == "bloquea" and salida["requisitos"]["X58"]["severidad"] == "vigila"


def test_toda_comprobacion_tiene_requisito():
    datos = validar.cargar_requisitos()
    for n in ("disco_solo_de_fuente_prohibida", "fuente_apagada_con_nota", "reglas_y_cache_al_dia", "duplicados", "duplicados_parecidos",
              "cobertura_universo"):
        assert any(n in r["comprobaciones"] for r in datos["requisitos"]), n


# ---------------------------------------------------------------- N9.103-4.2 / 4.3 / 4.5: muestra ciega, métricas y alias
FILA = dict(id="x", artista="A", titulo="T", subgeneros="", familias="", resultado="", nota="", esperado="", no_esperado="",
            familia_esperada="", familia_no_esperada="", fuera="", conjunto="prueba", prediccion="dentro", revision="")


def _filas(*extra):
    return [{**FILA, **e} for e in extra]


def test_solo_se_mide_lo_revisado_y_los_desaparecidos_van_aparte():
    discos = [{"id": "a", "artista": "A", "titulo": "T", "subgeneros": ["blues-rock"], "familias": ["blues"]},
              {"id": "b", "artista": "B", "titulo": "T", "subgeneros": ["ebm", "synthwave"], "familias": ["synthdark"]}]
    filas = _filas({"id": "a", "artista": "A", "subgeneros": "blues-rock", "familias": "blues", "revision": "correcto"},
                   {"id": "b", "artista": "B", "subgeneros": "ebm", "familias": "synthdark", "revision": ""},          # por revisar: no se mide
                   {"id": "c", "artista": "C", "revision": "corregido", "esperado": "ebm"},                           # ya no está: aparte
                   {"id": "b", "artista": "B", "revision": "corregido", "esperado": "ebm", "familia_esperada": "synthdark"})
    m = validar.medir_muestra(filas, discos)["prueba"]
    assert (m["filas"], m["revisadas"], m["por_revisar"], m["bien"]) == (4, 2, 1, 1)
    assert m["desaparecidos"] == ["C – T"] and "sobra synthwave" in m["errores"][0]


def test_una_fila_ciega_sin_revisar_no_cuenta_pero_la_antigua_si():
    assert validar.verdad_de_fila({**FILA, "subgeneros": "ebm", "familias": "synthdark"}) is None
    antigua = validar.verdad_de_fila({**FILA, "conjunto": "", "esperado": "ebm", "no_esperado": "synthwave"})
    assert antigua["pos"] == {"ebm"} and antigua["neg"] == {"synthwave"} and not antigua["completa"]
    fuera = validar.verdad_de_fila({**FILA, "prediccion": "fuera", "revision": "correcto"})
    assert fuera["fuera"] and fuera["estaba_fuera"]


def test_metricas_por_subgenero_con_intervalo():
    discos = [{"id": "a", "artista": "A", "titulo": "T", "subgeneros": ["ebm", "synthwave"], "familias": ["synthdark"]},
              {"id": "b", "artista": "B", "titulo": "T", "subgeneros": ["ebm"], "familias": ["synthdark"]}]
    filas = _filas({"id": "a", "artista": "A", "revision": "corregido", "esperado": "ebm", "familia_esperada": "synthdark"},
                   {"id": "b", "artista": "B", "revision": "corregido", "esperado": "ebm|aor", "familia_esperada": "synthdark"},
                   {"id": "z", "artista": "Z", "prediccion": "fuera", "revision": "corregido", "fuera": "si"},
                   {"id": "w", "artista": "W", "prediccion": "fuera", "revision": "corregido", "esperado": "aor"})   # descartado y debía estar
    tax = {"familias": {"synthdark": {"grupos": [["ebm", "synthwave"]]}, "hardrock": {"grupos": [["aor"]]}}}
    m = validar.metricas_por_clase(filas, discos, tax)
    e, sw, aor = m["subgeneros"]["ebm"], m["subgeneros"]["synthwave"], m["subgeneros"]["aor"]
    assert (e["tp"], e["fp"], e["fn"]) == (2, 0, 0) and e["precision"] == 1.0
    assert (sw["tp"], sw["fp"]) == (0, 1) and sw["precision"] == 0.0 and sw["precision_ic95"][0] == 0.0
    assert aor["fn"] == 1 and aor["recuerdo"] == 0.0
    assert m["fuera"]["tp"] == 1 and m["fuera"]["fp"] == 1 and m["revisadas"] == 4
    lo, hi = validar.wilson(8, 10)
    assert 0.49 <= lo < 0.5 and 0.94 < hi < 0.95 and validar.wilson(0, 0) is None


def test_la_muestra_ciega_falla_si_un_subgenero_tiene_menos_de_6_filas(en_validar):
    c = validar.Contexto()
    subs = validar.subgeneros_de_taxonomia(c)
    filas = [{**FILA, "id": f"{s}-{i}", "subgeneros": s} for s in subs for i in range(6)]
    filas += [{**FILA, "id": f"zz-fuera-{i}", "prediccion": "fuera"} for i in range(40)]
    en_validar("leer_muestra", lambda: filas)
    assert validar.muestra_ciega_cobertura(c)["estado"] == "ok"
    en_validar("leer_muestra", lambda: [f for f in filas if f["id"] != f"{subs[0]}-5"])
    r = validar.muestra_ciega_cobertura(c)
    assert r["estado"] == "fallo" and subs[0] in r["ejemplos"][0]
    en_validar("leer_muestra", lambda: [f for f in filas if not f["id"].startswith("zz-fuera")])
    assert "«fuera»" in validar.muestra_ciega_cobertura(c)["ejemplos"][0]


def test_la_muestra_ciega_del_repositorio_cumple_su_cobertura():
    """Las 330 filas de data/revision_clasificacion.csv: ≥ 6 por subgénero, ≥ 40 «fuera», cada revisión dice quién la hizo."""
    c = validar.Contexto()
    r = validar.muestra_ciega_cobertura(c)
    assert r["estado"] == "ok" and r["valor"] == 330, r
    prueba = [f for f in validar.leer_muestra() if f["conjunto"] == "prueba"]
    rev = [f for f in prueba if f["revision"]]
    assert all(f["revision"] in ("correcto", "corregido") and f["revisor"] for f in rev)
    assert all(f["esperado"] or f["fuera"] == "si" for f in rev if f["revision"] == "corregido")
    assert not any(f["revisor"] for f in prueba if not f["revision"])
    assert len({f["id"] for f in prueba}) == len(prueba)


def test_muestra_de_referencia_manda_la_ciega_solo_con_filas_revisadas(en_validar):
    c = validar.Contexto()
    disco = {"id": "d", "artista": "A", "titulo": "T", "subgeneros": ["ebm"], "familias": ["synthdark"]}
    c.discos = [disco]
    c.umb = {**c.umb, "muestra_prueba_min_revisadas": 2}
    cal = {**FILA, "conjunto": "calibracion", "esperado": "ebm", "id": "d"}
    en_validar("leer_muestra", lambda: [cal, {**FILA, "id": "d", "subgeneros": "ebm", "familias": "synthdark"}])
    r = validar.muestra_de_referencia(c)
    assert r["valor"] == 100.0 and "calibración" in r["detalle"] and "1 por revisar" in r["detalle"]
    ciega = [{**FILA, "id": "d", "revision": "corregido", "esperado": "aor"}, {**FILA, "id": "d", "revision": "correcto", "subgeneros": "ebm"}]
    en_validar("leer_muestra", lambda: [cal] + ciega)
    r = validar.muestra_de_referencia(c)
    assert r["valor"] == 50.0 and "prueba ciega" in r["detalle"]


def test_alias_dudosos_avisa_con_menos_de_70_por_ciento(en_validar):
    c = validar.Contexto()
    c.umb = {**c.umb, "alias_dudosos": [{"alias": "r&b", "subgenero": "soul-blues"}]}
    fila = lambda v: {"alias": "r&b", "subgenero": "soul-blues", "id": "i", "veredicto": v}
    en_validar("leer_csv", lambda rel: [fila("")] * 10)
    assert validar.alias_dudosos(c)["estado"] == "sin_datos"
    en_validar("leer_csv", lambda rel: [fila("acierta")] * 3 + [fila("falla")] * 4 + [fila("")] * 3)
    r = validar.alias_dudosos(c)
    assert r["estado"] == "aviso" and "42.9" in r["ejemplos"][0]
    en_validar("leer_csv", lambda rel: [fila("acierta")] * 8 + [fila("falla")] * 2)
    assert validar.alias_dudosos(c)["estado"] == "ok"
    en_validar("leer_csv", lambda rel: [])
    assert validar.alias_dudosos(c)["estado"] == "fallo"


def test_la_revision_de_alias_del_repositorio_tiene_los_9_alias_y_cada_veredicto_dice_quien_lo_dio():
    c = validar.Contexto()
    filas = validar.leer_csv("data/revision_alias.csv")
    assert {r["alias"] for r in filas} == {a["alias"] for a in c.umb["alias_dudosos"]} and len(c.umb["alias_dudosos"]) == 9
    assert all(r["veredicto"] in ("", "acierta", "falla") for r in filas)
    assert all(r.get("revisor") for r in filas if r["veredicto"])


# ---------------------------------------------------------------- N9.103-7.3: las falsas seguridades que quedaban ahora ejecutan lo que dicen
def test_el_ranking_bayesiano_se_ejecuta_y_con_peso_cero_falla():
    assert validar.ranking_orden_bayesiano(2.0)[0] is True
    assert validar.ranking_orden_bayesiano(0.0)[0] is False        # sin media bayesiana, una nota de 10 gana a cinco de 8,5


def test_varios_subgeneros_exige_una_parte_real_de_los_discos():
    from types import SimpleNamespace
    mk = lambda n, de: SimpleNamespace(umb={}, discos=[{"subgeneros": ["a", "b"]}] * n + [{"subgeneros": ["a"]}] * (de - n))
    f = validar.COMPROBACIONES["varios_subgeneros"]
    assert f(mk(1, 100))["estado"] == "fallo" and f(mk(30, 100))["estado"] == "ok" and f(mk(0, 0))["estado"] == "sin_datos"


def test_una_ejecucion_terminada_con_fases_fallidas_no_es_ok(en_validar, tmp_path):
    from types import SimpleNamespace
    e = {"terminada": True, "inicio": "2026-12-01T00:00", "fases": {"web": {"estado": "fallida"}, "recoger": {"estado": "ok"}}}
    en_validar("_leer", lambda rel, defecto=None: e)
    c = SimpleNamespace(rutas={})
    r = validar.COMPROBACIONES["ejecucion_sin_parar"](c)
    assert r["estado"] == "aviso" and r["ejemplos"] == ["web: fallida"]
    e["fases"]["web"]["estado"] = "ok"
    assert validar.COMPROBACIONES["ejecucion_sin_parar"](c)["estado"] == "ok"


def test_pruebas_web_que_faltan_cuenta_las_que_no_estan_en_e2e(tmp_path, en_validar):
    """N9.103-7.11: solo cuenta y nombra; un requisito `descartado` no cuenta; sin tests/e2e no inventa nada."""
    (tmp_path / "data").mkdir()
    (tmp_path / "tests/e2e").mkdir(parents=True)
    (tmp_path / "tests/e2e/web.mjs").write_text("comprobar(ok, 'x', 'esta_si')")
    reqs = [{"id": "A", "texto": "t", "capa": "web", "comprobaciones": ["web:esta_si"]},
            {"id": "B", "texto": "t", "capa": "web", "comprobaciones": ["web:esta_no"]},
            {"id": "C", "texto": "t", "capa": "web", "comprobaciones": ["web:otra_no"], "descartado": "motivo"}]
    (tmp_path / "data/requisitos.yaml").write_text(__import__("yaml").safe_dump({"requisitos": reqs}))
    en_validar("ruta", lambda rel: str(tmp_path / rel))
    r = validar.pruebas_web_que_faltan(None)
    assert r["estado"] == "aviso" and r["valor"] == 1 and r["ejemplos"] == ["esta_no (B)"]
    (tmp_path / "tests/e2e/web.mjs").write_text("'esta_si' 'esta_no'")
    assert validar.pruebas_web_que_faltan(None)["estado"] == "ok"
    (tmp_path / "tests/e2e/web.mjs").unlink()
    assert validar.pruebas_web_que_faltan(None)["estado"] == "sin_datos"


def test_pruebas_web_que_faltan_en_el_repositorio_real():
    r = validar.pruebas_web_que_faltan(None)
    assert r["estado"] == "ok", r["ejemplos"]


# ---------------------------------------------------------------- N9.103-7.3 / N9.105-2
def test_sin_discos_ninguna_comprobacion_de_discos_da_ok():
    from types import SimpleNamespace
    c = SimpleNamespace(discos=[])
    for n in ("solo_ingles", "sin_ep", "sin_reediciones", "taxonomia_valida", "fuente_por_disco", "duplicados",
              "web_publicada", "duplicados_parecidos"):
        assert validar.COMPROBACIONES[n](c)["estado"] == "sin_datos", n


def test_acierto_jerarquico_sin_muestra_es_sin_datos_y_con_muestra_mide(monkeypatch, en_validar):
    from types import SimpleNamespace
    tax = {"familias": {"country": {"grupos": {"clasico": ["honky_tonk", "outlaw"]}}, "rock": {"grupos": {"duro": ["aor"]}}}}
    c = SimpleNamespace(discos=[], tax_datos=tax)
    en_validar("leer_muestra", lambda: [])
    assert validar.COMPROBACIONES["acierto_jerarquico"](c)["estado"] == "sin_datos"
    import scraper.clasificacion_metricas as cm
    casos = [{"id": "a", "esperado": {"outlaw"}, "prediccion": ["outlaw"]}, {"id": "b", "esperado": {"aor"}, "prediccion": ["honky_tonk"]}]
    monkeypatch.setattr(cm, "casos_desde_filas", lambda filas, discos: casos)
    en_validar("leer_muestra", lambda: [{"id": "a"}])
    r = validar.COMPROBACIONES["acierto_jerarquico"](c)
    assert r["estado"] == "ok" and r["valor"] == 2 and c.metricas_acierto["principal"]["acierto"] == 0.5
    md = validar.escribir_md({"fecha": "2026-12-20T00:00:00", "capas": {}, "totales": {}, "comprobaciones": {}, "requisitos": {},
                              "metricas_acierto": c.metricas_acierto}, [])
    assert "Acierto de la clasificación" in md and "0.5" in md


def test_el_acierto_jerarquico_solo_vigila():
    d = validar.cargar_requisitos()
    sev = validar.severidades(d, {"fases": ["W1"]})
    assert sev["R57"]["severidad"] == "vigila"


# ---------------------------------------------------------------- N9.103-7.4 (pruebas con fixtures mínimas)
def test_id_sin_regla_y_regla_sin_id_fallan_con_fixtures_minimas():
    """Id sin regla: un requisito nombra una comprobación que no está registrada. Regla sin id: una registrada que nadie nombra."""
    reg = {"existe": lambda c: None}
    ok = {"requisitos": [{"id": "A", "texto": "t", "capa": "datos", "comprobaciones": ["existe"]}]}
    assert validar.problemas_de_forma(ok, reg) == [] and validar.reglas_sin_requisito(ok, reg) == []
    sin_regla = {"requisitos": [{"id": "A", "texto": "t", "capa": "datos", "comprobaciones": ["fantasma"]}]}
    assert any("«fantasma» no existe" in p for p in validar.problemas_de_forma(sin_regla, reg))
    sin_id = {"requisitos": [{"id": "A", "texto": "t", "capa": "datos", "comprobaciones": ["web:X1"]}]}
    assert validar.reglas_sin_requisito(sin_id, reg) == ["existe"]
    repetido = {"requisitos": [{"id": "A", "texto": "t", "capa": "datos", "comprobaciones": ["web:X1"]}] * 2}
    assert any("repetido" in p for p in validar.problemas_de_forma(repetido, reg))
    sev_huerfana = {**ok, "severidad": {"NOEXISTE": "bloquea"}}
    assert any("NOEXISTE" in p for p in validar.problemas_de_forma(sev_huerfana, reg))


def test_la_puerta_ignora_vigila_e_info_aunque_fallen_y_cierra_con_bloquea():
    cfg = {"fases": ["W1"]}
    base = {"fases": {"W1": {"faltan": ["V", "I"]}},
            "requisitos": {"V": {"severidad": "vigila", "estado": "fallo"}, "I": {"severidad": "info", "estado": "fallo"},
                           "S": {"severidad": "vigila", "estado": "fallo"}}}
    ok, _ = validar.puerta(base, cfg)
    assert ok                                                           # ni vigila ni info (en fase o suelto) cierran
    base["requisitos"]["B"] = {"severidad": "bloquea", "estado": "ok"}
    assert validar.puerta(base, cfg)[0]                                 # bloquea que cumple no cierra
    base["requisitos"]["B"]["estado"] = "fallo"
    assert not validar.puerta(base, cfg)[0]                             # bloquea suelto en fallo sí cierra
    base["fases"]["W1"]["faltan"].append("B")
    ok, lineas = validar.puerta(base, cfg)
    assert not ok and "faltan B" in lineas[0]


# ---------------------------------------------------------------- N9.319 (intervalo de Wilson, doble pasada con kappa, año)
def test_muestra_informa_intervalo_y_kappa_y_reparte_por_anio(monkeypatch, en_validar):
    from types import SimpleNamespace
    import scraper.clasificacion_metricas as cm
    # kappa: acuerdo total = 1; desacuerdo total = negativo; sin filas comunes = None
    uni = ["a", "b"]
    assert cm.kappa_cohen({"x": {"a"}, "y": {"b"}}, {"x": {"a"}, "y": {"b"}}, uni)["kappa"] == 1.0
    assert cm.kappa_cohen({"x": {"a"}, "y": {"b"}}, {"x": {"b"}, "y": {"a"}}, uni)["kappa"] < 0
    assert cm.kappa_cohen({"x": {"a"}}, {"z": {"a"}}, uni)["kappa"] is None
    # la medida de la muestra lleva su intervalo y el kappa; la vara (c.umb) no cambia
    tax = {"familias": {"country": {"grupos": {"g": ["outlaw", "honky_tonk"]}}}}
    c = SimpleNamespace(discos=[], tax_datos=tax)
    casos = [{"id": "a", "esperado": {"outlaw"}, "prediccion": ["outlaw"]}, {"id": "b", "esperado": {"outlaw"}, "prediccion": ["honky_tonk"]}]
    filas = [{"id": "a", "conjunto": "prueba", "revision": "corregido", "esperado": "outlaw", "esperado_2": "outlaw"},
             {"id": "b", "conjunto": "prueba", "revision": "corregido", "esperado": "outlaw", "esperado_2": "honky_tonk"}]
    monkeypatch.setattr(cm, "casos_desde_filas", lambda f, d: casos)
    en_validar("leer_muestra", lambda: filas)
    r = validar.COMPROBACIONES["acierto_jerarquico"](c)
    assert "intervalo 95 %" in r["detalle"] and "kappa" in r["detalle"]
    assert c.metricas_acierto["doble_pasada"]["filas"] == 2 and c.metricas_acierto["principal_ic95"][0] < 0.5 < c.metricas_acierto["principal_ic95"][1]
    # muestra nueva: el relleno al azar sale de todos los años, no de uno solo
    discos = [{"id": f"d{a}{i}", "artista": f"A{a}{i}", "titulo": f"T{a}{i}", "fecha": f"{a}-01-01", "subgeneros": []} for a in (2024, 2025, 2026) for i in range(10)]
    c2 = SimpleNamespace(discos=discos, descartados=[], umb={"muestra_total": 6, "muestra_min_filas_subgenero": 0, "muestra_min_fuera": 0},
                         tax_datos=tax)
    en_validar("leer_muestra", lambda: [])
    en_validar("subgeneros_de_taxonomia", lambda c: [])
    nuevas = validar.construir_muestra_ciega(c2)
    assert {d["id"][1:5] for d in nuevas} == {"2024", "2025", "2026"}


def test_la_puerta_cierra_lo_que_empeora_y_no_lo_que_ya_fallaba():
    """N9.479: comparada con la última validación, cierra solo lo que cumplía y deja de cumplir."""
    cfg = {"fases": ["W1"]}
    req = lambda **e: {i: {"severidad": "bloquea", "estado": x} for i, x in e.items()}
    antes = {"fases": {"W1": {"faltan": ["VIEJO"]}}, "requisitos": req(VIEJO="fallo", SUELTO="fallo", BIEN="ok", OTRO="ok")}
    ahora = {"fases": {"W1": {"faltan": ["VIEJO"]}}, "requisitos": req(VIEJO="fallo", SUELTO="fallo", BIEN="ok", OTRO="ok")}
    ok, lineas = validar.puerta(ahora, cfg, antes)
    assert ok and any("SUELTO, VIEJO" in x for x in lineas)
    assert not validar.puerta(ahora, cfg)[0]                                   # sin comparación, como siempre: todo lo que no cumple cierra
    ahora["fases"]["W1"]["faltan"].append("BIEN")
    assert not validar.puerta(ahora, cfg, antes)[0]                            # dejó de cumplir en una fase
    ahora["fases"]["W1"]["faltan"].remove("BIEN")
    ahora["requisitos"]["OTRO"]["estado"] = "fallo"
    assert not validar.puerta(ahora, cfg, antes)[0]                            # dejó de cumplir fuera de las fases
    nuevo = {"fases": {"W1": {"faltan": ["NUEVO"]}}, "requisitos": req(NUEVO="fallo")}
    assert not validar.puerta(nuevo, cfg, antes)[0]                            # un requisito nuevo que no cumple también cierra


# ---------------------------------------------------------------- N9.523: vigilancias que no tenían ninguna prueba
def test_un_mensaje_sin_apuntar_o_una_tarea_inventada_se_ve(monkeypatch, en_validar):
    pet = {"peticiones": [{"id": "Q1", "mensaje": 1, "tambien": [2], "requisitos": ["A"], "tarea": ["N1"]}], "mensajes_sin_peticion": [4]}
    en_validar("_yaml", lambda rel, defecto=None: pet)
    monkeypatch.setattr("scraper.tareas.cargar", lambda: [{"id": "N1"}])
    malas = validar.peticiones_registradas(None)["ejemplos"]
    assert "mensaje 3 sin apuntar" in malas and any("requisito desconocido A" in m for m in malas) and not any("N1" in m for m in malas)
    pet["peticiones"][0].update(requisitos=["P9"], tambien=[2, 3])
    assert validar.peticiones_registradas(None)["estado"] == "ok"
    pet["peticiones"][0]["tarea"] = ["N9.no"]
    assert "Q1: la tarea N9.no no existe" in validar.peticiones_registradas(None)["ejemplos"]


def test_el_historial_avisa_de_un_salto_y_de_una_fuente_que_se_queda_a_cero(tmp_path, en_validar):
    from types import SimpleNamespace as NS
    en_validar("ruta", lambda rel: str(tmp_path / rel)); (tmp_path / "data").mkdir()

    def pasa(dia, rock, items, lectura="completa"):
        c = NS(rutas={}, umb={"salto_max_pct": 30}, descartados=[], discos=[{"familias": ["rock"]}] * rock, estado_fuentes={"fuentes": {"x": {"items": items, "historial_items": [[lectura, items]]}}})
        return validar.historial({"fecha": f"2026-12-{dia}T00:00:00"}, c)
    assert pasa(20, 100, 50) == [] and pasa(21, 90, 45) == []
    avisos = pasa(22, 40, 0)
    assert any("familia «rock»: 90 → 40" in a for a in avisos) and any("«x» ha dejado de dar discos (45 → 0)" in a for a in avisos)
    assert pasa(23, 40, 340) == [] and pasa(24, 40, 30, "incremental") == [], "leer todo o solo lo nuevo no se compara (No Depression 341 → 18, sin perder ni una reseña)"
    assert any("«x»: 30 → 90" in a for a in pasa(25, 40, 90, "incremental"))


def test_un_dato_que_falta_en_lighthouse_avisa_y_no_tumba_la_validacion(tmp_path, capsys):
    """26-dic: con los nombres de Lighthouse 13.9.1 (informe real). Un dato menos es un aviso; antes, dos cargas se quedaron sin publicar la web."""
    from scraper.validar.web import resumir_lighthouse
    audits = {"largest-contentful-paint": {"displayValue": "6.9 s"}, "total-blocking-time": {"displayValue": "30 ms"}, "cumulative-layout-shift": {"displayValue": "0.026"},
              "first-contentful-paint": {"displayValue": "1.5 s"}, "dom-size-insight": {"numericValue": 1037}, "total-byte-weight": {"displayValue": "Total size was 1,784 KiB"}}
    p = tmp_path / "i.json"
    informe = {"fetchTime": "2026-12-26T19:00:00Z", "finalDisplayedUrl": "https://e2e.example/", "categories": {"performance": {"score": 0.76}}, "audits": audits}
    p.write_text(json.dumps(informe), encoding="utf-8")
    r = resumir_lighthouse(str(p))
    assert (r["puntuacion"], r["elementos"], r["lcp"]) == (76, 1037, "6.9 s") and "::warning" not in capsys.readouterr().out
    del audits["dom-size-insight"]
    p.write_text(json.dumps(informe), encoding="utf-8")
    assert resumir_lighthouse(str(p))["elementos"] is None and "dom-size-insight" in capsys.readouterr().out
