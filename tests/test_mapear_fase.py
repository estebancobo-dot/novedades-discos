"""N9.676: la fase `mapear` entera y los límites de `resolver`, sin red. De 14 roturas puestas a propósito en mapear.py se escapaban 11."""
import csv
import datetime as dt

import pytest

from scraper import mapear as M
from scraper.clasificar import CAMPOS_CSV, Taxonomia, cargar_mapeo
from tests.test_mapear_wikidata import WikidataFalso, _ent

TAX = {"familias": {"metal": {"nombre": "Metal", "genericas": ["metal"], "grupos": {"g": {
           "black-metal": {"alias": ["black metal"]}, "death-metal": {"alias": ["death metal"]}, "melodeath": {"alias": ["melodic death metal"]}}}},
       "country": {"nombre": "Country", "genericas": ["country"], "grupos": {"g": {"americana": {"alias": ["americana"]}}}}}}
G = ["Q188451"]


def test_resolver_sube_tres_niveles_y_no_mas():
    def sube(n):
        e = {f"Q{i}": _ent(f"Q{i}", f"n{i}", p31=G, p279=[f"Q{i + 1}"]) for i in range(1, n + 1)}
        e[f"Q{n + 1}"] = _ent(f"Q{n + 1}", "Americana", p31=G)
        return M.resolver("x", WikidataFalso({"x": [{"id": "Q1", "label": "x"}]}, e), Taxonomia(TAX))[0]
    assert [sube(n) for n in (1, 2, 3, 4)] == ["americana", "americana", "americana", "ninguno"]


def test_resolver_solo_se_fia_del_elemento_que_se_llama_igual():
    """«Heart» no es «Heartbeat», aunque Heartbeat sea un género nuestro; sí vale por otro nombre o por el texto que casó."""
    e = {"Q1": _ent("Q1", "Americana", p31=G)}
    r = lambda c: M.resolver("Heart", WikidataFalso({"Heart": [{"id": "Q1", **c}]}, e), Taxonomia(TAX))[0]
    assert r({"label": "Heartbeat"}) == "ninguno"
    assert r({"label": "Heartbeat", "aliases": ["HEART"]}) == r({"label": "Heartbeat", "match": {"text": "heart"}}) == "americana"


@pytest.mark.parametrize("desc,vale", [("music genre", True), ("subgenre of heavy metal", True), ("genre of folk", True), ("film genre", False), ("rock band from Texas", False), ("", False)])
def test_un_genero_de_cine_no_es_de_musica(desc, vale):
    assert M.es_genero(_ent("Q1", "x", desc=desc)) is vale


def test_por_palabras_gana_el_alias_mas_largo_y_con_empate_calla():
    t = Taxonomia(TAX)
    assert M.por_palabras("Swedish melodic death metal", t) == "melodeath"                 # y no «death metal»
    assert M.por_palabras("black metal and americana", t) == "black-metal"
    assert M.por_palabras("black metal death metal", t) is None                             # dos igual de largos: no se elige al azar
    assert M.por_palabras("one two three four black metal", t) == "black-metal" and M.por_palabras("one two three four five black metal", t) is None      # un título, no un género


class NavFalso:
    def __init__(self, *a): pass


def _fase(tmp_path, monkeypatch, filas, resolver, args=(), **cfg):
    p = tmp_path / "m.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, CAMPOS_CSV)
        w.writeheader()
        w.writerows({"etiqueta": e, "subgenero": s, "origen": o, "veces": v, "fecha": fe} for e, s, o, v, fe in filas)
    pedidas = []
    monkeypatch.setattr(M, "cargar_config", lambda: {"rutas": {"taxonomia": "t", "mapeo_etiquetas": "m.csv"}, "mapear": cfg})
    monkeypatch.setattr(M, "cargar_yaml", lambda r: TAX)
    monkeypatch.setattr(M, "ruta", lambda r: str(tmp_path / r))
    monkeypatch.setattr(M, "Navegador", NavFalso)
    monkeypatch.setattr(M, "registrar", lambda f: None)
    monkeypatch.setattr(M, "volcar_unidades", lambda *a, **k: None)

    def falso(etiqueta, wd, tax):
        pedidas.append(etiqueta)
        return resolver(etiqueta)
    monkeypatch.setattr(M, "resolver", falso)
    assert M.main(list(args)) == 0
    return pedidas, cargar_mapeo(str(p))


def test_la_fase_entera(tmp_path, monkeypatch):
    hoy = dt.date.today()
    vieja, reciente = (hoy - dt.timedelta(days=200)).isoformat(), (hoy - dt.timedelta(days=10)).isoformat()
    filas = [("Raracore", "pendiente", "", 1, ""), ("Comuncore", "pendiente", "", 90, ""), ("Faceless Burial", "pendiente", "", 5, ""), ("Oct25", "ninguno", "regla", 3, ""),
             ("Norwegian black metal", "pendiente", "", 7, ""), ("Viejacore", "ninguno", "wikidata", 40, vieja), ("Nuevacore", "ninguno", "wikidata", 40, reciente),
             ("Respondida", "americana", "llm", 2, vieja), ("Metal music", "pendiente", "", 3, "")]
    pedidas, m = _fase(tmp_path, monkeypatch, filas, lambda e: ("americana", "nota") if e == "Comuncore" else ("ninguno", "automático: género fuera de la taxonomía (Wikidata Q1: x)"))
    assert pedidas == ["Comuncore", "Viejacore", "Metal music", "Raracore"]                 # las de más discos primero; ni nombres propios, ni lo ya sabido, ni lo reciente
    assert "faceless burial" not in m and "oct25" not in m                                  # sin palabra de género: ni se pregunta ni se guarda
    assert {k: (v["subgenero"], v["origen"], v["tipo"], v["familia"]) for k, v in m.items()} == {
        "comuncore": ("americana", "wikidata", "subgenero", ""), "raracore": ("ninguno", "wikidata", "ajeno", ""), "viejacore": ("ninguno", "wikidata", "ajeno", ""),
        "nuevacore": ("ninguno", "wikidata", "ninguno", ""), "norwegian black metal": ("black-metal", "palabras", "subgenero", ""),
        "respondida": ("americana", "llm", "subgenero", ""), "metal music": ("ninguno", "wikidata", "generica", "metal")}


def test_si_wikidata_no_responde_cinco_veces_se_deja_para_otro_dia(tmp_path, monkeypatch):
    filas = [(f"cosa{i}core", "pendiente", "", 100 - i, "") for i in range(20)]
    pedidas, m = _fase(tmp_path, monkeypatch, filas, lambda e: None)
    assert len(pedidas) == 5 and all(v["subgenero"] == "pendiente" for v in m.values())
    turno = iter([None, None, None, None, ("ninguno", "x")] * 4)                            # cuatro fallos y una respuesta: no es una caída
    assert len(_fase(tmp_path, monkeypatch, filas, lambda e: next(turno))[0]) == 20
    assert len(_fase(tmp_path, monkeypatch, filas, lambda e: ("ninguno", "x"), ["--max=3"])[0]) == 3
    def rompe(e): raise ValueError("raro")
    assert len(_fase(tmp_path, monkeypatch, filas, rompe)[0]) == 5
