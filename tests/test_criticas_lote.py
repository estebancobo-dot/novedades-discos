"""C3 (N9.85): lectura de artículos de Wikipedia por lotes con la API; cae a la lectura de uno en uno si el lote falla."""
import json

from scraper import criticas_wikipedia as cw


def _api(paginas, normalizados=(), redirecciones=()):
    return json.dumps({"batchcomplete": True, "query": {
        "normalized": [{"from": a, "to": b} for a, b in normalizados],
        "redirects": [{"from": a, "to": b} for a, b in redirecciones],
        "pages": [({"title": t, "missing": True} if c is None else
                   {"title": t, "revisions": [{"slots": {"main": {"content": c}}}]}) for t, c in paginas]}})


def test_textos_de_lote_sigue_normalizaciones_y_redirecciones():
    r = _api([("No such", None), ("Dandelion (album)", "TEXTO")],
             normalizados=[("Dandelion_(Ella_Langley_album)", "Dandelion (Ella Langley album)"), ("No_such", "No such")],
             redirecciones=[("Dandelion (Ella Langley album)", "Dandelion (album)")])
    assert cw.textos_de_lote(r, ["Dandelion_(Ella_Langley_album)", "No_such"]) == {"Dandelion_(Ella_Langley_album)": "TEXTO", "No_such": ""}      # el que no existe se apunta


def test_un_enlace_a_un_apartado_da_el_articulo_entero():
    r = _api([("Artificial (2026 film)", "TEXTO")], normalizados=[("Artificial_(2026_film)#Music", "Artificial (2026 film)")])
    assert cw.textos_de_lote(r, ["Artificial (2026 film)#Music"]) == {"Artificial (2026 film)#Music": "TEXTO"}


def test_error_o_basura_no_da_texto():
    assert cw.textos_de_lote(json.dumps({"error": {"code": "maxlag"}}), ["A"]) == {}
    assert cw.textos_de_lote("<html>", ["A"]) == {}


def test_lotes():
    assert list(cw.lotes(list("abcde"), 2)) == [["a", "b"], ["c", "d"], ["e"]]
