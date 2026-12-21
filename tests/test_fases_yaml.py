"""N9.323: las fases salen de data/fases.yaml (orden topológico, importlib por nombre); una fase nueva = módulo + entrada YAML."""
import os
import sys

import pytest
import yaml

from scraper import fases, pipeline
from scraper.config import RAIZ


def test_el_yaml_da_el_mismo_orden_nombres_y_argumentos_que_la_lista_de_siempre():
    assert fases.cargar_fases() == fases.FASES_POR_DEFECTO
    assert pipeline.FASES == fases.FASES_POR_DEFECTO
    assert [f[0] for f in pipeline.FASES][:3] == ["recoger", "enriquecer", "criticas"]


def test_sin_yaml_se_usa_la_lista_actual(tmp_path):
    assert fases.cargar_fases(str(tmp_path / "no_existe.yaml")) == fases.FASES_POR_DEFECTO


def test_cada_modulo_de_las_fases_se_puede_importar_por_nombre():
    for nombre, modulo, _ in fases.cargar_fases():
        assert fases.modulo_existe(modulo), (nombre, modulo)
    assert not fases.modulo_existe("scraper.no_existe_jamas")


def test_orden_topologico_respeta_dependencias_y_a_igualdad_el_del_fichero():
    d = {"c": {"modulo": "m", "depende": ["a", "b"]}, "b": {"modulo": "m", "depende": []},
         "a": {"modulo": "m", "depende": []}, "z": {"modulo": "m", "depende": ["c"]}}
    assert [f[0] for f in fases.ordenar(d)] == ["b", "a", "c", "z"]


def test_ciclo_o_dependencia_desconocida_o_sin_modulo_son_error():
    with pytest.raises(ValueError, match="ciclo"):
        fases.ordenar({"a": {"modulo": "m", "depende": ["b"]}, "b": {"modulo": "m", "depende": ["a"]}})
    with pytest.raises(ValueError, match="no existen"):
        fases.ordenar({"a": {"modulo": "m", "depende": ["x"]}})
    with pytest.raises(ValueError, match="modulo"):
        fases.ordenar({"a": {"depende": []}})


def test_una_fase_nueva_solo_con_yaml_se_ejecuta(tmp_path, monkeypatch):
    """Módulo de juguete + una entrada en un fases.yaml de prueba: el orquestador la lanza sin tocar pipeline.py."""
    (tmp_path / "data").mkdir()
    (tmp_path / "fase_nueva.py").write_text("import sys\nopen(sys.argv[1], 'w').write('hecho')\n")
    marca = tmp_path / "marca.txt"
    y = tmp_path / "fases.yaml"
    y.write_text(yaml.safe_dump({"fases": {"recoger": {"modulo": "scraper.recoger", "depende": []},
                                           "nueva": {"modulo": "fase_nueva", "args": [str(marca)], "depende": ["recoger"]}}}))
    monkeypatch.syspath_prepend(str(tmp_path))
    lista = fases.cargar_fases(str(y))
    assert lista[-1] == ("nueva", "fase_nueva", [str(marca)]) and fases.modulo_existe("fase_nueva")
    import subprocess
    subprocess.run([sys.executable, "-m", lista[-1][1], *lista[-1][2]], check=True, cwd=tmp_path, env=dict(os.environ, PYTHONPATH=str(tmp_path)))
    assert marca.read_text() == "hecho"
    assert [f[0] for f in pipeline.pendientes({"fases": {}})] == [f[0] for f in fases.FASES_POR_DEFECTO]


def test_lee_escribe_de_una_fase_nueva_completan_los_contratos(tmp_path):
    y = tmp_path / "f.yaml"
    y.write_text(yaml.safe_dump({"fases": {"nueva": {"modulo": "m", "lee": ["tabla:disco"], "escribe": ["fichero:x"]}}}))
    assert fases.contratos_extra(str(y)) == {"nueva": {"lee": ["tabla:disco"], "escribe": ["fichero:x"]}}


def test_fases_yaml_y_contratos_tienen_las_mismas_fases():
    c = yaml.safe_load(open(os.path.join(RAIZ, "data/contratos.yaml"), encoding="utf-8"))["fases"]
    assert set(c) == {f[0] for f in fases.cargar_fases()}
