"""N9.671, N9.672: que un servicio no dé por bueno otro disco (otro volumen) y que un «ahora no puedo» no se guarde como «no lo tengo»."""
import datetime as dt
import json

import pytest

from scraper import musicbrainz, resenas
from scraper.bandcamp import Bandcamp
from scraper.servicios import Extras, poner_deezer, quitar_deezer, quitar_deezer_ajeno
from scraper.servicios.deezer import puntos_ficha
from scraper.util import mismos_numeros, similitud
from tests.red_falsa import Red, navegador


class Resp:
    def __init__(self, d, estado=200):
        self.estado, self.texto, self.desde_cache = estado, d if isinstance(d, str) else json.dumps(d), False


class Nav:
    def __init__(self, f):
        self.f, self.urls = f, []

    def registro_guardado(self, url):
        return None

    def get(self, url, acepta=None):
        self.urls.append(url)
        r = self.f(url)
        return r if isinstance(r, Resp) else Resp(r)


def ficha(i, titulo, artista="Legacy Pilots", n=9, tipo="album"):
    return {"id": i, "title": titulo, "link": f"https://www.deezer.com/album/{i}", "record_type": tipo, "nb_tracks": n, "artist": {"name": artista}}


@pytest.mark.parametrize("a, b, si", [
    ("Camera Obscura Volume I", "Camera Obscura Vol. 1", True), ("Fiend I", "Fiend II", False), ("Origins, Vol. 3", "Origins Vol. 1", False),
    ("Sampler Disc: 4", "Sampler Disc", False), ("Live 25", "Live 25 (2025)", True), ("Live 2024", "Live 2025", False), ("Volume Two", "Volume II", True), ("", None, True),
])
def test_los_numeros_del_titulo_tienen_que_ser_los_mismos(a, b, si):
    assert mismos_numeros(a, b) is mismos_numeros(b, a) is si


def test_deezer_no_da_otro_volumen_por_bueno(tmp_path):
    ex = Extras(Nav(lambda u: {"data": [ficha(1, "Camera Obscura Volume 2"), ficha(2, "Camera Obscura Volume 1")]}), {}, str(tmp_path / "c.json"))
    assert ex.deezer("Legacy Pilots", "Camera Obscura Volume I")["id"] == 2 and ex.deezer("Legacy Pilots", "Camera Obscura Volume III") == {}


def test_la_busqueda_exacta_solo_trae_otro_volumen_y_se_sigue_con_la_libre(tmp_path):
    """Amble, «Live from Dublin»: la búsqueda exacta de Deezer solo trae el «II»; la libre trae el bueno (26-dic)."""
    nav = Nav(lambda u: {"data": [ficha(2, "Live from Dublin II", "Amble", 10)] + ([] if "artist%3A" in u else [ficha(1, "Live from Dublin", "Amble", 12)])})
    assert Extras(nav, {}, str(tmp_path / "c.json")).deezer("Amble", "Live from Dublin", pistas=12)["id"] == 1 and len(nav.urls) == 2


def test_a_igualdad_gana_la_que_tiene_las_mismas_canciones_y_el_artista_contenido_vale_solo_con_ellas():
    p = lambda n, artista="The London Suede", pistas=10: puntos_ficha(ficha(1, "Antidepressants", artista, n), "Suede", "Antidepressants", pistas, 0.86)
    assert p(10, "Suede") > p(14, "Suede") > 0 and p(11) > 0 and p(14) == p(10, pistas=None) == p(10, "Otra Gente") == 0


def test_una_ficha_guardada_de_otro_volumen_se_busca_otra_vez_y_se_le_quita_al_disco(tmp_path):
    nav = Nav(lambda u: {"data": [ficha(7, "Fiend II", "Caustic", 11)]})
    ex = Extras(nav, {}, str(tmp_path / "c.json"))
    ex.cache["dz:caustic|fiend i"] = {"id": 7, "url": "https://www.deezer.com/album/7", "tipo": "album", "pistas": 11}           # como se guardaba antes: sin el título de Deezer
    assert ex.deezer("Caustic", "Fiend I", pistas=11) == {} and ex.deezer_fuera("Caustic", "Fiend I") == 7
    antes = len(nav.urls)
    assert ex.deezer("Caustic", "Fiend I", pistas=11) == {} and len(nav.urls) == antes                      # una sola vez
    ex.cache["dz:a|t"] = {"id": 8, "pistas": 10}
    assert ex.deezer("A", "T", pistas=10)["id"] == 8 and len(nav.urls) == antes                              # sin número y con las mismas canciones: no se vuelve a pedir


