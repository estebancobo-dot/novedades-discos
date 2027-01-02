"""N9.626: de las líneas que da cada fuente a una ficha de disco (scraper/recogida/disco.py): qué nombre, sello, portada, reseñas y fechas quedan."""
import datetime as dt
import re

import pytest

from scraper.lectores import Item
from scraper.recogida import disco as D

HOY = dt.date(2026, 12, 23)
FUENTES = {
    "rev": {"id": "rev", "nombre": "Revista – reseñas", "rol": "resena", "familia": "country", "web": "https://rev.example"},
    "lis": {"id": "lis", "nombre": "Lista", "rol": "listado", "familia": "country", "web": "https://lis.example"},
    "todo": {"id": "todo", "nombre": "Generalista", "rol": "listado", "familia": "todas", "mixta": True},
    "cat": {"id": "cat", "nombre": "Catálogo", "rol": "listado", "familia": "todas", "lector": "radar_deezer"},
    "sel": {"id": "sel", "nombre": "Sello X", "rol": "sello", "familia": "folk", "sello": "Sello X"},
    "anual": {"id": "anual", "nombre": "Lo mejor", "rol": "lista_anual", "familia": "todas"},
}


def ficha(items, mb=None, artistas=(), bc=None, previos=None, fecha=dt.date(2026, 11, 6), pistas=None, sec=(), **k):
    d = {"clave": "ruby hollow|long gone", "items": items, "mb": mb, "mb_artistas": list(artistas)}
    return D._disco(d, fecha, True, "fuente", pistas, set(sec), FUENTES, HOY, previos or {}, bc, **k)


class BandcampFalso:
    def __init__(self, respuesta):
        self.respuesta, self.pedidas = respuesta, []

    def disco(self, *a):
        self.pedidas.append(a)
        return self.respuesta


# ------------------------------------------------------------------ la ficha entera
def test_una_sola_linea_da_la_ficha_minima_completa():
    assert ficha([Item("lis", " Ruby Hollow ", "Long Gone", dt.date(2026, 11, 6))]) == {
        "id": "ruby-hollow-long-gone", "artista": "Ruby Hollow", "titulo": "Long Gone", "fecha": "2026-11-06", "fecha_exacta": True, "fecha_origen": "fuente",
        "estado": "publicado", "sello": None, "sello_origen": None, "familias": ["country"], "subgeneros": [], "etiquetas_originales": [], "descripciones": [],
        "etiquetas_musicbrainz_bandcamp": [], "portada": None, "imagenes": [], "pistas": None, "pistas_origen": None, "tipo": "álbum",
        "tipo_verificado": False, "idioma": None, "idioma_origen": None, "creditos": [],
        "fuentes": [{"id": "lis", "nombre": "Lista", "rol": "listado", "url": "https://lis.example", "fecha": None, "salida": "2026-11-06"}], "resenas": [], "enlaces": {},
        "enlace_artista_bandcamp": None, "en_bandcamp": False, "mbid": None, "mbid_artistas": [], "requiere_subgenero": False, "primera_mencion": None,
        "detectado": "2026-12-23"}


def test_sin_musicbrainz_manda_el_nombre_del_catalogo_y_no_el_copiado_a_mano():
    """26-dic: Pause & Play escribe «NODEGA» y Deezer «BODEGA»; con el nombre de la lista el disco se quedaba sin artista y sin género."""
    lista, catalogo = Item("lis", "NODEGA", "Rot in Helvetica"), Item("cat", "BODEGA", "Rot in Helvetica")
    for items in ([lista, catalogo], [catalogo, lista]):
        assert ficha(items)["artista"] == "BODEGA"
    assert ficha([Item("lis", "Ruby Hollow", "Long Gone"), Item("cat", "RUBY HOLLOW BAND", "LONG GONE")])["artista"] == "Ruby Hollow"      # todo en mayúsculas, no


