"""N7.4: la carga larga se para sola antes del límite de GitHub, para que se guarde lo hecho."""
import pathlib
import glob
import json
import os
import re

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_la_recogida_se_para_sola_antes_del_limite_del_trabajo():
    txt = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    wf = yaml.safe_load(txt)
    limite_trabajo = wf["jobs"]["datos"]["timeout-minutes"]
    from scraper.config import cargar_config      # N9.450: los minutos salen de la configuración
    assert "timeout --preserve-status -s TERM ${MIN}m" in txt and "['persistencia']['limite_carga_min']" in txt
    # parada ordenada (90 s) + empaquetar y guardar la caché + validación con su tope: tiene que caber antes de que corte GitHub (360)
    val = next(p for p in wf["jobs"]["datos"]["steps"] if p.get("id") == "validacion")["timeout-minutes"]
    assert int(cargar_config()["persistencia"]["limite_carga_min"]) + 20 + val <= limite_trabajo < 360
    assert "tests/e2e/web_paralelo.sh" in txt     # N9.434
    assert "-eq 124" in txt                      # el paro a propósito no es un fallo
    # y la memoria de páginas se guarda siempre, también si algo falla
    guardar = [p for p in wf["jobs"]["datos"]["steps"] if str(p.get("uses", "")).startswith("actions/cache/save")]
    assert guardar and str(guardar[0].get("if")).startswith("always()")


def _pasos():
    return _wf("semanal.yml")["jobs"]["datos"]["steps"]


def test_la_parada_por_tiempo_no_es_un_exito_silencioso():
    """N9.84/A4: el paso distingue 0 (ok), 75/124/143 (parcial, con aviso y resumen visibles) y otro (fallo, el paso falla)."""
    paso = next(p for p in _pasos() if p.get("id") == "fases")
    run = paso["run"]
    assert "--preserve-status" in run and "-eq 75" in run and "-eq 124" in run
    assert "::warning title=Carga PARCIAL" in run and "GITHUB_STEP_SUMMARY" in run
    assert "resultado=ok" in run and "resultado=parcial" in run and "resultado=fallo" in run
    assert re.search(r"resultado=fallo.*\n\s*exit \$c", run), "un fallo de verdad hace fallar el paso"
    resumen = next(p for p in _pasos() if str(p.get("name", "")).startswith("Resumen"))["run"]
    assert "PARCIAL" in resumen


def test_la_validacion_tras_la_parada_sube_y_si_no_puede_falla_a_la_vista():
    """D.0.3: tras una parada a los 320 min quedan ficheros sin guardar; `git pull --rebase` sin autostash fallaba 3 veces y todo salía en verde."""
    val = next(p for p in _pasos() if str(p.get("name", "")).startswith("Validación automática"))
    assert "--autostash" in val["run"] and "exit 1" in val["run"] and "::error" in val["run"]
    assert "steps.fases.outputs.resultado" in val["if"] and "'parcial'" in val["if"], "se valida tras terminar o parar a propósito, no tras un fallo temprano"
    # D.5.2/D.7.1-4: el paso lleva continue-on-error, así que otro paso posterior tiene que poner la ejecución en rojo si no subió
    assert val.get("id") == "validacion" and "sin_subir=si" in val["run"]
    pasos = _pasos()
    chk = next(p for p in pasos if p.get("name") == "Comprobar que la validación se subió")
    assert "steps.validacion.outputs.sin_subir == 'si'" in chk["if"] and "exit 1" in chk["run"] and chk["if"].startswith("always()")
    assert pasos.index(chk) > pasos.index(val)
    assert "steps.validacion.outcome == 'failure'" in chk["if"], "cortada a los 20 min o caída antes de subir, la carga salía en verde"


def test_la_cache_de_actions_es_un_solo_fichero_y_se_comprueba_que_se_guardo():
    """N9.84/A1: con 127.000 ficheros `actions/cache/save` reventaba («Maximum call stack size exceeded») y salía en verde."""
    pasos = _pasos()
    for p in pasos:
        if str(p.get("uses", "")).startswith(("actions/cache/save", "actions/cache/restore")):
            ruta = str(p["with"]["path"])
            assert ruta.strip().endswith((".tar.zst", ".jsonl.gz", ".db")) and "\n" not in ruta.strip(), "una sola ruta: un solo fichero (el .db ya guarda cada disco comprimido), no carpetas con miles de ficheros"
    texto = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    assert "tar -I 'zstd -T0 -3' -cf" in texto and "tar -I zstd -xf" in texto
    ultimo = pasos[-1]
    assert "Comprobar que la caché se guardó" in ultimo["name"] and "actions/caches?key=" in ultimo["run"] and "exit 1" in ultimo["run"]
    assert pasos.index(ultimo) > next(i for i, p in enumerate(pasos) if str(p.get("uses", "")).startswith("actions/cache/save"))


def test_publicar_regenera_la_web_entera_sin_esperar_a_la_carga():
    """N9.84/A19: scraper.web completo (7,5 s) en publicar.yml, que tiene su propia cola; antes solo la previa."""
    txt = open(os.path.join(RAIZ, ".github/workflows/publicar.yml"), encoding="utf-8").read()
    sin_comentarios = "\n".join(l.split("#")[0] for l in txt.splitlines())
    assert re.search(r"python -m scraper\.web\s*$", sin_comentarios, re.M) and "--previa" not in sin_comentarios
    assert txt.index("scraper.ramas superponer") < txt.index("python -m scraper.web") < txt.index("upload-pages-artifact")


def test_publicar_regenera_la_web_con_url_web():
    """Revisión 13-dic: scraper.web sin URL_WEB deja sin canonical, og:url, RSS con enlaces a la web, sitemap y robots.txt."""
    pasos = _wf("publicar.yml")["jobs"]["publicar"]["steps"]
    paso = next(p for p in pasos if "python -m scraper.web" in str(p.get("run", "")))
    assert "github.io" in str(paso.get("env", {}).get("URL_WEB", ""))


def test_aviso_no_interpola_el_evento_dentro_de_la_orden_y_dice_si_es_parcial():
    """N9.84/A14+A16."""
    txt = open(os.path.join(RAIZ, ".github/workflows/aviso.yml"), encoding="utf-8").read()
    run = "\n".join(p["run"] for p in _wf("aviso.yml")["jobs"]["avisar"]["steps"] if "run" in p)
    assert "${{" not in run, "los valores del evento van por env:, no dentro del script"
    assert "scraper.aviso" in run and "Pasos que fallaron" in txt


