"""N9.102-2.1/2.2/2.3/2.5: genéricas en el mapeo, columnas tipo y confianza, evidencia por disco y política en data/clasificacion.yaml."""
import copy
import csv
import json
import os
from collections import Counter

import pytest

from scraper.clasificar import (Taxonomia, cargar_mapeo, cargar_politica, clasificar_disco, guardar_mapeo, version_reglas)
from scraper.config import RAIZ, cargar_yaml
from scraper.mapear import completar_mapeo, generica_de, reabrir_baja_confianza, tipo_de

TAXD = cargar_yaml("data/taxonomia.yaml")
POL = cargar_politica()


def tax(**reglas):
    pol = copy.deepcopy(POL)
    pol["reglas"].update(reglas)
    return Taxonomia(TAXD, pol)


def disco(**k):
    base = {"artista": "Zzz Nadie", "titulo": "T", "etiquetas_originales": [], "etiquetas_musicbrainz_bandcamp": [],
            "etiquetas_extra": [], "descripciones": []}
    base.update(k)
    return base


# ---------------------------------------------------------------- 2.3: la evidencia no cambia la decisión
def test_mismos_subgeneros_que_antes_sobre_una_muestra():
    """300 discos reales (250 con subgénero, 50 sin): lo que clasificó el código ANTERIOR (subgéneros, familias genéricas y
    «suman») sigue saliendo igual; la evidencia solo se añade. Fixture: tests/fixtures/muestra_clasificacion.json."""
    with open(os.path.join(RAIZ, "tests/fixtures/muestra_clasificacion.json"), encoding="utf-8") as f:
        datos = json.load(f)
    mapeo = {f_["etiqueta"].lower(): {**f_, "tipo": "", "familia": "", "confianza": ""} for f_ in datos["mapeo"]}
    from scraper.util import normalizar
    mapeo = {normalizar(v["etiqueta"]): v for v in mapeo.values()}
    t = Taxonomia(TAXD)
    for d in datos["discos"]:
        t.ignorar = {normalizar(str(x)) for x in TAXD.get("ignorar", [])} | {normalizar(d["artista"])}
        r = clasificar_disco(d, t, mapeo, Counter(), {})
        antes = d["antes"]
        assert (r["subgeneros"], r["familias_genericas"], r["familias_suman"]) == \
            (antes["subgeneros"], antes["familias_genericas"], antes["familias_suman"]), f"{d['artista']} – {d['titulo']}"
        # el rastro explica la decisión
        usadas = {e["subgenero"] for e in r["evidencia"] if e["usada"] and e["subgenero"]}
        assert set(r["subgeneros"]) <= usadas or not r["evidencia"] or len(r["evidencia"]) >= 12      # recortado: nunca sin rastro
        if r["subgeneros"]:
            assert r["motivo_sin_subgenero"] is None
        else:
            assert r["motivo_sin_subgenero"] in POL["motivos_sin_subgenero"]
        for e in r["evidencia"]:
            assert {"fuente", "etiqueta", "peso", "subgenero", "via", "usada"} <= set(e)


def test_evidencia_guarda_fuente_etiqueta_peso_y_subgenero():
    d = disco(etiquetas_originales=["Americana"], etiquetas_extra=[{"etiqueta": "outlaw country", "origen": "deezer"}])
    r = clasificar_disco(d, tax(), {}, Counter(), {})
    assert r["subgeneros"] == ["americana", "outlaw-country"][:len(r["subgeneros"])] or set(r["subgeneros"]) == {"americana", "outlaw-country"}
    por_sub = {e["subgenero"]: e for e in r["evidencia"]}
    assert por_sub["americana"] == {"fuente": "fuente", "etiqueta": "Americana", "peso": POL["reglas"]["pesos_origen"]["fuente"],
                                    "subgenero": "americana", "via": "alias", "usada": True}
    assert por_sub["outlaw-country"]["fuente"] == "deezer" and por_sub["outlaw-country"]["peso"] == POL["reglas"]["pesos_origen"]["deezer"]


