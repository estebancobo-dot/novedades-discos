from scraper.clasificacion_metricas import (acierto_por_familia, acierto_principal, arbol_de_taxonomia, con_abstencion,
                                            f1_jerarquica, f1_por_nivel, metricas)

TAX = {"familias": {
    "blues": {"grupos": {"Blues": {"blues-rock": {}, "soul-blues": {}}}},
    "country": {"grupos": {"Country": {"outlaw-country": {}}, "Americana": ["alt-country"]}},
}}
ARB = arbol_de_taxonomia(TAX)
CASOS = [
    {"id": "a", "esperado": {"blues-rock"}, "prediccion": ["blues-rock"]},               # exacto
    {"id": "b", "esperado": {"blues-rock"}, "prediccion": ["soul-blues"]},               # mismo grupo, otro subgénero
    {"id": "c", "esperado": {"outlaw-country"}, "prediccion": ["alt-country"]},          # misma familia, otro grupo
    {"id": "d", "esperado": {"soul-blues"}, "prediccion": []},                           # abstención
    {"id": "e", "esperado": {"alt-country"}, "prediccion": ["blues-rock"]},              # familia errónea
]


def test_arbol():
    assert ARB["blues-rock"] == ("blues/Blues", "blues")
    assert ARB["alt-country"] == ("country/1", "country") or ARB["alt-country"][1] == "country"


def test_principal():
    r = acierto_principal(CASOS)
    assert (r["n"], r["bien"], r["acierto"]) == (5, 1, 0.2)
    assert acierto_principal([])["acierto"] is None


def test_f1_nivel():
    f = f1_por_nivel(CASOS, ARB)
    # subgénero: tp=1, fp=3, fn=4
    assert f["subgenero"]["precision"] == 0.25 and f["subgenero"]["recuerdo"] == 0.2
    # familia: tp=3 (a, b, c), fp=1 (e), fn=2 (d, e)
    assert f["familia"]["precision"] == 0.75 and f["familia"]["recuerdo"] == 0.6
    # grupo: tp=2 (a, b), fp=2, fn=3
    assert f["grupo"]["precision"] == 0.5 and f["grupo"]["recuerdo"] == 0.4


def test_f1_jerarquica_da_credito_parcial():
    perfecto = f1_jerarquica([{"esperado": {"blues-rock"}, "prediccion": ["blues-rock"]}], ARB)
    assert perfecto["hF"] == 1.0
    parcial = f1_jerarquica([{"esperado": {"blues-rock"}, "prediccion": ["soul-blues"]}], ARB)
    assert parcial["hP"] == parcial["hR"] == round(2 / 3, 4)
    nada = f1_jerarquica([{"esperado": {"blues-rock"}, "prediccion": ["alt-country"]}], ARB)
    assert nada["hF"] == 0.0


def test_por_familia():
    r = acierto_por_familia(CASOS, ARB)
    assert r["blues"] == {"n": 3, "bien": 2, "acierto": round(2 / 3, 4)}
    assert r["country"]["n"] == 2 and r["country"]["bien"] == 1


def test_abstencion():
    r = con_abstencion(CASOS)
    assert (r["respondidos"], r["abstenciones"], r["cobertura"]) == (4, 1, 0.8)
    assert r["acierto_sobre_respondidos"] == 0.25


def test_metricas_descarta_sin_esperado():
    m = metricas(CASOS + [{"id": "z", "esperado": set(), "prediccion": ["blues-rock"]}], ARB)
    assert m["casos"] == 5 and m["sin_esperado"] == 1
