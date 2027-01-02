"""El veredicto de la prueba en Android (mensaje 724): cada lista contra una página sin nuestro código, en su misma máquina, y la media de todas."""
import json

import pytest

pytest.importorskip("numpy")
from tests.e2e.android_huecos import fichas, juicio  # noqa: E402


def _maquinas(tmp_path, *medidas):
    carpetas = []
    for i, m in enumerate(medidas):
        c = tmp_path / f"android-{i}"
        c.mkdir()
        (c / "huecos.json").write_text(json.dumps({f"{k}-normal": {"sin_dibujar_pct": v} for k, v in m.items()}), encoding="utf-8")
        carpetas.append(str(c))
    return carpetas


def test_una_maquina_lenta_no_suspende_a_la_web(tmp_path):
    lenta, buena = {"sin-codigo": 20, "web-portada": 22}, {"sin-codigo": 1, "web-portada": 2}
    dice, mal = juicio(_maquinas(tmp_path, lenta, buena), 5)
    assert not mal
    assert "+1.5 ± 0.5 puntos" in dice[0]


def test_suspende_si_de_media_se_ve_peor_que_sin_codigo(tmp_path):
    assert juicio(_maquinas(tmp_path, {"sin-codigo": 1, "web-portada": 23}, {"sin-codigo": 2, "web-portada": 5}), 5)[1] == ["web-portada"]


def test_al_subir_codigo_se_juzga_el_nuevo_y_no_el_publicado(tmp_path):
    assert juicio(_maquinas(tmp_path, {"sin-codigo": 1, "web-portada": 30, "nueva-portada": 2}), 5)[1] == []
    otra = tmp_path / "otra"
    otra.mkdir()
    assert juicio(_maquinas(otra, {"sin-codigo": 1, "web-portada": 2, "nueva-portada": 30}), 5)[1] == ["nueva-portada"]


def test_de_cada_maquina_cuenta_la_media_de_sus_pasadas(tmp_path):
    c = tmp_path / "android-1"
    c.mkdir()
    sin = {"sin-codigo-normal": 1, "sin-codigo-normal-2": 3, "web-portada-normal": 20, "web-portada-normal-2": 2, "web-portada-deprisa": 90}
    (c / "huecos.json").write_text(json.dumps({k: {"sin_dibujar_pct": v} for k, v in sin.items()}), encoding="utf-8")
    dice, mal = juicio([str(c)], 5)
    assert "+9.0" in dice[0]
    assert mal == ["web-portada"]


def test_la_pagina_con_tiras_y_sin_codigo_se_ensena_pero_no_se_juzga(tmp_path):
    c = tmp_path / "android-1"
    c.mkdir()
    (c / "huecos.json").write_text(json.dumps({f"{k}-normal": {"sin_dibujar_pct": v} for k, v in {"sin-codigo": 1, "sin-codigo-tiras": 9, "web-portada": 9}.items()}), encoding="utf-8")
    dice, mal = juicio([str(c)], 5)
    assert any(x.startswith("sin-codigo-tiras +8.0") for x in dice)
    assert mal == ["web-portada"]


def test_lo_que_tarda_en_abrirse_un_disco_se_ensena_por_maquina(tmp_path):
    c = tmp_path / "android-1"
    c.mkdir()
    filas = [{"nombre": "web-country", "disco": [[0, "nada"], [3428, "1350 letras"]]}, {"nombre": "sin-codigo", "disco": [[0, "nada"]]}, {"nombre": "sin-codigo-tiras"},
             {"nombre": "web-portada", "disco": None}, {"nombre": "web-zeta", "disco": [[1, "900 letras"]]}]
    (c / "medidas.json").write_text(json.dumps(filas), encoding="utf-8")
    assert [x.split(":")[1].strip() for x in fichas([str(c)])] == ["no se abrió", "3428 ms", "sin disco a mano", "ya estaba abierta"]
