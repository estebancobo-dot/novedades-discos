"""N9.312: el volcado de artistas (artist.tar.xz y release-group.tar.xz) como fuente primaria de ficha y discografía.
Todo con un volcado MINÚSCULO sintético en tmp_path: no se descarga nada."""
import io
import json
import tarfile

import pytest

from scraper import artistas
from scraper import artistas_ficha

A1, A2, A3 = "a1111111-0000-0000-0000-000000000001", "a2222222-0000-0000-0000-000000000002", "a3333333-0000-0000-0000-000000000003"


def _artista(mbid, nombre, pais="US", alias=()):
    return {"id": mbid, "name": nombre, "sort-name": nombre, "type": "Group", "country": pais, "area": {"name": "United States", "iso-3166-1-codes": ["US"]},
            "begin-area": {"name": "Austin"}, "life-span": {"begin": "1999-05-01", "ended": False},
            "genres": [{"name": "country rock", "count": 4}], "tags": [{"name": "rock", "count": 2}], "ipis": ["x"], "annotation": "relleno " * 50,
            "aliases": [{"name": a, "sort-name": a} for a in alias],
            "relations": [{"type": "member of band", "direction": "backward", "begin": "2000", "end": None, "target-type": "artist", "artist": {"id": "m1", "name": "Miembro"}},
                          {"type": "wikidata", "target-type": "url", "url": {"resource": "https://www.wikidata.org/wiki/Q123"}},
                          {"type": "social network", "target-type": "url", "url": {"resource": "https://x.com/a"}}]}


def _rg(i, mbid, titulo="Disco", fecha="2024-05-01", tipo="Album"):
    return {"id": f"rg{i}", "title": f"{titulo} {i}", "first-release-date": fecha, "primary-type": tipo, "secondary-types": [], "annotation": "x" * 40,
            "artist-credit": [{"name": "X", "joinphrase": "", "artist": {"id": mbid}}]}


def _tar(ruta, filas):
    datos = ("\n".join(json.dumps(f) for f in filas) + "\n").encode()
    with tarfile.open(ruta, "w:xz") as t:
        info = tarfile.TarInfo("mbdump/x")
        info.size = len(datos)
        t.addfile(info, io.BytesIO(datos))
    return ruta


@pytest.fixture
def volcados(tmp_path):
    arts = [_artista(A1, "Los Conocidos"), _artista(A2, "Otro Grupo", alias=["The Otros"]), _artista(A3, "Sin Pareja", "GB"),
            _artista("a9999999-0000-0000-0000-000000000009", "Ajeno")]
    rgs = [_rg(1, A1), _rg(2, A1, fecha="2020"), _rg(3, A2, tipo="EP"), _rg(4, "a9999999-0000-0000-0000-000000000009")]
    return _tar(tmp_path / "artist.tar.xz", arts), _tar(tmp_path / "release-group.tar.xz", rgs)


def _cfg():
    from scraper.config import cargar_yaml
    return cargar_yaml("data/volcados.yaml")


def test_extractor_generico_se_queda_con_los_nuestros_y_recorta(volcados):
    from scraper.volcado_mb import extraer, lineas_volcado
    cfg = _cfg()["volcados"]
    art = list(extraer(lineas_volcado(str(volcados[0])), cfg["artistas"], {A1, A2}, {"sin pareja"}))
    por_id = {f["id"]: f for f in art}
    assert set(por_id) == {A1, A2, A3}                            # A3 entra por el nombre (índice de nombres), el ajeno no
    assert "annotation" not in por_id[A1] and "ipis" not in por_id[A1]
    assert por_id[A1]["country"] == "US" and por_id[A1]["genres"][0]["name"] == "country rock"
    assert [r["type"] for r in por_id[A1]["relations"]] == ["member of band", "wikidata"]      # «social network» fuera
    assert por_id[A3].get("_nombre") is True and "relations" not in por_id[A3]
    assert por_id[A2]["aliases"] == [{"name": "The Otros"}] or "aliases" in por_id[A2]
    grupos = list(extraer(lineas_volcado(str(volcados[1])), cfg["grupos"], {A1, A2}, set()))
    assert sorted(g["id"] for g in grupos) == ["rg1", "rg2", "rg3"] and set(grupos[0]) == {"id", "title", "first-release-date", "primary-type", "secondary-types", "_ids"}


