"""N9.103-2.13: discos sin idioma en MusicBrainz; casos reales del 22-dic."""
import pytest

from scraper.config import cargar_config
from scraper.idioma import idioma_de_titulos, motivo_idioma

R = cargar_config()["reglas"]


@pytest.mark.parametrize("titulos, espera", [
    (["Comme à la radio", "Tanka II", "Le brouillard", "J'ai 26 ans", "L'été l'été"], "fra"),
    (["L'età dell'amore", "Il tuo migliore amico", "É all'amore che penso", "Una ragazza come le altre"], "ita"),
    (["In deinem Namen", "Herr der Wellen", "Auf und davon", "Sonnenseite", "Mit der Flut", "Der Totengräber"], "deu"),
    (["Storm Never Rests", "God of Oblivion", "Mercury Moon", "On This Hill I Will Die"], "eng"),
    (["Arles 75 Eins", "Arles 75 Zwei", "Arles 75 Drei", "Arles 75 Vier"], None),          # partes de una pieza instrumental (Can)
    (["Le brouillard", "Il pleut"], None),
    ([], None)])
def test_idioma_por_los_titulos(titulos, espera):
    assert idioma_de_titulos(titulos, R["idioma_canciones"]) == espera


def test_solo_decide_si_no_se_sabia_y_solo_aparta_lo_que_no_es_ingles():
    fr = [{"t": t} for t in ("Mes épaules", "Toi là-bas", "Pourquoi on pleure", "Je te manque")]
    en = [{"t": t} for t in ("Tidal Wave", "All the Things We Said", "Down by the River", "Nobody Knows My Name")]
    assert motivo_idioma({"canciones": fr}, R).startswith("idioma fra")
    assert motivo_idioma({"canciones": fr, "idioma": "eng"}, R) == ""                     # manda MusicBrainz
    d = {"canciones": en}
    assert motivo_idioma(d, R) == "" and d["idioma"] == "eng"
    assert motivo_idioma({}, R) == "" and motivo_idioma({"canciones": fr}, {}) == ""
