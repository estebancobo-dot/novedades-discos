"""Consolidación: duplicados que la recogida dejó separados y lo que no es un disco nuevo."""
import json

import yaml

from scraper.consolidar import motivo_no_nuevo, unir_duplicados
from tests.conftest import RAIZ

REGLAS = yaml.safe_load(open(f"{RAIZ}/data/config.yaml", encoding="utf-8"))["consolidacion"]


def disco(id_, artista, titulo, fecha="2026-09-04", mbid=None, fuentes=1, **k):
    return {"id": id_, "artista": artista, "titulo": titulo, "fecha": fecha, "fecha_exacta": True, "mbid": mbid,
            "fuentes": [{"id": f"f{id_}{i}", "url": f"u{id_}{i}"} for i in range(fuentes)], "resenas": [],
            "etiquetas_originales": [], "enlaces": {}, **k}


def test_mismo_mbid_con_artista_escrito_distinto():
    r, n = unir_duplicados([disco("a", "Cosmic Country", "Ryman to Robert's", mbid="m1"),
                            disco("b", "Daniel Donato's Cosmic Country", "Ryman to Robert's", mbid="m1", fuentes=2)])
    assert n == 1 and len(r) == 1 and len(r[0]["fuentes"]) == 3 and r[0]["unidos"] == ["a"]


def test_al_unir_dos_fichas_del_mismo_disco_se_suman_sus_etiquetas_de_genero():
    """26-dic: BODEGA «Rot in Helvetica» estaba también como «NODEGA»; mandaba la que solo decía «Rock» y el disco se quedaba sin género."""
    et = lambda *n: [{"etiqueta": e, "origen": o} for e, o in n]
    a = {"id": "a", "artista": "NODEGA", "titulo": "Rot in Helvetica", "fecha": "2025-07-18", "mbid": "m1", "fuentes": [{"id": "x"}], "enlaces": {"deezer": "https://www.deezer.com/album/9"},
         "etiquetas_extra": et(("Rock", "deezer"))}
    b = {"id": "b", "artista": "BODEGA", "titulo": "Rot in Helvetica", "fecha": "2025-07-18", "fuentes": [{"id": "radar_deezer", "url": "https://www.deezer.com/album/9"}],
         "etiquetas_extra": et(("post-punk", "wikidata"), ("Rock", "deezer"))}
    (d,), n = unir_duplicados([a, b])
    assert n == 1 and [e["etiqueta"] for e in d["etiquetas_extra"]] == ["Rock", "post-punk"]


def test_erratas_y_espacios_mismo_artista_y_fechas_cercanas():
    r, n = unir_duplicados([disco("a", "Ricky Warwick", "Fire & Vengeance"), disco("b", "Ricky Warwick", "Fire & Vengence"),
                            disco("c", "Iron Savior", "Deathbringer", "2026-11-13"), disco("d", "Iron Savior", "Death Bringer", "2026-11-06")])
    assert n == 2 and len(r) == 2


def test_un_titular_leido_como_artista_se_une_al_disco_de_verdad():
    """Visto en la web el 22-dic: 56 discos salían dos veces, una con el titular como nombre de artista."""
    buenos = [disco("a", "Luke Combs", "The Way I Am", "2026-03-20", mbid="m1"), disco("b", "Garrett Boys", "It Runs Deep", "2026-02-27", mbid="m2"),
              disco("c", "Ernest", "Deep Blue", "2026-03-27", mbid="m3")]
    malos = [disco("x", "Luke Combs Is Giving Fans A Early", "The Way I Am", "2026-03-02"),
             disco("y", "A Remarkable Debut from the Garrett Boys", "It Runs Deep", "2026-02-23"), disco("z", "Clay Street Unit’s Eclectic Sound", "Sin", "2026-02-15")]
    r, n = unir_duplicados(malos + buenos)
    assert n == 2 and sorted(d["artista"] for d in r) == ["Clay Street Unit’s Eclectic Sound", "Ernest", "Garrett Boys", "Luke Combs"]
    assert all(len(d["fuentes"]) == 2 for d in r if d["artista"] in ("Luke Combs", "Garrett Boys"))


def test_un_grupo_escrito_con_y_sin_acompanantes_es_el_mismo_disco():
    r, n = unir_duplicados([disco("a", "Bob Corritore & Friends", "Early Blues Sessions", "2025-11-14"), disco("b", "Bob Corritore", "Early Blues Sessions", "2025-10-17")])
    assert n == 1 and r[0]["artista"] == "Bob Corritore"
    # el disco bueno puede venir él mismo repetido
    r, n = unir_duplicados([disco("a", "Acclaimed Songwriter Emily Scott Robinson", "Appalachia", "2025-11-04"), disco("b", "Emily Scott Robinson", "Appalachia", "2026-01-30"),
                            disco("c", "Emily Scott Robinson", "Appalachia", "2026-01-30")])
    assert n == 2 and len(r) == 1


def test_el_uno_de_enero_de_relleno_pasa_a_la_primera_resena():
    """N9.593: visto en la web el 23-dic: 37 discos en enero reseñados meses después («Eliza Gilkyson – Dark Ages», agosto)."""
    from scraper.consolidar import fecha_por_resenas
    d = {"fecha": "2025-01-01", "fecha_exacta": False, "fecha_origen": "musicbrainz", "resenas": [{"fecha": "2025-08-22"}, {"fecha": "2025-08-20"}, {"fecha": None}]}
    assert {k: v for k, v in fecha_por_resenas(d).items() if k != "resenas"} == {"fecha": "2025-08-20", "fecha_exacta": False, "fecha_origen": "reseña"}
    assert fecha_por_resenas({**d, "fecha_exacta": True})["fecha"] == "2025-08-20"
    for igual in ({**d, "fecha_exacta": True, "resenas": [{"fecha": "2025-01-19"}]}, {**d, "resenas": [{"fecha": "2026-02-01"}]}, {**d, "resenas": []},
                  {**d, "fecha_origen": "fuente"}, {**d, "fecha": "2025-01-02"}):
        assert fecha_por_resenas(igual) is igual


def test_un_disco_fechado_por_una_lista_pasa_a_su_primera_resena():
    """N9.594: «Zero Again» salía en diciembre por la lista de lo mejor del año, con una reseña de enero."""
    from scraper.consolidar import fecha_por_resenas
    d = {"fecha": "2025-12-04", "fecha_exacta": False, "fecha_origen": "reseña", "resenas": [{"fecha": "2025-03-02"}, {"fecha": "2025-01-30"}, {"fecha": "2025-01-01"}]}
    assert fecha_por_resenas(d)["fecha"] == "2025-01-30" and not fecha_por_resenas(d)["fecha_exacta"]
    for igual in ({**d, "resenas": [{"fecha": "2026-01-10"}]}, {**d, "resenas": [{"fecha": "2022-05-02"}]}, {**d, "fecha_origen": "fuente"}):
        assert fecha_por_resenas(igual) is igual


def test_no_se_une_por_contener_otro_nombre_a_medias_ni_con_dudas():
    bueno = disco("a", "Ernest", "Deep Blue", mbid="m1")
    for otro in (disco("b", "Ernestine Jones", "Deep Blue"), disco("b", "Ernest Officially", "Deep Red"), disco("b", "Ernest Officially", "Deep Blue", "2025-01-10"),
                 disco("b", "Ernest Tubb", "Deep Blue", mbid="m2")):
        assert unir_duplicados([bueno, otro])[1] == 0, otro["artista"]
    dos = [disco("a", "Ernest", "Deep Blue", mbid="m1"), disco("c", "Tubb", "Deep Blue", mbid="m2"), disco("b", "Ernest Meets Tubb", "Deep Blue")]
    assert unir_duplicados(dos)[1] == 0


