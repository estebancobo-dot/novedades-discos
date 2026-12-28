"""N9.653: los detalles de los discos, sacados de la copia completa de MusicBrainz en vez de preguntarlos de uno en uno."""
import pytest

from scraper import detalles_mb as DM
from scraper.musicbrainz import MusicBrainz
from scraper.recogida.disco import completar_con_la_copia

G1, G2, G3 = ("%08d-0000-0000-0000-000000000000" % n for n in (1, 2, 3))
N = "\\N"


@pytest.fixture
def copia(tmp_path):
    """Una copia en miniatura, con las columnas en su sitio: el disco 1 con dos ediciones y créditos; el 2, casi vacío; el 3 no es de los nuestros."""
    t = {
        "release_group": [["1", G1, "Uno", "9", "1"], ["2", G2, "Dos", "9", "1"], ["3", G3, "Tres", "9", "1"]],
        "language": [["120", "eng", "eng", "en", "English", "2", "eng"], ["150", "fra", "fre", "fr", "French", "2", "fra"]],
        "release_status": [["1", "Official"], ["3", "Bootleg"]],
        "release": [["10", "r-pirata", "Uno", "9", "1", "3", N, "120", N], ["11", "r-buena", "Uno", "9", "1", "1", N, "120", N], ["12", "r-tarde", "Uno", "9", "1", "1", N, "150", N],
                    ["20", "r-dos", "Dos", "9", "2", N, N, N, N], ["30", "r-tres", "Tres", "9", "3", "1", N, N, N]],
        "iso_3166_1": [["222", "US"], ["221", "GB"]],
        "release_country": [["10", "222", "2024", "1", "1"], ["11", "222", "2026", "3", "6"], ["11", "221", "2026", "3", "6"], ["12", "222", "2026", "9", "1"]],
        "release_unknown_country": [["20", "2026", N, N]],
        "medium": [["1", "11", "1", "1", "", "0", "f", "7", "g"], ["2", "11", "2", "1", "", "0", "f", "5", "g"], ["3", "30", "1", "1", "", "0", "f", "9", "g"], ["4", "12", "1", "12", "", "0", "f", "12", "g"],
                   ["5", "20", "1", "12", "", "0", "f", "0", "g"]],
        "recording": [["1", "rec-1", "Primera"], ["2", "rec-2", "Segunda"], ["9", "rec-9", "De otro"]],
        "track": [[str(i), "g", {"Primera": "1", "Segunda": "2"}.get(nombre, "8"), m, pos, "A1", nombre, "7", ms, "0", "h", datos] for i, (m, pos, nombre, ms, datos) in enumerate(
            [("2", "1", "Tercera\\\\B", N, "f"), ("1", "2", "Segunda", "61500", "f"), ("1", "1", "Primera", "200499", "f"), ("1", "0", "Escondida", "9", "f"), ("2", "2", "Datos", "9", "t"),
             ("3", "1", "De otro", "9", "f")])],
        "release_label": [["1", "11", "50", N], ["2", "12", "51", N], ["3", "11", N, "CAT"]],
        "label": [["50", "l1", "Sello Bueno"], ["51", "l2", "Otro"]],
        "l_release_url": [["1", "70", "11", "90"], ["2", "70", "12", "91"], ["3", "70", "30", "92"]],
        "url": [["90", "u1", "https://uno.bandcamp.com/album/uno"], ["91", "u2", "https://otro.bandcamp.com/album/uno"], ["92", "u3", "https://x.y"]],
        "l_artist_release": [["1", "80", "7", "11"], ["2", "81", "8", "11"], ["3", "82", "8", "11"], ["4", "80", "7", "12"]],
        "link": [["80", "30"], ["81", "44"], ["82", "99"]],
        "link_type": [["30", N, "0", "g", "artist", "release", "producer"], ["44", N, "0", "g", "artist", "release", "instrument"], ["99", N, "0", "g", "artist", "release", "publishing"]],
        "link_attribute": [["81", "5"]],
        "link_attribute_type": [["5", "14", "14", "0", "g", "guitar"]],
        "artist": [["7", "a7", "Ana"], ["8", "a8", "Bea"]],
        "genre": [["1", "g1", "Acid House", "", "0", "x"]],
        "genre_alias": [["1", "1", "acid", "en", "0", "x"]],
        "cover_art_archive.cover_art": [["400", "12"], ["401", "20"], ["402", "11"], ["403", "10"]],
        "cover_art_archive.cover_art_type": [["400", "1"], ["401", "2"], ["402", "1"], ["403", "1"]],
    }
    c = tmp_path / "copia"
    c.mkdir()
    for nombre, filas in t.items():
        (c / nombre).write_text("".join("\t".join(f) + "\n" for f in filas), encoding="utf-8")
    assert set(t) == {*DM.TABLAS, *DM.TABLAS_PORTADA}
    destino = str(tmp_path / "detalles.db")
    assert DM.escribir(DM.leer(str(c), {G1, G2}), destino, "20261216", 1, DM.generos(str(c))) == 2
    return DM.Detalles.abrir(destino)


