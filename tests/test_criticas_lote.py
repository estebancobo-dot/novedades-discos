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
    assert cw.textos_de_lote(r, ["Dandelion_(Ella_Langley_album)", "No_such"]) == {"Dandelion_(Ella_Langley_album)": "TEXTO"}


def test_error_o_basura_no_da_texto():
    assert cw.textos_de_lote(json.dumps({"error": {"code": "maxlag"}}), ["A"]) == {}
    assert cw.textos_de_lote("<html>", ["A"]) == {}


def test_lotes():
    assert list(cw.lotes(list("abcde"), 2)) == [["a", "b"], ["c", "d"], ["e"]]


def test_main_usa_la_api_por_lotes(tmp_path, monkeypatch):
    pedidas = []

    class R:
        def __init__(self, texto, estado=200):
            self.texto, self.estado = texto, estado

    lista = "{| class=wikitable\n|-\n| [[Uno]]\n| ''[[Alfa (album)|Alfa]]''\n|-\n| [[Dos]]\n| ''[[Beta]]''\n|}"
    tabla = ("{{Album ratings\n|rev1 = [[Allmusic]]\n|rev1score = {{Rating|4|5}}\n}}\n")

    class Falso:
        def __init__(self, *a, **k): pass

        def get(self, url):
            pedidas.append(url)
            if "api.php" in url:
                if "List_of_2026_albums" in url:
                    return R(_api([("List of 2026 albums", lista)]))
                return R(_api([("Alfa (album)", tabla), ("Beta", tabla)]))
            return R("", 404)

    monkeypatch.setattr(cw, "Navegador", Falso)
    cand = tmp_path / "c.json"
    cand.write_text(json.dumps({"discos": [{"artista": "Uno", "titulo": "Alfa", "fecha": "2026-05-01"},
                                           {"artista": "Dos", "titulo": "Beta", "fecha": "2026-05-02"}]}))
    cfg = {"criticas_wikipedia": {"activo": True, "listas": ["List_of_{anio}_albums"], "dispersion_dias": 0,
                                  "api": {"activo": True, "lote": 20, "url": "https://x/api.php?titles={titulos}"}},
           "rutas": {"candidatos": str(cand), "referencia_wikipedia": str(tmp_path / "ref.json"),
                     "cache_criticas_wikipedia": str(tmp_path / "cache.json"), "cache_lecturas": str(tmp_path / "lec")}}
    monkeypatch.setattr(cw, "cargar_config", lambda: cfg)
    assert cw.main([]) == 0
    api = [u for u in pedidas if "api.php" in u and "List_of" not in u]
    assert len(api) == 1 and "Alfa_(album)%7CBeta" in api[0]
    assert not [u for u in pedidas if "action=raw" in u and "Alfa" in u], "los artículos del lote no se leen de uno en uno"