@pytest.mark.parametrize("d,motivo", [
    (disco(), "sin_etiquetas"),
    (disco(etiquetas_originales=["zzz qqq xxx"]), "sin_reconocer"),
    (disco(etiquetas_originales=["blues"]), "solo_genericas"),
    (disco(etiquetas_musicbrainz_bandcamp=["k-pop", "kpop", "hip hop"], etiquetas_originales=["outlaw country"]), "ajenos"),
])
def test_motivo_sin_subgenero(d, motivo):
    r = clasificar_disco(d, tax(), {}, Counter(), {})
    assert r["subgeneros"] == [] and r["motivo_sin_subgenero"] == motivo
    assert motivo in POL["motivos_sin_subgenero"]


# ---------------------------------------------------------------- 2.5: nada en el código, todo en la política
def test_cambiar_un_peso_cambia_el_resultado():
    d = disco(etiquetas_originales=["Americana"], etiquetas_extra=[{"etiqueta": "outlaw country", "origen": "lastfm"}])
    base = {"apoyo_minimo_relativo": 0.9}
    r1 = clasificar_disco(d, tax(**base), {}, Counter(), {})["subgeneros"]
    pesos = {**POL["reglas"]["pesos_origen"], "lastfm": 5}
    r2 = clasificar_disco(d, tax(**base, pesos_origen=pesos), {}, Counter(), {})["subgeneros"]
    assert r1 == ["americana"] and r2 == ["outlaw-country"]


def test_cambiar_un_umbral_cambia_el_resultado():
    d = disco(etiquetas_originales=["Americana"], etiquetas_extra=[{"etiqueta": "outlaw country", "origen": "lastfm"}])
    assert len(clasificar_disco(d, tax(apoyo_minimo_relativo=0), {}, Counter(), {})["subgeneros"]) == 2
    assert clasificar_disco(d, tax(apoyo_minimo_relativo=0.9), {}, Counter(), {})["subgeneros"] == ["americana"]
    assert len(clasificar_disco(d, tax(apoyo_minimo_relativo=0, max_subgeneros=1), {}, Counter(), {})["subgeneros"]) == 1


def test_el_umbral_de_generica_fuerte_es_configurable():
    d = disco(etiquetas_extra=[{"etiqueta": "country", "origen": "deezer"}], requiere_subgenero=True)
    assert clasificar_disco(d, tax(), {}, Counter(), {})["familias_suman"] == ["country"]
    assert clasificar_disco(d, tax(generica_fuerte_min_peso=9), {}, Counter(), {})["familias_suman"] == []


def test_la_politica_no_deja_claves_sin_valor_y_falla_en_voz_alta():
    for k in ("max_subgeneros", "apoyo_minimo_relativo", "pesos_origen", "ajenos_ratio", "ajenos_min", "max_etiquetas_musicbrainz",
              "musicbrainz_top_n", "etiqueta_largo_max", "separadores_etiqueta", "desempate", "generica_fuerte_min_peso"):
        assert k in POL["reglas"], k
    # nada de esto vive ya en taxonomia.yaml (una sola fuente)
    assert not {"pesos_origen", "apoyo_minimo_relativo", "max_subgeneros", "ajenos_ratio"} & set(TAXD["reglas"])
    pobre = {"reglas": {k: v for k, v in POL["reglas"].items() if k != "ajenos_min"}}
    with pytest.raises(KeyError, match="ajenos_min"):
        clasificar_disco(disco(etiquetas_originales=["Americana"]), Taxonomia(TAXD, pobre), {}, Counter(), {})


def test_interruptor_de_modelo():
    assert POL["modelo"] == "puntos"                       # producción: no cambia sin pasar la muestra
    with pytest.raises(NotImplementedError):
        Taxonomia(TAXD, {**POL, "modelo": "evidencias"})
    with pytest.raises(ValueError):
        Taxonomia(TAXD, {**POL, "modelo": "otro"})


