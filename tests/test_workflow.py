"""N7.4: la carga larga se para sola antes del límite de GitHub, para que se guarde lo hecho."""
import os
import re

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_la_recogida_se_para_sola_antes_del_limite_del_trabajo():
    txt = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    wf = yaml.safe_load(txt)
    limite_trabajo = wf["jobs"]["datos"]["timeout-minutes"]
    m = re.search(r"timeout -s TERM (\d+)m", txt)
    assert m, "el paso de la recogida debe usar timeout"
    assert int(m.group(1)) < limite_trabajo - 10
    assert "-eq 124" in txt                      # el paro a propósito no es un fallo
    # y la memoria de páginas se guarda siempre, también si algo falla
    guardar = [p for p in wf["jobs"]["datos"]["steps"] if str(p.get("uses", "")).startswith("actions/cache/save")]
    assert guardar and guardar[0].get("if") == "always()"


# ---- N1.4–N1.6 (7-dic-2026): publicar la web no espera a las cargas de datos ----
def _wf(nombre):
    import yaml
    return yaml.safe_load(open(os.path.join(RAIZ, ".github/workflows", nombre), encoding="utf-8").read())


def test_publicar_tiene_su_propia_cola_distinta_de_la_de_datos():
    pub, sem = _wf("publicar.yml"), _wf("semanal.yml")
    assert pub["concurrency"]["group"] == "publicar"
    assert sem["concurrency"]["group"] == "datos" and pub["concurrency"]["group"] != sem["concurrency"]["group"]


def test_la_semanal_ya_no_despliega_ni_se_lanza_por_cambios_de_la_web():
    texto = open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()
    sem = _wf("semanal.yml")
    assert "deploy-pages" not in texto and "upload-pages-artifact" not in texto
    assert "push" not in sem[True] and set(sem["jobs"]) == {"datos"}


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
    assert "ref: main" in txt and "git fetch -q origin datos" in txt and "scraper.ramas superponer" in txt
    assert txt.index("scraper.ramas superponer") < txt.index("upload-pages-artifact")   # antes de empaquetar la web


def test_las_pruebas_ponen_encima_los_datos_de_datos_antes_de_probar():
    """N1.3/N1.8: el código no guarda datos generados, así que cada sitio que prueba los trae de la rama `datos`."""
    for wf in ("pruebas.yml", "publicar-rama.yml"):
        txt = open(os.path.join(RAIZ, ".github/workflows", wf), encoding="utf-8").read()
        assert "scraper.ramas superponer" in txt and re.search(r"git fetch -q( --depth=1)? origin datos", txt), wf
    pr = open(os.path.join(RAIZ, ".github/workflows/pruebas.yml"), encoding="utf-8").read()
    assert "branches-ignore: [datos]" in pr, "las cargas suben fase a fase a `datos`: no se prueban"


def test_apuntar_peticiones_o_tareas_no_lanza_las_pruebas():
    """13-dic: un envío que solo toca documentación, peticiones o tareas no gasta pruebas; si lleva código, sí corren."""
    wf = yaml.safe_load(open(os.path.join(RAIZ, ".github/workflows/pruebas.yml"), encoding="utf-8").read())
    ign = wf[True]["push"]["paths-ignore"]          # `on:` lo lee YAML como True
    assert {"docs/**", "data/peticiones.yaml", "data/tareas.yaml"} <= set(ign)
    assert not any(x.startswith(("scraper", "site", "tests", ".github")) for x in ign), "el código nunca se ignora"