def test_los_artistas_especiales_de_musicbrainz_no_son_artistas():
    from scraper.config import cargar_config
    from scraper.consolidar import quitar_artistas_especiales
    unknown, varios = "125ec42a-7229-4250-afc5-e057484327fe", "89ad4ac3-39f7-470e-963a-56509c546377"
    r = quitar_artistas_especiales([{"mbid_artistas": [unknown]}, {"mbid_artistas": [varios, "oram"]}, {"mbid_artistas": ["x"]}, {}], cargar_config())
    assert [d.get("mbid_artistas") for d in r] == [[], ["oram"], ["x"], None]


def test_las_etiquetas_de_various_artists_no_dan_genero():
    """N9.609: Disney, ruido y techno salían como «alternative rock» por la ficha genérica de MusicBrainz."""
    from scraper.config import cargar_config
    from scraper.consolidar import quitar_etiquetas_sin_artista
    k = "etiquetas_musicbrainz_bandcamp"
    ficha = ["alternative rock", "electropop", "pop rock", "special purpose artist", "special purpose", "compilation", "anthems: electronic 80s", "soundtrack"]
    r = quitar_etiquetas_sin_artista([{k: ficha + ["techno"]}, {k: ["alternative rock", "pop rock"]}, {}], cargar_config())
    assert [d.get(k) for d in r] == [["techno"], ["alternative rock", "pop rock"], None]


def test_mismo_dia_titulo_contenido_o_muy_parecido():
    r, n = unir_duplicados([disco("a", "Pug Johnson", "A Beaumont Bar", "2026-10-23"), disco("b", "Pug Johnson", "From a Beaumont Bar", "2026-10-23"),
                            disco("c", "Kaz Murphy", "Songs of Rebellion & Redemption", "2026-09-17"),
                            disco("d", "Kaz Murphy", "Making Noise: Songs of Rebellion and Redemption", "2026-09-18")])
    assert n == 2 and len(r) == 2


def test_volumenes_distintos_el_mismo_dia_no_se_unen():
    r, n = unir_duplicados([disco("a", "Band", "Live Volume II", "2026-10-23"), disco("b", "Band", "Live Volume III", "2026-10-23"),
                            disco("c", "Band", "Part 1", "2026-10-23"), disco("d", "Band", "Part 2", "2026-10-23")])
    assert n == 0 and len(r) == 4


def test_serie_secuela_o_directo_no_se_unen():
    r, n = unir_duplicados([
        disco("a", "Jon Batiste", "Thelonious Monk: Monk Meditations (Batiste Piano Series, Vol. 3)", "2026-08-14"),
        disco("b", "Jon Batiste", "Thelonious Monk: Monk Movements (Batiste Piano Series, Vol. 4)", "2026-08-14"),
        disco("c", "Cafferty", "Eddie and the Cruisers", "2026-09-21"), disco("d", "Cafferty", "Eddie and the Cruisers II - Eddie Lives!", "2026-09-21"),
        disco("e", "Rwake", "Built From Stardust", "2026-11-13"), disco("f", "Rwake", "Built From Stardust Live in Little Rock", "2026-11-13")])
    assert n == 0 and len(r) == 6


def test_no_une_discos_distintos():
    r, n = unir_duplicados([disco("a", "Band", "Volume II"), disco("b", "Band", "Volume III"),               # títulos distintos
                            disco("c", "X", "Same", "2026-01-10"), disco("d", "X", "Same", "2026-09-10"),     # fechas lejanas
                            disco("e", "Y", "Live", mbid="m1"), disco("f", "Y", "Live", mbid="m2"),           # dos discos de MusicBrainz
                            disco("g", "Z", "Home"), disco("h", "W", "Home")])                                # otro artista
    assert n == 0 and len(r) == 8


def test_union_conserva_lo_mejor_de_cada_uno():
    a = disco("a", "A", "T", fecha="2026-09-01", sello=None, portada="p.jpg", primera_mencion="2026-08-01")
    a["fecha_exacta"] = False
    b = disco("b", "A", "T", fecha="2026-09-04", sello="Loma Vista", fuentes=2, primera_mencion="2026-07-15",
              enlaces={"deezer": "dz"})
    (r,), _ = unir_duplicados([a, b])
    assert r["sello"] == "Loma Vista" and r["portada"] == "p.jpg" and r["fecha"] == "2026-09-04"
    assert r["primera_mencion"] == "2026-07-15" and r["enlaces"] == {"deezer": "dz"}


def test_union_guarda_de_donde_sale_la_fecha_y_que_una_fuente_es_de_genero():
    """N9.586."""
    from scraper.consolidar import fusionar
    a = {"id": "a", "mbid": "rg1", "fecha": "2026-01-01", "fecha_exacta": False, "fecha_origen": "musicbrainz", "requiere_subgenero": True}
    b = {"id": "b", "fecha": "2026-05-08", "fecha_exacta": True, "fecha_origen": "fuente", "requiere_subgenero": False}
    r = fusionar(a, b)
    assert (r["id"], r["fecha"], r["fecha_origen"], r["requiere_subgenero"]) == ("a", "2026-05-08", "fuente", False)


def test_no_es_disco_nuevo():
    casos = {("Various Artists", "Felice County Fair"): True, ("Tributes", "Buffalo Rock City"): True,
             ("John Cafferty", "Eddie and the Cruisers (Original Motion Picture Soundtrack)"): True,
             ("Budgie", "Running From My Soul The MCA Years 1973-75"): True,
             ("Ian Munsick", "Untamed: The Mountain Goat Deluxe"): True,
             ("Margo Price", "Hard Headed Woman"): False, ("X", "Deluxe"): False, ("X", "The Lost Years"): False,
             ("X", "Live in 2026"): False,
             ("Eliza Carthy", "Mr Sits in the Dark (a Tribute to Martin Carthy)"): False}   # versiones nuevas de un artista
    for (art, tit), esperado in casos.items():
        assert bool(motivo_no_nuevo({"artista": art, "titulo": tit}, REGLAS)) == esperado, tit


def test_abreviaturas_y_grafias_especiales_se_unen():
    eq = {"ei8ht": "eight"}
    r, n = unir_duplicados([disco("a", "Green Carnation", "A Dark Poem, Part II: Sanguis"),
                            disco("b", "Green Carnation", "A Dark Poem, Pt. II: Sanguis"),
                            disco("c", "Jerry Joseph", "Panther Tracks Volume 2", "2026-08-24"),
                            disco("d", "Jerry Joseph", "Panther Tracks Vol. 2", "2026-07-29"),
                            disco("e", "Shinedown", "Ei8ht", "2026-05-29"), disco("f", "Shinedown", "Eight", "2026-05-29")],
                           equivalentes=eq)
    assert n == 3 and len(r) == 3