def test_la_version_de_reglas_incluye_la_politica():
    pol2 = copy.deepcopy(POL)
    pol2["reglas"]["pesos_origen"]["fuente"] = 1
    assert version_reglas(TAXD, {}, None, POL) != version_reglas(TAXD, {}, None, pol2)
    assert version_reglas(TAXD, {}, None) == version_reglas(TAXD, {}, None, POL)


# ---------------------------------------------------------------- 2.2: tipo y confianza, lectura retrocompatible
def test_lectura_retrocompatible_de_un_csv_sin_tipo_ni_confianza(tmp_path):
    p = tmp_path / "m.csv"
    p.write_text("etiqueta,subgenero,origen,fecha,veces,ejemplo,nota\nblues,ninguno,llm,2026-11-22,,,\nscreamo,screamo,llm,2026-11-22,3,x,\n",
                 encoding="utf-8")
    m = cargar_mapeo(str(p))
    assert m["blues"]["tipo"] == "" and m["blues"]["confianza"] == "" and m["screamo"]["familia"] == ""
    completar_mapeo(m, Taxonomia(TAXD))
    assert (m["blues"]["tipo"], m["blues"]["familia"]) == ("generica", "blues") and m["screamo"]["tipo"] == "subgenero"
    guardar_mapeo(str(p), m)
    otra = cargar_mapeo(str(p))
    assert otra["blues"]["tipo"] == "generica" and otra["screamo"]["confianza"] == "0.72"
    assert completar_mapeo(otra, Taxonomia(TAXD)) == 0              # idempotente
    assert list(csv.DictReader(open(p, encoding="utf-8")))[0].keys() >= {"tipo", "familia", "confianza"}


def test_lo_que_el_llm_dio_con_poca_confianza_se_rehace():
    m = {"a": {"etiqueta": "a", "subgenero": "punk", "origen": "llm", "confianza": "0.5", "tipo": "subgenero", "familia": ""},
         "b": {"etiqueta": "b", "subgenero": "punk", "origen": "llm", "confianza": "0.9", "tipo": "subgenero", "familia": ""},
         "c": {"etiqueta": "c", "subgenero": "punk", "origen": "wikidata", "confianza": "0.1", "tipo": "subgenero", "familia": ""},
         "d": {"etiqueta": "d", "subgenero": "punk", "origen": "llm", "confianza": "", "tipo": "subgenero", "familia": ""}}
    assert reabrir_baja_confianza(m, 0.6) == 1
    assert m["a"]["subgenero"] == "pendiente" and m["b"]["subgenero"] == "punk" and m["c"]["subgenero"] == "punk" and m["d"]["subgenero"] == "punk"


def test_etiquetas_llm_guarda_la_confianza():
    from scraper.etiquetas_llm import aplicar
    m = {"x y": {"etiqueta": "x y", "subgenero": "pendiente", "origen": "", "fecha": "", "nota": ""}}
    aplicar(m, {"x y": ["punk", "nota", 0.4]}, Taxonomia(TAXD))
    assert m["x y"]["confianza"] == "0.4" and m["x y"]["subgenero"] == "punk"
    assert reabrir_baja_confianza(m, float(POL["mapeo"]["rehacer_bajo"])) == 1


# ---------------------------------------------------------------- 2.1: las genéricas de familia no son «ninguno»
def test_genericas_de_familia_ya_no_son_ninguno():
    t = Taxonomia(TAXD)
    assert generica_de("blues", "", t) == "blues" and generica_de("metal", "", t) == "metal" and generica_de("indie", "", t) == "indiepop"
    assert generica_de("COUNTRY MUSIC", "", t) == "country"
    nota = "automático: género fuera de la taxonomía (Wikidata Q2782580: American metal → metal music → music of the United States)"
    assert generica_de("American Metal", nota, t) == "metal"
    assert generica_de("Faceless Burial", "", t) is None
    assert tipo_de({"subgenero": "ninguno", "etiqueta": "Oct25", "origen": "regla", "nota": ""}, t) == ("ruido", "")
    assert tipo_de({"subgenero": "ninguno", "etiqueta": "country music", "origen": "wikidata", "nota": ""}, t) == ("generica", "country")