def test_con_musicbrainz_y_bandcamp_la_ficha_lleva_lo_de_los_dos():
    mb = {"rg": "g1", "artista": "Ruby Hollow", "titulo": "Long Gone Daddy", "sellos": ["Fat Possum", "Otro"], "tipo": "Album", "idioma": "eng", "creditos": [{"n": "x"}],
          "artistas_id": ["a1"], "enlaces": {"bandcamp": "https://ruby.bandcamp.com/album/daddy", "spotify": "s"}, "portada": None}
    artistas = [{"enlaces": {"bandcamp": "https://ruby.bandcamp.com", "web": "w1"}, "generos": ["country"], "etiquetas": ["outlaw", "country"]},
                {"enlaces": {"bandcamp": "https://otro.bandcamp.com"}, "etiquetas": ["folk"]}]
    bc = BandcampFalso({"url": "https://ruby.bandcamp.com/album/long-gone", "portada": "p.jpg", "pistas": 11, "etiquetas": ["folk", "twang"]})
    d = ficha([Item("lis", "Ruby Hollow", "Long Gone", sello="Sello de la lista", portada="lista.jpg")], mb, artistas, bc, sec={"Live"})
    assert bc.pedidas == [("Long Gone Daddy", "https://ruby.bandcamp.com/album/daddy", "https://ruby.bandcamp.com")]
    assert (d["titulo"], d["sello"], d["portada"], d["pistas"]) == ("Long Gone Daddy", "Fat Possum", "p.jpg", 11)
    assert d["enlaces"] == {"bandcamp": "https://ruby.bandcamp.com/album/long-gone", "spotify": "s", "musicbrainz": "https://musicbrainz.org/release-group/g1"}
    assert d["etiquetas_musicbrainz_bandcamp"] == ["country", "outlaw", "folk", "twang"]
    assert (d["tipo"], d["tipo_verificado"], d["idioma"], d["creditos"]) == ("álbum (directo)", True, "eng", [{"n": "x"}])
    assert (d["mbid"], d["mbid_artistas"], d["en_bandcamp"], d["enlace_artista_bandcamp"]) == ("g1", ["a1"], True, "https://ruby.bandcamp.com")
    assert mb["enlaces"]["bandcamp"].endswith("/daddy")          # lo guardado de MusicBrainz no se toca


def test_bandcamp_no_pisa_la_portada_ni_las_pistas_que_ya_hay_y_un_enlace_de_artista_no_es_el_del_disco():
    bc = BandcampFalso({"url": "u", "portada": "bc.jpg", "pistas": 3})
    d = ficha([Item("lis", "Ruby Hollow", "Long Gone")], {"enlaces": {"bandcamp": "https://ruby.bandcamp.com"}, "portada": "mb.jpg"}, bc=bc, pistas=12)
    assert bc.pedidas == [("Long Gone", None, None)] and (d["portada"], d["pistas"], d["enlaces"]) == ("mb.jpg", 12, {"bandcamp": "u"})
    solo_artista = BandcampFalso(None)
    d = ficha([Item("lis", "Ruby Hollow", "Long Gone", portada="lista.jpg")], artistas=[{"enlaces": {"bandcamp": "b"}}], bc=solo_artista)
    assert solo_artista.pedidas == [("Long Gone", None, "b")] and d["en_bandcamp"] and d["enlaces"] == {} and d["portada"] == "lista.jpg"
    sin_enlace = BandcampFalso({"url": "u"})
    assert ficha([Item("lis", "Ruby Hollow", "Long Gone")], bc=sin_enlace)["enlaces"] == {} and sin_enlace.pedidas == []


def test_el_nombre_en_mayusculas_cede_ante_el_bien_escrito():
    bien, gritado = Item("lis", "Ruby Hollow", "Long Gone"), Item("rev", "RUBY HOLLOW", "LONG GONE")
    d = ficha([gritado, bien])
    assert (d["artista"], d["titulo"]) == ("Ruby Hollow", "Long Gone")
    d = ficha([gritado, bien], {"artista": "RUBY HOLLOW", "titulo": "LONG GONE"})          # también si es MusicBrainz quien grita
    assert (d["artista"], d["titulo"]) == ("Ruby Hollow", "Long Gone")
    d = ficha([gritado], {"artista": "RUBY HOLLOW", "titulo": "LONG GONE"})                # nadie lo escribe mejor: se queda
    assert (d["artista"], d["titulo"]) == ("RUBY HOLLOW", "LONG GONE")
    d = ficha([bien], {"artista": "Ruby Hollow Band", "titulo": "Long Gone Again"})          # si MusicBrainz lo escribe bien, manda
    assert (d["artista"], d["titulo"]) == ("Ruby Hollow Band", "Long Gone Again")
    d = ficha([Item("rev", "Ruby H.", "Long gone"), Item("lis", "Ruby Hollow", "Long Gone")])      # a igualdad manda el listado, no el titular de la reseña
    assert (d["artista"], d["titulo"]) == ("Ruby Hollow", "Long Gone")