def test_titulo_identico_admite_fechas_mas_lejanas_pero_no_sin_limite():
    a = disco("a", "Albert Bouchard", "Imaginos IV: Rhyme of the Starclock", "2026-09-25")
    b = disco("b", "Albert Bouchard", "Imaginos IV - Rhyme of the Star Clock", "2026-08-06")      # 50 días
    assert unir_duplicados([a, b])[1] == 1
    c = disco("c", "Band", "Same Name", "2026-01-10")
    d = disco("d", "Band", "Same Name", "2026-11-20")                                           # 314 días: otro disco
    assert unir_duplicados([c, d])[1] == 0
    e = disco("e", "Band", "Almost the Same Name", "2026-01-10")
    f = disco("f", "Band", "Almost the Same Name!", "2026-04-10")                                # 90 días, igual
    assert unir_duplicados([e, f])[1] == 1
    g = disco("g", "Gnod", "Chronicles of Gnowt (Vol 2)", "2026-10-09")
    h = disco("h", "Gnod", "Chronicles of Gnowt (Vol 1)", "2026-04-10")
    assert unir_duplicados([g, h])[1] == 0                                                      # volúmenes distintos


def test_titulares_de_noticia_no_son_discos():
    assert motivo_no_nuevo({"artista": "Twisted Teens", "titulo": "Watch the Video for “Florida Water Blues"}, REGLAS)
    assert motivo_no_nuevo({"artista": "The Wild High", "titulo": "Listen to The Wild High"}, REGLAS)
    assert motivo_no_nuevo({"artista": "New Found Glory", "titulo": "Listen Up!"}, REGLAS) is None
    assert motivo_no_nuevo({"artista": "Mega Colossus", "titulo": "Watch Out!"}, REGLAS) is None
    assert motivo_no_nuevo({"artista": "Compulsion", "titulo": "The Future Is Medium (30 years on"}, REGLAS) and motivo_no_nuevo({"artista": "X", "titulo": "Ten Years Later"}, REGLAS) is None


def test_ediciones_ampliadas_de_un_disco_anterior():
    from scraper.consolidar import ampliaciones
    l = [disco("a", "Jackson Dean", "Magnolia Sage", "2026-04-24"),
         disco("b", "Jackson Dean", "Magnolia Sage (In Full Bloom)", "2026-10-09"),
         disco("c", "Albert Bouchard", "Imaginos", "2026-01-10"),
         disco("d", "Albert Bouchard", "Imaginos IV", "2026-09-25"),               # otra parte: disco nuevo
         disco("e", "Band", "Night", "2026-03-01"), disco("f", "Band", "Night Live", "2026-09-01"),  # directo: otro disco
         disco("g", "Other", "Sun", "2026-05-01"), disco("h", "Other", "Sun Rising", "2026-05-10")]  # 9 días: no
    r = ampliaciones(l)
    assert list(r) == [1] and "Magnolia Sage" in r[1]
    # 27-dic: «Eusexua Afterglow», en las listas de 2025, se apartaba como «Eusexua» ampliado
    e = lambda rol, mbid="mb-2": list(ampliaciones([disco("a", "FKA twigs", "Eusexua", "2025-01-24"),
                                                    {**disco("b", "FKA twigs", "EUSEXUA Afterglow", "2025-11-13"), "mbid": mbid, "fuentes": [{"id": "x", "rol": rol}]}]))
    assert e("resena") == e("lista_anual") == [] and e("listado") == e("resena", None) == e("lista_anual", None) == [1]      # Jade, «…The Encore»: en una lista, sin ficha propia


def test_dos_fichas_de_musicbrainz_del_mismo_disco():
    """N9.574: una ficha por cada forma del nombre del artista. Título distinto, otro artista o lejos en el tiempo: no se tocan."""
    def d(i, artista, titulo, fecha):
        return {**disco(str(i), artista, titulo, fecha), "mbid": f"mb-{i}"}
    def quedan(*l):
        return len(unir_duplicados([d(i, *x) for i, x in enumerate(l)])[0])
    assert quedan(("Kai Hansen", "Born With a Hammer", "2026-09-18"), ("Hansen", "Born with a Hammer", "2026-09-18")) == 1
    assert quedan(("Jizzy Pearl's Love/Hate", "Punk Rock Fiesta!", "2025-03-01"), ("Love/Hate", "Punk Rock Fiesta!", "2025-05-02")) == 1
    assert quedan(("Kai Hansen", "Hammer", "2026-09-18"), ("Hansen", "Hammer", "2026-11-18")) == 2
    trio = "Shye Ben Tzur, Jonny Greenwood{} and The Rajasthan Express"          # título corto: solo con el mismo nombre y el mismo día
    assert quedan((trio.format(","), "Ranjha", "2026-05-08"), (trio.format(""), "Ranjha", "2026-05-08")) == 1
    assert quedan((trio.format(","), "Ranjha", "2026-05-08"), (trio.format(""), "Ranjha", "2026-05-09")) == 2
    assert quedan(("Kai Hansen", "Born With a Hammer", "2026-09-18"), ("Beck Hansen", "Born With a Hammer", "2026-09-18")) == 2
    assert quedan(("Kai Hansen", "Born With a Hammer", "2026-09-18"), ("Hansen", "Born With a Song", "2026-09-18")) == 2


def test_una_serie_de_discos_no_son_ediciones_ampliadas():
    """23-dic: a Vince Gill se le quitaban nueve discos de su serie «50 Years From Home: …»; y «XI» y «XII» también son números de parte."""
    from scraper.consolidar import ampliaciones
    serie = [disco("0", "Vince Gill", "50 Years From Home…", "2025-10-23")] + [
        disco(str(i), "Vince Gill", f"50 Years From Home: {t}", f"2026-0{i}-09") for i, t in enumerate(("Down at the Borderline", "End of the Night", "Eighteen Summers", "Marty and Me"), 1)]
    assert ampliaciones(serie) == {} and list(ampliaciones(serie[:3])) == [1, 2]      # con dos sueltas sigue siendo una reedición
    assert ampliaciones([disco("a", "L", "Chrysopoeian Waves", "2025-01-01"), disco("b", "L", "Chrysopoeian Waves XII", "2025-12-30")]) == {}


def test_la_fuente_lo_etiqueta_como_reedicion_o_caja():
    assert "Box sets" in motivo_no_nuevo({"artista": "Rainbow", "titulo": "Live In Koln",
                                           "etiquetas_originales": ["ALBUM REVIEWS", "Box sets"]}, REGLAS)
    assert motivo_no_nuevo({"artista": "X", "titulo": "Y", "etiquetas_originales": ["Reviews", "reissue culture"]}, REGLAS) is None


def test_mismo_artista_escrito_con_and_the_o_ampersand():
    from scraper.util import clave_nombre
    assert clave_nombre("Neil Young & The Chrome Hearts") == clave_nombre("Neil Young & Chrome Hearts") == clave_nombre("neil-young-and-the-chrome-hearts")
    assert clave_nombre("Echo and the Bunnymen") == clave_nombre("echo-the-bunnymen") and clave_nombre("The The") != ""
    r, n = unir_duplicados([disco("a", "Neil Young & The Chrome Hearts", "Second Song", "2026-09-18"),
                            disco("b", "Neil Young & Chrome Hearts", "Second Song", "2026-09-18")])
    assert n == 1 and len(r) == 1


