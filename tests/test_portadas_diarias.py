"""N9.481: cuándo se copian las portadas del día."""
import os

import yaml

from scraper.portadas_diarias import decidir

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fuera = lambda n: [{"portada": "caa:x"}] * n + [{"portada": "img/p/a.webp"}, {"portada": None}]
A_MEDIAS = {"terminada": False, "fases": {"recoger": {"estado": "en_curso"}}}


def test_se_copian_si_faltan_y_la_carga_no_esta_reescribiendo_la_web():
    lista = {"variantes_propias": True}
    assert decidir({**lista, "discos": fuera(132)}, {"terminada": True})[0]
    assert decidir({**lista, "discos": fuera(132)}, A_MEDIAS)[0]                      # una carga recogiendo no estorba
    assert decidir({"variantes_propias": False, "discos": fuera(0)}, {"terminada": True})[0]     # faltan las miniaturas
    assert not decidir({**lista, "discos": fuera(2)}, {"terminada": True})[0]
    assert not decidir({**lista, "discos": fuera(132)}, {"terminada": False, "fases": {"clasificar_2": {"estado": "hecha"}}})[0]


def test_el_proceso_lanza_solo_portadas_y_web_en_su_cola():
    t = open(os.path.join(RAIZ, ".github/workflows/portadas.yml"), encoding="utf-8").read()
    assert "-f fases=portadas,web" in t
    assert "inputs.fases == 'portadas,web' && 'portadas'" in open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()


def test_ninguna_actualizacion_de_datos_arranca_sola_hasta_terminar_la_web():
    """22-dic (mensaje 484): la recogida semanal, la reanudación diaria y las portadas del día se lanzan solo a mano. El horario se repone en N9.562."""
    for f in ("semanal.yml", "portadas.yml"):
        disparos = yaml.safe_load(open(os.path.join(RAIZ, ".github/workflows", f), encoding="utf-8"))[True]
        assert "schedule" not in disparos and "workflow_dispatch" in disparos, f
