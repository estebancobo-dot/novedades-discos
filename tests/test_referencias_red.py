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