def test_si_deezer_no_contesta_se_queda_la_ficha_que_habia(tmp_path):
    ex = Extras(Nav(lambda u: Resp("", 503)), {}, str(tmp_path / "c.json"))
    ex.cache["dz:caustic|fiend i"] = previa = {"id": 7, "pistas": 11}
    assert ex.deezer("Caustic", "Fiend I", pistas=11) == previa and ex.cache["dz:caustic|fiend i"] == previa


def test_al_cambiar_de_ficha_se_va_todo_lo_del_disco_equivocado():
    malo = {"id": 7, "url": "u7", "pistas": 11, "portada": "p7"}
    d = {"deezer": malo, "canciones": [{"t": "x"}], "portada": "p7", "enlaces": {"deezer": "u7", "x": "y"}, "pistas": 11, "sello": "S", "sello_origen": "deezer",
         "fecha": "2026-01-02", "fecha_origen": "deezer", "fecha_exacta": True}
    otro = json.loads(json.dumps({**d, "portada": "mia", "pistas": 9, "sello_origen": "musicbrainz", "fecha_origen": "musicbrainz"}))
    poner_deezer(d, {"id": 8, "url": "u8", "titulo": "T"})
    assert d["deezer"] == {"id": 8, "url": "u8"} and d["enlaces"] == {"deezer": "u8", "x": "y"} and not d["canciones"]
    assert d["portada"] is d["pistas"] is d["sello"] is d["sello_origen"] is None and d["fecha_exacta"] is False
    quitar_deezer(otro)
    assert "deezer" not in otro and otro["enlaces"] == {"x": "y"} and (otro["portada"], otro["pistas"], otro["sello"], otro["fecha_exacta"]) == ("mia", 9, "S", True)


def test_un_album_de_deezer_es_de_un_solo_disco():
    """N9.672: «Live: Waves From The Underground», de Daal, llevaba la ficha y la portada del de estudio, que es el que anunció Deezer."""
    ficha = lambda *fuentes: {"deezer": {"id": 9, "url": "u9", "portada": "p9"}, "portada": "p9", "enlaces": {"deezer": "u9"}, "fuentes": [{"id": f} for f in fuentes]}
    estudio, directo = ficha("radar_deezer", "dprp"), ficha("dprp")
    assert quitar_deezer_ajeno([directo, estudio]) == 1 and "deezer" not in directo and directo["portada"] is None and directo["enlaces"] == {} and estudio["portada"] == "p9"
    suyas = {**ficha("a"), "pistas": 9, "pistas_origen": "musicbrainz"}
    suyas["deezer"]["pistas"] = 9
    assert quitar_deezer_ajeno([suyas, ficha("radar_deezer")]) == 1 and suyas["pistas"] == 9, "las canciones que cuenta MusicBrainz no eran de Deezer"
    assert quitar_deezer_ajeno([ficha("a"), ficha("b")]) == 0 and quitar_deezer_ajeno([ficha("a")]) == 0, "no se sabe de cuál es: no se toca"


def test_las_canciones_de_deezer_guardadas_se_van(tmp_path):
    """N9.672: sus condiciones prohíben tener copia; lo demás de la caché se queda."""
    p = tmp_path / "c.json"
    p.write_text('{"dzc:5": [{"t": "vieja"}], "dza:5": {"sello": "S"}}', encoding="utf-8")
    assert Extras(Nav(lambda u: {}), {}, str(p)).cache == {"dza:5": {"sello": "S"}}


def test_demasiado_deprisa_con_un_200_se_espera_se_repite_y_no_se_guarda(tmp_path, monkeypatch):
    """N9.671: Deezer contesta 200 y {"error": {"code": 4}}; se apuntaba como «no está en Deezer»."""
    monkeypatch.setattr("time.sleep", lambda s: None)
    nav = navegador(tmp_path, errores_pasajeros={"api.deezer.com": [4, 700]}, respetar_robots_txt=False)
    deprisa, bien = (200, '{"error":{"type":"Exception","message":"Quota limit exceeded","code":4}}'), (200, '{"data":[]}')
    red = Red(nav, [deprisa, bien])
    assert nav.get("https://api.deezer.com/a", acepta="application/json").texto == bien[1] and red.llamadas == 2
    red = Red(nav, lambda p: deprisa)
    for _ in range(2):
        with pytest.raises(ConnectionError, match="error pasajero"):
            nav.get("https://api.deezer.com/b", acepta="application/json")
    assert nav.registro_guardado("https://api.deezer.com/b") is None and red.llamadas >= 4
    ex = Extras(nav, {}, str(tmp_path / "c.json"))
    assert ex.deezer("A", "T") == {} and "dz:a|t" not in ex.cache                # no es un «no está»: se pregunta en otra carga
    Red(nav, lambda p: (200, '{"error":{"code":800}}'))                          # «no existe» sí es una respuesta
    assert nav.get("https://api.deezer.com/c", acepta="application/json").estado == 200


