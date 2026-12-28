"""La auditoría de mensajes: cada petición del usuario debe tener evidencia real, y el cruce debe ser coherente."""
from scraper import auditoria


def test_todas_las_peticiones_tienen_evidencia():
    filas, pet = auditoria.auditar()
    assert len(filas) == len(pet["peticiones"])
    # 13-dic (N9.103-7.3): estas peticiones antes «pasaban» con una comprobación vacía; ahora se dice la verdad (siguen sin prueba
    # real; se cierran con N9.103-7.11 y las tareas de cada una). La lista solo puede encogerse: una petición nueva sin prueba falla.
    conocidas = {"Q015", "Q016", "Q027", "Q068", "Q070", "Q073"}      # Q016 (un commit por fase) solo salía «pendiente» por el plan borrado en N9.493
    sin = [f["id"] for f in filas if f["nivel"] == "sin_prueba" and f["id"] not in conocidas]
    assert not sin, f"peticiones sin ninguna prueba que las compruebe: {sin}"


def test_peticion_de_web_no_se_da_por_buena_solo_con_datos():
    """Las peticiones cuyos requisitos son de la capa web deben tener prueba en navegador (salvo rendimiento medido con Lighthouse)."""
    import yaml
    from scraper.auditoria import RAIZ
    reqs = {r["id"]: r for r in yaml.safe_load((RAIZ / "data/requisitos.yaml").read_text(encoding="utf-8"))["requisitos"]}
    filas, _ = auditoria.auditar()
    flojas = []
    for f in filas:
        for rid in f["requisitos"]:
            r = reqs[rid]
            if r["capa"] == "web" and r.get("comprobaciones") and not any(c.startswith("web:") for c in r.get("comprobaciones", [])) and rid not in ("R39", "F5", "N3"):
                flojas.append((f["id"], rid))
    assert not flojas, f"requisitos de web comprobados solo con datos: {flojas}"


def test_escribir_deja_el_informe_con_todas_las_peticiones(tmp_path, monkeypatch):
    """El informe se escribe y cuenta las peticiones por nivel de evidencia (sin tocar los ficheros del repositorio)."""
    import json
    (tmp_path / "docs").mkdir()
    (tmp_path / "data").mkdir()
    filas, pet = auditoria.auditar()
    monkeypatch.setattr(auditoria, "RAIZ", tmp_path)          # solo para escribir: el informe va a la carpeta temporal
    cuenta = auditoria.escribir(filas, pet)
    assert sum(cuenta.values()) == len(filas)
    md = (tmp_path / "docs/auditoria-mensajes.md").read_text(encoding="utf-8")
    assert "# Auditoría de mensajes" in md and all(f["id"] in md for f in filas)
    datos = json.loads((tmp_path / "data/auditoria_mensajes.json").read_text(encoding="utf-8"))
    assert len(datos["peticiones"]) == len(filas)


def test_peticion_con_requisito_inexistente_queda_sin_prueba(monkeypatch):
    """Una petición que apunta a un requisito que no existe no se da por comprobada."""
    cargado = auditoria.cargar()
    pet, reqs, val, web = cargado
    falsa = {"id": "QX", "mensaje": 0, "pide": "x", "requisitos": ["NOEXISTE"]}
    monkeypatch.setattr(auditoria, "cargar", lambda: ({**pet, "peticiones": [falsa]}, reqs, val, web))
    filas, _ = auditoria.auditar()
    assert filas[0]["nivel"] == "sin_prueba" and "no existe" in filas[0]["detalle"][0]


def test_niveles_de_evidencia_de_un_requisito():
    """Cada combinación de comprobaciones da el nivel que toca: navegador, datos, fallo o sin prueba."""
    val = {"comprobaciones": {"d_ok": {"estado": "ok"}, "d_mal": {"estado": "fallo"}}}
    ev = auditoria.evidencia_requisito
    assert ev({"id": "T", "comprobaciones": ["web:a"]}, val, {"a": True})[0] == "navegador"
    assert ev({"id": "T", "comprobaciones": ["web:a"]}, val, {"a": {"ok": True}})[0] == "navegador"
    assert ev({"id": "T", "comprobaciones": ["web:a"]}, val, {"a": False})[0] == "fallo"
    assert ev({"id": "T", "comprobaciones": ["web:a"]}, val, {})[0] == "sin_prueba"
    assert ev({"id": "T", "comprobaciones": ["d_ok"]}, val, {})[0] == "datos"
    assert ev({"id": "T", "comprobaciones": ["d_mal"]}, val, {})[0] == "fallo"
    assert ev({"id": "T", "comprobaciones": ["d_nueva"]}, val, {})[0] == "sin_prueba"
    assert ev({"id": "T", "comprobaciones": []}, val, {})[0] == "sin_prueba"


