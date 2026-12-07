"""N4.11: «destacado» con una regla única para todos los años."""
from scraper.web import es_destacado

M, P = 7.52, 2.0


def test_varias_reseñas_altas_entran_y_una_sola_media_no():
    assert es_destacado([8.0, 8.0, 8.0], 0, M, P, 7.5, 2)
    assert not es_destacado([7.0], 0, M, P, 7.5, 2)          # una reseña de 7,0 pondera a 7,35 y no llega


def test_sin_nota_solo_entra_por_listas():
    assert not es_destacado([], 1, M, P, 7.5, 2)
    assert es_destacado([], 2, M, P, 7.5, 2)


def test_nota_media_o_baja_no_entra():
    assert not es_destacado([7.0, 7.0, 7.0], 0, M, P, 7.5, 2)
    assert es_destacado([7.0, 7.0, 7.0], 2, M, P, 7.5, 2)