def test_listas_y_avisos_no_son_discos_sin_esperar_a_una_carga():
    """N9.478: lo que la regla o una revisión a mano dan por «no es un disco» sale al generar la web; los títulos parecidos de verdad se quedan."""
    from scraper.config import cargar_config
    from scraper.consolidar import publicables
    fuera = [("Suno AI (Uzbek Music)", "Dilmix"), ("Folk Alliance Int’l 2026", "Shawn’s Favorites"), ("Mayer’s Picks", "Best of 2025, the Albums"), ("Jeff's Picks", "Best Album of 2025"), ("Kate Rusby", "new album and tour dates"),
             ("The Gentle Good", "new album"), ("Dolly Parton", "In Memoriam"), ("White Noise Radiance & Rocket FX", "852 Hz - Achieve Serenity"),
             ("Chestnut Vibes on a Saturday Night", "A Boston Playlist")]
    dentro = [("Boris", "New Album"), ("Dead on a Sunday", "In Memoriam"), ("The Shops at Silver Moon", "CORPORATE PLAYLIST"),
              ("Christina Crofts", "The Best of Bottleneck"), ("PowerSolo", "Rip It!"), ("Smith/Kotzen", "Black Light / White Noise")]
    d = lambda xs: [{"artista": a, "titulo": t} for a, t in xs]
    si, no = publicables(d(fuera + dentro), cargar_config())
    assert no == d(fuera) and si == d(dentro)
    a, b = {"id": "x", "artista": "A", "titulo": "T", "resenas": []}, {"id": "x", "artista": "A", "titulo": "T", "resenas": [{"fuente": "x"}]}
    assert publicables([a, b], cargar_config()) == ([b], [a])


def test_una_grabacion_antigua_de_radio_no_es_una_novedad():
    """N9.540: se descartan al publicar, sin esperar a una carga; un directo o un disco que habla de la radio se quedan."""
    from scraper.config import cargar_config
    from scraper.consolidar import publicables
    fuera = ["Paradise Theater, Boston, July 16th, 1978 (Remastered, Live On Broadcasting)", "Live, Cold & Ugly – Live Broadcast Recording 1993",
             "Python Boot (Buffalo '74 WNEW broadcast)", "Live in Germany (Official Radio Broadcast, 2004)"]
    dentro = ["Broadcast to the Surf Ballroom", "BBC Radio 6 Music Sessions", "Live at Third Man Records", "PublicBroadcast", "Radio!! Radio!!", "1989"]
    si, no = publicables([{"artista": "X", "titulo": t} for t in fuera + dentro], cargar_config())
    assert [d["titulo"] for d in no] == fuera and [d["titulo"] for d in si] == dentro


def test_lo_que_solo_dice_una_fuente_que_se_equivoca_espera_confirmacion():
    """N9.571: el calendario de Ultimate Classic Rock trae reediciones y Whiskey Riff, titulares leídos como artista: no se publican hasta que alguien más lo diga."""
    import datetime as dt
    from scraper.consolidar import sin_confirmar
    hoy, esperas = dt.date(2026, 12, 22), {"ucr_lanzamientos": 14, "whiskeyriff": "siempre"}
    d = lambda *fuentes, fecha="2026-04-17", **x: {"fuentes": [{"id": f} for f in fuentes], "fecha": fecha, **x}
    assert sin_confirmar(d("ucr_lanzamientos"), esperas, hoy) and sin_confirmar(d("whiskeyriff", fecha="2027-02-01"), esperas, hoy)
    assert not sin_confirmar(d("ucr_lanzamientos", fecha="2026-12-18"), esperas, hoy)            # recién salido: se le da tiempo
    assert not sin_confirmar(d("ucr_lanzamientos", fecha="2027-03-05"), esperas, hoy)            # anunciado para 2027: sale en Próximos
    assert not sin_confirmar(d("ucr_lanzamientos", "loudwire"), esperas, hoy)
    assert not sin_confirmar(d("ucr_lanzamientos", mbid="x"), esperas, hoy) and not sin_confirmar(d("whiskeyriff", resenas=[{}]), esperas, hoy)
    assert not sin_confirmar(d("loudwire"), esperas, hoy) and not sin_confirmar(d(), esperas, hoy)
    # N9.589: una fecha que esa fuente dio mal (rumores pegados al último día) espera a que otra la confirme
    mal = {"ucr_lanzamientos": ["2027-05-28"]}
    assert sin_confirmar(d("ucr_lanzamientos", fecha="2027-05-28"), esperas, hoy, mal)
    assert not sin_confirmar(d("ucr_lanzamientos", "wikipedia", fecha="2027-05-28"), esperas, hoy, mal)
    assert not sin_confirmar(d("ucr_lanzamientos", fecha="2027-05-21"), esperas, hoy, mal)


def test_un_disco_que_solo_se_sostiene_por_etiquetas_corregidas_no_se_publica(tmp_path):
    """N9.422: Mendelssohn salía como post-rock por «symphonic music» y Rumonoise, con 249 «muros de ruido», como rock experimental."""
    from scraper.clasificar import cargar_mapeo, correcciones_etiquetas, guardar_mapeo
    from scraper.consolidar import solo_por_etiquetas_corregidas
    corr = correcciones_etiquetas()
    ev = lambda *es: {"evidencia": [{"etiqueta": e, "usada": True, "subgenero": "x"} for e in es]}
    assert solo_por_etiquetas_corregidas(ev("Symphonic Music"), corr) and solo_por_etiquetas_corregidas(ev("harsh noise wall", "Harsh Noise"), corr)
    assert not solo_por_etiquetas_corregidas(ev("harsh noise", "noise rock"), corr) and not solo_por_etiquetas_corregidas(ev("mathcore"), corr) and not solo_por_etiquetas_corregidas({}, corr)
    p = str(tmp_path / "m.csv")
    guardar_mapeo(p, {e: {"etiqueta": e, "subgenero": s, "origen": "wikidata"} for e, s in (("mathcore", "grindcore"), ("speed garage", "garage-rock"), ("shoegaze", "shoegaze"))})
    assert {k: r["subgenero"] for k, r in cargar_mapeo(p).items()} == {"mathcore": "metalcore", "speed garage": "ninguno", "shoegaze": "shoegaze"}


def test_correcciones_apuntan_a_subgeneros_que_existen():
    from scraper.clasificar import correcciones_etiquetas
    from scraper.clasificar import Taxonomia
    from scraper.config import cargar_yaml
    assert set(correcciones_etiquetas().values()) - {"ninguno"} <= {s for v in Taxonomia(cargar_yaml("data/taxonomia.yaml")).alias.values() for s in v}


def test_titulo_entero_en_otro_alfabeto_no_se_publica():
    """N9.107: antes se miraban artista y título juntos y un artista con nombre latino salvaba un título en japonés. Las letras de adorno sí son latinas."""
    from scraper.config import cargar_config
    from scraper.consolidar import publicables
    fuera, dentro = ["ショートバースト送信", "Память", "2025年の桜の開花予想 ❀"], ["𝒞𝑅𝒯 𝒮𝓌𝑜𝓇𝒹 & 𝒮𝑜𝓇𝒸𝑒𝓇𝓎", "★", "Björk Orkestral", "夢 (Dream State)", "1984", "Ａｆｔｅｒ"]
    si, no = publicables([{"artista": "Nova Dive", "titulo": t} for t in fuera + dentro], cargar_config())
    assert [d["titulo"] for d in no] == fuera and [d["titulo"] for d in si] == dentro


