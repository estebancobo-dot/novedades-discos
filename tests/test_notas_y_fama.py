"""Notas de 0 a 10, orden de «Lo mejor» y fama de los artistas."""
import pytest
from scraper.web import nota_10


@pytest.mark.parametrize("texto,esperado", [
    ("8/10", 8.0), ("7.5 / 10", 7.5), ("4/5", 8.0), ("3.5/5", 7.0), ("85%", 8.5), ("17/20", 8.5),   # escala 20 válida en data/medios.yaml (notas.escalas)
    ("9", None), ("11/10", None), (None, None), ("", None), ("8,5/10", 8.5),
])
def test_nota_10(texto, esperado):
    assert nota_10(texto) == esperado


def test_lo_mejor_una_sola_resena_de_10_no_gana_a_cinco_buenas():
    from scraper.web import puntuacion
    una = puntuacion([10.0], 0, 1, 1, True, media_global=7.45)
    cinco = puntuacion([8.5, 8.5, 8.0, 9.0, 8.5], 0, 5, 5, True, media_global=7.45)
    assert cinco > una
    assert puntuacion([8.0], 2, 1, 1, True) > puntuacion([9.0], 0, 1, 1, True)      # dos listas de fin de año pesan
    assert puntuacion([], 0, 0, 1, False) < puntuacion([6.0], 0, 1, 1, False)        # sin nota, al final


def test_fama_pone_primero_a_los_conocidos():
    """R42: la fama junta seguidores del artista (la mejor de Deezer y ListenBrainz), oyentes del disco, reseñas,
    listas y Wikipedia; un artista con muchos seguidores en Deezer y ninguno en ListenBrainz (country comercial) cuenta."""
    from scraper.web import fama, interes, cortes_fama
    s = {
        "famoso_deezer": {"fans": 900000, "oyentes_artista": 0, "oyentes_disco": 0, "resenas": 3, "listas": 0, "wikipedia": 1},
        "famoso_lb": {"fans": 0, "oyentes_artista": 50000, "oyentes_disco": 900, "resenas": 2, "listas": 1, "wikipedia": 0},
        "medio": {"fans": 2000, "oyentes_artista": 300, "oyentes_disco": 5, "resenas": 1, "listas": 0, "wikipedia": 0},
        "desconocido": {"fans": 10, "oyentes_artista": 0, "oyentes_disco": 0, "resenas": 0, "listas": 0, "wikipedia": 0},
        "sin_nada": {"fans": 0, "oyentes_artista": 0, "oyentes_disco": 0, "resenas": 0, "listas": 0, "wikipedia": 0},
    }
    f = fama(s)
    assert f["famoso_deezer"] > f["medio"] > f["desconocido"] > f["sin_nada"] == 0
    assert f["famoso_lb"] > f["medio"]
    n = interes(f)
    assert max(n.values()) == 5 and min(n["famoso_deezer"], n["famoso_lb"]) >= 4 and n["sin_nada"] == 1
    cortes = cortes_fama(f, n)
    # la web calcula los puntos con los cortes: tiene que dar lo mismo que el servidor
    assert all(1 + sum(f[k] >= c for c in cortes) == n[k] for k in f)


def test_artista_de_deezer_desde_las_canciones():
    from scraper.artistas_fama import artista_deezer
    cs = [{"artist": {"id": 7, "name": "Invitado"}}, {"artist": {"id": 3, "name": "Ella Langley"}},
          {"artist": {"id": 3, "name": "Ella Langley"}}]
    assert artista_deezer(cs, "Ella Langley") == 3
    assert artista_deezer([{"artist": {"id": 7, "name": "Invitado"}}] * 2 + cs[1:2], "Ella Langley") == 3
    assert artista_deezer([], "X") is None


def test_la_fama_del_artista_vale_para_todos_sus_discos():
    from scraper.web import compartir_fama_artista
    s = {"a": {"fans": 500000, "oyentes_artista": 0, "oyentes_disco": 10, "resenas": 0, "listas": 0, "wikipedia": 0},
         "b": {"fans": 0, "oyentes_artista": 0, "oyentes_disco": 0, "resenas": 0, "listas": 0, "wikipedia": 0}}
    compartir_fama_artista(s, {"a": "Miranda Lambert", "b": "MIRANDA LAMBERT"})
    assert s["b"]["fans"] == 500000 and s["b"]["oyentes_disco"] == 0


def test_una_sola_nota_no_sube_por_reseñas_sin_nota():
    """11-dic: 1 nota + 4 reseñas no puede pasar por delante de 11 notas de nota parecida (prueba F5 de la web)."""
    from scraper.web import puntuacion
    poco = puntuacion([7.0], 0, 4, 5, False, media_global=7.61)
    mucho = puntuacion([6.7] * 11, 0, 11, 5, False, media_global=7.61)
    assert poco < mucho


def test_una_sola_resena_no_gana_a_seis_de_nota_parecida():
    """N9.501: casos reales de la carga del 22-dic («Diamonds» > «In Metal», «Domination» > «Play»); en listas de fin de año sí suma."""
    from scraper.web import puntuacion
    assert puntuacion([7.8], 0, 1, 5, True, 7.62) < puntuacion([7.4] * 6, 0, 6, 5, False, 7.62)
    assert puntuacion([5.0], 0, 1, 5, False, 7.62) < puntuacion([5.9] * 10, 0, 10, 1, False, 7.62)
    assert puntuacion([7.8], 2, 1, 5, True, 7.62) > puntuacion([7.8], 0, 1, 5, True, 7.62) + 3


def test_nota_10_web_delega_en_scraper_resenas():
    """N9.103-3.2: una sola normalización; la de la web da lo mismo que scraper.resenas.nota_10 (incluye letras y dobles)."""
    from scraper.resenas import cargar_medios, nota_10 as central
    for t in ["7.5/10", "4/5", "85%", "9", None, "B+", "1.5/5 4.0/5", "Positive", "3,5/5"]:
        assert nota_10(t) == central(t, cargar_medios()), t


def test_nota_publicada_es_la_agregada_con_minimo_de_medios():
    from scraper.web import nota_agregada_disco
    rs = lambda *n: [{"nombre": f"Medio{i}", "nota": x} for i, x in enumerate(n)]
    assert nota_agregada_disco(rs("8/10", "6/10")) is None          # menos de notas.minimo_medios
    assert nota_agregada_disco(rs("8/10", "6/10", "7/10")) == 7.0


def test_un_homonimo_desconocido_no_lleva_la_fama_del_famoso():
    from scraper.artistas_deezer import quitar_homonimos_deezer
    f = {"dz_disco": {"10": 1, "20": 1, "30": 2, "40": 3}, "dz": {"1": {"fans": 8_000_000}, "2": {"fans": 500}, "3": {"fans": 90_000}},
         "lb": {"famoso": 400_000}, "lb_fecha": {"otro": "2026-12-14", "famoso": "2026-12-14", "chico": "2026-12-14"}}
    def d(m, k): return {"artista": m, "mbid_artistas": [m], "deezer": {"id": k}}
    # se quita solo el desconocido con millones; ni el famoso, ni el pequeño, ni uno al que ListenBrainz aún no ha contestado
    assert quitar_homonimos_deezer([d("otro", 10), d("famoso", 20), d("chico", 30), d("sin_preguntar", 40)], f, 20000) == ["otro"]
    assert sorted(f["dz_disco"]) == ["20", "30", "40"]
