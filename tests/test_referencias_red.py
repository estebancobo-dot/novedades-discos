"""referencias: red caída y página vacía no tumban la fase ni salen «ok»."""
import requests

from scraper import referencias


class _Nav:
    def __init__(self, exc=None, texto=""):
        self.exc, self.texto = exc, texto

    def get(self, url):
        if self.exc:
            raise self.exc
        return type("R", (), {"estado": 200, "texto": self.texto})()


REF = {"url": "http://x/", "paginas": 1, "enlace": r"/m/(?P<titulo>[a-z]+)/(?P<artista>[a-z]+)/", "minimo_items": 2}


def test_red_caida():
    items, est = referencias.leer_referencia(_Nav(requests.ConnectionError()), REF)
    assert items == [] and "error de red" in est


def test_pagina_con_pocos_items():
    items, est = referencias.leer_referencia(_Nav(texto="/m/a/b/"), REF)
    assert est.startswith("aviso") and len(items) == 1


def test_ventana_de_anios():
    import datetime as dt
    ref = {"url": "http://x/{anio}/new/", "meses_anio_anterior": 6}
    assert referencias.urls_base(ref, dt.date(2027, 1, 3)) == ["http://x/2027/new/", "http://x/2026/new/"]
    assert referencias.urls_base(ref, dt.date(2026, 9, 1)) == ["http://x/2026/new/"]
    assert referencias.urls_base({"url": "http://x/current-year/"}, dt.date(2027, 1, 3)) == ["http://x/current-year/"]


def test_listenbrainz_como_segunda_referencia():
    import json
    cuerpo = json.dumps({"payload": {"releases": [
        {"release_group_primary_type": "Album", "artist_credit_name": "A", "release_name": "T", "release_tags": ["rock"]},
        {"release_group_primary_type": "Single", "artist_credit_name": "B", "release_name": "S", "release_tags": ["rock"]}]}})
    class N:
        def get(self, url, acepta=None): return type("R", (), {"estado": 200, "texto": cuerpo})()
    items, est = referencias.leer_referencia(N(), {"tipo": "listenbrainz", "minimo_items": 1})
    assert est == "ok" and [i["titulo"] for i in items] == ["T"]
    class Caida:
        def get(self, url, acepta=None): raise requests.ConnectionError()
    assert "error de red" in referencias.leer_referencia(Caida(), {"tipo": "listenbrainz"})[1]


def test_reglas_fijas_en_config():
    import re
    assert "super deluxe" not in open(referencias.__file__).read()          # la regla vive en data/config.yaml
    from scraper.config import cargar_config
    assert re.compile(cargar_config()["validacion"]["rx_extra"]).search("Super Deluxe")