def test_el_mismo_volumen_con_y_sin_el_nombre_del_concierto_es_un_solo_disco():
    """23-dic: «Dave's Picks Volume 61» y «Dave's Picks Vol. 61: Campus Stadium… 5/25/74» salían dos veces: los números de la fecha parecían otro volumen."""
    from scraper.consolidar import _mismo_titulo
    igual = lambda a, b, dias=0: _mismo_titulo({"titulo": a}, {"titulo": b}, 0.9, dias)
    assert igual("Dave's Picks Volume 61", "Dave's Picks Vol. 61: Campus Stadium, UCSB, Santa Barbara CA, 5/25/74")
    assert not igual("Dave's Picks Volume 61", "Dave's Picks Vol. 61: Campus Stadium, UCSB, 5/25/74", 30)
    assert not igual("Opvs Noir Vol. 1", "OPVS NOIR Vol. 1 (Instrumental)") and not igual("Songs Vol. 1", "Songs Vol. 10") and not igual("Songs Vol. 1", "Songs Vol. 1 2")


def test_un_ep_segun_su_resena_no_se_publica_salvo_que_musicbrainz_diga_que_es_un_album():
    from scraper.config import cargar_config
    from scraper.consolidar import publicables
    d = lambda i, frase, **k: {"id": i, "artista": f"Artista {i}", "titulo": f"Título {i}", "fecha": "2026-05-01", "familias": ["blues"], "subgeneros": [], "etiquetas": [],
                               "fuentes": [{"id": "americanahighways", "rol": "resena"}], "resenas": [{"fuente": "americanahighways", "url": f"https://x/{i}", "frase": frase}], **k}
    si, no = publicables([d("a", "EP This is a 5-song extended play set by the Bay area-raised Ellie Rollins."), d("b", "There are no love songs on Jack Barksdale’s new five-song EP, Battleground."),
                          d("c", "EP This is a 5-song set, says the magazine.", mbid="x"), d("d", "After their debut EP in 2012, Steak’s star has been slowly rising.")], cargar_config())
    assert {x["id"] for x in no} >= {"a", "b"} and {x["id"] for x in si} == {"c", "d"}


def test_un_recopilatorio_que_musicbrainz_no_conoce_no_se_publica():
    """Mensaje 191: «sin EP, single ni recopilatorio»."""
    from scraper.config import cargar_config
    from scraper.consolidar import publicables
    d = lambda t, **k: {"id": t, "artista": "Artista", "titulo": t, "fecha": "2026-05-01", "familias": ["blues"], "subgeneros": [], "etiquetas": [], "fuentes": [], "resenas": [], **k}
    fuera = ["The Best Of", "Best of Babybird", "Decades Report - The Best of A.C.T", "Straw Donkey… The Complete Singles", "Anthology II", "Singles", "All The Hits Plus More", "Seaside the B-sides", "Sentido Pésame (Demo)"]
    dentro = ["The Best of Bottleneck", "Smash Hits", "Best of Luck", "The Best of All Worlds Band : The Residency", "Essential Tremors", "Single Mothers", "SOS Deluxe: LANA"]
    si, no = publicables([d(t) for t in fuera + dentro] + [d("The Best of Carlights", mbid="x")], cargar_config())
    assert [x["id"] for x in no] == fuera and [x["id"] for x in si] == [*dentro, "The Best of Carlights"]


def test_el_mismo_disco_escrito_de_otra_manera_en_otra_fuente_es_uno_solo():
    """23-dic: 25 discos salían dos veces por el número en romanos o en letra, por el «(Live)» que solo pone una fuente o por el nombre del grupo delante."""
    d = lambda t, mbid=None, fecha="2026-05-29", a="Artista Uno": {**disco(t + str(mbid), a, t, fecha), "mbid": mbid}
    une = lambda *x: unir_duplicados(list(x))[1]
    for a, b in (("Twin Flames Part I: The Evergreen", "Twin Flames Part 1: The Evergreen"), ("Susto Stringband (Volume 2)", "Susto Stringband (Volume Two)"), ("Month Of May I", "Month Of May 1"),
                 ("Stage (Live)", "Stage"), ("Vaxis – Act III: The Father of Make Believe", "The Father of Make Believe"), ("At Montreux Jazz Festival", "Artista Uno at Montreux Jazz Festival")):
        assert une(d(a, "m1"), d(b)) == 1, (a, b)
    for a, b in (("Phrases Part 1", "Phrases Part 2"), ("Artifex", "Artifex (Instrumental)"), ("Whispers", "Whispers (Live Acoustic)"), ("Lateral", "Luminal"), ("Artista Uno", "LP4")):
        assert une(d(a, "m1"), d(b)) == 0, (a, b)
    assert une(d("Home", "m1"), d("Home (Live)", "m2")) == 0 and une(d("Home", "m1"), d("Home (Live)", fecha="2026-06-29")) == 0      # dos fichas de MusicBrainz, o un mes después: son dos


def test_el_mismo_disco_con_el_artista_o_el_titulo_escrito_de_otra_manera():
    """N9.606 (23-dic): unas 50 parejas salían dos veces en la web."""
    une = lambda *x: unir_duplicados([disco(str(i), *y) for i, y in enumerate(x)])[1]
    assert une(("Taj Mahal & Keb’ Mo", "Room on the Porch", "2025-05-23"), ("Keb’ Mo’ and Taj Mahal (TajMo)", "Room on the Porch", "2025-05-23"))
    assert une(("Hackett & Rothery", "The Roaring Waves", "2026-08-28"), ("Steve Hackett and Steve Rothery", "The Roaring Waves", "2026-08-28"))
    assert une(("Horslips", "Horslips at the BBC", "2025-07-04"), ("HORSLIPS", "At The BBC", "2025-06-12"))
    assert une(("Reg Meuross", "Fire & Dust", "2025-03-06"), ("Reg Meuross", "Fire & Dust: A Woody Guthrie Story", "2025-03-23"))
    assert une(("Coheed and Cambria", "Vaxis – Act III: The Father of Make Believe", "2025-03-14"), ("Coheed And Cambria", "Vaxis III: The Father of Make Believe", "2025-03-01"))
    (r,), n = unir_duplicados([{**disco("a", "Ice Nine Kills", "Every Flick in the Book: The Silver Scream 3", "2027-01-01", mbid="m1"), "fecha_exacta": False}, disco("b", "Ice Nine Kills", "The Silver Scream 3: Every Flick in the Book", "2027-06-04")])
    assert (n, r["fecha"], r["mbid"]) == (1, "2027-06-04", "m1")          # título y subtítulo al revés; manda la fecha que tiene día
    assert not une(("Waldo", "Songs: Part One", "2027-01-01"), ("Waldo", "Part One: Songs", "2027-06-04"))          # con las dos fechas sabidas y cinco meses en medio, son dos
    # discos distintos: otro volumen, instrumental, sin separador, otro artista, o demasiado lejos
    assert not une(("AWITW", "Lifetime OS: One", "2026-10-16"), ("AWITW", "Lifetime OS: Two", "2026-11-18"))
    assert not une(("Idle Heirs", "Life is Violence", "2025-04-11"), ("Idle Heirs", "Life is Violence - The Instrumentals", "2025-05-10"))
    assert not une(("Lily Seabird", "Lightspheres on Their Way", "2026-09-04"), ("Lily Seabird", "Lightspheres", "2026-10-02"))
    assert not une(("Bill Evans", "Live at Home", "2026-09-04"), ("Gil Evans Trio", "Live at Home", "2026-09-04"))
    assert not une(("Vince Gill", "50 Years From Home", "2025-10-23"), ("Vince Gill", "50 Years From Home: Lonely’s What I Do", "2026-03-13"))
    assert not une(("Waldo", "Songs II: The Long Way Home", "2025-11-07"), ("Waldo", "Songs III: The Long Way Home", "2025-12-07"))
    (r,), _ = unir_duplicados([disco("a", "Brandi Carlile", "Returning to Myself", "2025-10-24"), {**disco("b", "Brandi Carlile", "Returning To Myself (Commentary Album)", "2025-10-28"), "fuentes": [{"id": "x"}, {"id": "y"}, {"id": "z"}]}])
    assert (r["titulo"], r["fecha"]) == ("Returning to Myself", "2025-10-24")
    (r,), _ = unir_duplicados([disco("a", "John Elefante", "Stories", "2026-10-25"), disco("b", "Elefante, John", "Stories", "2026-08-07", mbid="m1")])
    assert r["artista"] == "John Elefante"


