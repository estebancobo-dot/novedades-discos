"""N0.18: casos de negocio, nominales, borde, esquina y de error de la clasificación de géneros."""
from collections import Counter

import pytest

from scraper.clasificar import Taxonomia, clasificar_disco

TAX = {
    "reglas": {"max_subgeneros": 3, "alias_en_texto_min_palabras": 2},
    "ignorar": ["vinyl", "cd"],
    "ignorar_regex": r"(?i)\b(album reviews?|news)\b",
    "familias": {
        "country": {"genericas": ["country"], "grupos": {"g": {
            "outlaw-country": {"nombre": "Outlaw", "alias": ["outlaw", "red dirt"]},
            "americana": {"nombre": "Americana", "alias": ["roots", "alt-americana"]},
            "bluegrass": {"nombre": "Bluegrass", "alias": ["newgrass"]},
        }}},
        "metal": {"genericas": ["metal"], "grupos": {"g": {
            "death-metal": {"nombre": "Death metal", "alias": ["osdm", "death metal"]},
            "black-metal": {"nombre": "Black metal", "alias": ["black metal"]},
            "doom-metal": {"nombre": "Doom", "alias": ["doom"]},
        }}},
        "synthdark": {"genericas": ["synth"], "grupos": {"g": {
            "synthwave": {"nombre": "Synthwave", "alias": ["retrowave", "outrun", "new retro wave"]},
            "darkwave": {"nombre": "Darkwave", "alias": ["dark wave"]},
        }}},
    },
}


def disco(**k):
    base = {"artista": "A", "titulo": "T", "etiquetas_originales": [], "etiquetas_musicbrainz_bandcamp": [],
            "etiquetas_extra": [], "descripciones": []}
    base.update(k)
    return base


def clasificar(d, mapeo=None):
    tax, desconocidas = Taxonomia(TAX), Counter()
    return clasificar_disco(d, tax, mapeo or {}, desconocidas, {}), desconocidas


# --- nominales: variantes de escritura de la misma etiqueta
@pytest.mark.parametrize("etiqueta", ["Outlaw", "OUTLAW", "  outlaw  ", "Outlaw.", "outlaw!"])
def test_mayusculas_espacios_y_signos(etiqueta):
    r, _ = clasificar(disco(etiquetas_originales=[etiqueta]))
    assert r["subgeneros"] == ["outlaw-country"], etiqueta


@pytest.mark.parametrize("etiqueta", ["Red-Dirt", "red_dirt", "red  dirt"])
def test_separadores_distintos_son_el_mismo_alias(etiqueta):
    r, _ = clasificar(disco(etiquetas_originales=[etiqueta]))
    assert r["subgeneros"] == ["outlaw-country"], etiqueta


def test_etiqueta_con_almohadilla_de_bandcamp():
    r, _ = clasificar(disco(etiquetas_musicbrainz_bandcamp=["#outrun"]))
    assert r["subgeneros"] == ["synthwave"]


# --- borde
def test_etiquetas_vacias_y_solo_espacios_no_rompen():
    r, desconocidas = clasificar(disco(etiquetas_originales=["", "   ", "-"]))
    assert r["subgeneros"] == [] and not any(k.strip(" -") for k in desconocidas)


def test_disco_sin_ninguna_clave_de_etiquetas():
    r, _ = clasificar({"artista": "A", "titulo": "T"})
    assert r["subgeneros"] == []


def test_misma_etiqueta_repetida_no_cambia_el_resultado():
    uno, _ = clasificar(disco(etiquetas_originales=["Outlaw", "Roots"]))
    muchos, _ = clasificar(disco(etiquetas_originales=["Outlaw", "Roots"] * 3))
    assert set(uno["subgeneros"]) == set(muchos["subgeneros"])


def test_limite_de_subgeneros():
    r, _ = clasificar(disco(etiquetas_originales=["outlaw", "roots", "newgrass", "osdm", "doom"]))
    assert len(r["subgeneros"]) <= 3


