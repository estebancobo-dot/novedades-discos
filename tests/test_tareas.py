"""data/tareas.yaml (abiertas) y data/tareas_cerradas.yaml: cada tarea dice qué, dónde y cómo se comprueba, y nada se cierra sin motivo o sin prueba."""
import subprocess

from scraper import tareas

BIEN = {"id": "ZZ.1", "orden": 1, "bloque": "1. X", "que": "x", "cambios": ["scraper/tareas.py"], "valida": "v", "estado": "pendiente"}


def test_la_lista_del_repositorio_no_tiene_problemas():
    assert tareas.comprobar() == []


def test_problemas_detecta_tareas_mal_escritas():
    assert tareas.problemas([BIEN]) == []
    for cambio, texto in (({"valida": ""}, "sin forma de comprobarla"), ({"cambios": []}, "sin ficheros"), ({"bloque": ""}, "sin bloque"), ({"estado": "rara"}, "estado raro"),
                          ({"orden": 2}, "orden"), ({"depende": ["NO"]}, "que no existe")):
        assert any(texto in p for p in tareas.problemas([{**BIEN, **cambio}])), cambio
    assert any("repetida" in p for p in tareas.problemas([BIEN, BIEN]))
    segunda = {**BIEN, "id": "ZZ.2", "orden": 2}
    assert any("antes en el orden" in p for p in tareas.problemas([{**BIEN, "depende": ["ZZ.2"]}, segunda]))


def test_cerrar_exige_motivo_o_prueba():
    def p(x, maximo=None): return " ".join(tareas.problemas([BIEN, {"id": "ZZ.9", "que": "y", **x}], maximo))
    assert "hecha sin `prueba:`" in p({"estado": "hecha"})
    assert p({"estado": "hecha", "prueba": "tests/test_tareas.py::test_cerrar_exige_motivo_o_prueba"}) == ""
    assert "no existe" in p({"estado": "hecha", "prueba": "tests/no_existe.py"})
    assert "no existe" in p({"estado": "hecha", "prueba": "tests/test_tareas.py::test_inventada"})
    assert "el máximo es 0" in p({"estado": "hecha", "sin_prueba": "antigua"}, 0)
    assert "descartada sin motivo" in p({"estado": "descartada"})
    assert "que no existe o no se hace" in p({"estado": "unida", "une_con": "NO"}) and p({"estado": "unida", "une_con": "ZZ.1"}) == ""


def test_lo_siguiente_salta_lo_que_espera_y_dice_que_leer():
    t = [{**BIEN, "bloqueo": "decisión"}, {**BIEN, "id": "ZZ.2", "orden": 2}, {**BIEN, "id": "ZZ.3", "orden": 3, "depende": ["ZZ.2"]}]
    assert [x["id"] for x in tareas.listas(t)] == ["ZZ.2"]
    assert tareas.leer_antes({"cambios": ["site/js/01-base.js", "nuevo:tests/e2e/x.cjs", "scraper/recoger.py"]},
                             {"site/": "docs/web.md", "tests/e2e/": "docs/web.md", "scraper/": "docs/fuentes-y-generos.md"}) == ["docs/fuentes-y-generos.md", "docs/web.md"]


# En `cambios`: ruta normal = existe; «nuevo:<ruta>» = la va a crear la tarea; «datos:<ruta>» = vive solo en la rama `datos`.
def test_las_tareas_abiertas_citan_rutas_que_existen():
    en_git = subprocess.run(["git", "ls-files"], cwd=str(tareas.RAIZ), capture_output=True, text=True, check=True).stdout.splitlines()
    rotas = []
    for x in tareas.abiertas(tareas.cargar()):
        for c in x["cambios"]:
            clase, _, ruta = c.rpartition(":")
            esta = (tareas.RAIZ / ruta).exists() if clase == "" else any(f == ruta.rstrip("/") or f.startswith(ruta.rstrip("/") + "/") for f in en_git)
            if (clase == "" and not esta) or (clase == "nuevo" and esta): rotas.append((x["id"], c))
    assert not rotas


def test_escribir_ensena_lo_abierto_en_orden(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr(tareas, "RAIZ", tmp_path)
    monkeypatch.setattr(tareas, "cargar", lambda: [{**BIEN, "id": "ZZ.2", "orden": 2, "depende": ["ZZ.1"]}, BIEN, {"id": "ZZ.0", "estado": "hecha", "que": "vieja", "prueba": "t"}])
    assert tareas.escribir() == 2
    doc = (tmp_path / "docs/tareas.md").read_text(encoding="utf-8")
    assert doc.index("**ZZ.1**") < doc.index("**ZZ.2** · espera a ZZ.1") and "1 hechas" in doc and "vieja" not in doc


def test_hecha_no_es_aceptada():
    """N9.622 (mensaje 526): solo el usuario acepta, y consta en qué mensaje. Lo descartado sin preguntarle se le enseña."""
    from scraper.estado import texto_estado
    t = [{"id": "A", "que": "a", "estado": "hecha", "prueba": "tests/test_tareas.py", "aceptada": 1}, {"id": "B", "que": "b", "estado": "hecha", "sin_prueba": "se ve"},
         {"id": "C", "que": "cabecera nueva", "estado": "en_curso", "orden": 1, "bloque": "1", "valida": "x", "cambios": ["site/"], "publicada": "2026-12-23"},
         {"id": "D", "que": "contar compases", "estado": "descartada", "motivo": "No aporta"}, {"id": "E", "que": "e", "estado": "descartada", "motivo": "El usuario no la quiere (mensaje 479)"}]
    c = tareas.cuentas(t)
    assert (c["hechas"], c["con_prueba"], c["aceptadas"]) == (2, 1, 1) and [x["id"] for x in c["esperan"]] == ["C"] and [x["id"] for x in c["sin_preguntar"]] == ["D"]
    assert (c["cerradas"], c["por_revisar"]) == (4, 4) and tareas.cuentas([{**t[1], "revisada": "2027-01-02"}])["por_revisar"] == 0
    assert tareas.problemas(t) == []
    assert tareas.problemas([{**t[0], "aceptada": 99999}]) == ["A: aceptada sin un mensaje del usuario que lo diga (99999)"]
    e = texto_estado({}, None, tareas.abiertas(t), [], "ahora", None, c)
    assert "4 de las 4 tareas cerradas, por volver a comprobar" in e
    assert "**1 aceptadas por ti**" in e and "- C (en la web desde el 2026-12-23): cabecera nueva" in e and "- D: contar compases" in e and "- E:" not in e
