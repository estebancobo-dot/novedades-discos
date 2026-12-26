"""N9.412: el texto de presentación de Discogs para los artistas sin Wikipedia, con un volcado minúsculo (sin red)."""
import datetime as dt
import gzip
import io
import json
import lzma
import sqlite3

import pytest

from scraper.discogs_artistas import completar, limpiar, ultimo

M = "a1111111-0000-0000-0000-000000000001"


@pytest.mark.parametrize("bruto, limpio", [
    ("Reserver is an indie rock band from Chicago, formed in 2025. They play with [a=The Others (2)] and record at [b]home[/b].\n\n[b]Current Members:[/b]\nAna - Vocals",
     "Reserver is an indie rock band from Chicago, formed in 2025. They play with The Others and record at home."),
    ("Rock &amp; blues band from the north of England, together since 2010. He left the band [a123] in 2012. They released their second album in 2020.",
     "Rock & blues band from the north of England, together since 2010. They released their second album in 2020."),
    ("Banda de rock de Sevilla formada en el año 2010 por cuatro amigos del barrio. Tocan en todas las fiestas del verano y han grabado dos discos.", ""),
    ("Swedish band composed of [a5826286] (vocals), [a5625290] (guitar), and many other friends from the same town of the north.", ""),
    ("Rock band.", ""), ("", "")])
def test_se_queda_con_el_texto_corrido_en_ingles(bruto, limpio):
    assert limpiar(bruto) == limpio


class Nav:
    def __init__(self, textos=None, datos=b""):
        self.textos, self.datos = textos or {}, datos

    def get(self, url, **k):
        return type("R", (), {"texto": next((t for c, t in self.textos.items() if c in url), "")})()

    def flujo(self, url):
        return type("F", (), {"raw": io.BytesIO(self.datos), "close": lambda s: None})()


def test_el_ultimo_volcado_aunque_acabe_de_empezar_el_anio():
    nav = Nav({"data/2026/": "discogs_20261101_artists.xml.gz discogs_20261201_artists.xml.gz discogs_20261201_labels.xml.gz"})
    assert ultimo(nav, "https://d/", dt.date(2027, 1, 2)) == "https://d/?download=data%2F2026%2Fdiscogs_20261201_artists.xml.gz"
    assert ultimo(Nav(), "https://d/", dt.date(2027, 1, 2)) is None


def test_el_texto_llega_a_la_ficha_solo_si_no_hay_wikipedia(tmp_path, monkeypatch):
    from scraper import artistas as A
    from scraper.volcado_artistas import IndiceArtistas, _clave, _paquete, construir
    indice, vacio = str(tmp_path / "i.db"), tmp_path / "v.tar.xz"
    vacio.write_bytes(lzma.compress(b""))
    construir({"volcados": {"artistas": {"minimo_filas": 0}, "grupos": {"minimo_filas": 0}}}, {"artistas": vacio, "grupos": vacio}, set(), indice, "v")
    with sqlite3.connect(indice) as db:
        db.execute("INSERT INTO ficha VALUES (?, ?)", (_clave(M), _paquete({"id": M, "relations": [{"type": "discogs", "url": {"resource": "https://www.discogs.com/artist/77"}}]})))
    texto = "Uno is a rock band from Chicago, formed in 2020 by four friends who met at school."
    xml = f"<artists><artist><id>7</id><name>No</name><profile>{texto}</profile></artist><artist><id>77</id><name>Uno</name><profile>{texto}</profile></artist></artists>"
    nav = Nav({"data/": "discogs_20261201_artists.xml.gz"}, gzip.compress(xml.encode()))
    assert completar(nav, {"base": "https://d/", "minimo_letras": 80, "letras": 600}, indice) == 1
    ind = IndiceArtistas.cargar(indice)                        
    assert ind.perfiles == {M: {"t": texto, "u": "https://www.discogs.com/artist/77"}}

    monkeypatch.setattr(A, "ruta", lambda r: r)
    R = {k: str(tmp_path / k) for k in ("cache_artistas", "fama_artistas", "cache_bio_artistas", "artistas", "indice_artistas", "artistas_discos")}
    ficha = {"nombre": "Uno", "origen": {"wikidata": "Q1"}, "perfil": ind.perfiles[M], "discografia": []}
    for wikipedia, sale in (({}, (texto, "https://www.discogs.com/artist/77")), ({"Q1": {"t": "Wiki.", "u": "https://en.wikipedia.org/wiki/Uno"}}, ("Wiki.", "https://en.wikipedia.org/wiki/Uno"))):
        (tmp_path / "cache_artistas").write_text(json.dumps({M: ficha}))
        (tmp_path / "cache_bio_artistas").write_text(json.dumps(wikipedia))
        a = A.componer_salida({"rutas": R}, [{"artista": "Uno", "mbid_artistas": [M]}], {})[M]
        assert (a["origen"]["bio"], a["origen"]["bio_url"]) == sale and "perfil" not in a


def test_apagado_no_se_llama_a_su_web_y_un_bloqueo_se_dice_sin_romper_nada(monkeypatch, capsys):
    """22-dic: data.discogs.com respondió 403 y se apagó con ese único fallo. N9.660: si se enciende y falla, se dice qué contestó y se sigue."""
    import inspect

    from scraper import discogs_artistas, volcado_artistas
    from scraper.http import Bloqueado

    def corta(nav, base):
        raise Bloqueado("data.discogs.com: HTTP 403")
    monkeypatch.setattr(discogs_artistas, "ultimo", corta)
    assert discogs_artistas.main() == 0 and "HTTP 403" in capsys.readouterr().out
    fuente = inspect.getsource(volcado_artistas)
    assert fuente.index('(cfg.get("discogs") or {}).get("activo")') < fuente.index("completar(nav")

