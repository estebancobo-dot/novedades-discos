"""La auditoría de mensajes: cada petición del usuario debe tener evidencia real, y el cruce debe ser coherente."""
from scraper import auditoria


def test_todas_las_peticiones_tienen_evidencia():
    filas, pet = auditoria.auditar()
    assert len(filas) == len(pet["peticiones"])
    # 13-dic (N9.103-7.3): estas peticiones antes «pasaban» con una comprobación vacía; ahora se dice la verdad (siguen sin prueba
    # real; se cierran con N9.103-7.11 y las tareas de cada una). La lista solo puede encogerse: una petición nueva sin prueba falla.
    conocidas = {"Q015", "Q027", "Q068", "Q070", "Q073", "Q075", "Q076", "Q079"}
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
            if r["capa"] == "web" and r.get("comprobaciones") and not any(c.startswith("web:") for c in r.get("comprobaciones", [])) and rid not in ("R39", "F5"):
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


def test_requisito_sin_comprobaciones_de_un_paso_del_plan_esta_pendiente(monkeypatch):
    monkeypatch.setattr(auditoria, "pendientes_del_plan", lambda: {"T"})
    assert auditoria.evidencia_requisito({"id": "T", "comprobaciones": []}, {"comprobaciones": {}}, {})[0] == "pendiente"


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
    for f in ("peticiones.yaml", "requisitos.yaml", "plan_cierre.yaml"):
        shutil.copy(auditoria.RAIZ / "data" / f, tmp_path / "data" / f)
    monkeypatch.setattr(auditoria, "RAIZ", tmp_path)
    filas, _ = auditoria.auditar()
    assert filas


def test_plan_se_lee_una_vez(monkeypatch):
    """D.6.3: plan_cierre.yaml se lee una sola vez por ejecución (en cargar()), no una por requisito."""
    lecturas = []
    real = auditoria.Path.read_text
    monkeypatch.setattr(auditoria.Path, "read_text", lambda self, *a, **k: (lecturas.append(self.name), real(self, *a, **k))[1])
    auditoria.auditar()
    assert lecturas.count("plan_cierre.yaml") == 1
