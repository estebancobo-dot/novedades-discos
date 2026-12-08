"""N0.19: los géneros de Deezer (39 de 40 discos sin etiquetas los tenían) rescatan discos que antes se descartaban."""
from collections import Counter
from scraper.clasificar import Taxonomia, cargar_mapeo, clasificar_disco
from scraper.config import cargar_config, cargar_yaml, ruta

CFG = cargar_config()
TAX = Taxonomia(cargar_yaml(CFG["rutas"]["taxonomia"]))
MAPEO = cargar_mapeo(ruta(CFG["rutas"]["mapeo_etiquetas"]))


def clasif(generos):
    d = {"artista": "x", "titulo": "y", "etiquetas_extra": [{"etiqueta": g, "origen": "deezer"} for g in generos]}
    return clasificar_disco(d, TAX, MAPEO, Counter(), {})


def test_country_de_deezer_suma_familia():
    assert "country" in clasif(["Country"])["familias_suman"]


def test_blues_de_deezer_suma_familia():
    assert "blues" in clasif(["Rock", "Blues"])["familias_suman"]


def test_pop_y_electro_no_entran():
    r = clasif(["Pop"]); assert not r["subgeneros"] and not r["familias_suman"]
    r = clasif(["Electro", "Dance"]); assert not r["subgeneros"] and not r["familias_suman"]


def test_indie_rock_da_subgenero():
    assert "indie-rock" in clasif(["Alternative", "Indie Rock/Rock Pop"])["subgeneros"]


def test_theaudiodb_estilo_da_subgenero():
    d = {"artista": "x", "titulo": "y", "etiquetas_extra": [{"etiqueta": "Death Metal", "origen": "theaudiodb"}]}
    assert "death-metal" in clasificar_disco(d, TAX, MAPEO, Counter(), {})["subgeneros"]


def test_artista_principal_y_titulo_base():
    from scraper.enriquecer import artista_principal, titulo_base
    assert artista_principal("Julien Baker & TORRES") == "Julien Baker"
    assert artista_principal("Ike Reilly feat. Shane Reilly") == "Ike Reilly"
    assert artista_principal("Simon & Garfunkel") == "Simon"      # límite conocido: solo se usa como segundo intento
    assert titulo_base("Words Are Dead (Deluxe Edition)") == "Words Are Dead"
    assert titulo_base("Older (Live in Concert)") == "Older (Live in Concert)"


def test_tidal_vivo_quita_404_y_cachea():
    import datetime as dt
    from collections import Counter
    from scraper.enriquecer import Extras

    class R:
        def __init__(s, e): s.estado = e

    class Nav:
        def __init__(s): s.n = 0
        def get(s, url, acepta=None): s.n += 1; return R(404 if url.endswith("/1") else 200)

    ex = Extras.__new__(Extras)
    ex.nav, ex.cfg, ex.cache, ex.consultas, ex.bloqueos = Nav(), {}, {}, Counter(), {}
    assert ex.tidal_vivo("https://tidal.com/album/1") is False
    assert ex.tidal_vivo("https://tidal.com/album/2") is True
    assert ex.tidal_vivo("https://tidal.com/album/1") is False and ex.nav.n == 2      # la segunda vez sale de la caché
