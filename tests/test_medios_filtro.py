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


def test_el_mismo_medio_directo_y_por_wikipedia_es_uno_solo_en_el_filtro():
    """N9.560: The Line of Best Fit salía con 255 discos por su web y con 35 por Wikipedia, y al filtrar faltaban los segundos."""
    r = lambda f, n: {"fuente": f, "nombre": n}
    directa, wiki = r("tlobf", "The Line of Best Fit – reseñas (indie)"), r("wikipedia:line of best fit", "The Line of Best Fit")
    discos = [{"id": "a", "resenas": [directa]}, {"id": "b", "resenas": [directa]}, {"id": "c", "resenas": [wiki]}, {"id": "d", "resenas": [r("x", "Otro")]}]
    salida = [{"id": d["id"]} for d in discos]
    assert medios_filtro(discos, salida, {}, 1)[0] == {"id": "tlobf", "n": "The Line of Best Fit", "d": 3}       # el id de siempre: los enlaces guardados valen
    assert [s["medios"] for s in salida] == [[0], [0], [0], [1]]


def test_un_medio_con_descripcion_en_el_nombre_es_el_mismo_y_otra_edicion_nacional_no():
    from scraper.resenas import medio_id
    assert medio_id("Louder Than War (punk, post-punk, indie)") == medio_id("Louder Than War")
    assert medio_id("DIY (magazine)") == medio_id("DIY Magazine") == medio_id("DIY")
    assert medio_id("Rolling Stone (de)") != medio_id("Rolling Stone")