def test_el_sello_sale_de_musicbrainz_de_la_linea_o_de_la_fuente_en_ese_orden():
    de_linea, de_fuente = Item("lis", "A", "T", sello="De la línea"), Item("sel", "A", "T")
    assert ficha([de_fuente, de_linea], {"sellos": ["De MB"]})["sello"] == "De MB"
    assert ficha([de_fuente, de_linea], {"sellos": []})["sello"] == "De la línea"
    assert ficha([Item("lis", "A", "T"), de_fuente])["sello"] == "Sello X"


def test_estado_familias_y_genero_exigido():
    manana = HOY + dt.timedelta(days=1)
    assert ficha([Item("lis", "A", "T")], fecha=manana)["estado"] == "proximamente" and ficha([Item("lis", "A", "T")], fecha=HOY)["estado"] == "publicado"
    d = ficha([Item("todo", "A", "T"), Item("anual", "A", "T")])
    assert d["familias"] == [] and d["requiere_subgenero"] is True              # solo fuentes que mezclan géneros: tiene que demostrar que es de los nuestros
    d = ficha([Item("todo", "A", "T"), Item("sel", "A", "T"), Item("lis", "A", "T")])
    assert d["familias"] == ["country", "folk"] and d["requiere_subgenero"] is False


def test_un_disco_ya_conocido_conserva_cuando_se_vio_y_su_subgenero():
    previos = {"ruby-hollow-long-gone": {"detectado": "2026-01-02", "subgeneros": ["americana"]}, "otro": {"detectado": "2020-01-01"}}
    d = ficha([Item("lis", "A", "T")], previos=previos)
    assert (d["detectado"], d["subgeneros"]) == ("2026-01-02", ["americana"])


def test_las_descripciones_van_sin_repetir_con_las_listas_al_final_y_con_tope():
    items = [Item("anual", "A", "T", extra="AAA Mejores"), Item("lis", "A", "T", extra="zeta larga"), Item("lis", "A", "T", extra="beta"), Item("rev", "A", "T", extra="beta"),
             Item("lis", "A", "T", extra="cd")]
    assert ficha(items)["descripciones"] == ["beta", "zeta larga", "AAA Mejores"]          # «cd» (3 letras o menos) no describe nada
    assert ficha(items, max_descripciones=2)["descripciones"] == ["beta", "zeta larga"]


# ------------------------------------------------------------------ lo que suma cada fuente
def vacia():
    return {"fuentes": [], "resenas": [], "etiquetas_originales": [], "primera_mencion": None}


def test_una_resena_apunta_fuente_critica_etiquetas_y_primera_mencion():
    d = vacia()
    it = Item("rev", "Ruby Hollow", "Long Gone", dt.date(2026, 11, 20), "publicacion", url="https://rev.example/r", nota="8/10", etiquetas=["Folk", "", "Folk"], genero="Rock",
              extra="Ruby Hollow Long Gone A slow and warm record that grows with every listen until the end. More.")
    D._anadir_fuente(d, it, FUENTES)
    assert d == {"fuentes": [{"id": "rev", "nombre": "Revista – reseñas", "rol": "resena", "url": "https://rev.example/r", "fecha": "2026-11-20"}],
                 "resenas": [{"fuente": "rev", "nombre": "Revista – reseñas", "url": "https://rev.example/r", "nota": "8/10", "fecha": "2026-11-20",
                              "frase": "A slow and warm record that grows with every listen until the end."}],
                 "etiquetas_originales": ["Folk", "Rock"], "primera_mencion": "2026-11-20"}


def test_la_frase_de_la_resena_quita_lo_que_diga_su_fuente():
    d, texto = vacia(), "Album of the day: A slow and warm record that grows with every listen until the end. More."
    D._anadir_fuente(d, Item("rev", "Ruby Hollow", "Long Gone", extra=texto), {"rev": {**FUENTES["rev"], "frase_quitar": "^Album of the day: "}})
    assert d["resenas"][0]["frase"] == "A slow and warm record that grows with every listen until the end."
    d = vacia()
    D._anadir_fuente(d, Item("rev", "Ruby Hollow", "Long Gone", extra=texto, frase="La suya."), FUENTES)
    assert d["resenas"][0]["frase"] == "La suya."


