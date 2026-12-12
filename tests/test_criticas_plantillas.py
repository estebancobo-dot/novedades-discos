"""C2 (N9.81-B): plantillas de Wikipedia mal formadas no cuelgan ni se tragan el resto del artículo."""
import time

from scraper.criticas_wikipedia import _balanceado, parametros, plantilla


def test_plantilla_bien_formada_con_anidadas():
    t = "x {{Album ratings|rev1=A|rev1Score={{Rating|4|5}}|rev2=B}} y {{Otra|z=1}}"
    assert parametros(plantilla(t, ["Album ratings"]))["rev1score"] == "{{Rating|4|5}}"


def test_plantilla_sin_cerrar_no_devuelve_el_resto_del_articulo():
    t = "intro {{Album ratings|rev1=A|rev1Score=4\n== Siguiente disco ==\n{{Infobox album|name=Otro}} texto largo " * 3
    assert _balanceado(t, t.index("{{")) == -1 and plantilla(t, ["Album ratings"]) is None
    assert plantilla("{{Album ratings|rev1=A", ["Album ratings"]) is None


def test_ref_sin_cerrar_no_cuelga():
    t = "{{Album ratings|rev1=A|rev1Score=4 <ref name=a>sin cierre " + "x " * 20000 + "}}"
    t0 = time.time()
    plantilla(t, ["Album ratings"])
    parametros(plantilla(t, ["Album ratings"]) or "")
    assert time.time() - t0 < 2


def test_dos_discos_no_se_mezclan_si_el_primero_esta_roto():
    t = "{{Album ratings|rev1=A|rev1Score=3 ... {{Album ratings|rev1=B|rev1Score=5}}"
    cuerpo = plantilla(t, ["Album ratings"])
    # el primero nunca se cierra de verdad (cierra el segundo): lo que no puede pasar es que salga texto de fuera de la plantilla
    assert cuerpo is None or "rev1=B" in cuerpo