def test_una_errata_de_la_revista_no_hace_otro_disco():
    """N9.610: 14 discos salían dos veces por una letra («Live from Balise Session»). Se queda el título de MusicBrainz."""
    def par(t1, t2, f1="2025-05-23", f2="2025-08-17", m1="m1", m2=None):
        r, n = unir_duplicados([{**disco("a", "Gary Moore", t1, f1), "mbid": m1}, {**disco("b", "Gary Moore", t2, f2), "mbid": m2}])
        return n, r[0]["titulo"]
    for bueno, malo in (("Live from Baloise Session", "Live from Balise Session"), ("Tanzneid", "Tanzeid"), ("Boots No. 3: The Hickory Show", "Boots 3: The Hickory Show"),
                        ("The Dublin Sessions 2", "The Dublin Session 2"), ("Strange Things Happening", "Strange Things Happen"), ("I Used to Be Down", "I Use To Be Down")):
        assert par(bueno, malo) == (1, bueno)
    for uno, otro in (("The Red Box", "The Blue Box"), ("Panther Tracks, Vol. 1", "Panther Tracks Vol. 2"), ("Nightshift Tapes One", "Nightshift Tapes Two"),
                      ("Songs You’ll Never Find", "Songs You’ll Never Hear"), ("Year of the Dog", "Year of the Dogs of War"), ("Live at Home", "Life at Home")):
        assert par(uno, otro)[0] == 0
    assert par("Encoder", "Decoder", m2="m2")[0] == 0                  # MusicBrainz conoce los dos: son dos discos
    assert par("Live from Baloise Session", "Live from Balise Session", f2="2026-08-17")[0] == 0          # un año después: ante la duda, dos


# ---- N0.11: duplicados que se escapaban tras cargar 2025
def _d(a, t, f, mbid=None, rol="listado"):
    return {"artista": a, "titulo": t, "fecha": f, "mbid": mbid, "fuentes": [{"rol": rol}]}


def test_la_x_del_titulo_no_es_un_numero():
    r, u = unir_duplicados([_d("Hayward x Dälek", "Hayward x Dälek", "2025-12-05"),
                            _d("HAYWARDxDÄLEK", "HAYWARDxDÄLEK", "2025-12-05", "0ebd")])
    assert u == 1 and len(r) == 1


def test_la_fecha_de_una_resena_posterior_no_crea_otro_disco():
    r, u = unir_duplicados([_d("Wheel of Time", "Asymmetry", "2025-11-12", "cc71"),
                            _d("WheelOfTime", "Asymmetry", "2026-08-30", None, "resena")])
    assert u == 1 and len(r) == 1


def test_dos_discos_distintos_a_mucha_distancia_siguen_separados():
    r, u = unir_duplicados([_d("Banda", "Asymmetry", "2025-11-12", "aa"), _d("Banda", "Asymmetry", "2026-08-30", "bb", "resena")])
    assert u == 0 and len(r) == 2


def test_el_sencillo_que_un_calendario_anuncia_como_disco_no_entra():
    from scraper.config import cargar_config
    from scraper.consolidar import canciones_sueltas
    cfg = cargar_config()["reglas"]["cancion_de_otro_disco"]
    d = lambda i, t, f="2025-02-28", **k: {"id": i, "artista": "Arion", "titulo": t, "fecha": f, "fuentes": [{"id": "loudwire"}], **k}
    album = d("album", "The Light That Burns the Sky", mbid="x", canciones=[{"t": t} for t in ("The Darkest Day", "Like The Phoenix I Will Rise", "Wildfire", "Blasphemous Paradise", "In The Name Of Love")])
    suelto = d("suelto", "Like the Phoenix, I Will Rise")
    assert canciones_sueltas([album, suelto], cfg) == {"suelto"}
    # confirmado por alguien, de otra época o de otro artista: se queda
    for cambio in ({"mbid": "y"}, {"resenas": [{"nota": 8}]}, {"pistas": 9}, {"fuentes": [{"id": "a"}, {"id": "b"}]}, {"fecha": "2026-02-28"}, {"artista": "Otro"}):
        assert canciones_sueltas([album, {**suelto, **cambio}], cfg) == set(), cambio


def test_el_artista_mal_escrito_en_una_fuente_no_hace_otro_disco():
    """N9.656: 20 discos salían dos veces el 24-dic porque una revista escribió mal el nombre."""
    bueno = disco("b", "Hooveriii", "Manhunter", "2025-05-16", mbid="m1", fuentes=2)
    for mal in (disco("x", "Hoverii", "Manhunter", "2025-05-20"), disco("x", "HOOVER III", "Manhunter", "2025-05-16")):
        r, n = unir_duplicados([bueno, mal])
        assert [d["artista"] for d in r] == ["Hooveriii"] and n == 1
    largo = disco("l", "Eximperituserqethhzebib", "Meritoriousness of Equanimity", "2026-01-30", mbid="m2")
    assert len(unir_duplicados([largo, disco("c", "Eximperitus", "Meritoriousness of Equanimity", "2026-01-30")])[0]) == 1
    # no se unen: otra semana, otro nombre, dos fichas de MusicBrainz, dos volúmenes
    for otro in (disco("x", "Hoverii", "Manhunter", "2025-07-16"), disco("x", "Harriet", "Manhunter", "2025-05-16"), disco("x", "Hoverii", "Manhunter", "2025-05-16", mbid="m9"),
                 disco("x", "Hoverii", "Manhunter 2", "2025-05-16")):
        assert len(unir_duplicados([bueno, otro])[0]) == 2, otro


def test_si_de_uno_solo_se_sabe_el_ano_el_titulo_identico_basta():
    """25-dic: «Progressives Rock Vol. I» (MusicBrainz: 2026) y «Progressives Rock, Vol. 1» (Deezer: 25-sep) salían como dos discos."""
    def dos(titulo, fecha, exacta=False):
        return unir_duplicados([{**disco("a", "Chris Murphy", "Progressives Rock Vol. I", fecha), "fecha_exacta": exacta, "fecha_origen": "musicbrainz", "mbid": "m1"},
                                disco("b", "Chris Murphy", titulo, "2026-09-25")])[1]
    assert dos("Progressives Rock, Vol. 1", "2026-01-01") == 1
    assert dos("Progressives Rock, Vol. 2", "2026-01-01") == dos("Progressives Rock, Vol. 1", "2025-01-01") == dos("Progressives Rock, Vol. 1", "2026-01-01", True) == 0


