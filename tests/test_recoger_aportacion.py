"""N9.103-1.6: aportación por fuente (discos, únicos, reseñas, menciones) y aviso tras 3 cargas con 0."""
from scraper import recoger


def _disco(*fuentes, resenas=()):
    return {"fuentes": [{"id": f} for f in fuentes], "resenas": [{"fuente": r} for r in resenas]}


def test_aportacion_cuenta_discos_unicos_resenas_y_menciones():
    salida = [_disco("a", "b", resenas=["b"]), _disco("a"), _disco("c", resenas=["c:Pitchfork", "c"])]
    mf = {"b": {"total": 3, "emparejadas": 2, "sin_pareja": 1}, "z": {"total": 1, "emparejadas": 0, "sin_pareja": 1}}
    r = recoger.aportacion_por_fuente(salida, mf)
    assert r["a"] == {"discos": 2, "unicos": 1, "resenas": 0, "menciones": 0}
    assert r["b"] == {"discos": 1, "unicos": 0, "resenas": 1, "menciones": 2}
    assert r["c"] == {"discos": 1, "unicos": 1, "resenas": 2, "menciones": 0}
    assert r["z"]["menciones"] == 0


def test_aviso_solo_tras_tres_cargas_seguidas_con_cero():
    h, aviso = [], None
    for n, esperado in ((0, False), (0, False), (0, True)):
        h, aviso = recoger.evaluar_aportacion(h, {"discos": n}, 3)
        assert bool(aviso) is esperado
    h, aviso = recoger.evaluar_aportacion(h, {"discos": 1}, 3)      # vuelve a aportar: sin aviso
    assert aviso is None
    h, aviso = recoger.evaluar_aportacion([5, 0, 0], {"menciones": 0}, 3)     # el 5 está fuera de las últimas 3 → aviso
    assert aviso


def test_cargas_configurable_y_cero_lo_apaga():
    _, aviso = recoger.evaluar_aportacion([0, 0], {}, 0)
    assert aviso is None
    _, aviso = recoger.evaluar_aportacion([0], {}, 2)
    assert aviso


def test_una_recogida_real_escribe_aporta_e_historial_por_fuente(tmp_path):
    import json
    import os
    from tests.test_extremo_a_extremo import _ejecutar
    from tests.test_recoger_equivalencia import _montar_15
    tmp = str(tmp_path)
    _montar_15(tmp)
    for _ in range(3):
        _ejecutar(tmp, "scraper.recoger", "--sin-mb", "--sin-bandcamp", "--refrescar")
    est = json.load(open(os.path.join(tmp, "data/estado_fuentes.json"), encoding="utf-8"))["fuentes"]
    assert est["lista0"]["aporta"]["discos"] >= 1 and est["lista0"]["historial_aporta"][-1] > 0
    assert len(est["lista0"]["historial_aporta"]) == 3 and not est["lista0"].get("aviso_aportacion")
    assert est["rev0"]["aporta"]["resenas"] >= 1