def test_cada_disco_de_la_referencia_sale_con_su_motivo(tmp_path, monkeypatch):
    """N9.626: de cada disco que otra web tiene se dice si está, si se descartó y por qué, si no es de lo nuestro o si se nos ha escapado."""
    import copy
    import json
    from scraper.config import cargar_config
    cfg = copy.deepcopy(cargar_config())
    for k, v in (("discos", [{"id": "d1", "artista": "Ella Langley", "titulo": "Dandelion"}]),
                 ("descartados", [{"artista": "Otro", "titulo": "En Vivo", "motivo": "idioma"}])):
        cfg["rutas"][k] = str(tmp_path / f"{k}.json")
        (tmp_path / f"{k}.json").write_text(json.dumps(v))
    cfg["rutas"]["cache_musicbrainz"] = str(tmp_path / "mb.json")
    cfg["validacion"].update(referencias=[{"id": "r", "nombre": "Ref"}], max_consultas_mb=0, etiquetas_guardadas=2)
    generos = {"a1": ["outlaw country", "rock", "pop"], "a2": ["reggaeton", "salsa"], "a3": []}
    consultas = []

    class MB:
        def __init__(self, *a): pass
        def buscar(self, artista, titulo, completar=True):
            consultas.append(artista)
            return {"artistas_id": [artista]} if artista in generos else None
        def artista(self, a): return {"generos": generos.get(a, []), "etiquetas": []}
        def guardar(self): consultas.append("guardado")
    lista = [("ELLA LANGLEY", "Dandelion!"), ("Otro", "En vivo"), ("X", "Clasico (Super Deluxe Edition)"), ("a1", "Uno"), ("a2", "Dos"), ("a3", "Tres")]
    monkeypatch.setattr(referencias, "cargar_config", lambda: cfg)
    monkeypatch.setattr(referencias, "MusicBrainz", MB)
    monkeypatch.setattr(referencias, "Navegador", lambda *a: None)
    monkeypatch.setattr(referencias, "exigir_discos", lambda *a: None)
    monkeypatch.setattr(referencias, "buscar_artista", lambda *a: None)
    monkeypatch.setattr(referencias, "leer_referencia", lambda nav, ref: (
        [{"artista": a, "titulo": t, "clave": [referencias.clave(a), referencias.clave(t)]} for a, t in lista], "ok"))
    guardado = {}
    monkeypatch.setattr(referencias, "guardar_json", lambda p, d, **k: guardado.update(d))
    assert referencias.main() == 0
    r = guardado["referencias"]["r"]
    assert [i["resultado"] for i in r["items"]] == ["en_web", "descartado", "no_es_nuevo", "perdido", "fuera_de_genero", "sin_genero"]
    assert r["items"][1]["motivo"] == "idioma" and r["items"][3]["generos"] == ["outlaw country", "rock"]
    assert (r["nombre"], r["estado"]) == ("Ref", "ok") and r["resumen"]["perdido"] == 1 and consultas == ["a1", "a2", "a3", "guardado"]
    cfg["validacion"]["max_consultas_mb"] = 1                                   # modo humo: el resto se queda «sin comprobar», no «perdido»
    referencias.main()
    assert [i["resultado"] for i in guardado["referencias"]["r"]["items"]][3:] == ["perdido", "sin_comprobar", "sin_comprobar"]


# N9.626: roturas a propósito que ninguna prueba cazaba (23-dic) ------------------------------------------------------------------
class _Paginas:
    """Sirve una respuesta (texto, estado o excepción) por dirección y apunta lo pedido."""
    def __init__(self, paginas):
        self.paginas, self.pedidas = paginas, []

    def get(self, url, **k):
        self.pedidas.append((url, k))
        v = self.paginas.get(url, 404)
        if isinstance(v, Exception):
            raise v
        return type("R", (), {"estado": v if isinstance(v, int) else 200, "texto": "" if isinstance(v, int) else v})()


def test_se_leen_todas_las_paginas_de_cada_ano_sin_repetir_discos():
    import datetime as dt
    ref = {**REF, "url": "http://x/{anio}/", "meses_anio_anterior": 1, "paginas": 2, "pagina": "?p={n}", "enlace": r"/m/(?P<titulo>[a-z-]+)/(?P<artista>[a-z-]+)/", "minimo_items": 3}
    nav = _Paginas({"http://x/2027/": "/m/long-gone/ruby-hollow/ /m/long-gone/ruby-hollow/", "http://x/2027/?p=2": "/m/b/c/", "http://x/2026/": "/m/the-b/c/ /m/d/e/", "http://x/2026/?p=2": ""})
    items, est = referencias.leer_referencia(nav, ref, dt.date(2027, 1, 31))
    assert [u for u, _ in nav.pedidas] == ["http://x/2027/", "http://x/2027/?p=2", "http://x/2026/", "http://x/2026/?p=2"] and est == "ok"
    assert items[0] == {"artista": "ruby hollow", "titulo": "long gone", "clave": ["rubyhollow", "longgone"], "url": "http://x/2027/"}
    assert [(i["titulo"], i["url"]) for i in items[1:]] == [("b", "http://x/2027/?p=2"), ("d", "http://x/2026/")]
    assert referencias.leer_referencia(nav, {**ref, "minimo_items": 4}, dt.date(2027, 1, 31))[1] == "aviso: solo 3 discos (mínimo 4); ¿cambió el formato de la página?"