def test_discogs_otro_volumen_y_una_ficha_que_no_contesta(tmp_path):
    lista = {"releases": [{"id": 1, "type": "master", "title": "Fiend II"}, {"id": 2, "type": "master", "title": "Fiend I"}]}
    dice = {"releases": lista, "masters/2": Resp("", 500)}
    ex = Extras(Nav(lambda u: next(v for k, v in dice.items() if k in u)), {}, str(tmp_path / "c.json"))
    art = "https://www.discogs.com/artist/9"
    assert ex.discogs(None, art, "Fiend I") == [] and not any(k.startswith(("dga:", "dg:")) for k in ex.cache)
    dice["masters/2"] = {"styles": ["EBM"]}
    assert ex.discogs(None, art, "Fiend I") == ["EBM"] and ex.discogs(None, art, "Fiend III") == []


def test_bandcamp_y_musicbrainz_tampoco_dan_otro_volumen(tmp_path):
    pagina = '<a href="/album/far-out-country-ii">Far Out Country II</a><a href="/album/otro">Far Out Country I</a>'
    bc = Bandcamp.__new__(Bandcamp)
    bc.umbral, bc.cache, bc._get = 0.86, {}, lambda u: Resp(pagina)
    assert bc._buscar_en_artista("https://x.bandcamp.com", "Far Out Country I").endswith("/album/otro") and bc._buscar_en_artista("https://x.bandcamp.com", "Far Out Country III") == ""
    mb = musicbrainz.MusicBrainz.__new__(musicbrainz.MusicBrainz)
    mb.umbral = 0.86
    g = lambda t: {"id": t, "title": t, "primary-type": "Album", "artist-credit": [{"name": "Caustic"}]}
    assert mb._elegir([g("Fiend II")], "Caustic", "Fiend I")[0] is None and mb._elegir([g("Fiend II"), g("Fiend I")], "Caustic", "Fiend I")[0]["id"] == "Fiend I"


def test_un_genero_de_wikidata_sin_nombre_no_se_queda_sin_el_para_siempre(tmp_path):
    nombres = {}
    def wd(u):
        ids = u.split("ids=")[1].split("|")
        return {"entities": {q: {"claims": {"P136": [{"mainsnak": {"datavalue": {"value": {"id": g}}}} for g in ("G1", "G2")]}} if "claims" in u else {"labels": nombres.get(q, {})} for q in ids}}
    nombres["G1"] = {"en": {"value": "rock"}}
    ex = Extras(Nav(wd), {}, str(tmp_path / "c.json"))
    assert ex.wikidata("Q1") == ["rock"]
    nombres["G2"] = {"mul": {"value": "Oi!"}}                                     # Wikidata guarda como «mul» los nombres iguales en todos los idiomas
    assert ex.wikidata("Q1") == ["rock", "Oi!"]


def test_si_el_agregador_de_criticas_no_contesta_el_disco_sigue():
    class Cae:
        def get(self, url):
            raise ConnectionError("AnyDecentMusic no contesta")
    assert resenas.leer_agregador(Cae(), "https://x", {}) is None


def test_letras_que_no_se_separan_del_acento():
    assert similitud("MØL", "Mol") == similitud("Behemoth ł", "behemoth l") == 1.0 and similitud("", "x") == 0.0


def test_theaudiodb_con_dos_artistas_del_mismo_nombre(tmp_path):
    dos = {"artists": [{"strArtist": "Nirvana", "strGenre": "Psych", "strMusicBrainzID": "uk"}, {"strArtist": "Nirvana", "strGenre": "Grunge", "strMusicBrainzID": "us"}]}
    pide = lambda mbid, n: Extras(Nav(lambda u: dos), {"theaudiodb": {"url": "https://x/{artista}"}}, str(tmp_path / f"{n}.json")).theaudiodb("Nirvana", mbid)
    assert pide("us", 1) == ["Grunge"] and pide(None, 2) == ["Psych"] and pide("otro", 3) == []


def test_un_disco_que_deezer_ha_juntado_con_otro_no_se_pide_en_cada_carga(tmp_path):
    """Se pide el 5 y contesta con el 9: al no coincidir los números se volvía a preguntar siempre (474 discos)."""
    nav = Nav(lambda u: ficha(9, "Uno"))
    ex = Extras(nav, {}, str(tmp_path / "c.json"))
    for _ in range(3):
        assert ex.deezer_exacto("https://www.deezer.com/album/5", "Legacy Pilots", "Uno")["id"] == 9
    assert len(nav.urls) == 1
    d = {}
    poner_deezer(d, ex.deezer_exacto("https://www.deezer.com/album/5", "Legacy Pilots", "Uno"))
    assert not {"pedido", "titulo"} & set(d["deezer"])          # son apuntes de la caché, no del disco


