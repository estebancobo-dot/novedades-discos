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
        "medium": [["1", "11", "1", "1", "", "0", "f", "7", "g"], ["2", "11", "2", "1", "", "0", "f", "5", "g"], ["3", "30", "1", "1", "", "0", "f", "9", "g"]],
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
        "cover_art_archive.cover_art": [["400", "12"], ["401", "20"]],
        "cover_art_archive.cover_art_type": [["400", "1"], ["401", "2"]],
    }
    c = tmp_path / "copia"
    c.mkdir()
    for nombre, filas in t.items():
        (c / nombre).write_text("".join("\t".join(f) + "\n" for f in filas), encoding="utf-8")
    assert set(t) == {*DM.TABLAS, *DM.TABLAS_PORTADA}
    destino = str(tmp_path / "detalles.db")
    assert DM.escribir(DM.leer(str(c), {G1, G2}), destino, "20261216") == 2
    return DM.Detalles.abrir(destino)


UNO = {"release": "r-buena", "fecha_release": "2026-03-06", "pais": "GB", "idioma": "eng", "sellos": ["Sello Bueno"], "pistas": 12,
       "enlaces": {"bandcamp": "https://uno.bandcamp.com/album/uno"}, "portada": f"https://coverartarchive.org/release-group/{G1}/front-250",
       "creditos": [{"r": "producer", "n": "Ana", "m": "a7"}, {"r": "instrument", "n": "Bea", "m": "a8", "a": ["guitar"]}]}


def test_da_lo_mismo_que_la_api_de_la_edicion_oficial_mas_antigua(copia):
    assert copia.de(G1) == UNO
    assert copia.de(G2) == {**DM.Detalles.VACIO, "release": "r-dos", "fecha_release": "2026"}
    assert copia.de(G3) is None and copia.de("no es un id") is None and (copia.volcado, copia.discos) == ("20261216", 2)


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


def test_rellena_lo_que_falta_sin_pisar_lo_que_hay(copia):
    uno = {"mbid": G1, "sello": "El que había", "pistas": None, "creditos": [], "idioma": None, "enlaces": {"bandcamp": "el mío"}}
    otro = {"mbid": G3, "sello": None}
    n = completar_con_la_copia([uno, otro, {"mbid": None}], copia, {"eng"})
    assert (uno["sello"], uno["pistas"], uno["idioma"], uno["enlaces"], len(uno["creditos"])) == ("El que había", 12, "eng", {"bandcamp": "el mío"}, 2) and otro["sello"] is None
    assert n == {"sellos": 0, "canciones": 1, "idiomas": 1, "créditos": 1, "en otro idioma": 0}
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
