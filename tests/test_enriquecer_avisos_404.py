"""E6 (aviso si un servicio devuelve vacío) y E7 (el 404 de Discogs se recuerda con caducidad) de N9.81-B."""
import datetime as dt
import json

from scraper.servicios import Extras


class Resp:
    def __init__(self, estado, texto=""):
        self.estado, self.texto, self.desde_cache = estado, texto, False


class Nav:
    def __init__(self, f):
        self.f, self.llamadas = f, 0

    def get(self, url, acepta=None):
        self.llamadas += 1
        return self.f(url)


def test_e7_404_de_discogs_no_se_repite_hasta_que_caduca(tmp_path):
    ex = Extras(Nav(lambda u: Resp(404)), {}, str(tmp_path / "c.json"))
    assert ex._discogs_estilos("release", "9") == [] and ex.nav.llamadas == 1
    assert ex._discogs_estilos("release", "9") == [] and ex.nav.llamadas == 1          # recordado: no pregunta otra vez
    ex.cache["no404:dg:release:9"] = (dt.date.today() - dt.timedelta(days=61)).isoformat()   # caducó (60 días)
    ex._discogs_estilos("release", "9")
    assert ex.nav.llamadas == 2


def test_e7_un_error_de_red_o_un_500_no_se_recuerda_como_inexistente(tmp_path):
    ex = Extras(Nav(lambda u: Resp(500)), {}, str(tmp_path / "c.json"))
    ex._discogs_estilos("release", "9")
    ex._discogs_estilos("release", "9")
    assert ex.nav.llamadas == 2 and "no404:dg:release:9" not in ex.cache


def test_e6_avisa_si_un_servicio_contesta_vacio_casi_siempre(tmp_path):
    ex = Extras(Nav(lambda u: Resp(200, "{}") if "deezer" in u else Resp(200, json.dumps({"a": 1}))), {"aviso_vacio_min_llamadas": 10}, str(tmp_path / "c.json"))
    for i in range(12):
        ex._json("deezer", f"https://api.deezer.com/x{i}")
        ex._json("wikidata", f"https://www.wikidata.org/y{i}")
    av = ex.avisos()
    assert len(av) == 1 and av[0].startswith("deezer: 12 de 12")


def test_e6_avisa_si_un_servicio_no_contesta_nunca_o_bloquea(tmp_path):
    """Con el servicio caído del todo no salía ningún aviso: solo se contaban las que habían contestado algo."""
    from scraper.http import Bloqueado

    class Caido:
        def get(self, url, **kw):
            raise Bloqueado("wikidata.org: 403") if "wikidata" in url else ConnectionError("sin red")
    ex = Extras(Caido(), {"aviso_vacio_min_llamadas": 10}, str(tmp_path / "c.json"))
    for i in range(12):
        ex._json("deezer", f"https://api.deezer.com/x{i}")
        ex._json("wikidata", f"https://www.wikidata.org/y{i}")
    assert [a.split(":")[0] for a in ex.avisos()] == ["deezer", "wikidata"] and "12 de 12" in ex.avisos()[0]
    assert not ex.consultas                                    # el tope de preguntas por carga no se gasta con las que no salieron


def test_e6_pocas_llamadas_no_avisan(tmp_path):
    ex = Extras(Nav(lambda u: Resp(200, "[]")), {}, str(tmp_path / "c.json"))
    for i in range(5):
        ex._json("deezer", f"https://api.deezer.com/x{i}")
    assert ex.avisos() == []
