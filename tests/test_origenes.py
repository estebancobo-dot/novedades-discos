"""N9.692 (mensaje 688): se sabe de quién es el sello, el idioma y el número de canciones de cada disco, y el origen no se separa de su dato."""
import datetime as dt
from types import SimpleNamespace

from scraper import clasificar, consolidar, fusion, idioma, origenes
from scraper.lectores import Item
from scraper.recogida import disco as D
from scraper.servicios.deezer import quitar_deezer

HOY = dt.date(2026, 11, 8)
FUENTES = {"lis": {"id": "lis", "nombre": "Lista", "rol": "listado", "familia": "country"}, "sel": {"id": "sel", "nombre": "Sello", "rol": "sello", "sello": "Su Sello"}}


class Bandcamp:
    def disco(self, *a):
        return {"url": "https://a.bandcamp.com/album/b", "pistas": 9, "etiquetas": []}


def leido(mb=None, pistas=None, fuente="lis", bc=None, **k):
    d = {"clave": "ruby|long", "items": [Item(fuente, "Ruby", "Long", dt.date(2026, 11, 6), **k)], "mb": mb, "mb_artistas": []}
    x = D._disco(d, dt.date(2026, 11, 6), True, "fuente", pistas, set(), FUENTES, HOY, {}, bc)
    return x["sello_origen"], x["pistas_origen"], x["idioma_origen"]


def test_al_leerlo():
    assert leido({"sellos": ["S"], "pistas": 9, "idioma": "eng"}, pistas=9) == ("musicbrainz", "musicbrainz", "musicbrainz")
    assert leido(pistas=8, sello="S") == ("fuente", "fuente", None) and leido(fuente="sel") == ("fuente", None, None)
    assert leido({"enlaces": {"bandcamp": "https://a.bandcamp.com/album/b"}}, bc=Bandcamp()) == (None, "bandcamp", None)


def test_un_sello_leido_hoy_no_hereda_el_origen_del_de_antes():
    """Con el origen suelto, un sello leído hoy en una revista quedaba como «de Deezer» y se borraba al quitar la ficha de Deezer."""
    base = lambda **k: {"id": "a", "fecha": "2026-01-02", "fecha_exacta": True, "fecha_origen": "fuente", "fuentes": [], "resenas": [], **k}
    viejo = base(sello="Viejo", sello_origen="deezer", pistas=10, pistas_origen="deezer", idioma="eng", idioma_origen="titulos")
    x = fusion.sumar(base(sello="Nuevo", sello_origen="fuente", pistas=None, pistas_origen=None), viejo, HOY)
    assert [x[k] for k in ("sello", "sello_origen", "pistas", "pistas_origen", "idioma", "idioma_origen")] == ["Nuevo", "fuente", 10, "deezer", "eng", "titulos"]
    x = fusion.sumar(base(sello="Nuevo"), viejo, HOY)
    assert x["sello"] == "Nuevo" and not x.get("sello_origen"), "si no se sabe de quién es, no se inventa"
    x = consolidar.fusionar({**base(sello="Uno"), "fuentes": [{"id": 1}]}, base(id="b", sello="Otro", sello_origen="deezer", pistas=7, pistas_origen="bandcamp"))
    assert x["sello"] == "Uno" and not x.get("sello_origen") and (x["pistas"], x["pistas_origen"]) == (7, "bandcamp")


def test_se_van_con_el_dato():
    d = {"deezer": {"id": 1, "pistas": 9, "url": "u"}, "pistas": 9, "pistas_origen": "deezer", "enlaces": {}}
    quitar_deezer(d)
    assert d["pistas"] is None and d["pistas_origen"] is None
    d = {"deezer": {"id": 1, "pistas": 2}, "pistas": 2, "pistas_origen": "deezer", "enlaces": {}}
    clasificar.quitar_adelanto(d)
    assert d["pistas"] is None and d["pistas_origen"] is None
    origenes.poner(d, "idioma", "", "titulos")
    assert d["idioma_origen"] is None


def test_el_idioma_por_sus_titulos_lo_dice(monkeypatch):
    monkeypatch.setattr(idioma, "idioma_de_titulos", lambda *a: "eng")
    d = {"canciones": [{"t": "x"}]}
    assert idioma.motivo_idioma(d, {"idioma_canciones": {"x": 1}, "idiomas_permitidos": ["eng"]}) == "" and (d["idioma"], d["idioma_origen"]) == ("eng", "titulos")


def test_el_idioma_que_ya_estaba_se_apunta_solo_si_los_titulos_dicen_lo_mismo(monkeypatch):
    monkeypatch.setattr(idioma, "idioma_de_titulos", lambda *a: "eng")
    igual, otro, mb = ({"canciones": [{"t": "x"}], "idioma": i, "idioma_origen": o} for i, o in (("eng", None), ("mul", None), ("eng", "musicbrainz")))
    assert [idioma.motivo_idioma(d, {"idioma_canciones": {"x": 1}, "idiomas_permitidos": ["eng"]}) for d in (igual, otro, mb)] == ["", "", ""]
    assert [d["idioma_origen"] for d in (igual, otro, mb)] == ["titulos", None, "musicbrainz"]


