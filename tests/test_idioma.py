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


def test_los_de_las_listas_de_lo_mejor_no_se_apartan_por_idioma(tmp_path):
    """N9.665 (mensaje 631): ni al clasificar, ni al depurar los guardados, ni al hacer la web, ni en la comprobación."""
    from scraper import consolidar, datos_io
    from scraper.clasificar import depurar_guardados
    from scraper.util import de_una_lista
    base = {"titulo": "Звезда", "fecha": "2026-01-02", "mbid": "m", "canciones": [{"t": x} for x in ("Les nuits de la pleine lune", "Je ne sais pas pourquoi", "Au bord de la rivière", "Le dernier jour de l'été")]}
    de_lista, radar = {**base, "id": "uno-x", "artista": "Кино", "fuentes": [{"id": "l", "rol": "lista_anual"}]}, {**base, "id": "dos-x", "artista": "Группа", "fuentes": [{"id": "r", "rol": "listado"}]}
    assert de_una_lista(de_lista) and not de_una_lista(radar) and de_una_lista({"listas_anuales": ["L"]})
    cfg = {"rutas": {"almacen_datos": str(tmp_path / "a.db"), "discos": str(tmp_path / "discos.json"), "descartados": str(tmp_path / "descartados.json"), "candidatos": str(tmp_path / "candidatos.json")},
           "reglas": {**R, "max_no_latino": 0.3, "max_no_latino_titulo": 0.5}, "recogida": {"listas_de_cualquier_idioma": True}}
    datos_io.escribir(cfg, "disco", [de_lista, radar])
    datos_io.escribir(cfg, "descartado", [])
    assert depurar_guardados(cfg) == 1 and [d["id"] for d in datos_io.leer(cfg, "disco")] == ["uno-x"]
    assert [d["id"] for d in consolidar.publicables([de_lista, radar], cfg)[0]] == ["uno-x"]
