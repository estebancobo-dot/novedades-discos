"""N9.81-A12/A13: los candidatos se guardan partidos por mes con una sola capa de lectura/escritura."""
import gzip
import json
import os

import pytest

from scraper import candidatos_io


def _d(i, f):
    return {"id": i, "fecha": f}


def test_escribe_por_mes_y_lee_igual(tmp_path):
    p = str(tmp_path / "candidatos.json")
    datos = [_d("a", "2026-11-03"), _d("b", "2026-12-01"), _d("c", "2026-11-20"), {"id": "d"}]
    candidatos_io.escribir(p, datos, indent=1)
    assert sorted(os.listdir(tmp_path / "candidatos")) == ["2026-11.jsonl", "2026-12.jsonl", "sin-fecha.jsonl"]
    assert sorted(x["id"] for x in candidatos_io.leer(p)) == ["a", "b", "c", "d"]
    assert candidatos_io.existe(p) and not os.path.exists(p)


def test_lee_el_fichero_antiguo_y_al_escribir_lo_sustituye(tmp_path):
    p = tmp_path / "candidatos.json"
    p.write_text(json.dumps({"discos": [_d("a", "2026-01-01")]}))
    assert candidatos_io.leer(str(p)) == [_d("a", "2026-01-01")]
    h_antiguo = candidatos_io.huella(str(p))
    candidatos_io.escribir(str(p), [_d("a", "2026-01-01"), _d("b", "2026-02-01")])
    assert not p.exists() and len(candidatos_io.leer(str(p))) == 2
    assert candidatos_io.huella(str(p)) != h_antiguo


def test_escritura_atomica_si_falla_queda_lo_anterior(tmp_path):
    p = str(tmp_path / "candidatos.json")
    candidatos_io.escribir(p, [_d("a", "2026-01-01")])

    class Roto:
        def get(self, *_):
            return "2026-05-01"

        def __iter__(self):
            raise OSError("corte")

    with pytest.raises(Exception):
        candidatos_io.escribir(p, [_d("b", "2026-02-01"), Roto()])
    assert candidatos_io.leer(p) == [_d("a", "2026-01-01")]
    assert sorted(os.listdir(tmp_path)) == ["candidatos"]


def test_huella_vacia_si_no_existe(tmp_path):
    assert candidatos_io.huella(str(tmp_path / "candidatos.json")) == b""
    assert not candidatos_io.existe(str(tmp_path / "candidatos.json"))


def test_lee_trozos_json_antiguos_y_jsonl_gz_y_gana_el_nuevo(tmp_path):
    """A12, N9.675: un cambio de formato lee lo ya guardado: los trozos `.json` y `.jsonl.gz` de antes conviven con los `.jsonl` nuevos."""
    p = str(tmp_path / "candidatos.json")
    d = tmp_path / "candidatos"
    d.mkdir()
    (d / "2026-01.json").write_text(json.dumps([_d("viejo", "2026-01-05")]))
    (d / "2026-02.json").write_text(json.dumps([_d("mes2_antiguo", "2026-02-05")]))
    candidatos_io.escribir(p, [_d("nuevo", "2026-02-09")])      # reescribe la carpeta entera en el formato nuevo
    assert sorted(os.listdir(d)) == ["2026-02.jsonl"]
    # y si conviven los dos formatos del mismo mes (corte entre medias), manda el nuevo
    (d / "2026-02.json").write_text(json.dumps([_d("mes2_antiguo", "2026-02-05")]))
    (d / "2026-01.json").write_text(json.dumps([_d("viejo", "2026-01-05")]))
    assert [x["id"] for x in candidatos_io.leer(p)] == ["viejo", "nuevo"]
    for mes, quien in (("2026-01", "comprimido"), ("2026-02", "tapado"), ("2026-03", "solo_gz")):
        (d / f"{mes}.jsonl.gz").write_bytes(gzip.compress((json.dumps(_d(quien, mes + "-05")) + "\n").encode()))
    assert [x["id"] for x in candidatos_io.leer(p)] == ["comprimido", "nuevo", "solo_gz"]
    todo = candidatos_io.leer(p)
    candidatos_io.escribir(p, todo)                             # la primera carga nueva: los pasa todos sin perder ninguno y quita los comprimidos
    assert sorted(os.listdir(d)) == ["2026-01.jsonl", "2026-02.jsonl", "2026-03.jsonl"] and candidatos_io.leer(p) == todo


def test_la_huella_no_cambia_si_no_cambia_el_contenido(tmp_path):
    p = str(tmp_path / "candidatos.json")
    datos = [_d("a", "2026-11-03"), _d("b", "2026-12-01")]
    candidatos_io.escribir(p, datos)
    h = candidatos_io.huella(p)
    import time
    time.sleep(1.1)
    candidatos_io.escribir(p, datos)
    assert candidatos_io.huella(p) == h


def test_tras_un_corte_los_datos_vuelven_ya_si_el_proceso_no_existe(tmp_path):
    """Un corte entre los dos renombrados dejaba la carpeta sin nombre dos minutos: quien leía veía «no hay nada» y, si escribía, se perdía lo anterior."""
    import subprocess
    import sys
    p = str(tmp_path / "candidatos.json")
    candidatos_io.escribir(p, [_d(i, "2026-01-01") for i in range(10)])
    muerto = subprocess.Popen([sys.executable, "-c", ""])
    muerto.wait()
    os.rename(candidatos_io.carpeta(p), f"{candidatos_io.carpeta(p)}.{muerto.pid}.viejo")
    assert candidatos_io.existe(p) and len(candidatos_io.leer(p)) == 10
    os.rename(candidatos_io.carpeta(p), f"{candidatos_io.carpeta(p)}.{os.getpid()}.viejo")      # de un proceso que sigue vivo: puede estar escribiendo ahora mismo
    assert not candidatos_io.existe(p)
