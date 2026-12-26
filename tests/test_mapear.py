"""N9.676: qué subgénero nuestro es una etiqueta que nadie ha contestado antes: el árbol de géneros de MusicBrainz y, si no, lo que diga su final. Sin red."""
import csv
import hashlib
import os
from copy import copy

import pytest
import yaml

from scraper import clasificar as C
from scraper import mapear
from scraper.clasificar import Taxonomia, clasificar_disco, tiene_palabra_de_genero
from scraper.config import RAIZ, cargar_yaml, ruta
from scraper.mapear import por_palabras, resolver, solo_contestadas

TAX = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
MINI = {"reglas": {"generos_ajenos": ["r&b"], "alias_amplios": {"noise": {"modo": "con_apoyo"}}}, "familias": {
    "metal": {"nombre": "Metal", "genericas": ["metal"], "grupos": {"g": {"black-metal": {}, "death-metal": {}, "melodeath": {"alias": ["melodic death metal"]}}}},
    "country": {"nombre": "Country", "genericas": ["country"], "grupos": {"g": {"americana": {"alias": ["shared"]}, "outlaw": {"alias": ["shared", "noise", "soul"]}}}}}}


@pytest.fixture
def arbol(monkeypatch):
    def pon(**padres):
        t = {k.replace("_", " "): frozenset(x.replace("_", " ") for x in v) for k, v in padres.items()}
        monkeypatch.setattr(mapear, "arbol_musicbrainz", lambda: t)
        monkeypatch.setattr(C, "arbol_musicbrainz", lambda: t)
        mapear._sin_espacios.cache_clear()
    yield pon
    mapear._sin_espacios.cache_clear()


def _r(e, tax=None):
    f = resolver(e, tax or Taxonomia(MINI))
    return f["subgenero"], f["tipo"], f["familia"]


def test_sube_por_el_arbol_hasta_el_primero_que_conocemos(arbol):
    arbol(nordicana=["roots"], roots=["folk"], folk=["americana"], americana=["death metal"], war_metal=["black metal", "death metal"], black_metal=["metal"],
          death_metal=["metal"], metal=[], power_metal=["metal"], drill=["hip hop"], hip_hop=[], uno=["dos"], dos=["uno"])
    assert _r("Nordicana") == ("americana", "subgenero", "")                       # para en el más cercano: no sigue hasta death metal
    assert _r("war metal") == ("black-metal|death-metal", "subgenero", "")         # es un tipo de los dos
    assert _r("power metal") == ("ninguno", "generica", "metal")                   # sabemos el género grande y no el subgénero
    assert _r("drill") == ("ninguno", "ajeno", "") and _r("uno") == ("ninguno", "ajeno", "")      # fuera de la lista; y un ciclo no lo cuelga
    assert resolver("nordicana", Taxonomia(MINI))["nota"] == "MusicBrainz: nordicana → roots → folk → americana"
    assert resolver("drill", Taxonomia(MINI))["nota"] == "género fuera de la taxonomía (MusicBrainz: drill → hip hop)"


def test_por_el_r_and_b_no_se_sube(arbol):
    """Decidido el 26-dic: el R&B solo es blues si el disco dice más de blues. «new jack swing» es un tipo de R&B."""
    arbol(new_jack_swing=["r and b"], r_and_b=["soul"], soul=[], neo_soul=["soul"])
    assert _r("new jack swing")[1] == "ajeno" and _r("neo soul")[0] == "outlaw"


def test_si_no_es_un_genero_de_musicbrainz_manda_el_final(arbol):
    arbol(metal=[])
    t = Taxonomia(MINI)
    assert por_palabras("Swedish melodic death metal", t) == "melodeath"           # y no «death metal»
    assert por_palabras("americana and black metal", t) == "black-metal"
    assert por_palabras("black metal fanzine", t) is None and por_palabras("", t) is None
    assert por_palabras("cosmic shared", t) is None and por_palabras("The Big Noise", t) is None      # de dos a la vez; y demasiado amplia
    assert por_palabras("Swedish metal", t) is None                                # género grande, no subgénero
    assert por_palabras("one two three four black metal", t) == "black-metal" and por_palabras("one two three four five black metal", t) is None      # un título, no un género
    assert _r("Swedish black metal") == ("black-metal", "subgenero", "") and _r("algo core") == ("ninguno", "ninguno", "")


@pytest.mark.parametrize("etiqueta,sub", [("barber beats", "synthwave"), ("Finnish Death Metal", "death-metal"), ("The Noise Cartel", "ninguno"), ("Heavy Psych Sounds", "ninguno"), ("concerto", "ninguno")])
def test_con_nuestra_taxonomia(etiqueta, sub):
    assert resolver(etiqueta, TAX)["subgenero"] == sub


