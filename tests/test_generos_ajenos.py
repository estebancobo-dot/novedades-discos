"""11-dic (N0.26): los discos de géneros ajenos (K-pop, hip hop, EDM…) no entran por una sola etiqueta que cae en nuestros subgéneros."""

import yaml

from scraper.clasificar import Taxonomia, cargar_mapeo, clasificar_disco

TAX = Taxonomia(yaml.safe_load(open("data/taxonomia.yaml", encoding="utf-8")))
MAPEO = cargar_mapeo("data/mapeo_etiquetas.csv")


def _clas(tags, **extra):
    d = {"artista": "A", "titulo": "T", "etiquetas_originales": [], "etiquetas_musicbrainz_bandcamp": tags, **extra}
    return clasificar_disco(d, TAX, MAPEO)


def test_kpop_con_electropop_no_es_synth_pop():
    r = _clas(["k-pop", "electropop", "pop rap", "trap", "trap edm", "boy group"])
    assert r["subgeneros"] == []


def test_synth_pop_con_algo_de_baile_sigue_dentro():
    r = _clas(["synth-pop", "electropop", "new wave", "dance-pop"])
    assert "synth-pop" in r["subgeneros"]


def test_un_disco_de_blues_con_una_etiqueta_de_rap_sigue_siendo_blues():
    r = _clas(["blues rock", "blues", "electric blues", "rap"])
    assert "blues-rock" in r["subgeneros"]


def _familias(tags, **extra):
    r = _clas(tags, **extra)
    return {TAX.sub[s]["familia"] for s in r["subgeneros"]}, r["motivo_sin_subgenero"]


def test_un_disco_de_otra_cosa_no_recibe_un_genero_nuestro_por_una_palabra_suelta():
    """N9.676: jazz, R&B, hip hop… los dice MusicBrainz, no una lista escrita a mano. Salían en Blues, Rock y Heavy metal."""
    for tags in (["pop", "r&b", "contemporary r&b"], ["jazz", "avant-garde jazz", "free improvisation", "experimental rock"],
                 ["gangsta rap", "conscious hip hop", "drumless hip hop", "east coast hip hop", "hard rock"], ["R&B"]):
        fam, motivo = _familias(tags)
        assert not fam and motivo in ("de_otro_genero", "ajenos"), tags


def test_un_tipo_de_algo_nuestro_es_nuestro_y_lo_general_no_cuenta_en_contra():
    assert _familias(["barber beats", "slushwave", "vaporwave"])[0] == {"synthdark"}           # hijos del vaporwave en el árbol de MusicBrainz
    assert _familias(["synth-pop", "pop"], etiquetas_extra=[{"etiqueta": "pop", "origen": o} for o in ("deezer", "discogs", "wikidata")])[0] == {"synthdark"}      # «pop» es «synth-pop» dicho en general


def test_el_nombre_del_artista_o_del_disco_no_cuenta_en_contra():
    assert _familias(["jazz", "death metal"], artista="Jazz")[0] == {"metal"}


def test_un_genero_grande_con_pocas_menciones_sobra_pero_el_principal_se_queda():
    assert _familias(["indie rock", "indie pop", "dream pop", "alternative", "outlaw country"])[0] == {"indiepop"}
    assert _familias(["punk", "rock", "rock music"], etiquetas_extra=[{"etiqueta": "rock", "origen": o} for o in ("deezer", "discogs", "wikidata")])[0] == {"punkgarage"}


def test_un_disco_de_otra_cosa_entra_igual_pero_sin_genero():
    from scraper.clasificar import aplicar
    r = _clas(["R&B"])
    d = {"fuentes": [{"id": "revista"}], "requiere_subgenero": True, "resenas": []}
    assert aplicar(d, r, {"revista": {"familia": "metal"}}, TAX, "si_no_hay_subgeneros_claros", 2) == (set(), None)


def _en_la_web(requiere=False, extra=(), **k):
    from scraper.clasificar import aplicar
    d = {"artista": "A", "titulo": "T", "fuentes": [{"id": "revista"}], "requiere_subgenero": requiere, "resenas": [], "etiquetas_originales": [],
         "etiquetas_extra": [{"etiqueta": e, "origen": o} for e, o in extra], **k}
    r = clasificar_disco(d, TAX, MAPEO)
    return *aplicar(d, r, {"revista": {"familia": "country"}}, TAX, "si_no_hay_subgeneros_claros", 2), r["motivo_sin_subgenero"], {e["via"] for e in r["evidencia"]}


def test_la_revista_no_pone_su_genero_a_un_disco_que_dos_fuentes_dicen_que_es_de_otra_musica():
    """N9.676: 46 discos; Vince Staples, Jill Scott, Thundercat y Don Cherry salían en Country porque los reseñan Glide o KLOF."""
    hip_hop = [("Hip Hop", "discogs"), ("Rap", "deezer")]
    assert _en_la_web(extra=hip_hop) == (set(), None, "de_otro_genero", {"ajeno"})                       # sigue en la web, sin género y con su porqué
    assert _en_la_web(extra=[*hip_hop, ("R&B", "wikidata")])[:3] == (set(), None, "de_otro_genero")      # también por el camino de los géneros ajenos
    assert _en_la_web(extra=[("Electro", "deezer"), ("Dance", "deezer")])[0] == {"country"}              # una sola fuente no basta: Deezer llama «Electro» al synth-pop
    assert _en_la_web()[0] == {"country"} and _en_la_web(extra=[("Pop", "deezer"), ("Pop", "theaudiodb")])[0] == {"country"}
    assert _en_la_web(requiere=True, extra=hip_hop)[1]                                                   # de una fuente mixta sigue sin entrar


def test_un_disco_de_otra_musica_no_guarda_un_genero_general_suelto():
    """N9.676: la medida contra Wikipedia contaba como inventados 8 discos que la web enseña sin género (Celeste, soul, con un «Metal» suelto)."""
    r = _clas(["soul", "r&b", "neo soul", "contemporary r&b"], etiquetas_extra=[{"etiqueta": e, "origen": "theaudiodb"} for e in ("Metal", "Black Metal")])
    assert r["subgeneros"] == [] and r["familias_genericas"] == []


def test_la_seccion_de_la_revista_vale_si_nada_mas_dice_el_genero():
    """N9.679: 100%WET, Emma Tricca o The Family Men se descartaban por no saberse su género, y Louder Than War los pone en «Shoegaze News», «Folk Reviews», «Industrial Music Reviews»."""
    r = lambda *e, **k: clasificar_disco({"artista": "A", "titulo": "T", "etiquetas_originales": list(e), **k}, TAX, MAPEO)
    assert r("Album Reviews", "Psych Rock News", "Shoegaze News")["subgeneros"] == ["psychedelic-rock", "shoegaze"]
    assert r("ALBUM REVIEWS", "Folk Music News")["subgeneros"] == ["contemporary-folk"]
    assert r("Album Reviews", "Punk Reviews", etiquetas_musicbrainz_bandcamp=["shoegaze"])["subgeneros"] == ["shoegaze"]      # si algo más lo dice, no se mezcla
    assert r("Punk Reviews", etiquetas_musicbrainz_bandcamp=["k-pop", "hip hop"])["subgeneros"] == []                         # y si dice que es de otra música, tampoco
    assert r("Album Reviews", "Music News", "Reviews", "Metal Blade Records")["subgeneros"] == []                             # secciones sin género y sellos