def test_la_segunda_lectura_completa_la_resena_pero_no_cambia_lo_que_ya_dice():
    d = vacia()
    D._anadir_fuente(d, Item("rev", "A", "T", url="u1", nota="7/10"), FUENTES)
    assert d["resenas"] == [{"fuente": "rev", "nombre": "Revista – reseñas", "url": "u1", "nota": "7/10", "fecha": None}]
    D._anadir_fuente(d, Item("rev", "A", "T", url="u2", nota="1/10", frase="Buena."), FUENTES)
    assert len(d["fuentes"]) == len(d["resenas"]) == 1 and (d["resenas"][0]["nota"], d["resenas"][0]["frase"], d["resenas"][0]["url"]) == ("7/10", "Buena.", "u1")


def test_que_es_resena_lo_dice_el_rol_o_la_direccion():
    por_id = {"n": {"id": "n", "nombre": "N", "rol": "noticia", "resena_si_url": "/reviews/"}, "r": {"id": "r", "nombre": "R", "rol": "resena", "no_resena_si_url": "/news/"}}

    def resenas(fuente, url, **k):
        d = vacia()
        D._anadir_fuente(d, Item(fuente, "A", "T", url=url, **k), por_id)
        assert [f["id"] for f in d["fuentes"]] == [fuente]
        return [r["fuente"] for r in d["resenas"]]
    assert resenas("n", "x/reviews/1") == ["n"] and resenas("n", "x/news/1") == []
    assert resenas("r", "x/reviews/1") == ["r"] and resenas("r", "x/news/1") == []
    assert resenas("r", "x/1", resenas_extra=[{"medio": "Mojo", "nota": "80"}]) == ["r:mojo"]          # un agregador no es autor de la crítica que cita


def test_un_agregador_apunta_cada_medio_una_vez():
    d, por_id = vacia(), {"agr": {"id": "agr", "nombre": "Agregador – todo", "rol": "resena"}}
    it = Item("agr", "A", "T", url="u", fecha_publicacion=dt.date(2026, 5, 4), resenas_extra=[{"medio": "Mojo", "nota": "80"}, {"medio": "MOJO", "nota": "10"}, {"medio": "Uncut"}])
    D._anadir_fuente(d, it, por_id)
    assert d["resenas"] == [{"fuente": "agr:mojo", "nombre": "Mojo (vía Agregador)", "url": "u", "nota": "80", "fecha": "2026-05-04"},
                            {"fuente": "agr:uncut", "nombre": "Uncut (vía Agregador)", "url": "u", "nota": None, "fecha": "2026-05-04"}]


def test_la_primera_mencion_es_la_fecha_de_publicacion_mas_antigua_y_no_la_de_salida():
    d = vacia()
    D._anadir_fuente(d, Item("lis", "A", "T", dt.date(2026, 1, 1)), FUENTES)          # fecha de lanzamiento: ni es mención ni la fecha de la fuente
    assert d["primera_mencion"] is None and d["fuentes"][0]["fecha"] is None
    for dia, queda in ((20, "2026-11-20"), (25, "2026-11-20"), (3, "2026-11-03")):
        D._anadir_fuente(d, Item("rev", "A", "T", fecha_publicacion=dt.date(2026, 11, dia)), FUENTES)
        assert d["primera_mencion"] == queda


# ------------------------------------------------------------------ fechas, nombres e identificadores
@pytest.mark.parametrize("texto, inicio, fin", [
    ("2026-02-30", (None, False), None), ("2026-13", (None, False), None), ("", (None, False), None),
    ("2025-12", (dt.date(2025, 12, 1), False), dt.date(2025, 12, 31)), ("2026-11", (dt.date(2026, 11, 1), False), dt.date(2026, 11, 30)),
    ("2026-01-05", (dt.date(2026, 1, 5), True), dt.date(2026, 1, 5))])
def test_fechas_de_musicbrainz(texto, inicio, fin):
    assert D._fecha_mb(texto) == inicio and D._fin_periodo(texto) == fin
    assert D._fin_periodo(None) is None