def test_avisa_de_todo_lo_que_falla_sin_que_nadie_mire():
    """26-dic: 9 publicaciones en rojo y 2 cortadas por tiempo sin aviso: no se escuchaban. Fuera, lo que se lanza a mano y el propio aviso."""
    import glob
    nombres = {_wf(os.path.basename(p))["name"] for p in glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml"))}
    aviso = _wf("aviso.yml")
    assert set(aviso[True]["workflow_run"]["workflows"]) == nombres - {aviso["name"], _wf("mutacion.yml")["name"]}
    assert "'cancelled'" in aviso["jobs"]["avisar"]["if"] and "'timed_out'" in aviso["jobs"]["avisar"]["if"]


def test_ninguna_descarga_de_git_se_queda_colgada():
    """26-dic: un `git fetch` estuvo 45 minutos callado y paró la cola de publicación."""
    import glob
    for p in glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml")):
        w = _wf(os.path.basename(p))
        if "actions/checkout" in str(w["jobs"]) or "git fetch" in str(w["jobs"]):
            assert w["env"] == {"GIT_HTTP_LOW_SPEED_LIMIT": 1000, "GIT_HTTP_LOW_SPEED_TIME": 60}, os.path.basename(p)


def test_un_programa_que_falla_no_se_esconde_dentro_de_echo():
    """`echo "x=$(programa)"` sale bien aunque el programa falle: la clave de la caché de los volcados quedaba vacía."""
    import glob
    mal = [(os.path.basename(p), ln.strip()) for p in glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml"))
           for ln in open(p, encoding="utf-8") if re.search(r'echo "\w+=\$\(python', ln)]
    assert not mal, mal


# ---- N1.4–N1.6 (7-dic-2026): publicar la web no espera a las cargas de datos ----
def _wf(nombre):
    import yaml
    return yaml.safe_load(open(os.path.join(RAIZ, ".github/workflows", nombre), encoding="utf-8").read())


def test_publicar_tiene_su_propia_cola_distinta_de_la_de_datos():
    pub, sem = _wf("publicar.yml"), _wf("semanal.yml")
    cola, vigila = (pub["jobs"][j]["concurrency"] for j in ("publicar", "comprobar"))
    assert cola["group"] == "publicar" and cola["cancel-in-progress"] is False and "concurrency" not in pub
    assert "'datos'" in sem["concurrency"]["group"] and cola["group"] not in sem["concurrency"]["group"]     # humo tiene su cola, el resto «datos»
    # 26-dic: comprobar la web publicada (10 min) no hace esperar a la siguiente publicación, y si sale otra versión se comprueba esa
    assert vigila == {"group": "comprobar-publicada-${{ matrix.parte }}", "cancel-in-progress": True} and pub["jobs"]["comprobar"]["needs"] == "publicar"
    assert "tests/e2e" not in str(pub["jobs"]["publicar"]["steps"]) and len([p for p in pub["jobs"]["comprobar"]["steps"] if "tests/e2e/" in str(p.get("run"))]) == 8
    # N9.680: repartido en tres máquinas; cada paso corre en alguna, y las pantallas, en los dos idiomas de siempre
    partes, pasos = pub["jobs"]["comprobar"]["strategy"]["matrix"]["parte"], [p for p in pub["jobs"]["comprobar"]["steps"] if "tests/e2e/" in str(p.get("run"))]
    assert partes == ["medidas", "huecos", "largas", "gestos", "enlaces", "movil-es", "movil-en"] and pub["jobs"]["comprobar"]["strategy"]["fail-fast"] is False
    assert [next((x for x in partes if f"matrix.parte == '{x}'" in p["if"]), "") for p in pasos] == ["medidas", "medidas", "huecos", "largas", "gestos", "enlaces", "medidas", ""]
    assert "--project=${{ matrix.parte }}" in pasos[7]["run"] and pasos[7]["if"] == "startsWith(matrix.parte, 'movil-')"
    assert 'startswith("comprobar") | not' in open(os.path.join(RAIZ, ".github/workflows/aviso.yml"), encoding="utf-8").read(), "si se corta por otra publicación más nueva, no se avisa"


def test_la_semanal_ya_no_despliega_ni_se_lanza_por_cambios_de_la_web():
    texto = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    sem = _wf("semanal.yml")
    assert "deploy-pages" not in texto and "upload-pages-artifact" not in texto
    assert "push" not in sem[True] and set(sem["jobs"]) == {"datos", "humo"}


def test_publicar_se_lanza_con_cambios_de_la_web_a_mano_y_desde_publicar_rama():
    pub = _wf("publicar.yml")
    assert pub[True]["push"]["paths"] == ["site/**"] and "workflow_dispatch" in pub[True]
    rama = open(os.path.join(RAIZ, ".github/workflows/publicar-rama.yml"), encoding="utf-8").read()
    assert "workflows/publicar.yml/dispatches" in rama and "semanal.yml/dispatches" not in rama
    assert "publicar.yml/dispatches" in open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()


def test_publicar_rama_no_empuja_a_la_rama_de_trabajo():
    """N1.7: la fusión a main la hace GitHub en el servidor; el workflow no hace `git push` (evita chocar con la sesión)."""
    t = open(os.path.join(RAIZ, ".github/workflows/publicar-rama.yml"), encoding="utf-8").read()
    assert "git push" not in "\n".join(l for l in t.splitlines() if not l.strip().startswith("#"))
    assert "estado_pipeline" not in t, "ya no espera a ninguna carga de datos"
    assert "pulls/$n/merge" in t and "publicar.yml/dispatches" in t
    assert "for i in 1 2 3 4 5 6 7 8" in t, "la fusión se reintenta: una petición recién abierta aún no sabe si se puede fusionar"


def test_las_cargas_de_datos_trabajan_solo_en_la_rama_datos():
    """N1.2: semanal.yml hace checkout de `datos`, trae el código de main y no sube nunca a la rama de código."""
    wf = yaml.safe_load(open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read())
    pasos = wf["jobs"]["datos"]["steps"]
    co = next(p for p in pasos if str(p.get("uses", "")).startswith("actions/checkout"))
    assert co["with"]["ref"] == "datos"
    txt = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    assert "scraper.ramas sincronizar" in txt
    assert not re.search(r"git push[^\n]*(main|claude/)", txt), "la carga no puede subir a main ni a la rama de código"
    assert "-f ref=main" in txt and "publicar.yml/dispatches" in txt      # y al acabar pide publicar con main + datos


def test_publicar_pone_los_datos_de_datos_sobre_el_codigo_de_main():
    txt = open(os.path.join(RAIZ, ".github/workflows/publicar.yml"), encoding="utf-8").read()
    assert "ref: main" in txt and "git fetch -q --depth=1 origin datos" in txt and "scraper.ramas superponer" in txt
    assert txt.index("scraper.ramas superponer") < txt.index("upload-pages-artifact")   # antes de empaquetar la web


def test_las_pruebas_ponen_encima_los_datos_de_datos_antes_de_probar():
    """N1.3/N1.8: el código no guarda datos generados, así que cada sitio que prueba los trae de la rama `datos`."""
    for wf in ("pruebas.yml", "publicar-rama.yml"):
        txt = open(os.path.join(RAIZ, ".github/workflows", wf), encoding="utf-8").read()
        assert "scraper.ramas superponer" in txt and re.search(r"git fetch -q( --no-filter)?( --depth=1)? origin datos", txt), wf
    pr = open(os.path.join(RAIZ, ".github/workflows/pruebas.yml"), encoding="utf-8").read()
    assert "branches-ignore: [datos, datos-humo]" in pr, "las cargas suben fase a fase a `datos`: no se prueban"


def test_apuntar_peticiones_o_tareas_no_lanza_las_pruebas():
    """13-dic: un envío que solo toca documentación, peticiones o tareas no gasta pruebas; si lleva código, sí corren."""
    wf = yaml.safe_load(open(os.path.join(RAIZ, ".github/workflows/pruebas.yml"), encoding="utf-8").read())
    ign = wf[True]["push"]["paths-ignore"]          # `on:` lo lee YAML como True
    assert {"docs/**", "data/peticiones.yaml", "data/tareas.yaml"} <= set(ign)
    assert not any(x.startswith(("scraper", "site", "tests", ".github")) for x in ign), "el código nunca se ignora"


def test_ningun_setup_python_con_cache_pip_sin_cache_dependency_path():
    """N9.84/A17: sin `cache-dependency-path` el glob recorre todo el repositorio y revienta con «Maximum call stack size exceeded»
    (#94 y #95 fallaron enteras en 1 s). Si alguien lo reintroduce, esta prueba falla en `Pruebas`."""
    for nombre in sorted(os.listdir(os.path.join(RAIZ, ".github/workflows"))):
        if not nombre.endswith(".yml"):
            continue
        for job in (_wf(nombre).get("jobs") or {}).values():
            for paso in job.get("steps") or []:
                if str(paso.get("uses", "")).startswith("actions/setup-python") and (paso.get("with") or {}).get("cache"):
                    assert (paso["with"]).get("cache-dependency-path"), f"{nombre}: setup-python con cache sin cache-dependency-path"


def test_a14_permisos_minimos_y_sin_evento_dentro_de_run():
    """N9.81-A14: `semanal` ya no pide pages/id-token (publica `publicar.yml`) y ningún `run:` interpola `github.event.*` (se pasa por `env`)."""
    perm = _wf("semanal.yml")["permissions"]
    assert "pages" not in perm and "id-token" not in perm
    for nombre in sorted(os.listdir(os.path.join(RAIZ, ".github/workflows"))):
        if not nombre.endswith(".yml"):
            continue
        for job in (_wf(nombre).get("jobs") or {}).values():
            for paso in job.get("steps") or []:
                assert "${{ github.event." not in str(paso.get("run", "")), f"{nombre}: github.event dentro de run:"
                assert "${{ inputs." not in str(paso.get("run", "")), f"{nombre}: inputs dentro de run:"


def test_a5_parada_parcial_relanza_con_tope():
    """N9.81-A5: tras una parada parcial se pide otra ejecución `reanudar` (sin esperar al cron), con tope de 4 seguidas."""
    wf = _wf("semanal.yml")
    assert "reanudar" in wf[True]["workflow_dispatch"]["inputs"]["modo"]["options"]
    paso = next(p for p in _pasos() if str(p.get("name", "")).startswith("Relanzar"))
    assert "parcial" in paso["if"] and "-ge 4" in paso["run"] and "modo=reanudar" in paso["run"]
    assert "${{" not in paso["run"], "valores por env"
    fases = next(p for p in _pasos() if p.get("id") == "fases")["run"]
    assert '"$MODO" = "reanudar"' in fases and "--solo-reanudar" in fases


# ---- N9.81-H (13-dic-2026): prueba de humo y volcados ----
def test_el_modo_humo_tiene_su_trabajo_su_cola_y_no_publica_ni_toca_datos():
    """modo=humo: otro trabajo (el de datos no corre), cola «humo», solo `--humo --subir-humo` (rama datos-humo), sin guardar caché ni pedir publicar."""
    sem = _wf("semanal.yml")
    assert "humo" in sem[True]["workflow_dispatch"]["inputs"]["modo"]["options"]
    assert "!= 'humo'" in sem["jobs"]["datos"]["if"] and sem["jobs"]["humo"]["if"] == "inputs.modo == 'humo'"
    assert "humo" in sem["concurrency"]["group"]
    h = sem["jobs"]["humo"]
    assert h["timeout-minutes"] <= 45
    texto = "\n".join(str(p.get("run", "")) for p in h["steps"])
    assert "scraper.pipeline --humo --subir-humo" in texto
    assert "git push" not in texto and "publicar.yml" not in texto and "--git" not in texto
    assert not [p for p in h["steps"] if str(p.get("uses", "")).startswith("actions/cache/save")]
    assert [p for p in h["steps"] if str(p.get("uses", "")).startswith("actions/cache/restore")]
    # la rama de humo no lanza las pruebas de código
    assert "datos-humo" in _wf("pruebas.yml")[True]["push"]["branches-ignore"]


def test_el_humo_prueba_el_codigo_de_la_rama_y_no_el_copia_vieja_de_datos():
    """13-dic-2026 (run 49112199416): `scraper.ramas` de la rama `datos` no conocía `--base` y trajo el código de main (sin humo): la
    prueba leyó ~80 fuentes 32 min. Ahora se pone primero el código de la rama en el árbol, se sincroniza con ese SHA, se comprueba
    y se pasa el SHA a la prueba (HUMO_CODIGO_SHA), que lo vuelve a comprobar al arrancar."""
    pasos = _wf("semanal.yml")["jobs"]["humo"]["steps"]
    paso = next(p for p in pasos if "ramas sincronizar" in str(p.get("run", "")))
    r = paso["run"]
    assert "FETCH_HEAD" not in r.replace('rev-parse FETCH_HEAD', ''), "se sincroniza con un SHA fijo, no con FETCH_HEAD"
    assert r.index('git checkout "$SHA" -- scraper') < r.index("ramas sincronizar"), "primero el código de la rama (su ramas.py), luego sincronizar"
    assert '--base="$SHA"' in r and "git diff --quiet" in r and "scraper/humo.py" in r and "^humo:" in r and "exit 1" in r
    assert "HUMO_CODIGO_SHA=$SHA" in r and "GITHUB_ENV" in r
    assert pasos.index(paso) < next(i for i, p in enumerate(pasos) if "scraper.pipeline --humo" in str(p.get("run", "")))


def test_volcados_baja_el_volcado_una_vez_a_la_semana_y_lo_guarda_en_la_cache_no_en_git():
    wf = _wf("volcados.yml")
    assert wf[True]["schedule"] and "workflow_dispatch" in wf[True]
    texto = open(os.path.join(RAIZ, ".github/workflows/volcados.yml"), encoding="utf-8").read()
    sin = "\n".join(l.split("#")[0] for l in texto.splitlines())
    assert "scraper.volcado_mb descargar" in sin and "actions/cache/save" in sin and "git push" not in sin and "git commit" not in sin
    assert wf["permissions"] == {"contents": "read"} and wf["concurrency"]["group"] == "volcados"
    claves = [p.get("with", {}).get("key", "") for p in wf["jobs"]["volcado"]["steps"] if "with" in p]
    assert any(k.startswith("volcado-mb-") for k in claves)


def test_volcados_reconoce_lo_que_construyo_forzando():
    """Con `forzar` la clave acaba en el número de la ejecución: `cache-hit` (clave exacta) decía que no estaba y volvía a bajar 9 GB."""
    pasos = [p for j in _wf("volcados.yml")["jobs"].values() for p in j["steps"]]
    mira = {p["id"]: p["with"] for p in pasos if (p.get("with") or {}).get("lookup-only")}
    guarda = {p["with"]["path"]: p["with"]["key"] for p in pasos if "cache/save" in p.get("uses", "")}
    assert len(mira) == 3 and all(guarda[w["path"]].startswith(w["key"] + "${{ inputs.forzar") for w in mira.values())
    for i in mira:
        assert [p["if"] for p in pasos if f"steps.{i}.outputs" in str(p.get("if"))] == [f"steps.{i}.outputs.cache-matched-key == '' || inputs.forzar"]


def test_el_indice_de_artistas_tiene_su_propio_tiempo_y_no_depende_de_los_detalles():
    """27-dic: detrás de los detalles, en el mismo trabajo, se quedaba sin tiempo; y sin él cada artista de la carga se pregunta por la API."""
    j = _wf("volcados.yml")["jobs"]
    texto = {n: str(j[n]["steps"]) for n in j}
    assert "scraper.volcado_artistas" in texto["artistas"] and "scraper.volcado_artistas" not in texto["volcado"] and "scraper.detalles_mb" in texto["volcado"]
    assert j["artistas"]["needs"] == "volcado" and "!cancelled()" in j["artistas"]["if"] and "steps.ultimo" not in texto["artistas"]
    trae = next(p["with"] for p in j["artistas"]["steps"] if "cache/restore" in p.get("uses", ""))
    guarda = next(p["with"] for p in j["volcado"]["steps"] if "cache/save" in p.get("uses", "") and p["with"]["path"] == trae["path"])
    assert trae["key"] == guarda["key"].replace("steps.ultimo", "needs.volcado")          # el que se acaba de construir, también con `forzar`


def test_los_paquetes_del_iphone_no_se_reintentan_a_la_vez():
    """27-dic: `timeout` corta npx pero no el apt que lanzó; el segundo intento chocaba con su cerrojo. Los reintentos son de apt."""
    r = next(p["run"] for p in _wf("pruebas.yml")["jobs"]["web"]["steps"] if "install webkit" in p.get("run", ""))
    bucle = r[r.index("for i in"):r.index("done")]
    assert "--with-deps" not in r and "install-deps" not in bucle and r.count("install-deps webkit") == 1 and "Acquire::Retries" in r


def test_pruebas_cancela_la_ejecucion_anterior_de_la_misma_rama():
    """D.7.5-1: dos envíos seguidos no ejecutan dos veces todo."""
    c = _wf("pruebas.yml")["concurrency"]
    assert "github.ref" in c["group"] and c["cancel-in-progress"] is True


def test_pruebas_web_corre_en_jobs_paralelos_y_publicar_rama_reutiliza_su_resultado():
    """N9.109-CI / N9.103-7.8: los trozos A, B, C de web.mjs y la fluidez son jobs paralelos (nada se quita), y publicar-rama
    reutiliza el resultado del navegador solo si lo unido tiene el mismo contenido que ya probó Pruebas."""
    web = _wf("pruebas.yml")["jobs"]["web"]
    assert set(web["strategy"]["matrix"]["parte"]) == {"A", "B", "C", "fluidez", "fluidez-2", "pantallas", "pantallas-2", "pantallas-3", "iphone", "iphone-2",
                                                        "recorrer-1", "recorrer-2", "recorrer-3", "inventario-1", "inventario-2", "inventario-3", "inventario-4", "averias-1", "averias-2", "averias-3"}
    assert '--parte "${PARTE#recorrer-}/3"' in next(p["run"] for p in web["steps"] if "recorrer.cjs" in str(p.get("run"))), "N9.699: entre las tres máquinas, todos los recorridos"
    assert '--parte "${PARTE#inventario-}/4"' in next(p["run"] for p in web["steps"] if "inventario.cjs" in str(p.get("run"))), "mensaje 702: entre las cuatro, todas las pantallas"
    assert '--parte "${PARTE#averias-}/3"' in next(p["run"] for p in web["steps"] if "cortes.cjs" in str(p.get("run"))), "mensaje 702: entre las tres, todas las pantallas"
    juntar = next(p["run"] for p in _wf("pruebas.yml")["jobs"]["cobertura"]["steps"] if "juntar.cjs" in str(p.get("run")))
    assert "/tmp/cobertura 7 " in juntar, "mensaje 701: se suman las siete máquinas; si falta una, en rojo"
    trozos = [sorted(re.findall(r"'(\d/\d)'", p["run"])) for p in web["steps"] if "--shard" in str(p.get("run"))]
    assert trozos == [["1/3", "2/3", "3/3"], ["1/2", "2/2"]], "todos los trozos, uno en cada máquina: si falta uno, sus pantallas no las prueba nadie"
    assert web["strategy"]["fail-fast"] is False
    txt = open(os.path.join(RAIZ, ".github/workflows/pruebas.yml"), encoding="utf-8").read()
    assert "WEB_PARTE=${{ matrix.parte }} node tests/e2e/web.mjs" in txt and "fluidez.cjs" in txt
    assert "validacion_web-${{ matrix.parte }}" in txt
    assert "playwright test -c tests/e2e/pantallas" in txt
    proyectos = re.findall(r"name: '([\w-]+)'", open(os.path.join(RAIZ, "tests/e2e/pantallas/playwright.config.cjs"), encoding="utf-8").read())
    assert len(proyectos) == 5 and sorted(re.findall(r"--project=([\w-]+)", txt)) == sorted(proyectos), "cada tamaño, idioma y motor se prueba una vez"
    assert "playwright test -c tests/e2e/pantallas" in open(os.path.join(RAIZ, ".github/workflows/publicar.yml"), encoding="utf-8").read(), "N9.565: también contra la web publicada"
    pub = open(os.path.join(RAIZ, ".github/workflows/publicar-rama.yml"), encoding="utf-8").read()
    assert "validacion_web-*" in pub and "github.event.workflow_run.head_sha" in pub
    assert "tests/e2e/web_paralelo.sh site" in pub, "con otro contenido se sigue probando en el navegador"
    assert 'git diff --quiet "$SHA_PROBADO" HEAD' in pub, "N9.516: por SHA no coincidía nunca (main lleva la fusión anterior)"


def test_un_apunte_no_repite_la_prueba_en_navegador():
    """N9.680: 7 de 24 fusiones repitieron 5 min de navegador porque la rama llevaba después un cambio en data/tareas.yaml. Lo que no cuenta es, en los dos pasos, lo que no lanza Pruebas."""
    wf = _wf("pruebas.yml")
    ignora = {x.removesuffix("/**") for x in (wf.get("on") or wf[True])["push"]["paths-ignore"]}
    ordenes = [o for p in _wf("publicar-rama.yml")["jobs"]["fusionar"]["steps"] for o in re.findall(r'git diff --quiet "\$SHA_PROBADO" (?:HEAD|FETCH_HEAD)(.*?); then', str(p.get("run")))]
    assert len(ordenes) == 2 and all(set(re.findall(r"':\(exclude\)([^']+)'", o)) == ignora for o in ordenes)


def test_la_fusion_no_se_baja_las_ramas_enteras():
    """N9.680: con `fetch-depth: 0` el checkout traía la historia de `datos`, que nadie mira ahí: 74 s de los 3,6 min de una fusión."""
    pasos = _wf("publicar-rama.yml")["jobs"]["fusionar"]["steps"]
    assert "fetch-depth" not in pasos[0]["with"]
    orden = pasos[1]["run"]
    assert "--unshallow" in orden and "refs/heads/main:" in orden and "refs/heads/$RAMA:" in orden, "sin la historia de las dos no se puede unir main"


def test_un_paso_informativo_que_falla_se_ve():
    """N9.680: `continue-on-error` deja el paso en verde; la medida del iPhone estuvo rota días sin que se viera."""
    for t in _wf("pruebas.yml")["jobs"].values():
        for i, p in enumerate(t["steps"]):
            if p.get("continue-on-error"):
                assert f"steps.{p['id']}.outcome != 'success'" in t["steps"][i + 1]["if"] and "::warning" in t["steps"][i + 1]["run"]


# ---- N9.302 / N9.303 (21-dic-2026): infraestructura de la carga (informes 06-infra y ea-01) ----
def _pasos_datos():
    return _wf("semanal.yml")["jobs"]["datos"]["steps"]


def _indice(pasos, f):
    return next(i for i, p in enumerate(pasos) if f(p))


def test_la_cache_de_actions_se_guarda_antes_de_validar():
    """06-infra H8: la validación (6-10 min) iba antes que el guardado y, si GitHub cortaba el trabajo, se perdían las páginas leídas."""
    pasos = _pasos_datos()
    val = _indice(pasos, lambda p: p.get("id") == "validacion")
    emp = _indice(pasos, lambda p: p.get("id") == "cache_empaquetar")
    gua = _indice(pasos, lambda p: str(p.get("uses", "")).startswith("actions/cache/save"))
    assert emp < gua < val
    assert str(pasos[emp].get("if")).startswith("always()") and str(pasos[gua].get("if")).startswith("always()")
    # 26-dic: con la copia abierta a medias se guardaba el trozo (601 páginas de 2.000 en la prueba) y la carga siguiente partía de él
    abre = _indice(pasos, lambda p: p.get("id") == "descomprimir")
    assert abre < emp and "steps.descomprimir.outcome == 'success'" in pasos[emp]["if"] and "empaquetada == 'si'" in pasos[gua]["if"]
    assert pasos[-1]["name"].startswith("Comprobar que la caché se guardó")


def test_una_carga_con_la_web_rota_sale_en_rojo_sin_dejar_de_publicar_los_datos():
    """N9.497: las 23 cargas del 14 al 22-dic que probaron la web fallaron y salieron en verde (`|| echo`)."""
    pasos = _pasos_datos()
    val = _indice(pasos, lambda p: p.get("id") == "validacion")
    pub = _indice(pasos, lambda p: "publicar.yml/dispatches" in str(p.get("run", "")))
    rojo = _indice(pasos, lambda p: "outputs.navegador" in str(p.get("if", "")))
    assert "navegador=mal" in pasos[val]["run"] and val < pub < rojo
    assert "always()" in pasos[rojo]["if"] and "exit 1" in pasos[rojo]["run"]


def test_la_validacion_tiene_su_propio_tope_de_tiempo():
    val = next(p for p in _pasos_datos() if p.get("id") == "validacion")
    assert 5 <= val["timeout-minutes"] <= 20


def test_los_workflows_de_main_se_ponen_en_datos_sin_commit_ni_indice():
    """`ramas sincronizar` no toca .github/: validar.py y web.mjs leían workflows viejos. Se traen de main solo a la carpeta de trabajo."""
    pasos = _pasos_datos()
    paso = next(p for p in pasos if "ramas sincronizar" in str(p.get("run", "")))
    r = paso["run"]
    assert "git restore --source=origin/main --worktree -- .github" in r
    assert "update-index --skip-worktree" in r and r.index("ramas sincronizar") < r.index("git restore")
    codigo = "\n".join(l for l in r.splitlines() if not l.strip().startswith("#"))
    assert "git commit" not in codigo and "git add" not in codigo
    assert pasos.index(paso) < _indice(pasos, lambda p: p.get("id") == "fases")


def test_la_auditoria_corre_tras_la_validacion_final_y_se_sube_con_ella():
    run = next(p for p in _pasos_datos() if p.get("id") == "validacion")["run"]
    assert run.index("scraper.validar") < run.index("scraper.auditoria") < run.index("git add -f")
    add = next(l for l in run.splitlines() if l.strip().startswith("git add -f"))
    assert "docs/auditoria-mensajes.md" in add and "data/auditoria_mensajes.json" in add


def test_el_grupo_de_datos_admite_cola_de_relanzados():
    """ea-01 §2.2 (verificado en el changelog de GitHub del 7-may-2026): `queue: max` solo con cancel-in-progress false."""
    c = _wf("semanal.yml")["concurrency"]
    assert c["queue"] == "max" and c["cancel-in-progress"] is False


def test_el_relanzado_conserva_fases_solo_y_fechas():
    """Antes: siempre `modo=reanudar`, que ignora fases/solo/fechas (pipeline.py: --solo-reanudar usa el estado principal)."""
    paso = next(p for p in _pasos_datos() if str(p.get("name", "")).startswith("Relanzar"))
    env, run = paso["env"], paso["run"]
    assert {"MODO", "FASES", "SOLO", "FECHAS"} <= set(env)
    assert '-f modo="$MODO" -f fases="$FASES" -f solo="$SOLO" -f fechas="$FECHAS"' in run
    assert "-f modo=reanudar" in run, "sin parámetros se sigue reanudando como antes"
    assert "${{" not in run and "*[!A-Za-z0-9_,:-]*" in run


def test_pruebas_analiza_los_workflows_con_actionlint_y_zizmor_con_linea_base():
    wf = _wf("pruebas.yml")["jobs"]["workflows"]
    texto = "\n".join(str(p.get("run", "")) for p in wf["steps"])
    assert "actionlint" in texto and "zizmor" in texto and "scripts/lint_workflows.py" in texto
    assert os.path.exists(os.path.join(RAIZ, "data/lint_workflows_base.txt"))
    # solo se instalan en el workflow, nunca en los requisitos locales
    for f in ("requirements.txt", "requirements-dev.txt"):
        assert "zizmor" not in open(os.path.join(RAIZ, f), encoding="utf-8").read().lower()


def test_la_linea_base_de_avisos_falla_solo_con_avisos_nuevos(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("lint_workflows", os.path.join(RAIZ, "scripts/lint_workflows.py"))
    lw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lw)
    act = tmp_path / "a.jsonl"
    act.write_text('{"message":"mal  uso","filepath":".github/workflows/x.yml","line":3}\n', encoding="utf-8")
    zz = tmp_path / "z.json"
    zz.write_text('[{"ident":"unpinned-uses","locations":[{"symbolic":{"key":{"Local":{"verbatim_path":".github/workflows/x.yml"}}}}]}]', encoding="utf-8")
    base = tmp_path / "b.txt"
    base.write_text("# SIN_LINEA_BASE\n", encoding="utf-8")
    assert lw.main([str(act), str(zz), "--base", str(base)]) == 0          # sin línea base: no falla y la imprime
    claves = lw.claves_actionlint(act.read_text()) + lw.claves_zizmor(zz.read_text())
    assert claves == ["actionlint|.github/workflows/x.yml|mal uso", "zizmor|.github/workflows/x.yml|unpinned-uses"]
    base.write_text(lw.escribir_base(claves), encoding="utf-8")
    assert lw.main([str(act), str(zz), "--base", str(base)]) == 0          # los mismos avisos: bien
    act.write_text(act.read_text() * 2, encoding="utf-8")                  # el mismo aviso dos veces: uno nuevo
    assert lw.main([str(act), str(zz), "--base", str(base)]) == 1
    act.write_text("", encoding="utf-8")                                   # un aviso admitido que ya no sale: hay que quitarlo de la lista, o cabe otro nuevo en su sitio
    assert lw.main([str(act), str(zz), "--base", str(base)]) == 1
    # shellcheck pone línea y columna del script en el texto: mover una línea no es un aviso nuevo (N9.516)
    sc = '{"message":"SC2012:info:%d:78: usa find","filepath":".github/workflows/x.yml"}'
    assert not lw.comparar(lw.claves_actionlint(sc % 8), lw.leer_base("1\t" + lw.claves_actionlint(sc % 7)[0])[0])
    # la línea base real del repositorio se puede leer
    lw.leer_base(open(os.path.join(RAIZ, "data/lint_workflows_base.txt"), encoding="utf-8").read())


def test_ninguna_comprobacion_pierde_su_resultado_en_una_tuberia():
    """N9.479: `orden | tee` devuelve el resultado de `tee` (GitHub usa `bash -e`, sin pipefail): del 5 al 21-dic la puerta decía «cerrada» y se publicaba igual."""
    malas = []
    for f in sorted(glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml"))):
        for trabajo in (yaml.safe_load(open(f, encoding="utf-8")).get("jobs") or {}).values():
            for paso in trabajo.get("steps") or []:
                orden = paso.get("run") or ""
                if re.search(r"^\s*(?!#)\S.*\|\s*tee\b", orden, re.M) and "pipefail" not in orden and paso.get("shell") != "bash":
                    malas.append(f"{os.path.basename(f)}: {paso.get('name')}")
    assert not malas, malas
    t = open(os.path.join(RAIZ, ".github/workflows/publicar-rama.yml"), encoding="utf-8").read()
    assert "--puerta --base=/tmp/validacion_base.json > puerta.txt || puerta=$?" in t and 'exit "$puerta"' in t


def test_toda_prueba_de_navegador_la_lanza_alguien():
    """N9.545: siete guiones no los lanzaba nadie; uno de ellos habría visto que Mi música no enseñaba los artistas que sigues."""
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[1]
    lanza = "".join(p.read_text(encoding="utf-8") for p in [*raiz.glob(".github/workflows/*.yml"), *raiz.glob("tests/e2e/*.sh")])
    guiones = {p.name for p in raiz.glob("tests/e2e/*.*js")}
    usados = {g for g in guiones if g in lanza}
    usados |= {g for g in guiones for u in usados if g in (raiz / "tests/e2e" / u).read_text(encoding="utf-8")}
    assert guiones - usados == set()


def test_todos_los_trabajos_tienen_tope_de_tiempo():
    """N9.537: un trabajo sin tope se queda 6 horas colgado y bloquea su cola."""
    import glob
    for p in glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml")):
        with open(p, encoding="utf-8") as f:
            for nombre, t in yaml.safe_load(f)["jobs"].items():
                assert t.get("timeout-minutes"), f"{os.path.basename(p)}: {nombre}"


def test_quien_lanza_las_pantallas_instala_lo_que_piden():
    """22-dic-2026: la prueba de accesibilidad pidió axe-core y publicar.yml no lo instalaba: la comprobación de la web publicada falló sin mirar nada."""
    import glob
    piden = set()
    for p in glob.glob(os.path.join(RAIZ, "tests/e2e/pantallas/*.cjs")):
        with open(p, encoding="utf-8") as f:
            piden |= {m.split("/")[0] for m in re.findall(r"""(?:require|require\.resolve)\(['"]([a-z][^'"]*)['"]\)""", f.read())}
    piden -= {"path", "fs", "http", "os", "url"} | {m for m in piden if m.startswith("node:")}
    with open(os.path.join(RAIZ, "package.json"), encoding="utf-8") as f, open(os.path.join(RAIZ, "package-lock.json"), encoding="utf-8") as g:
        paquete, fijado = json.load(f), json.load(g)["packages"]
    assert not piden - set(paquete["devDependencies"])
    assert all(p.get("integrity") for r, p in fijado.items() if r), "cada paquete lleva su huella: no puede cambiar sin que se note"
    assert {**fijado[""]["devDependencies"], **fijado[""]["optionalDependencies"]} == {**paquete["devDependencies"], **paquete["optionalDependencies"]}
    assert "axe-core" in piden and "playwright" in piden
    for p in glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml")):
        with open(p, encoding="utf-8") as f:
            txt = f.read()
        assert "npm install" not in txt, f"{os.path.basename(p)}: `npm install` trae lo que haya ese día; `npm ci` trae lo de package-lock.json"
        if "tests/e2e/pantallas" in txt:
            assert "npm ci --ignore-scripts" in txt, f"{os.path.basename(p)} no instala lo que pide"


def test_la_copia_de_seguridad_sube_la_nueva_antes_de_borrar_las_viejas():
    """N9.326: la copia anterior a esta nunca llegó a funcionar; si la subida falla no se borra ninguna."""
    from pathlib import Path
    t = (Path(__file__).resolve().parents[1] / ".github/workflows/respaldo.yml").read_text(encoding="utf-8")
    assert 0 < t.index("gh release create") < t.index("gh release delete")


def test_ruff_vigila_el_codigo_sin_uso():
    """N9.547: había ocho módulos y una docena de importaciones que nadie usaba; la herramienta estándar lo mira en cada subida."""
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[1]
    assert "ruff check scraper scripts tests" in (raiz / ".github/workflows/pruebas.yml").read_text(encoding="utf-8")
    assert "ruff==" in (raiz / "requirements-dev.txt").read_text(encoding="utf-8") and '"F"' in (raiz / "ruff.toml").read_text(encoding="utf-8")


def test_un_paso_informativo_no_puede_parar_la_publicacion():
    """22-dic: un paso con `continue-on-error` sin tiempo propio se colgó y canceló el trabajo entero."""
    from pathlib import Path
    import yaml
    w = yaml.safe_load((Path(__file__).resolve().parents[1] / ".github/workflows/pruebas.yml").read_text(encoding="utf-8"))
    sin = [p.get("name") for t in w["jobs"].values() for p in t["steps"] if p.get("continue-on-error") is True and not p.get("timeout-minutes")]
    assert not sin, sin


def test_la_carga_no_usa_claude():
    """N9.320: el paso no contestaba nada desde el 28-nov y llevaba una contraseña a la carga."""
    from pathlib import Path
    assert "claude" not in (Path(__file__).resolve().parents[1] / ".github/workflows/semanal.yml").read_text(encoding="utf-8").lower()


def _instalar_chromium(tmp_path, npx, node):
    """Ejecuta scripts/instalar_chromium.sh con un `npx` y un `node` falsos; devuelve (código, órdenes que recibió npx, segundos)."""
    import subprocess
    import time
    (tmp_path / "ordenes").write_text("")
    for nombre, cuerpo in (("npx", f'echo "$*" >> {tmp_path}/ordenes\n{npx}'), ("node", node)):
        (tmp_path / nombre).write_text(f"#!/bin/bash\n{cuerpo}\n")
        (tmp_path / nombre).chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "TOPE_CHROMIUM": "1"}
    t0 = time.time()
    r = subprocess.run([os.path.join(RAIZ, "scripts/instalar_chromium.sh")], env=env, capture_output=True)
    return r.returncode, (tmp_path / "ordenes").read_text().split("\n")[:-1], time.time() - t0


def test_la_descarga_del_navegador_se_corta_y_se_reintenta(tmp_path):
    """22-dic: la instalación de Chromium se quedó parada 17 minutos y frenó una publicación ya terminada."""
    n, solo, con = tmp_path / "ordenes", "playwright install chromium", "playwright install --with-deps chromium"
    # la primera descarga se cuelga; la segunda termina: no se toca Ubuntu
    codigo, ordenes, seg = _instalar_chromium(tmp_path, f"[ $(wc -l < {n}) -ge 2 ] || sleep 60", "exit 0")
    assert (codigo, ordenes) == (0, [solo, solo]) and seg < 20
    # baja pero no arranca (faltan librerías): entonces sí los paquetes de Ubuntu
    codigo, ordenes, _ = _instalar_chromium(tmp_path, "exit 0", f"grep -q with-deps {n}")
    assert (codigo, ordenes) == (0, [solo, con])
    # nunca funciona: el paso falla, no se da por bueno
    assert _instalar_chromium(tmp_path, "exit 0", "exit 1")[0] == 1


def test_ningun_workflow_descarga_chromium_por_su_cuenta():
    for f in glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml")):
        assert not re.search(r"playwright install[^\n]*chromium", open(f, encoding="utf-8").read()), f


def test_cada_accion_va_fijada_por_su_numero_exacto():
    """N9.446: con `@v4` un cambio ajeno en la acción entraba solo en la carga. La versión va al lado, en un comentario: dependabot la mantiene."""
    sueltas = []
    for f in glob.glob(os.path.join(RAIZ, ".github/workflows/*.yml")):
        for l in open(f, encoding="utf-8"):
            if (m := re.search(r"\buses:\s*(\S+)(.*)", l)) and not l.strip().startswith("#") and not m[1].startswith("./"):
                if not re.search(r"@[0-9a-f]{40}$", m[1]) or not re.search(r"#\s*v\d", m[2]):
                    sueltas.append(f"{os.path.basename(f)}: {m[1]}")
    assert sueltas == []


def test_lo_que_la_configuracion_dice_que_va_en_la_cache_va_de_verdad():
    """N9.453: config.yaml decía que el almacén de datos viajaba con la caché de Actions y ningún proceso lo guardaba."""
    config = open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8").read()
    dichos = re.findall(r"^\s+\w+:\s*(data/\S+)\s*#.*viaja con la caché", config, re.M)
    empaqueta = next(l for l in open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8") if "rutas=$(ls -d" in l).split()
    assert dichos and [r for r in dichos if not any(r.startswith(c) for c in empaqueta if c.startswith("data/"))] == []


def test_la_validacion_sube_todo_lo_que_reescribe():
    """22-dic: docs/estado.md se reescribía tras validar y no se subía: enseñaba 9 requisitos en rojo cuando ya eran 3."""
    t = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    subida = next(linea for linea in t.splitlines() if "git add -f data/validacion.json" in linea)
    for f in ("data/validacion_web.json", "data/historial_validacion.json", "docs/validacion.md", "docs/estado.md", "docs/auditoria-mensajes.md"):
        assert f" {f}" in subida, f


def test_las_librerias_se_instalan_despues_de_traer_el_codigo_nuevo():
    """22-dic: `datos` lleva una copia vieja de requirements.txt; la carga instalaba esa, traía el código de main y se caía por una librería nueva."""
    texto = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    partes = texto.split("python -m scraper.ramas sincronizar")[1:]
    ordenes = [p for p in partes if p.lstrip(" ").startswith(("\n", "--base="))]          # las órdenes, no los comentarios que lo nombran
    assert len(ordenes) == 2, "la carga y el humo"
    for p in ordenes:
        assert p.split("\n")[1].strip().startswith("pip install -q -r requirements.txt")


def test_lo_que_importa_el_programa_esta_en_requirements():
    """23-dic: `validar` usaba jsonschema, que solo estaba en requirements-dev.txt: Pruebas pasaba (instala los dos) y la publicación se paró."""
    import ast
    import sys
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[1]
    paquete = {"PIL": "pillow", "bs4": "beautifulsoup4", "dateutil": "python-dateutil", "usp": "ultimate-sitemap-parser", "yaml": "pyyaml"}
    puestos = {re.split(r"[=<>\[ ]", x)[0].lower() for x in (raiz / "requirements.txt").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"}
    usa = set()
    for f in (raiz / "scraper").rglob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            usa |= {a.name.split(".")[0] for a in n.names} if isinstance(n, ast.Import) else {n.module.split(".")[0]} if isinstance(n, ast.ImportFrom) and not n.level else set()
    faltan = sorted(m for m in usa - set(sys.stdlib_module_names) - {"scraper"} if paquete.get(m, m).lower().replace("_", "-") not in puestos)
    assert "requests" in usa and not faltan, f"el programa importa algo que no está en requirements.txt: {faltan}"


def test_un_paso_de_fluidez_en_rojo_no_tapa_los_siguientes():
    """26-dic: «Core Web Vitals» no corría si fallaba uno anterior, y su rojo salió dos tandas más tarde."""
    pasos = [p for p in _wf("pruebas.yml")["jobs"]["web"]["steps"] if "node tests/e2e/" in str(p.get("run")) and p.get("if", "").startswith("matrix.parte == 'fluidez")]
    assert len(pasos) >= 5 and not [p["name"] for p in pasos[1:] if "!cancelled()" not in p["if"] and not p.get("continue-on-error")]


def test_no_se_publica_codigo_subido_despues_de_las_pruebas(tmp_path):
    """26-dic: el paso que fusiona cogía la punta de la rama, con lo que se hubiera subido mientras tanto. Se ejecuta el trozo real sobre un repositorio de verdad."""
    import subprocess
    pasos = yaml.safe_load(open(os.path.join(RAIZ, ".github/workflows/publicar-rama.yml"), encoding="utf-8"))["jobs"]
    orden = next(p["run"] for j in pasos.values() for p in j["steps"] if p.get("name") == "Fusionar a main y publicar la web")
    trozo = orden[:orden.index("# N1.7")] + "\necho FUSIONA\n"
    assert '-f sha="$(git rev-parse FETCH_HEAD)"' in orden, "GitHub rechaza la fusión si la rama cambia después de mirarla"
    g = lambda *a, d=tmp_path / "copia": subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()
    (tmp_path / "copia").mkdir()
    g("init", "-q", "--bare", str(tmp_path / "origen"))
    g("init", "-q", "-b", "rama")
    g("remote", "add", "origin", str(tmp_path / "origen"))

    def sube(fichero):
        f = tmp_path / "copia" / fichero
        f.parent.mkdir(exist_ok=True)
        f.write_text(f.read_text() + "x" if f.exists() else "x")
        g("add", "-A"), g("commit", "-qm", fichero), g("push", "-q", "origin", "rama")
        return g("rev-parse", "HEAD")
    corre = lambda sha: subprocess.run(["bash", "-e", "-c", trozo], cwd=tmp_path / "copia", env={**os.environ, "RAMA": "rama", "SHA_PROBADO": sha}, capture_output=True, text=True, check=True).stdout
    probado = sube("scraper/a.py")
    assert "FUSIONA" in corre(probado) and "FUSIONA" in corre("")
    sube("docs/nota.md"), sube("data/tareas.yaml")
    assert "FUSIONA" in corre(probado)                       # solo apuntes: sigue siendo lo probado
    sube("scraper/a.py")
    assert "FUSIONA" not in corre(probado)


def test_la_lista_de_avisos_admitidos_no_nombra_procesos_que_ya_no_estan():
    """27-dic: se quitó `universo.yml` y sus dos avisos seguían en la lista: el trabajo «workflows» falló en GitHub, minutos después de subir."""
    raiz = pathlib.Path(__file__).resolve().parents[1]
    lineas = [x for x in (raiz / "data/lint_workflows_base.txt").read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
    assert lineas and not [x for x in lineas if not (raiz / x.split("|")[1]).exists()]
