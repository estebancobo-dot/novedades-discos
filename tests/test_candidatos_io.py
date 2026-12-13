"""N9.81-A12/A13: los candidatos se guardan partidos por mes con una sola capa de lectura/escritura."""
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
    assert sorted(os.listdir(tmp_path / "candidatos")) == ["2026-11.json", "2026-12.json", "sin-fecha.json"]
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