def test_que_cuenta_como_escrito_en_mayusculas():
    assert D._mayusculas("RUBY HOLLOW") and D._mayusculas("RUBY 77") and not D._mayusculas("Ruby Hollow")
    assert not D._mayusculas("MGK") and D._mayusculas("ABBA")                                # tres letras son unas siglas
    assert not D._mayusculas("ABCDe") and D._mayusculas("ABCDEf") and not D._mayusculas("")   # hace falta más del 80 %


def test_el_artista_se_recorta_del_titular_con_su_etiqueta():
    rx = re.compile(r"\s+(finds|’s|'s|on)\b", re.I)
    f = lambda a, *e: D.artista_desde_etiquetas(a, list(e), rx)
    assert f("Jack Barksdale Finds His Place", "jack barksdale", "country") == "Jack Barksdale"
    assert f("Jack Barksdale Finds His Place", "jack", None) == "Jack Barksdale Finds His Place"          # una palabra sola no basta
    assert f("Jack Barksdale Band", "jack barksdale") == "Jack Barksdale Band"                              # lo que sobra no es de un titular
    assert f("Jack Barksdale", "jack barksdale") == "Jack Barksdale" and f(None, "a b") == ""
    assert f("Jack White On Fire Finds Us", "jack white", "jack white on fire") == "Jack White On Fire"          # la etiqueta más larga primero
    assert f("Zeta Jones On Fire Finds Us", "zeta jones", "zeta jones on fire", "aaa bbb") == "Zeta Jones On Fire"
    assert D.artista_desde_etiquetas("Muscadine Bloodline’s New Record", ["muscadine bloodline"], re.compile("[’']s")) == "Muscadine Bloodline"


def test_un_sencillo_es_adelanto_solo_si_salio_bastante_antes():
    f = lambda primera, tipo="Single", fuente=dt.date(2026, 2, 28): D.sencillo_previo({"tipo": tipo, "primera_fecha": primera}, fuente, 21)
    assert f("2026-01-17") is True and f("2026-02-07") is True and f("2026-02-08") is False
    assert not f("2026-01-17", "Album") and not f("2026-01") and not f(None) and not f("2026-01-17", fuente=None) and not f("2026-01-17", None)


def test_identificador_del_disco():
    assert D._slug("The Beths|Straight Line") == "beths-straight-line" and D._slug("x|b") == "x-b"
    assert D._slug("x" * 100) == "x" * 90 and D._slug("ab").startswith("ab-") and len(D._slug("ab")) == 11
    a, b = D._slug("東京|夜"), D._slug("東京|朝")
    assert a != b and len(a) == len(b) == 8                                                     # sin letras latinas: una huella, y distinta


def test_fuentes_que_mezclan_generos():
    assert [D._mixta(f) for f in ({"mixta": True, "familia": "folk"}, {"rol": "lista_anual"}, {"rol": "lista_anual", "familia": "todas"},
                                  {"rol": "lista_anual", "familia": "folk"}, {"rol": "listado", "familia": "todas"}, {})] == [True, True, True, False, False, False]


# ------------------------------------------------------------------ Bandcamp adelantado
def test_lo_que_se_pide_a_bandcamp_por_adelantado_es_lo_mismo_que_pide_la_ficha():
    mb = {"titulo": "LONG GONE", "enlaces": {"bandcamp": "https://r.bandcamp.com/album/x"}}
    d = {"items": [Item("rev", "RUBY HOLLOW", "LONG GONE"), Item("lis", "Ruby Hollow", "Long Gone")], "mb": mb,
         "mb_artistas": [{"enlaces": {"bandcamp": "b1"}}, {"enlaces": {"bandcamp": "b2"}}, {}]}
    assert D._args_bandcamp(d, FUENTES) == ("Long Gone", "https://r.bandcamp.com/album/x", "b1")
    bc = BandcampFalso(None)
    ficha(d["items"], mb, d["mb_artistas"], bc)
    assert bc.pedidas == [D._args_bandcamp(d, FUENTES)]
    d["mb"] = {"enlaces": {"bandcamp": "https://r.bandcamp.com"}}
    assert D._args_bandcamp(d, FUENTES) == ("Long Gone", None, "b1")
    assert D._args_bandcamp({"items": d["items"], "mb": None, "mb_artistas": None}, FUENTES) is None
    otros = {"items": [Item("rev", "Ruby H.", "Long gone"), Item("lis", "Ruby Hollow", "Long Gone")], "mb_artistas": [{"enlaces": {"bandcamp": "b"}}]}
    assert D._args_bandcamp(otros, FUENTES)[0] == "Long Gone" and D._args_bandcamp({**otros, "mb": {"titulo": "Long Gone!"}}, FUENTES)[0] == "Long Gone!"
    medio = [Item("lis", "Ruby Hollow", "LONG GONE"), Item("rev", "Ruby H.", "Long gone")]                      # basta con que el título esté en mayúsculas para dejarlo el último
    assert D._args_bandcamp({**otros, "items": medio}, FUENTES)[0] == "Long gone" == ficha(medio)["titulo"]
    assert D._args_bandcamp({"items": d["items"][:1], "mb_artistas": [{"enlaces": {"bandcamp": "b"}}]}, FUENTES) == ("LONG GONE", None, "b")


