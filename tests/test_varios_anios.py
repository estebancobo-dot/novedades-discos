"""N9.658 (mensaje 577: «si pido un año, 2024, ¿esto funciona?»): lo que hacía falta para que otro año entre entero. Sin red."""
import datetime as dt
import json
import os

import yaml

from scraper import almacen, candidatos_io, datos_io, lectores
from scraper.config import RAIZ, cargar_config, cargar_fuentes, desde_anio

DISCOS = [{"id": "a", "fecha": "2026-01-05", "artista": "A"}, {"id": "b", "fecha": "2024-03-01", "artista": "B"}, {"id": "c", "fecha": "2026-01-02", "artista": "C"}]


def _cfg(tmp):
    return {"almacen": {"activo": True, "tablas": ["disco"], "por_mes": ["disco"], "doble_escritura": True},
            "rutas": {"discos": str(tmp / "discos.json"), "almacen_datos": str(tmp / "a.db")}}


def test_los_discos_se_guardan_por_meses_y_se_parte_del_fichero_unico(tmp_path):
    cfg = _cfg(tmp_path)
    (tmp_path / "discos.json").write_text(json.dumps(DISCOS))                 # lo que hay hoy en la rama `datos`
    assert {d["id"] for d in datos_io.leer(cfg, "disco")} == {"a", "b", "c"}
    datos_io.escribir(cfg, "disco", DISCOS)
    assert sorted(os.listdir(tmp_path / "discos")) == ["2024-03.jsonl.gz", "2026-01.jsonl.gz"] and not (tmp_path / "discos.json").exists()
    assert datos_io.leer(cfg, "disco") == candidatos_io.leer(cfg["rutas"]["discos"]) == [DISCOS[1], DISCOS[0], DISCOS[2]]
    antes = (tmp_path / "discos/2024-03.jsonl.gz").read_bytes()
    datos_io.escribir(cfg, "disco", [*DISCOS, {"id": "d", "fecha": "2026-02-01", "artista": "D"}])      # otro mes: los demás ficheros quedan idénticos
    assert (tmp_path / "discos/2024-03.jsonl.gz").read_bytes() == antes and len(datos_io.leer(cfg, "disco")) == 4
    almacen.cerrar_todos()


def test_sin_discos_se_devuelve_lo_que_se_pide(tmp_path):
    assert candidatos_io.leer(str(tmp_path / "discos.json"), []) == []


def test_nadie_abre_discos_json_por_su_cuenta():
    """Quien lo abra a mano no encontrará nada: ya no es un fichero."""
    malos = []
    for carpeta, _, ficheros in os.walk(os.path.join(RAIZ, "scraper")):
        for f in ficheros:
            if f.endswith(".py"):
                for n, linea in enumerate(open(os.path.join(carpeta, f), encoding="utf-8"), 1):
                    if '["discos"]' in linea and ("rutas" in linea or "R[" in linea) and ("open(" in linea or "_leer_json(" in linea):
                        malos.append(f"{f}:{n}")
    assert not malos, malos


def test_todas_las_listas_y_patrones_siguen_a_la_ventana():
    cfg = cargar_config()
    fuentes = {f["id"]: f for f in desde_anio(cargar_fuentes(cfg), 2024)}
    hoy = dt.date(2026, 12, 24)
    assert "https://theshfl.com/year/2024" in lectores._urls(fuentes["shfl"], hoy)
    patron = lectores.expandir(fuentes["headbangingmoose"]["patrones"][0])
    import re
    assert re.search(patron, "Album Review – Seid / Dystopolis (2024)") and not re.search(patron, "Album Review – Seid / Dystopolis (2023)")
    cargar_fuentes(cfg)                       # deja la macro como estaba para las demás pruebas
    assert not re.search(lectores.expandir(fuentes["headbangingmoose"]["patrones"][0]), "Album Review – Seid / Dystopolis (2024)")
    # las que empiezan en un año fijo lo hacen porque antes no existe esa página: se dice en el propio fichero
    fijas = {f["id"] for f in yaml.safe_load(open(os.path.join(RAIZ, "data/fuentes.yaml"), encoding="utf-8"))["fuentes"]
             if f.get("activa", True) and str((((f.get("paginacion") or {}).get("anios")) or {}).get("desde", "ventana")).isdigit()}
    assert fijas == {"hh_mejores", "scm_esenciales", "scm_nominados", "holler_mejores", "louder_mejores", "ucr_lanzamientos"}, fijas