def test_construir_guarda_un_fichero_con_cabecera_y_cierre_y_no_pisa_uno_bueno_con_uno_malo(volcados, tmp_path):
    from scraper.volcado_mb import IndiceArtistas, construir_artistas
    cfg = _cfg()
    cfg["volcados"]["artistas"]["minimo_filas"] = cfg["volcados"]["grupos"]["minimo_filas"] = 1
    salida = tmp_path / "salida.jsonl.gz"
    meta = construir_artistas(cfg, {"artistas": volcados[0], "grupos": volcados[1]}, {A1, A2}, {"sin pareja"}, str(salida), "20261219-001001")
    assert meta["artistas"] == 3 and meta["grupos"] == 3
    ind = IndiceArtistas.cargar(str(salida))
    assert ind.volcado == "20261219-001001" and ind.ficha(A1)["name"] == "Los Conocidos" and ind.ficha("nadie") is None
    assert [g["id"] for g in ind.grupos(A1)] == ["rg1", "rg2"]
    assert ind.por_nombre("The Otros") == [A2] and ind.por_nombre("sin pareja") == [A3] and ind.por_nombre("zzz") is None      # no se buscó: no se puede decir que no esté
    # un mínimo no alcanzado falla y deja el índice anterior como estaba
    antes = salida.read_bytes()
    cfg["volcados"]["artistas"]["minimo_filas"] = 100
    with pytest.raises(ValueError):
        construir_artistas(cfg, {"artistas": volcados[0], "grupos": volcados[1]}, {A1}, set(), str(salida), "otro")
    assert salida.read_bytes() == antes


def test_un_indice_cortado_no_se_carga(volcados, tmp_path):
    from scraper.volcado_mb import IndiceArtistas, construir_artistas
    import gzip
    cfg = _cfg()
    cfg["volcados"]["artistas"]["minimo_filas"] = cfg["volcados"]["grupos"]["minimo_filas"] = 1
    salida = tmp_path / "s.jsonl.gz"
    construir_artistas(cfg, {"artistas": volcados[0], "grupos": volcados[1]}, {A1}, set(), str(salida), "v")
    lineas = gzip.open(salida, "rt").read().splitlines()[:-1]                  # sin la línea de cierre
    with gzip.open(tmp_path / "corto.jsonl.gz", "wt") as f:
        f.write("\n".join(lineas) + "\n")
    assert IndiceArtistas.cargar(str(tmp_path / "corto.jsonl.gz")) is None


def test_artistas_no_consulta_musicbrainz_para_los_que_estan_en_el_indice(volcados, tmp_path, monkeypatch):
    from scraper.volcado_mb import IndiceArtistas, construir_artistas
    cfg = _cfg()
    cfg["volcados"]["artistas"]["minimo_filas"] = cfg["volcados"]["grupos"]["minimo_filas"] = 1
    salida = tmp_path / "vol.jsonl.gz"
    construir_artistas(cfg, {"artistas": volcados[0], "grupos": volcados[1]}, {A1, A2}, set(), str(salida), "v")

    class Nav:
        llamadas = []
        registro_guardado = staticmethod(lambda url: None)

        def get(self, url, **k):
            Nav.llamadas.append(url)
            raise ConnectionError("sin red en la prueba")

    discos = [{"artista": "Los Conocidos", "mbid_artistas": [A1]}, {"artista": "Otro Grupo", "mbid_artistas": [A2]}]
    ind = IndiceArtistas.cargar(str(salida))
    assert ind and ind.edad_dias() == 0
    R = {"cache_artistas": str(tmp_path / "artistas.json"), "indice_volcado_artistas": str(salida)}
    monkeypatch.setattr(artistas, "_taxonomia", lambda R: None)
    c = {"volcado": {"activo": True}, "tipos_discografia": ["Album", "EP"]}
    artistas._discografias(c, R, discos, Nav())
    assert Nav.llamadas == []                                                   # 0 consultas a MusicBrainz
    cache = json.load(open(tmp_path / "artistas.json"))
    assert cache[A1]["origen"]["pais"] == "US" and cache[A1]["origen"]["wikidata"] == "Q123" and cache[A1]["fuente_ficha"] == "volcado" and cache[A1]["fuente_discografia"] == "volcado"
    assert [d["rg"] for d in cache[A1]["discografia"]] == ["rg1", "rg2"] and cache[A2]["discografia"][0]["tipo"] == "EP"
    assert cache[A1]["rg_total"] == cache[A1]["rg_leidos"] == 2 and "truncada" not in cache[A1]
    # N9.538: fichas viejas y discografías de una sola página se rehacen todas de la copia aunque el tope de peticiones ya esté gastado
    for e in cache.values():
        e.pop("wd_visto"), e.pop("rg_total"), e.update(discografia=[])
    json.dump(cache, open(tmp_path / "artistas.json", "w"))
    artistas._discografias({**c, "wd_max_por_ejecucion": 0}, R, discos, Nav())
    cache = json.load(open(tmp_path / "artistas.json"))
    assert Nav.llamadas == [] and all(e["wd_visto"] == artistas_ficha.VERSION_FICHA and "rg_total" in e and e["discografia"] for e in cache.values())