def test_el_enlace_que_puso_nuestra_busqueda_no_es_exacto(tmp_path):
    """26-dic: «Fiend I» y «Fiend II» llevaban la misma ficha; el enlace equivocado, guardado en el disco, pasaba por ser el de MusicBrainz y no se volvía a mirar."""
    nav = Nav(lambda u: ficha(2, "Fiend II", "Caustic") if u.endswith("/album/2") else {"data": [ficha(1, "Fiend I", "Caustic"), ficha(2, "Fiend II", "Caustic")]})
    ex, url = Extras(nav, {}, str(tmp_path / "c.json")), "https://www.deezer.com/album/2"
    for t in ("Fiend I", "Fiend II"):
        ex.cache[ex._clave("Caustic", t)] = {"id": 2, "pistas": 11, "tipo": "album", "url": url}        # como se guardaba antes: sin su título
    assert ex.deezer_exacto(url, "Caustic", "Fiend I", 11) == {} and ex.deezer("Caustic", "Fiend I", pistas=11)["id"] == 1
    assert ex.deezer_exacto(url, "Caustic", "Fiend II", 11)["id"] == 2
    n = len(nav.urls)
    assert ex.deezer_exacto(url, "Caustic", "Fiend II", 11)["id"] == 2 and ex.deezer("Caustic", "Fiend I", pistas=11)["id"] == 1 and len(nav.urls) == n == 2       # una sola vez


def test_los_nombres_sin_letras_latinas_no_comparten_ficha(tmp_path):
    nav = Nav(lambda u: {"data": [ficha(1, "新しい日々", "羊文学"), ficha(2, "夜の歌", "羊文学")]})
    ex = Extras(nav, {}, str(tmp_path / "c.json"))
    assert [ex.deezer("羊文学", t)["id"] for t in ("新しい日々", "夜の歌")] == [1, 2]
    assert similitud("羊文学", "羊文学") == 1 and similitud("羊文学", "きのこ帝国") < 0.5 and similitud("", "") == similitud("†", None) == 0


def test_la_foto_que_deezer_aun_no_tenia_se_vuelve_a_pedir(tmp_path):
    """27-dic: la ficha guardada sin foto valía para siempre: lo nuevo de Simple Minds se quedaba sin portada aunque Deezer ya la tuviera."""
    foto, hoy = {}, dt.date.today()
    nav = Nav(lambda u: {**ficha(7, "Sacrosanct"), "cover_medium": None, "cover_xl": None, "cover_big": None, **foto})
    ex = Extras(nav, {"deezer": {"reintentar_dias": 7}}, str(tmp_path / "c.json"))
    guardada = ex.cache[ex._clave("Simple Minds", "Sacrosanct")] = {"id": 7, "titulo": "Sacrosanct", "portada": None, "portada_grande": None, "pistas": 13}
    assert not ex.con_su_foto(guardada)["portada"] and not ex.con_su_foto(guardada)["portada"] and len(nav.urls) == 1      # una vez por semana, no en cada carga
    foto.update(cover_medium="https://x/250.jpg", cover_xl="https://x/1000.jpg")
    ex.cache["dzf:7"] = (hoy - dt.timedelta(days=8)).isoformat()
    assert ex.con_su_foto(guardada)["portada"] == "https://x/250.jpg" and guardada["portada_grande"] == "https://x/1000.jpg" and guardada["pistas"] == 13
    ex.cache["dzf:7"] = "2020-01-01"
    assert ex.con_su_foto(guardada)["id"] == 7 and len(nav.urls) == 2                                                      # ya la tiene: no se pide más
    nav.f = lambda u: Resp("", 500)
    sin = {"id": 8, "portada": None}
    assert ex.con_su_foto(sin) == sin


def test_un_disco_anunciado_sin_foto_se_busca_cada_semana_hasta_que_sale(tmp_path):
    hoy = dt.date.today()
    dentro = lambda n: (hoy + dt.timedelta(days=n)).isoformat()
    nav = Nav(lambda u: {"data": []})
    ex = Extras(nav, {"deezer": {"reintentar_dias": 7, "ventana_reintento": {"antes_dias": 7, "despues_dias": 14}}}, str(tmp_path / "c.json"))
    k = ex._clave("Staind", "Nuevo")
    for sin_portada, preguntado, pide in ((True, -8, True), (True, -3, False), (False, -8, False)):
        ex.cache[k], nav.urls = {"_no": dentro(preguntado), "v": 99}, []
        ex.deezer("Staind", "Nuevo", dentro(60), sin_portada)
        assert bool(nav.urls) == pide, (sin_portada, preguntado)
