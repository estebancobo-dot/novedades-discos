from scraper import tareas


def test_todas_las_tareas_dicen_como_se_comprueban():
    t, pasos = tareas.cargar()
    assert len(t) >= 50
    assert not tareas.problemas(t, pasos)


# Convenio de rutas en `cambios` de las tareas NO hechas (las hechas quedan exentas):
#   ruta normal  → debe existir en el repo;
#   nuevo:<ruta> → fichero o carpeta que la tarea va a crear: NO debe existir aún (si existe, quitar el prefijo);
#   datos:<ruta> → fichero que vive solo en la rama `datos` (no está en main);
#   o bien la `nota` de la tarea dice «ruta antigua <ruta>: pendiente de actualizar» (ruta borrada sin equivalente claro).
def _rutas_rotas():
    import pathlib
    raiz = pathlib.Path(__file__).resolve().parent.parent
    t, _ = tareas.cargar()
    rotas = []
    for x in t:
        if x.get("estado") == "hecha":
            continue
        nota = x.get("nota") or ""
        for c in x.get("cambios") or []:
            existe = (raiz / c.split(":", 1)[1] if c.startswith(("nuevo:", "datos:")) else raiz / c).exists()
            if c.startswith("nuevo:"):
                ruta = c.split(":", 1)[1].rstrip("/")
                existe = any(f == ruta or f.startswith(ruta + "/") for f in _versionados())   # un fichero generado e ignorado por git no cuenta
                if existe:
                    rotas.append((x["id"], c, "ya existe: quitar «nuevo:»"))
            elif c.startswith("datos:"):
                continue
            elif not existe and f"ruta antigua {c}: pendiente de actualizar" not in nota:
                rotas.append((x["id"], c, "no existe"))
    return rotas


def _versionados():
    import pathlib, subprocess
    return subprocess.run(["git", "ls-files"], cwd=str(pathlib.Path(__file__).resolve().parents[1]), capture_output=True, text=True, check=True).stdout.splitlines()


def test_tareas_no_hechas_citan_rutas_que_existen():
    assert not _rutas_rotas()


# N9.318: una tarea hecha exige una prueba (`prueba:`); las anteriores al campo están en una lista explícita
def test_tarea_hecha_sin_prueba_falla_salvo_las_toleradas(monkeypatch):
    t, pasos = tareas.cargar()
    assert not tareas.problemas(t, pasos)                               # hoy: todas las hechas sin prueba están en la lista
    nueva = {"id": "ZZ.1", "orden": 0, "paso": t[0]["paso"], "que": "x", "cambios": ["scraper/tareas.py"], "valida": "v", "estado": "hecha"}
    assert any("ZZ.1" in m and "prueba" in m for m in tareas.problemas(t + [nueva], pasos))
    nueva["prueba"] = "tests/test_tareas.py::test_tarea_hecha_sin_prueba_falla_salvo_las_toleradas"
    assert not any("ZZ.1" in m for m in tareas.problemas(t + [nueva], pasos))
    nueva["prueba"] = "tests/no_existe.py"
    assert any("no_existe" in m for m in tareas.problemas(t + [nueva], pasos))


def test_auditar_lista_las_hechas_sin_prueba(capsys):
    assert tareas.mostrar_auditoria() == 0
    assert "sin prueba:" in capsys.readouterr().out
