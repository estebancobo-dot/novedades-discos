"""11-dic (N0.26): los discos de géneros ajenos (K-pop, hip hop, EDM…) no entran por una sola etiqueta que cae en nuestros subgéneros."""
import collections

import yaml

from scraper.clasificar import Taxonomia, cargar_mapeo, clasificar_disco

TAX = Taxonomia(yaml.safe_load(open("data/taxonomia.yaml", encoding="utf-8")))
MAPEO = cargar_mapeo("data/mapeo_etiquetas.csv")


def _clas(tags, **extra):
    d = {"artista": "A", "titulo": "T", "etiquetas_originales": [], "etiquetas_musicbrainz_bandcamp": tags, **extra}
    return clasificar_disco(d, TAX, MAPEO, collections.Counter(), {})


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