def test_requisito_sin_comprobaciones_con_su_tarea_esta_pendiente():
    ev = auditoria.evidencia_requisito
    assert ev({"id": "T", "comprobaciones": [], "tarea": "N9.1"}, {"comprobaciones": {}}, {}) == ("pendiente", ["lo hace la tarea N9.1"])
    assert ev({"id": "T", "comprobaciones": ["prueba:tests/test_auditoria.py::test_sin_validacion_ni_validacion_web"]}, {"comprobaciones": {}}, {})[0] == "datos"
    assert ev({"id": "T", "comprobaciones": ["prueba:tests/test_auditoria.py::test_que_no_existe"]}, {"comprobaciones": {}}, {})[0] == "fallo"


def test_lo_que_lleva_dos_validaciones_en_rojo_tiene_que_tener_tarea():
    """N9.489: Frontiers llevaba 690 días sin dar discos y salía en rojo en cada validación, pero lo que ya estaba en rojo no se reclamaba."""
    from scraper import tareas, validar
    r = {"A": {"estado": "fallo"}, "B": {"estado": "fallo", "tarea": "N9.1"}, "C": {"estado": "ok"}, "D": {"estado": "fallo"}}
    validar.apuntar_rojos(r, {"A": {"estado": "fallo", "rojo_seguidas": 3}, "B": {"estado": "fallo"}, "D": {"estado": "ok"}})
    assert [r[k].get("rojo_seguidas") for k in "ABCD"] == [4, 2, None, 1] and validar.rojos_sin_tarea(r) == ["A"]
    vivas = {t["id"] for t in tareas.abiertas(tareas.cargar())}
    citadas = {x["id"]: x["tarea"] for x in validar.cargar_requisitos()["requisitos"] if x.get("tarea")}
    assert citadas and set(citadas.values()) <= vivas, "un requisito cita una tarea que ya no está abierta"


def test_el_informe_de_auditoria_incluye_todas_las_peticiones():
    """N2.7: el informe escrito (docs/auditoria-mensajes.md) no se queda atrás: tiene todas las peticiones del momento."""
    import json
    from scraper.auditoria import RAIZ
    filas, _ = auditoria.auditar()
    if not (RAIZ / "data/auditoria_mensajes.json").exists():
        import pytest
        pytest.skip("la auditoría escrita vive en la rama datos")
    escrito = json.loads((RAIZ / "data/auditoria_mensajes.json").read_text(encoding="utf-8"))
    assert [f["id"] for f in escrito["peticiones"]] == [f["id"] for f in filas], "ejecuta: python -m scraper.auditoria"


def test_la_auditoria_es_una_fase_del_proceso_automatico():
    from scraper.pipeline import FASES
    nombres = [f[0] for f in FASES]
    assert "auditoria" in nombres and nombres.index("auditoria") > nombres.index("validar")


def test_sin_validacion_ni_validacion_web(tmp_path, monkeypatch):
    """D.6.1: en main faltan validacion.json y validacion_web.json (viven en la rama datos): no es un error."""
    import shutil
    (tmp_path / "data").mkdir()
    for f in ("peticiones.yaml", "requisitos.yaml"):
        shutil.copy(auditoria.RAIZ / "data" / f, tmp_path / "data" / f)
    monkeypatch.setattr(auditoria, "RAIZ", tmp_path)
    filas, _ = auditoria.auditar()
    assert filas