UNO = {"release": "r-buena", "fecha_release": "2026-03-06", "pais": "GB", "idioma": "eng", "sellos": ["Sello Bueno"], "pistas": 12,
       "enlaces": {"bandcamp": "https://uno.bandcamp.com/album/uno"}, "portada": f"https://coverartarchive.org/release-group/{G1}/front-250",
       "creditos": [{"r": "producer", "n": "Ana", "m": "a7"}, {"r": "instrument", "n": "Bea", "m": "a8", "a": ["guitar"]}]}


def test_da_lo_mismo_que_la_api_de_la_edicion_oficial_mas_antigua(copia):
    assert copia.de(G1) == UNO
    assert copia.de(G2) == {**DM.Detalles.VACIO, "release": "r-dos", "fecha_release": "2026"}
    assert copia.de(G3) is None and copia.de("no es un id") is None and (copia.volcado, copia.discos) == ("20261216", 2)


def test_las_canciones_en_orden_y_un_indice_de_antes_sin_ellas_sigue_valiendo(copia, tmp_path):
    assert copia.canciones(G1) == [{"t": "Primera", "s": 200}, {"t": "Segunda", "s": 62}, {"t": "Tercera\\B", "s": None}]
    assert "canciones" not in copia.de(G1) and copia.canciones(G2) == copia.canciones("no es un id") == []
    assert copia.grabaciones(G1) == ["rec-1", "rec-2", None] and copia.grabaciones(G2) == []
    import sqlite3
    with sqlite3.connect(str(tmp_path / "detalles.db")) as db:
        db.execute("DROP TABLE canciones")
    viejo = DM.Detalles.abrir(str(tmp_path / "detalles.db"))
    assert viejo.canciones(G1) == viejo.grabaciones(G1) == [] and viejo.de(G1) == UNO


def test_la_portada_de_cover_art_archive_va_primero_aunque_ya_hubiera_otra(copia):
    """Mensaje 686: 67 discos seguían con la de Deezer teniendo la suya."""
    suya = copia.de(G1)["portada"]
    d = {"mbid": G1, "portada": "https://r.example/a.jpg", "portada_origen": "resena"}
    assert suya and completar_con_la_copia([d], copia, {"eng"})["portadas de Cover Art Archive"] == 1 and d["portada"] == suya and "portada_origen" not in d
    assert completar_con_la_copia([d], copia, {"eng"})["portadas de Cover Art Archive"] == 0


