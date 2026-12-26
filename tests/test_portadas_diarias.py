"""N9.481: cuándo se copian las portadas del día."""
import json
import os

import yaml

from scraper import portadas_diarias
from scraper.portadas_diarias import decidir

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A_MEDIAS = {"terminada": False, "fases": {"recoger": {"estado": "en_curso"}}}
LISTA = {"2025": {"a": ""}, "2026": {"b": ""}}


def test_se_publica_si_hay_copias_nuevas_y_la_carga_no_esta_reescribiendo_la_web():
    nuevas = {"2025": {"a": 800}, "2026": {"b": 800, "c": 800}}
    assert decidir(LISTA, nuevas, {"terminada": True}) == (True, "1 portadas copiadas que la web aún no enseña")
    assert decidir(LISTA, nuevas, A_MEDIAS)[0] and decidir({}, nuevas, A_MEDIAS)[0]                      # una carga recogiendo no estorba
    assert decidir(LISTA, {"2025": {"a": 800}, "2026": {}}, {"terminada": True}) == (False, "0 portadas copiadas que la web aún no enseña")
    for estado, si in (("en_curso", False), ("hecha", False), ("fallida", True)):
        assert decidir(LISTA, nuevas, {"fases": {"clasificar_2": {"estado": estado}}})[0] is si


def test_el_proceso_lanza_solo_portadas_y_web_en_su_cola():
    t = open(os.path.join(RAIZ, ".github/workflows/portadas.yml"), encoding="utf-8").read()
    assert "-f fases=portadas,web" in t
    assert "inputs.fases == 'portadas,web' && 'portadas'" in open(os.path.join(RAIZ, ".github/workflows/semanal.yml"), encoding="utf-8").read()


def test_los_datos_se_actualizan_solos():
    """24-dic (mensaje 561): repuestas la recogida del sábado, la reanudación diaria y las portadas de cada noche, quitadas el 19 y el 22-dic. La diaria se reconoce por su
    horario: si se cambia arriba y no en el paso, cada día saldría una recogida entera."""
    leer = lambda f: open(os.path.join(RAIZ, ".github/workflows", f), encoding="utf-8").read()
    horas = lambda f: [x["cron"] for x in yaml.safe_load(leer(f))[True]["schedule"]]
    semana, diaria = horas("semanal.yml")
    assert semana.endswith("* * 6") and diaria.endswith("* * *") and f'[ "$CRON" = "{diaria}" ]' in leer("semanal.yml") and len(horas("portadas.yml")) == 1
    assert yaml.safe_load(open(os.path.join(RAIZ, "data/config.yaml"), encoding="utf-8"))["persistencia"]["semanal_automatica"] is True


def test_lo_que_lee_el_proceso(tmp_path, monkeypatch, capsys):
    """N9.626: el proceso de GitHub solo mira la primera línea («si»/«no»); el motivo va aparte."""
    from scraper import portadas_anio
    monkeypatch.setattr(portadas_anio, "navegador", lambda cfg: type("N", (), {"get": lambda s, u, **k: type("R", (), {"texto": '{"a": 800}'})()})())
    (tmp_path / "e.json").write_text('{"terminada": true}')
    for lista, dice in (({"2025": {"a": ""}, "2026": {"a": ""}}, "no"), ({"2025": {"a": ""}}, "si")):
        (tmp_path / "l.json").write_text(json.dumps(lista))
        monkeypatch.setattr("sys.argv", ["x", f"--lista={tmp_path / 'l.json'}", f"--estado={tmp_path / 'e.json'}"])
        assert portadas_diarias.main() == 0
        s = capsys.readouterr()
        assert s.out == dice + "\n" and "portadas copiadas" in s.err
