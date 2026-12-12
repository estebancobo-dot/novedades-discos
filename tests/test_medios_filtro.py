"""N9.62: el filtro «Reseñado por» solo ofrece los medios con muchos discos y el índice lleva sus números."""
from scraper.web import medios_filtro


def _disco(i, *fuentes):
    return {"id": i, "resenas": [{"fuente": f, "nombre": f.upper()} for f in fuentes]}


def test_solo_medios_con_el_minimo_de_discos_y_numeros_en_el_indice():
    discos = [_disco("a", "x", "y"), _disco("b", "x"), _disco("c", "x", "y"), _disco("d")]
    salida = [{"id": d["id"]} for d in discos]
    medios = medios_filtro(discos, salida, {}, 3)
    assert [m["id"] for m in medios] == ["x"] and medios[0]["d"] == 3
    assert [s.get("medios") for s in salida] == [[0], [0], [0], None]
    assert medios_filtro(discos, [{"id": "a"}], {}, 99) == []