def test_un_disco_del_que_una_lista_solo_da_el_ano_se_une_al_que_ya_estaba():
    """N9.665: 1 de enero «por una lista» no es una fecha con la que comparar, y manda la otra."""
    a = {"id": "a", "artista": "Robert Plant", "titulo": "Saving Grace", "fecha": "2025-01-01", "fecha_exacta": False, "fecha_origen": "lista", "fuentes": [{"id": "l", "rol": "lista_anual"}]}
    b = {"id": "b", "artista": "Robert Plant", "titulo": "Saving Grace", "fecha": "2025-09-26", "fecha_exacta": False, "fecha_origen": "reseña", "fuentes": [{"id": "r", "rol": "resena"}]}
    (d,), n = unir_duplicados([a, b])
    assert (n, d["fecha"], d["fecha_exacta"], d["fecha_origen"]) == (1, "2025-09-26", False, "reseña")


def test_una_lista_que_escribe_titulo_y_artista_al_reves_no_crea_otro_disco():
    from scraper.consolidar import unir_duplicados
    bueno = {"artista": "Imperial Triumphant", "titulo": "Goldstar", "fecha": "2025-03-21", "mbid": "m1", "fuentes": [{"id": "wikipedia", "rol": "calendario"}]}
    lista = {"artista": "Goldstar", "titulo": "Imperial Triumphant", "fecha": "2025-03-13", "fuentes": [{"id": "yearendlists", "rol": "lista_anual"}]}
    for orden in ([bueno, lista], [lista, bueno]):
        salida, n = unir_duplicados([dict(d) for d in orden])
        assert n == 1 and [(d["artista"], d["titulo"], len(d["fuentes"])) for d in salida] == [("Imperial Triumphant", "Goldstar", 2)]
    otro = {**lista, "fuentes": [{"id": "klof", "rol": "resena"}]}          # si lo trae alguien más, puede ser otro disco de verdad
    assert len(unir_duplicados([dict(bueno), otro])[0]) == 2
    homonimo = {**lista, "artista": "Goldstar", "titulo": "Goldstar"}
    assert len(unir_duplicados([homonimo])[0]) == 1


def test_otra_version_de_un_disco_no_es_una_novedad():
    """N9.674 (mensajes 610 y 614): decide si existe el original, no una lista de discos. Fuera la edición, el mismo sin voz y las sesiones de radio; dentro lo que MusicBrainz
    tiene como disco propio sin otro del que venga, lo que trae una revista o una lista del año, y los títulos que solo llevan esa palabra en el nombre."""
    from scraper.consolidar import versiones
    disco = lambda t, mbid="propio", rol="listado", fecha="2026-05-01": {"artista": "X", "titulo": t, "mbid": mbid, "mbid_artistas": ["a"], "fecha": fecha, "fuentes": [{"id": "x", "rol": rol}]}
    artistas = {"a": {"discografia": [{"t": "Cabin Fever", "a": "2012", "rg": "r1"}, {"t": "Woe", "a": "2022", "rg": "r2"}, {"t": "Dreamer+", "a": "2026", "rg": "r3"},
                                      {"t": "Infinity Rave (Definitive Edition)", "a": "2026", "rg": "propio"}, {"t": "Mañana", "a": "2027", "rg": "r4"}]}}
    fuera = [disco("Cabin Fever Deluxe (Dark Horse Edition)", None), disco("Woe (Instrumental Version)"), disco("Dreamer+ Deluxe"), disco("Modern Pain (Dark Horse Edition)", None),
             disco("Audiotree Live"), disco("Guitar (Live On KEXP)"), disco("The Dark – The Instrumentals")]
    dentro = [disco("The Dark"), disco("Infinity Rave (Definitive Edition)"), disco("Deluxe Company", None), disco("Instrumental Exorcism"), disco("Mañana (Deluxe)"),
              disco("Woe (Instrumental)", rol="resena"), disco("Woe (Deluxe Edition)", rol="lista_anual"), disco("Woe (Live)"), disco("Woe II")]
    todos = fuera + dentro
    motivos = versiones(todos, REGLAS, artistas)
    assert sorted(motivos) == list(range(len(fuera))), {todos[i]["titulo"]: m for i, m in motivos.items()}
    assert motivos[1] == "otra versión de «Woe (2022)»" and motivos[6] == "otra versión de «The Dark»"
    assert versiones(todos, {}, artistas) == {} and set(versiones(fuera, REGLAS, {})) == {0, 3, 4, 5}      # sin discografía no se adivina


def test_al_publicar_se_quitan_las_otras_versiones(monkeypatch):
    from scraper import consolidar
    from scraper.config import cargar_config
    monkeypatch.setattr(consolidar, "leer_artistas", lambda config: {"a": {"discografia": [{"t": "Woe", "a": "2022", "rg": "r2"}]}})
    d = lambda i, t: {"id": i, "artista": "X", "titulo": t, "mbid": i, "mbid_artistas": ["a"], "fecha": "2026-05-01", "fuentes": [{"id": "x", "rol": "listado"}]}
    si, no = consolidar.publicables([d("1", "Woe (Instrumental)"), d("2", "The Sleeping City")], cargar_config())
    assert [x["id"] for x in si] == ["2"] and [x["id"] for x in no] == ["1"]


def test_el_mismo_album_de_deezer_es_el_mismo_disco():
    """N9.677 (26-dic): 27 parejas de la web compartían álbum de Deezer; unas eran el mismo disco dos veces y otras dos volúmenes con el enlace cruzado."""
    from scraper.consolidar import unir_duplicados
    def pareja(a, b, n1="7", n2="7"):
        return [{"id": str(i), "artista": x[0], "titulo": x[1], "fecha": x[2], "mbid": x[3], "fuentes": [{"id": f"f{i}"}], "enlaces": {"deezer": f"https://www.deezer.com/album/{n}"}}
                for i, (x, n) in enumerate(((a, n1), (b, n2)))]
    mismo = [(("Lone Assembly", "Knots & Chains", "2026-02-24", "m1"), ("Lone Assembly", "Knots 8 Chains", "2025-12-01", None)),
             (("NMB", "L.I.F.T.", "2026-02-27", "m1"), ("Neal Morse Band", "L.I.F.T.", "2026-02-27", None)),
             (("Carrellee", "Carrellee", "2025-05-02", "m1"), ("Carellee", "Carrellee", "2025-05-02", "m2")),
             (("Glen Hansard", "Don’t Settle (Vol. 1 - Transmissions East)", "2026-04-24", "m1"), ("Glen Hansard", "Don't Settle – Transmissions East", "2026-04-24", None)),
             (("Bob Catley", "Whispers & Tales", "2026-09-18", "m1"), ("Bob Catley", "Tales & Whispers (Acoustic)", "2026-09-18", None))]
    distinto = [(("Legacy Pilots", "Camera Obscura Volume I", "2026-09-06", None), ("Legacy Pilots", "Camera Obscura Volume II", "2026-09-06", None)),
                (("Waldgeflüster", "Knochengesänge II", "2025-11-07", "m1"), ("Waldgeflüster", "Knochengesänge", "2025-11-07", "m2")),
                (("Amble", "Live from Dublin II", "2026-02-27", "m1"), ("Amble", "Live from Dublin", "2025-07-04", None)),
                (("Ana Gil", "Blue Rooms", "2025-02-07", "m1"), ("Ana Gil", "Blue Rooms Remixes", "2026-02-07", None))]
    for a, b in mismo:
        assert len(unir_duplicados(pareja(a, b))[0]) == 1, a
    for a, b in distinto:
        assert len(unir_duplicados(pareja(a, b))[0]) == 2, a
    assert len(unir_duplicados(pareja(*mismo[0], n2="8"))[0]) == 2


