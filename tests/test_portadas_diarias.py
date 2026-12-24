"""N9.481: cuándo se copian las portadas del día."""
import json
import os

import yaml

from scraper import portadas_diarias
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


def test_el_limite_el_motivo_y_lo_que_lee_el_proceso(tmp_path, monkeypatch, capsys):
    """N9.626: el proceso de GitHub solo mira la primera línea («si»/«no»); el motivo va aparte."""
    lista = {"variantes_propias": True}
    assert decidir({**lista, "discos": fuera(5)}, {"terminada": True}) == (True, "5 portadas vienen de fuera")
    assert decidir({**lista, "discos": fuera(4)}, {"terminada": True}) == (False, "solo 4 portadas vienen de fuera")
    assert decidir({**lista, "discos": [{"portada": "pa:1"}, {"portada": "dz:2"}]}, {}, 1) == (False, "solo 0 portadas vienen de fuera")
    assert decidir({}, {"terminada": True}) == (True, "0 portadas vienen de fuera; faltan las miniaturas")
    for estado, copiar in (("en_curso", False), ("hecha", False), ("fallida", True)):
        assert decidir({**lista, "discos": fuera(9)}, {"fases": {"clasificar_2": {"estado": estado}}})[0] is copiar
    monkeypatch.setattr(portadas_diarias, "cargar_config", lambda: {"portadas": {"diaria_minimo": 3}})
    for n, dice in ((3, "si"), (2, "no")):
        (tmp_path / "i.json").write_text(json.dumps({**lista, "discos": fuera(n)})), (tmp_path / "e.json").write_text('{"terminada": true}')
        monkeypatch.setattr("sys.argv", ["x", f"--inicio={tmp_path / 'i.json'}", f"--estado={tmp_path / 'e.json'}"])
        assert portadas_diarias.main() == 0
        s = capsys.readouterr()
        assert s.out == dice + "\n" and f"{n} portadas" in s.err
