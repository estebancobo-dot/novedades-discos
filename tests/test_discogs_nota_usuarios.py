"""N9.30: la nota de usuarios de Discogs se guarda de la misma respuesta que ya pedimos para los estilos."""
import json
from scraper.enriquecer import Extras


def test_guarda_nota_de_usuarios(tmp_path):
    class Resp:
        estado = 200
        texto = json.dumps({"styles": ["Indie Rock"], "genres": ["Rock"], "community": {"rating": {"average": 4.31, "count": 57}}})

    class Nav:
        def get(self, url, acepta=None):
            return Resp()

    ex = Extras(Nav(), {}, str(tmp_path / "c.json"))
    assert ex._discogs_estilos("release", "1", "") == ["Indie Rock", "Rock"]
    assert ex.cache["dgr:release:1"] == {"v": 4.31, "n": 57}