def test_las_canciones_salen_de_la_copia_y_las_de_deezer_se_van(copia):
    from scraper.clasificar import quitar_adelanto
    from scraper.idioma import motivo_idioma
    from scraper.servicios.deezer import quitar_deezer
    sin, con, otra = {"mbid": G1, "pistas": 3}, {"mbid": G1, "pistas": 3, "canciones": [{"t": "de Deezer", "s": 1, "i": 5, "r": 9}]}, {"mbid": G1, "pistas": 9}
    solo_deezer = {"mbid": None, "canciones": [{"t": "de Deezer", "s": 1, "i": 5, "r": 9}]}
    n = completar_con_la_copia([sin, con, otra, solo_deezer], copia, {"eng"}, {G1})
    assert (n["listas de canciones"], n["listas de Deezer quitadas"], solo_deezer["canciones"]) == (3, 2, [])
    assert con["titulos_dicen_idioma"] and "titulos_dicen_idioma" not in sin                                              # sus títulos ya decían el idioma; los del que se rellena, no
    nuevo = {"mbid": G1}
    completar_con_la_copia([nuevo], copia, {"eng"}, {G2})
    assert nuevo["titulos_dicen_idioma"] and completar_con_la_copia([nuevo, con], copia, {"eng"}, {G1})["listas de canciones"] == 0      # otro día: nada que hacer
    assert [c["t"] for c in sin["canciones"]] == ["Primera", "Segunda", "Tercera\\B"] and sin["canciones_origen"] == "musicbrainz"
    assert con["canciones"] == otra["canciones"] == sin["canciones"] and con["canciones_origen"] == "musicbrainz"                  # las de Deezer se van (N9.672)
    antes = [dict(c) for c in sin["canciones"]]
    sin["deezer"] = {"id": 1, "url": "u", "pistas": 1}
    quitar_adelanto(sin)
    sin["deezer"] = {"id": 1, "url": "u"}
    quitar_deezer(sin)
    assert sin["canciones"] == antes                                                                                       # no eran de la ficha equivocada
    fr = {"canciones": [{"t": x} for x in ("Les nuits de la pleine lune", "Je ne sais pas pourquoi", "Au bord de la rivière", "Le dernier jour de l'été")]}
    regla = __import__("scraper.config", fromlist=["x"]).cargar_config()["reglas"]
    assert motivo_idioma({**fr, "canciones_origen": "musicbrainz", "titulos_dicen_idioma": True}, regla)
    assert motivo_idioma(dict(fr), regla) and not motivo_idioma({**fr, "canciones_origen": "musicbrainz"}, regla)              # rellenar no quita discos


def test_musicbrainz_mira_la_copia_antes_de_preguntar_y_refresca_lo_guardado(copia, tmp_path):
    class Nav:
        pedidas = []

        def get(self, url, **k):
            self.pedidas.append(url)
            raise ConnectionError("sin red")
    mb = MusicBrainz(Nav(), str(tmp_path / "mb.json"), detalles=copia)
    nuevo, viejo, de_hoy = {"rg": G1}, {"rg": G1, "release": "r-vieja", "sellos": ["Antiguo"], "pistas": 3, "pais": "US"}, {"rg": G3}
    assert mb.completar(nuevo) == {"rg": G1, **UNO, "copia": "20261216"}
    assert mb.completar(viejo)["pistas"] == 12 and viejo["creditos"] and viejo["copia"] == "20261216"
    assert mb.desde_detalles == 2 and not Nav.pedidas
    mb.completar(viejo)
    assert mb.desde_detalles == 2                             # ya está al día con esta copia
    mb.completar(de_hoy)
    assert len(Nav.pedidas) == 1 and "release" not in de_hoy      # no está en la copia: a la API, como siempre


def test_el_mismo_disco_por_nombre_y_por_id_es_una_sola_ficha(copia, tmp_path):
    """7.941 discos tenían dos fichas y solo se ponía al día la que se pedía: el sello o el idioma dependían de por dónde se llegara."""
    import json
    por_nombre = {"rg": G3, "titulo": "Tres", "primera_fecha": "2026-01-01", "volcado": "200-1798145583", "release": "r1", "sellos": ["Viejo"], "pistas": 9, "creditos": [{"n": "x"}]}
    por_id = {"rg": G3, "titulo": "Tres", "primera_fecha": "2025", "volcado": "300-1797977128", "release": "r2", "sellos": ["Nuevo"], "copia": "20261216"}
    solo, nada = {"rg": G2, "titulo": "Dos"}, {"no_encontrado": "2026-12-01"}
    (tmp_path / "mb.json").write_text(json.dumps({"rg:a|tres": por_nombre, f"gid:{G3}": por_id, "rg:b|dos": solo, "rg:c|x": nada, "rg:c|y": None}))
    mb = MusicBrainz(None, str(tmp_path / "mb.json"), detalles=copia)
    una = mb.cache["rg:a|tres"]
    assert una is mb.cache[f"gid:{G3}"] and una == {**por_id, "primera_fecha": "2026-01-01", "volcado": "200-1798145583", "pistas": 9, "creditos": [{"n": "x"}]}
    assert (mb.cache["rg:b|dos"], mb.cache["rg:c|x"], mb.cache["rg:c|y"]) == (solo, nada, None) and mb._una_por_disco() == 0