def test_los_mas_escuchados_van_antes_que_los_demas(tmp_path, monkeypatch):
    """N9.538: por orden de identificador, The Strokes y U2 se quedaban sin discografía ni biografía al acabarse los minutos."""
    from scraper import artistas_textos
    json.dump({"lb": {"f2": 900, "a1": 5}}, open(tmp_path / "fama.json", "w"))
    vistos = []

    class Nav:
        registro_guardado = staticmethod(lambda url: None)

        def get(self, url, **k):
            vistos.append(url)
            raise ConnectionError("sin red en la prueba")
    monkeypatch.setattr(artistas, "_taxonomia", lambda R: None)
    R = {"cache_artistas": str(tmp_path / "artistas.json"), "fama_artistas": str(tmp_path / "fama.json"), "cache_bio_artistas": str(tmp_path / "bio.json")}
    artistas._discografias({}, R, [{"mbid_artistas": [m]} for m in ("a1", "a1", "b7", "f2")], Nav())
    orden = [m for u in vistos if "/artist/" in u for m in ("a1", "b7", "f2") if m in u]
    assert orden == ["f2", "a1", "b7"]
    lotes = []
    monkeypatch.setattr(artistas_textos.W, "traer_lote", lambda nav, lote, url: lotes.append(list(lote)) or {})
    artistas_textos.biografias({"rutas": R, "artistas": {"biografia": {"maximo": 2, "sparql": {"activo": True}}}},
                               {m: {"origen": {"wikidata": q}} for m, q in (("a1", "Q100"), ("b7", "Q20"), ("f2", "Q9"))}, Nav())
    assert lotes == [["Q9", "Q100"]]


def test_descarga_en_streaming_de_los_dos_volcados_sin_red_real(volcados, tmp_path, monkeypatch):
    """El camino del workflow (`volcado_mb artistas`): flujos de red simulados con los dos tar.xz pequeños; nada se baja de verdad."""
    from scraper import volcado_mb

    class R:
        def __init__(self, ruta):
            self.raw = open(ruta, "rb")
        def close(self):
            self.raw.close()

    class Nav:
        pedidas = []
        def flujo(self, url):
            Nav.pedidas.append(url)
            return R(volcados[0] if url.endswith("artist.tar.xz") else volcados[1])

    cfg = _cfg()
    cfg["volcados"]["artistas"]["minimo_filas"] = cfg["volcados"]["grupos"]["minimo_filas"] = 1
    salida = tmp_path / "vol.jsonl.gz"
    assert volcado_mb._construir_secuencial(Nav(), cfg, "20261219-001001", {A1, A2}, {"sin pareja"}, str(salida)) == 0
    assert [u.rsplit("/", 1)[1] for u in Nav.pedidas] == ["artist.tar.xz", "release-group.tar.xz"]
    ind = volcado_mb.IndiceArtistas.cargar(str(salida))
    assert ind.volcado == "20261219-001001" and len(ind.grupos(A1)) == 2
    # un volcado por debajo del mínimo: código 1 y el índice anterior intacto
    antes = salida.read_bytes()
    cfg["volcados"]["artistas"]["minimo_filas"] = 1000
    assert volcado_mb._construir_secuencial(Nav(), cfg, "otro", {A1}, set(), str(salida)) == 1 and salida.read_bytes() == antes


def test_ids_y_nombres_salen_de_los_discos_y_de_lo_resuelto(tmp_path):
    from scraper.volcado_mb import ids_y_nombres
    (tmp_path / "d.json").write_text(json.dumps([{"artista": "Con", "mbid_artistas": [A1]}, {"artista": "Los Sin Mbid"}]))
    (tmp_path / "b.json").write_text(json.dumps({"x": {"m": A2}, "y": {"m": None}}))
    R = {"discos": str(tmp_path / "d.json"), "cache_artistas_busqueda": str(tmp_path / "b.json"), "cache_artistas": str(tmp_path / "no.json")}
    assert ids_y_nombres({"rutas": R}) == ({A1, A2}, {"los sin mbid"})
