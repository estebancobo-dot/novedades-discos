"""N9.324: particiones por mes/trimestre/año: trozos pequeños, estado y huella por partición."""
import os
import random

import pytest

from scraper import particiones as P


def test_claves_por_mes_trimestre_y_anio():
    assert P.clave("2024-03-15") == "2024-03" and P.clave("2024-03-15", "trimestre") == "2024-T1" and P.clave("2024-11", "anio") == "2024"
    assert P.clave(None) == P.clave("basura") == P.clave("2024-13-01") == P.SIN_FECHA
    assert len(P.claves_ventana([2024, 2025], "mes")) == 24 and P.claves_ventana([2024], "trimestre") == ["2024-T1", "2024-T2", "2024-T3", "2024-T4"]


def test_configuracion_de_config_yaml_y_valor_no_valido():
    assert P.configuracion()["por"] in P.VALORES_POR
    with pytest.raises(ValueError):
        P.configuracion({"particiones": {"por": "siglo"}})


def test_100000_discos_sinteticos_ningun_fichero_pasa_de_20_mb(tmp_path):
    rnd = random.Random(1)
    discos = [{"id": f"d{i}", "artista": f"Artista {rnd.random():.9f}", "titulo": f"Disco {rnd.random():.9f} {'x' * 40}",
               "fecha": f"{2017 + i % 10}-{1 + (i // 10) % 12:02d}-{1 + i % 28:02d}", "etiquetas": [f"tag{rnd.randint(0, 5000)}" for _ in range(8)],
               "resenas": [{"fuente": "f", "texto": "t" * 200 + str(rnd.random())}]} for i in range(100_000)]
    carpeta = str(tmp_path / "discos")
    huellas = P.escribir_trozos(carpeta, discos, "mes")
    tam = [os.path.getsize(os.path.join(carpeta, n)) for n in os.listdir(carpeta)]
    assert len(tam) == len(huellas) == 120 and max(tam) < 20 * 1024 * 1024
    assert len(P.leer_trozos(carpeta)) == 100_000
    assert len(P.leer_trozos(carpeta, ["2020-05"])) == len([d for d in discos if d["fecha"].startswith("2020-05")])


def test_anadir_un_anio_ejecuta_solo_ese_anio(tmp_path):
    carpeta = str(tmp_path / "d")
    regs = [{"id": i, "fecha": f"{a}-0{1 + i % 9}-01"} for i, a in enumerate([2025] * 20 + [2026] * 20)]
    estado = {}
    h = P.escribir_trozos(carpeta, regs, "anio")
    assert P.pendientes(estado, h) == ["2025", "2026"]          # primera vez: todo
    for k, v in h.items():
        P.marcar(estado, k, v, "ya")
    assert P.pendientes(estado, h) == []                         # nada cambió: nada que hacer
    regs += [{"id": 100 + i, "fecha": "2024-02-01"} for i in range(5)]
    h2 = P.escribir_trozos(carpeta, regs, "anio")
    assert P.pendientes(estado, h2) == ["2024"]                  # solo el año nuevo
    regs[0] = {**regs[0], "titulo": "corregido"}
    assert P.pendientes(estado, P.escribir_trozos(carpeta, regs, "anio")) == ["2024", "2025"]
    assert sorted(os.listdir(carpeta)) == [f"{a}{P.EXT}" for a in (2024, 2025, 2026)]