def test_si_musicbrainz_la_cuelga_de_otros_no_manda_el_final(arbol):
    """26-dic: «afro-beat» acababa en garage-rock por «beat», y «UK garage» y «happy hardcore» en garage-rock y hardcore punk. Si no la cuelga de ninguno, sí manda el nombre."""
    arbol(uk_death_metal=["techno"], techno=[], proto_death_metal=[], blackmetal_wave=["black metal"], swedish_death_metal=["black metal"], r_and_b=["soul"])
    t = Taxonomia({**MINI, "familias": {**MINI["familias"], "blues": {"nombre": "Blues", "genericas": ["blues"], "grupos": {"g": {"soul-blues": {"alias": ["r&b"]}}}}}})
    assert _r("UK death metal") == ("ninguno", "ajeno", "") and _r("uk deathmetal") == ("ninguno", "ajeno", "")        # escrita junta es la misma
    assert _r("proto death metal")[0] == "death-metal" and _r("black metalwave")[0] == "black-metal"
    assert _r("swedish death metal")[0] == "black-metal|death-metal"                 # lo dicen los dos y no es lo mismo: valen los dos
    arbol(crescent_city_r_and_b=["r and b"], r_and_b=["soul"])
    assert _r("Crescent City R&B", t)[0] == "soul-blues"                             # cuenta como «R&B»


@pytest.mark.parametrize("etiqueta,sub", [("afro-beat", "ninguno"), ("UK garage", "ninguno"), ("happy hardcore", "ninguno"), ("shoe gaze", "shoegaze"), ("New Orleans R&B", "soul-blues"),
                                          ("post-britpop", "alternative-rock|pop-rock")])
def test_con_el_arbol_de_verdad(etiqueta, sub):
    assert resolver(etiqueta, TAX)["subgenero"] == sub


def test_lo_que_se_llama_metal_no_acaba_en_punk():
    """N9.422: lo que se llama «… metal», «… blues» o «… country» acaba en su género grande. Con Wikidata, «horror metal» y «jazz metal» caían en punk. Los pocos que no, lo dice
    MusicBrainz («talking blues» es folk) o nuestra lista («glam metal»)."""
    arbol, fuera = C.arbol_musicbrainz(), []
    assert "" not in arbol and not any("" in p for p in arbol.values())           # un nombre en otro alfabeto se queda sin letras
    suyos = [g for g in arbol if g.split()[-1] in ("metal", "blues", "country")]
    for g in suyos:
        f = resolver(g, TAX)
        fams = {TAX.sub[s]["familia"] for s in f["subgenero"].split("|") if s in TAX.sub} | {f["familia"]} - {""}
        if TAX.genericas[g.split()[-1]] not in fams:
            fuera.append(g)
    assert len(suyos) > 100 and len(fuera) <= 8, fuera
    assert not any("punk" in resolver(e, TAX)["subgenero"] for e in ("horror metal", "jazz metal"))


def test_precision_frente_a_lo_que_contesto_claude():
    p = os.path.join(RAIZ, "data/mapeo_etiquetas.csv")
    if not os.path.exists(p):
        pytest.skip("el mapeo vive en la rama datos")
    ref = [r for r in csv.DictReader(open(p, encoding="utf-8")) if r["origen"] == "llm" and r["subgenero"] not in ("pendiente", "", "ninguno")]
    if len(ref) < 200:
        pytest.skip("referencia pequeña")
    resp = [(set(s.split("|")), set(r["subgenero"].split("|"))) for r in ref for s in [resolver(r["etiqueta"], TAX)["subgenero"]] if s != "ninguno"]
    acierto = sum(1 for a, b in resp if a & b) / len(resp)
    assert acierto >= 0.85, f"precisión {acierto:.0%}"
    assert len(resp) / len(ref) >= 0.4, "responde a menos del 40 %"


def test_se_resuelve_al_leer_el_disco_y_da_igual_el_orden():
    """Una pasada basta: el disco que trae la etiqueta por primera vez ya la usa. De una lista se resuelven las partes, no la lista entera: si no, el segundo disco salía distinto."""
    d = lambda i, *e: {"artista": f"A{i}", "titulo": "T", "etiquetas_originales": list(e)}
    a, b, m = d(1, "Finnish Death Metal, barber beats"), d(2, "finnish death metal"), {}
    primero = [clasificar_disco(x, TAX, m)["subgeneros"] for x in (a, b, a)]
    assert set(primero[0]) == {"death-metal", "synthwave"} and primero[1] == ["death-metal"] and primero[2] == primero[0]
    assert set(m) == {"finnish death metal", "barber beats"} and m["barber beats"]["ejemplo"] == "A1 – T"
    clasificar_disco(d(3, "Faceless Burial", "Album Reviews", "x" * 200 + " metal"), TAX, m)
    assert len(m) == 2                                                             # ni nombres, ni secciones, ni párrafos