def test_si_una_pagina_falla_se_conserva_lo_leido_y_se_dice_por_que():
    from scraper.http import Bloqueado, Prohibido
    ref = {**REF, "paginas": 3, "pagina": "p{n}"}
    for fallo, texto in ((requests.Timeout(), "error de red en la página 2: Timeout"), (Bloqueado("captcha"), "bloqueada: captcha"), (Prohibido("no"), "robots.txt no lo permite: no"),
                         (503, "HTTP 503 en la página 2")):
        nav = _Paginas({"http://x/": "/m/a/b/", "http://x/p2": fallo})
        items, est = referencias.leer_referencia(nav, ref)
        assert len(items) == 1 and est == texto and len(nav.pedidas) == 2          # no sigue pidiendo páginas a una web que falla o bloquea
    assert referencias.leer_referencia(_Paginas({"http://x/": ""}), {"url": "http://x/", "enlace": "x"}) == ([], "ok")


def test_listenbrainz_solo_albumes_con_etiqueta_una_vez_y_sin_recopilatorios():
    import datetime as dt
    import json
    from scraper.http import Bloqueado, Prohibido
    r = lambda a="A", t="T", tipo="Album", tags=("rock",): {"release_group_primary_type": tipo, "artist_credit_name": a, "release_name": t, "release_tags": list(tags)}
    datos = [r(), r("the A", "t"), r("B", tipo=None), r("C", tags=()), r("Various Artists"), r("", "U"), r("D", None), r("E", "V", "album")]
    hoy, ref = dt.date(2026, 12, 23), {"tipo": "listenbrainz", "dias": 7, "minimo_items": 2}
    url = "https://api.listenbrainz.org/1/explore/fresh-releases/?release_date=2026-12-23&days=7&past=true&future=false&sort=release_date"
    nav = _Paginas({url: json.dumps({"payload": {"releases": datos}})})
    items, est = referencias.leer_referencia(nav, ref, hoy)
    assert nav.pedidas == [(url, {"acepta": "application/json"})] and est == "ok"
    assert items == [{"artista": "A", "titulo": "T", "clave": ["a", "t"], "url": url}, {"artista": "E", "titulo": "V", "clave": ["e", "v"], "url": url}]
    assert referencias.leer_listenbrainz(nav, {**ref, "minimo_items": 3}, hoy)[1] == "aviso: solo 2 discos (mínimo 3); ¿cambió el formato?"
    for fallo, texto in ((requests.Timeout(), "error de red: Timeout"), (Bloqueado("429"), "bloqueada: 429"), (Prohibido("no"), "robots.txt no lo permite: no"), (500, "HTTP 500")):
        assert referencias.leer_listenbrainz(_Paginas({url: fallo}), ref, hoy) == ([], texto)
    assert referencias.leer_listenbrainz(_Paginas({url.replace("days=7", "days=28"): '{"payload": null}'}), {"tipo": "listenbrainz"}, hoy) == ([], "ok")


def test_el_artista_se_busca_por_nombre_una_vez_y_solo_vale_si_se_parece():
    class MB:
        def __init__(self, d):
            self.cache, self.d, self.pedidas = {}, d, []

        def _json(self, u):
            self.pedidas.append(u)
            return self.d
    mb = MB({"artists": [{"id": "x", "name": "Ruby Falls"}, {"id": "a1", "name": "The Ruby-Hollow"}, {"id": "a2", "name": "Ruby Hollow"}]})
    assert referencias.buscar_artista(mb, "Ruby Hollow") == "a1" == referencias.buscar_artista(mb, "ruby hollow")
    assert mb.pedidas == ["artist/?fmt=json&limit=5&query=artist%3A%22Ruby%20Hollow%22"] and mb.cache == {"artnom:rubyhollow": "a1"}
    nadie = MB({})
    assert referencias.buscar_artista(nadie, "Zz") is None is referencias.buscar_artista(nadie, "Zz") and len(nadie.pedidas) == 1 and nadie.cache == {"artnom:zz": ""}
    caido = MB(None)
    assert referencias.buscar_artista(caido, "Zz") is None and caido.cache == {}                    # sin respuesta no se apunta «no existe»
    justo = MB({"artists": [{"id": "j", "name": "abcdefghiX"}]})                                     # 90 % de parecido
    assert referencias.buscar_artista(justo, "abcdefghiJ") == "j" and referencias.buscar_artista(MB(justo.d), "abcdefghiJ", 0.95) is None
