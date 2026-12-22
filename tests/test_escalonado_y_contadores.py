"""N9.85: caducidades escalonadas (A10/R3/C1) y contadores honestos de MusicBrainz (R10)."""
import collections
import datetime as dt
import json

from scraper.config import cargar_config
from scraper.http import Respuesta
from scraper.musicbrainz import MusicBrainz
from scraper.util import dias_escalonados


def test_dispersion_fija_y_repartida():
    claves = [f"rg:artista {i}|disco {i}" for i in range(1000)]
    # fija: mismo resultado siempre (no depende de la ejecución)
    assert [dias_escalonados(10, 10, k) for k in claves[:5]] == [dias_escalonados(10, 10, k) for k in claves[:5]]
    cuenta = collections.Counter(dias_escalonados(10, 10, k) for k in claves)
    assert min(cuenta) >= 10 and max(cuenta) <= 20
    assert max(cuenta.values()) <= 200          # ninguna caducidad concentra más del 20 % (A10)
    assert dias_escalonados(10, 0, "x") == 10


def test_oleada_de_reintentos_se_reparte_en_dias():
    """Simula 7.000 «no encontrado» guardados con 4-13 días de edad: cuántos caducan cada día de los próximos 10."""
    edades = [4] * 159 + [5] * 3190 + [6] * 654 + [7] * 353 + [8] * 574 + [13] * 2097
    claves = [f"rg:a{i}|t{i}" for i in range(len(edades))]
    por_dia = collections.Counter()
    for k, e in zip(claves, edades):
        umbral = dias_escalonados(10, 10, k)
        por_dia[max(0, umbral - e)] += 1          # en cuántos días desde hoy le toca
    assert max(por_dia.values()) <= 800           # sin dispersión: 3.190 juntos; con ella, medido 755 como máximo (el día 0 incluye los ya caducados)
    sin = collections.Counter(max(0, 10 - e) for e in edades)
    assert max(sin.values()) >= 3190 and max(por_dia.values()) < max(sin.values())


def test_config_trae_la_dispersion():
    c = cargar_config()
    assert int(c["recogida"]["dispersion_reintento_musicbrainz"]) >= 1
    assert int(c["criticas_wikipedia"]["dispersion_dias"]) >= 1


class _Nav:
    def __init__(self):
        self.cache = set()

    def get(self, url, usar_cache=True, acepta=None, guardar=True):
        vista = url in self.cache
        self.cache.add(url)
        return Respuesta(url, 200, json.dumps({"release-groups": []}), vista)


def test_mb_no_encontrado_caduca_escalonado(tmp_path):
    m = MusicBrainz(_Nav(), str(tmp_path / "mb.json"), 0.86, dias_reintento=10, dispersion_dias=10)
    k = "rg:zz|yy"
    espera = dias_escalonados(10, 10, k)
    ayer = lambda n: (dt.date.today() - dt.timedelta(days=n)).isoformat()
    m.cache[k] = {"no_encontrado": ayer(espera - 1)}
    m.buscar("zz", "yy", completar=False)
    assert m.consultas == 0                                  # todavía no toca: no se llama
    m.cache[k] = {"no_encontrado": ayer(espera)}
    m.buscar("zz", "yy", completar=False)
    assert m.consultas >= 1                                  # ya toca


def test_mb_cuenta_llamadas_reales_y_de_cache(tmp_path):
    nav = _Nav()
    m = MusicBrainz(nav, str(tmp_path / "mb.json"), 0.86)
    m._json("release-group/?x=1")
    m._json("release-group/?x=1")
    assert (m.consultas, m.llamadas_reales, m.desde_cache) == (2, 1, 1)


def test_e1_enriquecer_cuenta_reales_y_cache_por_servicio(tmp_path):
    from scraper.enriquecer import Extras
    ex = Extras(_Nav(), {}, str(tmp_path / "ex.json"))
    ex._json("deezer", "https://api.deezer.com/a")
    ex._json("deezer", "https://api.deezer.com/a")
    ex._json("wikidata", "https://www.wikidata.org/b")
    assert dict(ex.consultas) == {"deezer": 2, "wikidata": 1}
    assert dict(ex.reales) == {"deezer": 1, "wikidata": 1}
    assert dict(ex.de_cache) == {"deezer": 1}