def test_etiqueta_muy_larga_no_rompe():
    r, _ = clasificar(disco(etiquetas_originales=["x" * 5000]))
    assert r["subgeneros"] == []


# --- esquina: familias a la vez y genéricas
def test_dos_familias_a_la_vez():
    r, _ = clasificar(disco(etiquetas_originales=["Outlaw", "OSDM"]))
    assert set(r["subgeneros"]) == {"outlaw-country", "death-metal"}     # dos familias, cada subgénero con la suya


def test_generica_sola_no_inventa_subgenero_pero_da_familia():
    r, _ = clasificar(disco(etiquetas_originales=["Metal"]))
    assert r["subgeneros"] == [] and r["familias_genericas"] == ["metal"]


def test_generica_mas_subgenero_de_otra_familia_no_arrastra_la_generica():
    r, _ = clasificar(disco(etiquetas_originales=["Country", "OSDM"]))
    assert "death-metal" in r["subgeneros"]


# --- mapeo (respuestas guardadas de Claude/Wikidata/reglas)
def test_mapeo_con_dos_subgeneros():
    r, _ = clasificar(disco(etiquetas_originales=["blackened doom"]), {"blackened doom": {"subgenero": "black-metal|doom-metal"}})
    assert set(r["subgeneros"]) == {"black-metal", "doom-metal"}


def test_mapeo_a_subgenero_que_no_existe_se_ignora():
    r, _ = clasificar(disco(etiquetas_originales=["cosa"]), {"cosa": {"subgenero": "no-existe"}})
    assert r["subgeneros"] == []


def test_mapeo_ninguno_y_pendiente():
    _, desc = clasificar(disco(etiquetas_originales=["nombre de banda", "rara"]),
                         {"nombre de banda": {"subgenero": "ninguno"}, "rara": {"subgenero": "pendiente"}})
    assert "rara" in desc and "nombre de banda" not in desc


def test_mapeo_con_clave_en_otra_capitalizacion():
    r, _ = clasificar(disco(etiquetas_originales=["Yacht ROCK"]), {"yacht rock": {"subgenero": "outlaw-country"}})
    assert r["subgeneros"] == ["outlaw-country"]


# --- errores: etiquetas que no son géneros
@pytest.mark.parametrize("etiqueta", ["Vinyl", "CD", "Album Reviews", "News", "news 2026"])
def test_ruido_de_fuente_se_ignora(etiqueta):
    r, desconocidas = clasificar(disco(etiquetas_originales=[etiqueta]))
    assert r["subgeneros"] == [] and not desconocidas


def test_nombre_de_banda_no_clasifica_y_la_regla_lo_decide_al_momento():
    """N9.103-4.7: sin palabra de género es ruido por regla, calculado al momento (no se apunta como pendiente); con la regla apagada, queda desconocido."""
    r, desconocidas = clasificar(disco(etiquetas_originales=["Faceless Burial"]))
    assert r["subgeneros"] == [] and not desconocidas
    tax, desc = Taxonomia(TAX), Counter()
    tax.reglas["mapeo_regla_al_momento"] = False
    r = clasificar_disco(disco(etiquetas_originales=["Faceless Burial"]), tax, {}, desc, {})
    assert r["subgeneros"] == [] and "faceless burial" in desc


def test_etiqueta_con_palabra_de_genero_desconocida_sigue_pendiente():
    r, desconocidas = clasificar(disco(etiquetas_originales=["Faceless Burialcore"]))
    assert r["subgeneros"] == [] and "faceless burialcore" in desconocidas


# --- descripciones
def test_alias_de_varias_palabras_en_la_descripcion():
    r, _ = clasificar(disco(descripciones=["A brand new black metal record from Norway"]))
    assert r["subgeneros"] == ["black-metal"]


def test_alias_de_una_palabra_en_la_descripcion_no_cuenta():
    r, _ = clasificar(disco(descripciones=["a doom of a year for the band, with an outlaw spirit"]))
    assert r["subgeneros"] == []
