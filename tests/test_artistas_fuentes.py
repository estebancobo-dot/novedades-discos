"""Aportación y tasa de aciertos de cada fuente de artistas (estado.md y validar). Sin red."""
from scraper import artistas_metricas as M
from scraper import validar as V
from scraper.estado import texto_estado


def _datos():
    cache = {"m1": {"origen": {"pais": "US"}}, "m2": {"origen": {}}, "m3": {"origen": {"pais": "GB"}}}
    fama = {"lb": {"m1": 10, "m2": 0}, "dz_disco": {"a": 1, "b": 2}, "dz": {"1": {"fans": 5}}}
    bios = {"Q1": {"t": "texto"}, "Q2": {"f": "x"}}
    extra = {"tadb:x": {"v": []}, "tadb:y": {"v": ["Rock"]}, "otra": 1}
    return cache, fama, bios, extra


def test_cada_fuente_muestra_aportacion_y_tasa():
    f = M.aportacion_fuentes(*_datos())
    assert set(f) == {"musicbrainz", "listenbrainz", "deezer", "wikidata", "theaudiodb"}
    assert (f["musicbrainz"]["consultas"], f["musicbrainz"]["aciertos"], f["musicbrainz"]["tasa_pct"]) == (3, 2, 66.7)
    assert (f["listenbrainz"]["aciertos"], f["deezer"]["tasa_pct"], f["wikidata"]["aciertos"], f["theaudiodb"]["consultas"]) == (1, 50.0, 1, 2)
    assert all(x["aviso_aportacion"] is None for x in f.values())


def test_aviso_aportacion_sin_consultas_sin_aciertos_tasa_baja_y_errores():
    cache, fama, bios, extra = _datos()
    f = M.aportacion_fuentes(cache, fama, {}, {"tadb:x": {"v": []}})
    assert "sin consultas" in f["wikidata"]["aviso_aportacion"] and "ningún acierto" in f["theaudiodb"]["aviso_aportacion"]
    f = M.aportacion_fuentes(cache, {"lb": {f"m{i}": (1 if i == 0 else 0) for i in range(100)}}, bios, extra)
    assert "1 %" in f["listenbrainz"]["aviso_aportacion"]
    ej = {"trabajos": {"popularidad": {"por_web": {"api.listenbrainz.org": {"red": 10, "errores": 8}}}}}
    f = M.aportacion_fuentes(cache, fama, bios, extra, ej)
    assert "8 errores en 10" in f["listenbrainz"]["aviso_aportacion"]


def test_estado_y_validar_muestran_las_fuentes(en_validar):
    f = M.aportacion_fuentes(*_datos())
    t = texto_estado({}, None, [], [], "ahora", f)
    assert "## Fuentes de artistas" in t and "**TheAudioDB**: 1 de 2" in t and "66,7 %" in t
    assert "Aún no se ha ejecutado" in texto_estado({}, None, [], [], "ahora")
    cache, fama, bios, extra = _datos()
    datos = {"data/cache/artistas.json": cache, "data/fama_artistas.json": fama, "data/cache/bio_artistas.json": bios,
             "data/cache/etiquetas_extra.json": extra}
    en_validar("_leer", lambda rel, defecto=None: datos.get(rel, defecto))

    class C:
        rutas, umb = {}, {}
    r = V.aportacion_fuentes_artistas(C())
    assert r["estado"] == "ok" and set(r["valor"]) == {"musicbrainz", "listenbrainz", "deezer", "wikidata", "theaudiodb"}
    datos["data/cache/bio_artistas.json"] = {}
    r = V.aportacion_fuentes_artistas(C())
    assert r["estado"] == "aviso" and any("Wikidata" in x for x in r["ejemplos"])
    datos.pop("data/cache/artistas.json")
    assert V.aportacion_fuentes_artistas(C())["estado"] == "sin_datos"


def test_deezer_por_wikidata_sin_buscar_por_nombre():
    """N9.568: el artista sin disco en Deezer toma su número de Wikidata por su identificador de MusicBrainz; quien ya lo tiene no se pregunta."""
    import json as J
    import threading
    from types import SimpleNamespace as N
    from scraper import artistas_fama
    from scraper.artistas_deezer import del_disco
    reina, otro, con = ("0383dadf-2a4e-4d10-a46a-e9e041da8eb3", "11111111-2222-3333-4444-555555555555", "66666666-2222-3333-4444-555555555555")
    pedidos = []

    class Nav:
        def post_json(self, url, cuerpo, **k):
            pedidos.append(cuerpo.decode())
            return N(estado=200, texto=J.dumps({"results": {"bindings": [{"m": {"value": reina}, "dz": {"value": "412"}, "img": {"value": "http://commons.wikimedia.org/wiki/Special:FilePath/Queen%20%281984%29.jpg"}}]}}))
    discos = [{"mbid_artistas": [reina]}, {"mbid_artistas": [otro]}, {"artista": "Con", "mbid_artistas": [con], "deezer": {"id": 5}}, {"mbid_artistas": []}]
    fama = {"dz_disco": {"5": 99}, "dz": {"99": {"foto": "a"}}}
    enlaces = artistas_fama.Enlaces(discos, fama, {con: "Con"})
    artistas_fama.enlazar_deezer({}, Nav(), enlaces, threading.Lock())
    assert enlaces.de_fuera() == [412] and fama["dz_mb"][reina]["img"] == "Queen (1984).jpg"
    assert len(pedidos) == 1 and reina in pedidos[0] and con not in pedidos[0]
    assert "id" not in fama["dz_mb"][otro] and fama["dz_mb"][otro]["f"]          # sin dato: se apunta para no repetir cada día
    artistas_fama.enlazar_deezer({}, Nav(), enlaces, threading.Lock())
    assert len(pedidos) == 1
    assert [del_disco(d, fama) for d in discos] == [412, None, 99, None]