def test_la_lectura_adelantada_que_falla_no_tumba_nada():
    class Roto(BandcampFalso):
        def disco(self, *a):
            super().disco(*a)
            raise ConnectionError("sin red")
    bc = Roto(None)
    assert D._bc_seguro(bc, "T", "u", "a") is None and bc.pedidas == [("T", "u", "a")]


# ------------------------------------------------------------------ cargas parciales
def _guardado(id_, fecha, **k):
    return {"id": id_, "fecha": fecha, "fecha_exacta": True, "fecha_origen": "fuente", "fuentes": [], "resenas": [], "descripciones": [], **k}


def test_una_carga_parcial_conserva_lo_de_antes_que_sigue_en_la_ventana():
    limite = dt.date(2026, 1, 1)
    previos = {"a": _guardado("a", "2026-03-01", portada="vieja.jpg", descripciones=["x1", "x2", "x3"]), "justo": _guardado("justo", "2026-01-01"),
               "viejo": _guardado("viejo", "2025-12-31"), "sin": {"id": "sin"}}
    r = {d["id"]: d for d in D._fusionar([_guardado("a", "2026-03-01", portada=None), _guardado("nuevo", "2020-01-01")], previos, limite, HOY, max_descripciones=2)}
    assert list(r) == ["a", "nuevo", "justo"] and r["a"]["portada"] == "vieja.jpg" and r["a"]["descripciones"] == ["x1", "x2"]


def test_los_descartes_anteriores_se_conservan_salvo_que_ya_no_valgan():
    x = lambda t, fecha="2026-05-01", fuentes=("a",): {"artista": "A", "titulo": t, "fecha": fecha, "fuentes": list(fuentes)}
    previos = [x("sigue"), x("entró"), x("otra vez"), x("releído", fuentes=("b",)), x("a medias", fuentes=("a", "b")), x("antiguo", "2025-12-31"), x("límite", "2026-01-01"), x("sin fecha", None)]
    nuevos = [x("Otra Vez")]
    r = D.fusionar_descartados(previos, nuevos, [x("ENTRÓ")], {"b"})
    assert [d["titulo"] for d in r] == ["sigue", "a medias", "antiguo", "límite", "sin fecha", "Otra Vez"]
    assert [d["titulo"] for d in D.fusionar_descartados(previos, nuevos, [], None)] == ["sigue", "entró", "releído", "a medias", "antiguo", "límite", "sin fecha", "Otra Vez"]
    # con --fechas solo se ha leído un tramo: lo anterior y lo que no tiene fecha se conserva aunque sea de esa fuente
    assert [d["titulo"] for d in D.fusionar_descartados([x("marzo", "2026-03-01"), x("mayo"), x("sin fecha", None)], [], [], {"a"}, "2026-04-01")] == ["marzo", "sin fecha"]


