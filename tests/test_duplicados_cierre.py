"""N0.11: duplicados que se escapaban tras cargar 2025."""
from scraper.consolidar import unir_duplicados


def _d(a, t, f, mbid=None, rol="listado"):
    return {"artista": a, "titulo": t, "fecha": f, "mbid": mbid, "fuentes": [{"rol": rol}]}


def test_la_x_del_titulo_no_es_un_numero():
    r, u = unir_duplicados([_d("Hayward x Dälek", "Hayward x Dälek", "2025-12-05"),
                            _d("HAYWARDxDÄLEK", "HAYWARDxDÄLEK", "2025-12-05", "0ebd")])
    assert u == 1 and len(r) == 1


def test_la_fecha_de_una_resena_posterior_no_crea_otro_disco():
    r, u = unir_duplicados([_d("Wheel of Time", "Asymmetry", "2025-11-12", "cc71"),
                            _d("WheelOfTime", "Asymmetry", "2026-08-30", None, "resena")])
    assert u == 1 and len(r) == 1


def test_dos_discos_distintos_a_mucha_distancia_siguen_separados():
    r, u = unir_duplicados([_d("Banda", "Asymmetry", "2025-11-12", "aa"), _d("Banda", "Asymmetry", "2026-08-30", "bb", "resena")])
    assert u == 0 and len(r) == 2