def test_cumplida_solo_si_se_hizo_lo_pedido():
    """N9.544: «las fotos van lentas» salía cumplida porque su único requisito era «lo largo se hace en GitHub»."""
    from scraper import tareas
    t = [{"id": "A", "estado": "en_curso"}, {"id": "B", "estado": "hecha"}, {"id": "C", "estado": "unida", "une_con": "A"}, {"id": "D", "estado": "descartada"}]
    fin = tareas.como_acaba(t)
    assert fin == {"A": "abierta", "B": "hecha", "C": "abierta", "D": "descartada"}
    est = lambda reqs, tarea=None, mal=(): tareas.estado_peticion({"requisitos": reqs, "tarea": tarea}, set(mal), {"P10"}, fin)
    assert est(["P10"], ["B"]) == ("cumplida", []) and est(["X1"]) == ("cumplida", [])
    assert est(["P10"], ["B", "C"]) == ("pendiente", ["C"]) and est(["X1"], mal=["X1"]) == ("pendiente", ["X1"])
    assert est(["P10"])[0] == est(["P10"], ["D"])[0] == "sin_comprobar"
    generales = {r["id"] for r in auditoria.cargar()[1].values() if r.get("general")}
    fotos = next(p for p in auditoria.cargar()[0]["peticiones"] if p["id"] == "Q193")
    assert "P10" in generales and tareas.estado_peticion(fotos, set(), generales, tareas.como_acaba(tareas.cargar()))[0] in ("pendiente", "cumplida")


def test_la_auditoria_y_la_validacion_dan_la_misma_cifra_de_cumplidas(monkeypatch):
    """N9.103-7.10: dos cuentas de lo mismo, con un tercio de las comprobaciones en rojo a propósito."""
    from scraper import auditoria, validar
    pet, reqs, _, _ = auditoria.cargar()
    comps = sorted({c for r in reqs.values() for c in r.get("comprobaciones") or [] if not c.startswith("prueba:")})
    bien = {c: i % 3 != 0 for i, c in enumerate(comps)}
    val = {"comprobaciones": {c: {"estado": "ok" if b else "fallo"} for c, b in bien.items() if not c.startswith("web:")}}
    monkeypatch.setattr(auditoria, "cargar", lambda: (pet, reqs, val, {c[4:]: b for c, b in bien.items() if c.startswith("web:")}))
    res = {i: {"estado": "ok" if r.get("comprobaciones") and all(bien.get(c, True) for c in r["comprobaciones"]) else "fallo"} for i, r in reqs.items()}
    cumplidas = {x["id"] for x in validar.estado_peticiones(res)["lista"] if x["estado"] == "cumplida"}
    assert .1 < len(cumplidas) / len(pet["peticiones"]) < .75          # ni casi ninguna ni casi todas (hasta el 28-dic, menos de 200: eran 230 peticiones y ya son 337)
    assert cumplidas == {f["id"] for f in auditoria.auditar()[0] if f["nivel"] in ("datos", "navegador")}


def test_un_rojo_de_la_prueba_en_navegador_anterior_no_se_reclama(monkeypatch, tmp_path):
    """N9.680: dentro de la carga se valida antes de probar la web nueva; X26, X102 y X160 salían como «dos validaciones en rojo» y minutos después cumplían."""
    import os
    from scraper import validar
    from scraper.validar import motor
    r = {"A": {"estado": "fallo", "de_la_web_anterior": True}, "B": {"estado": "fallo"}}
    validar.apuntar_rojos(r, {k: {"estado": "fallo", "rojo_seguidas": 1} for k in "AB"})
    assert (r["A"]["rojo_seguidas"], r["B"]["rojo_seguidas"]) == (1, 2) and validar.rojos_sin_tarea(r, 1) == ["B"]
    monkeypatch.setattr(motor, "ruta", lambda p: str(tmp_path / p.replace("/", "_")))
    prueba, web = tmp_path / "data_validacion_web.json", tmp_path / "site_data_inicio.json"
    assert not motor.navegador_de_otra_web()
    prueba.write_text("{}"); web.write_text("{}")
    os.utime(prueba, (100, 100)); os.utime(web, (200, 200))
    assert motor.navegador_de_otra_web()
    os.utime(prueba, (300, 300))
    assert not motor.navegador_de_otra_web()