def test_solo_se_guarda_lo_que_contesto_alguien():
    """Lo calculado se rehace en cada pasada; de Wikidata, solo cuando dio algo."""
    f = lambda o, s="ninguno", t="": {"origen": o, "subgenero": s, "tipo": t}
    m = {"a": f("llm"), "b": f("correccion", "punk"), "c": f("taxonomia", "punk"), "d": f("wikidata", "punk", "subgenero"), "e": f("wikidata", t="generica"),
         "f": f("wikidata", t="entidad"), "g": f("palabras", "punk"), "h": f("musicbrainz", "punk"), "i": f("regla"), "j": f("", "pendiente"), "k": f("llm", "pendiente")}
    assert set(solo_contestadas(m)) == set("abcde")


def test_que_es_una_palabra_de_genero():
    """Lo dicen los géneros de MusicBrainz, nuestros alias y las raíces; no una lista de palabras a mano. «Post-black metal» (151 discos) se callaba por «post»."""
    for e in ("countrypolitan", "cowpunk", "Barber Beats", "klezmer", "post-black metal", "post-industrial", "jazzwave", "Finnish Death Metal", "noisegaze", "#acousticblues", "zydeco", "Blackened Crust", "deathcore"):
        assert tiene_palabra_de_genero(e, TAX), e
    for e in ("Faceless Burial", "Black Royal", "The Cold Steel", "Metal Blade Records", "Hard Rock Reviews", "Folk Music News", "vinyl", "2026", "female vocalists", "", "Bart Billekens",
              "Alvin Youngblood Hart", "Abbey Road", "Ain't Wasting Time"):
        assert not tiene_palabra_de_genero(e, TAX), e
    t = copy(TAX)
    t.generos_extra = {"faceless"}                                                 # un género nuevo de la copia mensual cuenta sin tocar el fichero
    assert tiene_palabra_de_genero("Faceless Burial", t)


# N9.103-4.8: la lista de propuestas sale de los géneros que no llegan a ninguno nuestro y no toca la taxonomía
MAPEO = {
    "nordic folk": {"etiqueta": "Nordic Folk", "subgenero": "ninguno", "veces": "7", "ejemplo": "A - B",
                    "nota": "automático: género fuera de la taxonomía (Wikidata Q123: nordic folk → folk music → music genre)"},
    "dream x": {"etiqueta": "dream x", "subgenero": "ninguno", "veces": "20", "nota": "género fuera de la taxonomía (MusicBrainz: dream x → genre)"},
    "madrid": {"etiqueta": "Madrid", "subgenero": "ninguno", "veces": "50", "nota": "automático: en Wikidata no es un género musical (lugar, persona, sello, tema…)"},
    "country music": {"etiqueta": "Country Music", "subgenero": "ninguno", "veces": "81", "tipo": "generica", "familia": "country",       # ya da la familia: no falta
                      "nota": "automático: género fuera de la taxonomía (Wikidata Q83440: country music → music genre)"},
    "punk": {"etiqueta": "punk", "subgenero": "punk", "veces": "99", "nota": "x"},
}


def test_propuestas_ordenadas_por_discos_y_sin_lo_que_no_es_genero():
    r = mapear.propuestas_subgenero(MAPEO)
    assert [x["etiqueta"] for x in r] == ["dream x", "Nordic Folk"]
    assert r[1]["cadena"] == ["nordic folk", "folk music", "music genre"] and r[1]["discos"] == 7
    assert [x["etiqueta"] for x in mapear.propuestas_subgenero(MAPEO, minimo=10)] == ["dream x"]


def test_escribir_propuestas_no_toca_la_taxonomia(tmp_path):
    antes = hashlib.sha256(open(ruta("data/taxonomia.yaml"), "rb").read()).hexdigest()
    d = tmp_path / "p.yaml"
    assert mapear.escribir_propuestas(MAPEO, str(d)) == 2
    y = yaml.safe_load(d.read_text(encoding="utf-8"))
    assert y["total"] == 2 and y["propuestas"][0]["discos"] == 20
    assert hashlib.sha256(open(ruta("data/taxonomia.yaml"), "rb").read()).hexdigest() == antes