def test_dos_fuentes_de_acuerdo_ganan_la_fecha_a_musicbrainz():
    """N9.678 (26-dic): 93 de 3.502 discos llevaban la fecha de MusicBrainz aunque dos o más fuentes coincidieran en otra."""
    import datetime as dt

    from scraper.consolidar import fecha_por_fuentes
    copia = {"radar_musicbrainz": "musicbrainz", "radar_listenbrainz": "musicbrainz"}
    def queda(salidas, origen="musicbrainz", exacta=True, fecha="2026-02-24"):
        d = {"fecha": fecha, "fecha_exacta": exacta, "fecha_origen": origen, "estado": "publicado", "fuentes": [{"id": i, "salida": s} if s else {"id": i} for i, s in salidas.items()]}
        r = fecha_por_fuentes(d, copia, dt.date(2026, 3, 1))
        return r["fecha"], r["fecha_origen"], r["estado"]
    igual = ("2026-02-24", "musicbrainz", "publicado")
    assert queda({"pauseandplay": "2026-02-27", "wikipedia": "2026-02-27", "radar_musicbrainz": "2026-02-24"}) == ("2026-02-27", "fuente", "publicado")
    assert queda({"loudwire": "2026-04-10", "wikipedia": "2026-04-10"}) == ("2026-04-10", "fuente", "proximamente")
    assert queda({"loudwire": "2026-02-27"}) == igual                                                                  # una sola no basta
    assert queda({"loudwire": "2026-02-27", "wikipedia": "2026-03-06"}) == igual                                        # no se ponen de acuerdo
    assert queda({"loudwire": "2026-02-27", "wikipedia": "2026-02-27", "radar_deezer": "2026-02-24"}) == igual          # empate: se queda la que está
    assert queda({"radar_musicbrainz": "2026-02-27", "radar_listenbrainz": "2026-02-27"}) == igual                      # las dos copian a MusicBrainz
    assert queda({"loudwire": None, "wikipedia": None}) == igual
    assert queda({"a": "2026-02-20", "b": "2026-02-20"}, "reseña", False) == ("2026-02-20", "fuente", "publicado")


def test_cada_fuente_guarda_el_dia_de_salida_que_dice():
    import datetime as dt

    from scraper.fusion import sumar
    from scraper.lectores import Item
    from scraper.recogida.disco import _anadir_fuente
    por_id = {i: {"id": i, "nombre": i, "rol": r} for i, r in (("loudwire", "listado"), ("dprp", "resena"))}
    d = {"titulo": "T", "artista": "A", "fuentes": [], "resenas": [], "etiquetas_originales": []}
    _anadir_fuente(d, Item(fuente="loudwire", artista="A", titulo="T", fecha=dt.date(2026, 2, 27), fecha_tipo="lanzamiento"), por_id)
    _anadir_fuente(d, Item(fuente="dprp", artista="A", titulo="T", fecha=dt.date(2026, 3, 9), fecha_tipo="publicacion"), por_id)
    assert [(x.get("salida"), x["fecha"]) for x in d["fuentes"]] == [("2026-02-27", None), (None, "2026-03-09")]
    base = {"fecha": "2026-02-24", "fecha_exacta": True, "fecha_origen": "musicbrainz", "resenas": []}
    nuevo = sumar({**base, "fuentes": [{"id": "loudwire"}]}, {**base, "fuentes": [{"id": "loudwire", "salida": "2026-02-27"}]}, dt.date(2026, 3, 1))
    assert nuevo["fuentes"] == [{"id": "loudwire", "salida": "2026-02-27"}]


def test_al_unir_dos_fichas_queda_el_titulo_del_disco_y_no_el_de_la_edicion():
    for orden in (1, -1):
        r, n = unir_duplicados([disco("a", "Noemi Aurora", "Kintsugi (Disaster Version)", fuentes=2), disco("b", "Noemi Aurora", "Kintsugi")][::orden])
        assert n == 1 and r[0]["titulo"] == "Kintsugi" and motivo_no_nuevo(r[0], REGLAS) is None


def test_un_enlace_a_una_pagina_que_ya_no_existe_no_vuelve_con_el_disco_guardado(tmp_path):
    from scraper.consolidar import enlaces_muertos, quitar_enlaces_muertos
    (tmp_path / "b.json").write_text(json.dumps({"https://a.bandcamp.com/album/ido": {"_no_existe": "2026-12-28"}, "https://a.bandcamp.com/album/vivo": {"pistas": 3}, "https://a.bandcamp.com/album/vacio": {}}))
    (tmp_path / "e.json").write_text(json.dumps({"tidal:https://tidal.com/album/1": {"vivo": False, "hasta": "2027-01-01"}, "tidal:https://tidal.com/album/2": {"vivo": True, "hasta": "2027-01-01"}, "dz:tidal": {"_no": "x"}}))
    muertos = enlaces_muertos({"rutas": {"cache_bandcamp": str(tmp_path / "b.json"), "cache_etiquetas_extra": str(tmp_path / "e.json")}})
    assert muertos == {"https://a.bandcamp.com/album/ido", "https://tidal.com/album/1"} and enlaces_muertos({}) == set()
    hoy, guardado = disco("a", "Banda", "Disco", mbid="m1"), disco("b", "Banda", "Disco", mbid="m1")
    hoy["enlaces"], guardado["enlaces"] = {"musicbrainz": "mb"}, {"bandcamp": "https://a.bandcamp.com/album/ido", "tidal": "https://tidal.com/album/1", "qobuz": "q"}
    (d,), _ = unir_duplicados([hoy, guardado])
    assert "bandcamp" in d["enlaces"]                # al juntarlos vuelve: por eso se mira después
    assert quitar_enlaces_muertos([d, {"enlaces": None}], muertos) == 2 and d["enlaces"] == {"musicbrainz": "mb", "qobuz": "q"}


def test_la_pagina_de_bandcamp_de_otro_disco_se_quita_con_su_portada():
    """N9.668: «Amber Road» abría, y enseñaba, «A Quiet Place For Broken Satellites» (MusicBrainz les pone la misma página)."""
    from scraper.consolidar import quitar_bandcamp_ajeno
    d = lambda t, slug, foto="https://f4.bcbits.com/img/a1_10.jpg": {"artista": "A", "titulo": t, "portada": foto, "enlaces": {"bandcamp": f"https://a.bandcamp.com/album/{slug}"}}
    ajeno, suyo, caa = d("Amber Road", "a-quiet-place"), d("A Quiet Place", "a-quiet-place"), d("Otro", "a-quiet-place", "https://coverartarchive.org/x")
    assert quitar_bandcamp_ajeno([ajeno, suyo, caa]) == 2
    assert (ajeno["enlaces"], ajeno["portada"], caa["portada"]) == ({}, None, "https://coverartarchive.org/x") and suyo["enlaces"]["bandcamp"] and suyo["portada"]
    uno_y_dos, dos = d("Far Out Country I", "far-out-country-i-ii"), d("Far Out Country I & II", "far-out-country-i-ii")
    assert quitar_bandcamp_ajeno([uno_y_dos, dos]) == 1 and dos["enlaces"]["bandcamp"]
    assert quitar_bandcamp_ajeno([d("Uno", "x"), d("Dos", "x")]) == 0 and quitar_bandcamp_ajeno([d("Raro", "otro-nombre")]) == 0      # no se sabe de quién es: no se toca