def test_rellena_lo_que_falta_sin_pisar_lo_que_hay(copia):
    uno = {"mbid": G1, "sello": "El que había", "sello_origen": "fuente", "pistas": None, "creditos": [], "idioma": None, "enlaces": {"bandcamp": "el mío"}}
    otro = {"mbid": G3, "sello": None}
    n = completar_con_la_copia([uno, otro, {"mbid": None}], copia, {"eng"})
    assert (uno["sello"], uno["pistas"], uno["idioma"], uno["enlaces"], len(uno["creditos"])) == ("El que había", 12, "eng", {"bandcamp": "el mío"}, 2) and otro["sello"] is None
    assert n == {"sellos": 0, "números de canciones": 1, "idiomas": 1, "créditos": 1, "en otro idioma": 0, "listas de canciones": 1, "listas de Deezer quitadas": 0, "portadas de Cover Art Archive": 1}
    frances = {"mbid": G1}
    assert completar_con_la_copia([frances], copia, {"deu"})["en otro idioma"] == 1 and not frances.get("idioma")


def test_un_indice_roto_o_corto_no_sustituye_al_bueno_ni_para_la_carga(copia, tmp_path):
    bueno = str(tmp_path / "detalles.db")
    with pytest.raises(ValueError, match="solo 1 discos"):
        DM.escribir([(G1, {"release": "x"})], bueno, "nuevo", minimo=2)
    assert DM.Detalles.abrir(bueno).volcado == "20261216"
    (tmp_path / "roto.db").write_text("esto no es una base de datos")
    assert DM.Detalles.abrir(str(tmp_path / "roto.db")) is None and DM.Detalles.abrir(str(tmp_path / "no.db")) is None and DM.Detalles.abrir(None) is None


def test_los_generos_de_un_artista_se_refrescan_con_la_copia_semanal(tmp_path):
    """N9.655: se guardaban la primera vez y no se volvían a mirar nunca."""
    class Fichas:
        volcado = "20261223"

        def ficha(self, i):
            return {"a1": {"genres": [{"name": "alt-country", "count": 3}], "tags": [{"name": "texas", "count": 1}]}, "a2": {"genres": [], "tags": []}}.get(i)
    mb = MusicBrainz(None, str(tmp_path / "mb.json"), fichas=Fichas())
    mb.cache.update({f"art:{i}": {"nombre": i, "generos": ["rock"], "etiquetas": [], "enlaces": {"bandcamp": "b"}} for i in ("a1", "a2", "a3")})
    assert mb.artista("a1") == {"nombre": "a1", "generos": ["alt-country"], "etiquetas": ["texas"], "enlaces": {"bandcamp": "b"}, "volcado": "20261223"}
    assert mb.artista("a2")["generos"] == ["rock"] and mb.artista("a3") == {"nombre": "a3", "generos": ["rock"], "etiquetas": [], "enlaces": {"bandcamp": "b"}}


def test_los_generos_de_la_copia_se_suman_a_los_del_fichero(copia, tmp_path):
    """N9.676: un género que MusicBrainz añada se reconoce con la siguiente copia mensual; sin copia, o con una de antes de guardarlos, ninguno."""
    assert copia.generos() == ["acid", "acid house"]
    assert DM.generos_de_la_copia({"rutas": {"indice_detalles_mb": str(tmp_path / "detalles.db")}}) == {"acid", "acid house"}
    assert DM.generos_de_la_copia({"rutas": {"indice_detalles_mb": str(tmp_path / "no-esta.db")}}) == set() == DM.generos_de_la_copia({})
    copia.tablas.discard("genero")
    assert copia.generos() == []


def test_la_portada_se_coge_de_la_edicion_digital_si_tambien_hay_foto_del_cd(copia, tmp_path):
    """N9.681: Cover Art Archive daba la foto del CD o del vinilo (oscura, torcida o con la pegatina) teniendo la digital limpia. `Dos` no tiene portada: no sale."""
    assert copia.portadas_digitales() == {G1: "r-tarde"} and "portada_digital" not in copia.de(G1)
    assert set(copia.portadas_varias()) == {G1} and "r-tarde" in copia.portadas_varias()[G1].split() and "portada_varias" not in copia.de(G1)      # N9.596
    import sqlite3
    with sqlite3.connect(str(tmp_path / "detalles.db")) as db:
        db.execute("DROP TABLE portada_digital")
    assert DM.Detalles.abrir(str(tmp_path / "detalles.db")).portadas_digitales() == {}