def test_un_disco_sin_ficha_en_musicbrainz_tambien_dice_de_quien_es_cada_dato():
    d, con = ({"mbid": m, "sello": "S", "idioma": "eng", "pistas": 9, "deezer": {"pistas": 9}} for m in (None, "1"))
    origenes.deducir(d, {}); origenes.deducir(con, {"sellos": ["A"]})
    assert [d.get(k + "_origen") for k in ("sello", "idioma", "pistas")] == ["fuente", "titulos", "deezer"]
    assert [con.get(k + "_origen") for k in ("sello", "idioma", "pistas")] == [None, None, "deezer"]


def test_los_que_ya_estaban_se_apuntan_con_la_copia_de_musicbrainz():
    """Lo que coincide con MusicBrainz es de MusicBrainz; lo que coincide con su ficha de Deezer, de Deezer; lo demás toma lo que dice hoy MusicBrainz."""
    class Copia:
        def de(self, mbid):
            return {"sellos": ["S"], "pistas": 9, "idioma": "eng", "creditos": [], "portada": None, "enlaces": {}}

        def canciones(self, mbid):
            return []
    d = [{"mbid": "1", "sello": "S", "sello_origen": "deezer", "pistas": 9, "idioma": "eng"}, {"mbid": "2", "sello": "Otro", "pistas": 11, "deezer": {"pistas": 11}, "idioma": "spa"}, {"mbid": "3"}]
    D.completar_con_la_copia(d, Copia(), {"eng"})
    assert [[x.get(k + "_origen") for k in ("sello", "pistas", "idioma")] for x in d] == [["musicbrainz"] * 3, ["musicbrainz", "deezer", "musicbrainz"], ["musicbrainz"] * 3] and (d[1]["sello"], d[1]["idioma"]) == ("S", "eng")


def test_lo_que_no_se_sabe_de_quien_es_cede_ante_lo_que_hoy_dice_musicbrainz():
    """28-dic: 468 sellos, 274 idiomas y 92 números de canciones de antes de apuntar el origen, que ya no coinciden con ninguna fuente. Con dueño, no se tocan."""
    hoy = {"sellos": ["River Lea"], "pistas": 12, "creditos": [], "portada": None, "idioma": "eng", "enlaces": {}}
    copia = SimpleNamespace(de=lambda _: hoy, canciones=lambda _: None)
    huerfano = {"mbid": "m", "sello": "River Lea / Rough Trade", "pistas": 14, "idioma": "mul"}
    con_dueno = {**huerfano, "sello_origen": "fuente", "pistas_origen": "deezer", "idioma_origen": "titulos"}
    nadie = {"mbid": "m", "sello": "[no label]"}
    D.completar_con_la_copia([huerfano, con_dueno, nadie], copia, {"eng"})
    ver = lambda d: [(d[k], d[k + "_origen"]) for k in ("sello", "pistas", "idioma")]
    assert ver(huerfano) == [("River Lea", "musicbrainz"), (12, "musicbrainz"), ("eng", "musicbrainz")]
    assert ver(con_dueno) == [("River Lea / Rough Trade", "fuente"), (14, "deezer"), ("mul", "titulos")]
    assert (nadie["sello"], nadie["sello_origen"]) == ("[no label]", "musicbrainz"), "«sin sello» solo lo escribe así MusicBrainz"
    hoy["idioma"], ajeno = "spa", {"mbid": "m", "idioma": "eng"}
    D.completar_con_la_copia([ajeno], copia, {"eng"})
    assert ajeno["idioma"] == "eng" and not ajeno.get("idioma_origen"), "un idioma que no es de los nuestros no se decide aquí"


def test_el_sello_sin_dueno_se_reconoce_en_lo_que_ya_leimos(tmp_path):
    """28-dic: 200 de los 315 que quedaban estaban, iguales, en una revista ya leída o en su ficha de Deezer. Sin pedir nada."""
    import json

    from scraper.recogida.lecturas import sellos_de_lo_leido
    from scraper.servicios import sello_de_deezer
    leido = [{"artista": "ye vagabonds", "titulo": "All Tied Together", "sello": "River Lea"}, {"artista": "Otro", "titulo": "Disco", "sello": "Distinto"}, {"artista": "Sin", "titulo": "Sello"}]
    (tmp_path / "loudwire.json").write_text(json.dumps({"items": leido}), encoding="utf-8")
    d = [{"artista": "Ye Vagabonds", "titulo": "All tied together", "sello": "River Lea"}, {"artista": "Otro", "titulo": "Disco", "sello": "El suyo"},
         {"artista": "Sin", "titulo": "Sello", "sello": "4AD", "deezer": {"id": 7}}, {"artista": "Con", "titulo": "Dueño", "sello": "A", "sello_origen": "fuente", "deezer": {"id": 7}}, {}]
    assert sellos_de_lo_leido(d, str(tmp_path)) == 1 and [x.get("sello_origen") for x in d] == ["fuente", None, None, "fuente", None]
    assert sello_de_deezer(d, {"dza:7": {"sello": "4AD Ltd"}, "dza:None": {}}) == 1 and [(x.get("sello"), x.get("sello_origen")) for x in d[2:4]] == [("4AD Ltd", "deezer"), ("A", "fuente")]
    assert sellos_de_lo_leido([], str(tmp_path / "no-hay")) == 0
