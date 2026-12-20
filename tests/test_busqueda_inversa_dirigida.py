"""N0.30 / N9.103-3.1: ejecución dirigida de la búsqueda inversa (famosos sin reseña) y plan en seco. Sin red."""
import datetime as dt

import pytest

from scraper import busqueda_inversa as bi

HOY = dt.date(2026, 12, 20)
COUNTRY = {"id": "klof", "familia": "country", "nombre": "KLOF", "web": "https://y"}
BLUES = {"id": "bb", "familia": "todas", "nombre": "Blues Blast", "web": "https://x"}


def _d(i, fuentes, fecha="2024-03-01", familias=("country",), resenas=()):
    return {"id": str(i), "artista": f"A{i}", "titulo": f"T{i}", "fecha": fecha, "familias": list(familias),
            "fuentes": list(range(fuentes)), "resenas": [{"url": u} for u in resenas]}


def test_famosos_ordena_por_menciones_sin_ventana_de_fechas():
    discos = [_d(1, 2), _d(2, 6, fecha="2019-01-01"), _d(3, 4), _d(4, 1), _d(5, 9, resenas=["x"])]
    out = bi.elegir_famosos(discos, HOY, 10, [COUNTRY])
    assert [d["id"] for d in out] == ["2", "3", "1"]            # el de 2019 entra (sin ventana); el de 1 mención y el reseñado no
    assert [d["id"] for d in bi.elegir_famosos(discos, HOY, 2, [COUNTRY])] == ["2", "3"]


def test_famosos_desempata_por_fecha_reciente_y_exige_familia():
    discos = [_d(1, 3, fecha="2026-01-01"), _d(2, 3, fecha="2026-06-01"), _d(3, 3, familias=("metal",))]
    assert [d["id"] for d in bi.elegir_famosos(discos, HOY, 10, [COUNTRY])] == ["2", "1"]
    assert [d["id"] for d in bi.elegir_famosos(discos, HOY, 10, [BLUES])] == ["2", "1", "3"]       # familia «todas» vale para todo


def test_famosos_deja_fuera_lo_ya_preguntado():
    discos = [_d(1, 5), _d(2, 4)]
    cache = {"1|klof": {"fecha": HOY.isoformat(), "url": None}}
    assert [d["id"] for d in bi.elegir_famosos(discos, HOY, 10, [COUNTRY], cache)] == ["2"]


def test_plan_cuenta_preguntas_por_revista_y_aplica_el_tope():
    discos = [_d(i, 3) for i in range(4)]
    cache = {"0|klof": {"fecha": HOY.isoformat(), "url": None}}
    p = bi.plan(discos, [COUNTRY, BLUES], cache, HOY, 30, 1, 90, 5)
    assert p["por_revista"] == {"klof": 3, "bb": 4} and p["total"] == 7 and p["con_tope"] == 5


def _cfg(tmp_path, monkeypatch, discos, **extra):
    cfg = {"busqueda_inversa": {"activo": True, "fuentes": ["klof"], "cache": str(tmp_path / "c.json"),
                                "max_consultas": 3, "dirigida": {"famosos": 2, "min_fuentes": 2}, **extra},
           "rutas": {"estado_fuentes": str(tmp_path / "e.json"), "busqueda_inversa_resumen": str(tmp_path / "r.json")}}
    monkeypatch.setattr(bi, "cargar_config", lambda: cfg)
    monkeypatch.setattr(bi, "cargar_yaml", lambda p: {"fuentes": [{**COUNTRY, "activa": True}, {**BLUES, "activa": True}]})
    monkeypatch.setattr(bi.datos_io, "preparar", lambda *a: None)
    monkeypatch.setattr(bi.datos_io, "leer", lambda *a: discos)

    def sin_red(*a, **k):
        raise AssertionError("el plan en seco no puede tocar la red")
    monkeypatch.setattr(bi, "Navegador", sin_red)
    return cfg


def test_seco_no_usa_red_ni_escribe(tmp_path, monkeypatch, capsys):
    _cfg(tmp_path, monkeypatch, [_d(1, 5), _d(2, 4), _d(3, 3)])
    assert bi.main(["--seco"]) == 0
    out = capsys.readouterr().out
    assert "2 discos, 2 preguntas posibles" in out and "klof: 2" in out        # famosos: 2 de config.dirigida
    assert not list(tmp_path.glob("*.json"))                                  # ni caché ni resumen


def test_seco_con_fuentes_y_tope_por_argumento(tmp_path, monkeypatch, capsys):
    _cfg(tmp_path, monkeypatch, [_d(i, 5) for i in range(6)], fuentes=["klof", "bb"])
    assert bi.main(["--seco", "--famosos", "5", "--fuentes", "bb", "--max-consultas", "2"]) == 0
    out = capsys.readouterr().out
    assert "5 discos, 5 preguntas posibles, 2 con el tope de 2" in out and "klof" not in out