def test_lo_que_no_queda_en_ningun_sitio_se_cuenta():
    """N9.679: 25 lanzamientos leídos desaparecían sin que nada avisara."""
    leidos = [Item("a", "Ruby Hollow", "Sale"), Item("a", "Ruby Hollow", "Descartado"), Item("a", "Ruby Hollow", "De Lista"), Item("a", "Ruby Hollow", "Perdido"), Item("b", "RUBY HOLLOW", "Perdido!"),
              Item("a", "Ruby Hollow", "Titular", mencion="Ruby Hollow announce")]
    antes = [{"id": "viejo-id", "artista": "Ruby Hollow", "titulo": "Otro Nombre"}, {"artista": "Ruby Hollow", "titulo": "Sin Id"}]
    salida = [{"id": D._slug("ruby hollow|sale"), "artista": "Ruby Hollow", "titulo": "Sale"}, {"id": "viejo-id", "artista": "R. Hollow", "titulo": "Nuevo Nombre"}]
    r = D.sin_rastro(leidos, antes, salida, [{"artista": "Ruby Hollow", "titulo": "DESCARTADO"}], ["ruby hollow|de lista"])
    assert r == {"total": 2, "ejemplos": ["Ruby Hollow – Perdido (leído en a)", "Ruby Hollow – Sin Id (ya estaba)"]}
    assert D.sin_rastro(leidos, antes, [], [], maximo=1)["ejemplos"] == ["Ruby Hollow – Sale (leído en a)"] and D.sin_rastro([], [], [], []) == {"total": 0, "ejemplos": []}


def test_un_descarte_apunta_por_que_y_de_quien():
    g = [Item("rev", "A", "T", dt.date(2026, 2, 1)), Item("lis", "B", "U"), Item("lis", "B", "U")]
    assert D._descartado(g, "EP", FUENTES) == {"artista": "A", "titulo": "T", "motivo": "EP", "fuentes": ["lis", "rev"], "fecha": "2026-02-01", "familia": ["country"]}


# ------------------------------------------------------------------ contrato
def test_el_contrato_cambia_si_cambia_una_clave():
    from dataclasses import fields
    assert D.claves_item() == [f.name for f in fields(Item)] and D.claves_item()[:4] == ["fuente", "artista", "titulo", "fecha"]
    assert D.claves_candidato() == list(ficha([Item("lis", "A", "T")]))
    h = D.huella_contrato(["a"], ["b"])
    assert re.fullmatch("[0-9a-f]{16}", h) and h == D.huella_contrato(("a",), ("b",)) and h != D.huella_contrato(["a", "b"], []) != D.huella_contrato([], ["a", "b"])


def test_una_revista_que_titula_en_mayusculas_no_las_lleva_a_la_web():
    """24-dic: Maximum Volume Music escribe todo el titular en mayúsculas. Si MusicBrainz u otra fuente da el nombre, manda ese."""
    assert [D.sin_mayusculas(s) for s in ("THE HEART WANTS WHAT IT WANTS", "LION’S SHARE", "AC/DC", "ROLLIN’ WITH DJ IV", "Songs OF love")] == \
        ["The Heart Wants What It Wants", "Lion’s Share", "AC/DC", "Rollin’ with DJ IV", "Songs OF love"]
    FUENTES["mvm"] = {"id": "mvm", "nombre": "MVM", "rol": "resena", "familia": "hardrock", "titulares_en_mayusculas": True}
    try:
        solo, con_otra = ficha([Item("mvm", "KAZ MURPHY", "MAKING NOISE")]), ficha([Item("mvm", "MGMT BAND", "LOSS OF LIFE"), Item("lis", "MgmT Band", "Loss Of Life")])
        assert (solo["artista"], solo["titulo"]) == ("Kaz Murphy", "Making Noise") and (con_otra["artista"], con_otra["titulo"]) == ("MgmT Band", "Loss Of Life")
        mb = ficha([Item("mvm", "KISSIN DYNAMITE", "BACK")], mb={"artista": "KISSIN’ DYNAMITE", "titulo": "BACK WITH A BANG"})
        assert mb["titulo"] == "BACK WITH A BANG"                       # así lo escribe MusicBrainz
    finally:
        del FUENTES["mvm"]


@pytest.mark.parametrize("mb, lineas, queda", [
    (None, [("cat", "Perfect Strangers (Deluxe Edition)"), ("lis", "Perfect Strangers")], "Perfect Strangers"),
    ({"titulo": "OCMS XMAS"}, [("cat", "OCMS XMAS (Deluxe)")], "OCMS XMAS"),                          # en mayúsculas ganaba la otra lectura
    (None, [("cat", "Karma Alarm (Deluxe)")], "Karma Alarm (Deluxe)"),                                # nadie da el normal: sigue siendo una edición
])
def test_la_edicion_ampliada_no_tapa_el_titulo_del_disco(mb, lineas, queda):
    assert ficha([Item(f, "Ruby Hollow", t, dt.date(2026, 11, 6)) for f, t in lineas], mb)["titulo"] == queda