def test_una_generica_mapeada_da_familia_sin_inventar_subgenero():
    t = Taxonomia(TAXD)
    m = {"country music": {"etiqueta": "country music", "subgenero": "ninguno", "origen": "wikidata", "nota": "", "tipo": "generica",
                           "familia": "country", "confianza": ""}}
    d = disco(etiquetas_extra=[{"etiqueta": "Country Music", "origen": "deezer"}], requiere_subgenero=True)
    r = clasificar_disco(d, t, m, Counter(), {})
    assert r["subgeneros"] == [] and r["familias_suman"] == ["country"] and r["motivo_sin_subgenero"] == "solo_genericas"
    assert r["evidencia"][0]["via"] == "mapeo_generica" and r["evidencia"][0]["subgenero"] is None
    assert clasificar_disco(d, t, {}, Counter(), {})["familias_suman"] == []                 # antes: «ninguno», sin familia


def test_en_el_mapeo_real_ninguna_generica_queda_ninguno():
    p = os.path.join(RAIZ, "data/mapeo_etiquetas.csv")
    if not os.path.exists(p):
        pytest.skip("el mapeo vive en la rama datos")
    t = Taxonomia(TAXD)
    m = cargar_mapeo(p)
    antes = sum(1 for k, v in m.items() if v["subgenero"] == "ninguno" and generica_de(v["etiqueta"], v.get("nota", ""), t))
    completar_mapeo(m, t)
    malas = [k for k, v in m.items() if v["subgenero"] == "ninguno" and v["tipo"] != "generica" and generica_de(v["etiqueta"], v.get("nota", ""), t)]
    assert malas == []
    assert sum(1 for v in m.values() if v["tipo"] == "generica") >= antes
    for k in ("blues", "metal", "country music", "american metal"):
        if k in m:
            assert m[k]["tipo"] == "generica", k
    assert all(v["tipo"] in POL["mapeo"]["tipos"] for v in m.values())


# ---------------------------------------------------------------- N9.103-4.6: alias amplios (nashville, experimental, vaporwave, soft rock, pop rock, hard rock)
def _subs(**k):
    return clasificar_disco(disco(**k), tax(), {}, Counter(), {})["subgeneros"]


def test_alias_amplios_con_apoyo_experimental_y_soft_rock():
    assert _subs(etiquetas_originales=["Experimental"]) == []                               # solo, no es experimental-rock
    assert "experimental-rock" in _subs(etiquetas_originales=["Experimental", "Alternative Rock"])  # con otro subgénero de rock, sí
    assert _subs(etiquetas_originales=["Soft Rock"]) == []                                  # soft rock solo no da AOR
    assert "aor" in _subs(etiquetas_originales=["Soft Rock", "Melodic Rock"])               # ya es AOR por otra etiqueta firme


def test_alias_amplio_pop_rock_cede_ante_un_genero_principal_mayor():
    assert _subs(etiquetas_originales=["Pop Rock"]) == ["pop-rock"]
    assert "pop-rock" not in _subs(etiquetas_originales=["Death Metal", "Death Metal"], etiquetas_musicbrainz_bandcamp=["pop rock"])


def test_alias_amplio_hard_rock_no_es_clasico_si_es_post_grunge():
    assert _subs(etiquetas_originales=["Hard Rock"]) == ["classic-hard-rock"]
    assert "classic-hard-rock" not in _subs(etiquetas_originales=["Hard Rock", "Post-Grunge"])


def test_nashville_ya_no_es_alias():
    """«Nashville» es un lugar. (Vaporwave vuelve a ser alias de synthwave por decisión del usuario, 13-dic.)"""
    assert _subs(etiquetas_originales=["Nashville"]) == []
