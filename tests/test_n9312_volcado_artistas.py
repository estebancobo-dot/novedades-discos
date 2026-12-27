"""N9.312: el volcado de artistas (artist.tar.xz y release-group.tar.xz) como fuente primaria de ficha y discografía.
Todo con un volcado MINÚSCULO sintético en tmp_path: no se descarga nada."""
import gzip
import io
import json
import shutil
import sqlite3
import tarfile
from types import SimpleNamespace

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
                          {"type": "bandcamp", "target-type": "url", "url": {"resource": "https://a.bandcamp.com/"}},
                          {"type": "social network", "target-type": "url", "url": {"resource": "https://www.instagram.com/a"}},
                          {"type": "lyrics", "target-type": "url", "url": {"resource": "https://genius.com/a"}}]}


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
    rgs = [_rg(1, A1), _rg(2, A1, fecha="2020"), _rg(3, A2, tipo="EP"), _rg(5, A1, tipo="Single"), _rg(4, "a9999999-0000-0000-0000-000000000009")]
    return _tar(tmp_path / "artist.tar.xz", arts), _tar(tmp_path / "release-group.tar.xz", rgs)


def _cfg():
    from scraper.config import cargar_yaml
    cfg = cargar_yaml("data/volcados.yaml")
    assert min(v["minimo_filas"] for v in cfg["volcados"].values()) >= 100000
    for v in cfg["volcados"].values():
        v["minimo_filas"] = 1
    return cfg


@pytest.fixture
def indice(volcados, tmp_path):
    from scraper.volcado_artistas import IndiceArtistas, construir
    cfg = _cfg()
    salida = tmp_path / "vol.db"
    cuentas = construir(cfg, {"artistas": volcados[0], "grupos": volcados[1]}, {A1, A2}, str(salida), "20261219-001001")
    return SimpleNamespace(ruta=salida, ind=IndiceArtistas.cargar(str(salida)), cuentas=cuentas, cfg=cfg)


def test_extraer_se_queda_con_los_pedidos_y_recorta(volcados):
    from scraper.volcado_artistas import extraer
    from scraper.volcado_mb import lineas_volcado
    cfg, vistos = _cfg()["volcados"], []
    art = {f["id"]: f for _, f in extraer(lineas_volcado(str(volcados[0])), cfg["artistas"], {A1, A2}, lambda r: vistos.append(r["name"]))}
    assert set(art) == {A1, A2} and vistos == ["Los Conocidos", "Otro Grupo", "Sin Pareja", "Ajeno"]
    assert set(art[A1]) == {"id", "name", "sort-name", "type", "country", "area", "begin-area", "life-span", "genres", "tags", "relations"}
    assert [r["type"] for r in art[A1]["relations"]] == ["member of band", "wikidata", "bandcamp", "social network"]      # la letra de las canciones, fuera
    grupos = list(extraer(lineas_volcado(str(volcados[1])), cfg["grupos"], {A1, A2}))
    assert [(de, g["id"]) for de, g in grupos] == [([A1], "rg1"), ([A1], "rg2"), ([A2], "rg3")]                    # el sencillo rg5 no
    assert set(grupos[0][1]) == {"id", "title", "first-release-date", "primary-type"}


def test_el_indice_da_ficha_discos_y_a_quien_corresponde_cada_nombre(indice):
    ind = indice.ind
    assert indice.cuentas == {"artistas": 2, "grupos": 3, "nombres": 5, "volcado": "20261219-001001"} and ind.volcado == "20261219-001001" and ind.edad_dias() == 0
    assert ind.ficha(A1)["name"] == "Los Conocidos" and A1 in ind and A3 not in ind and len(ind) == 2 and ind.ficha(A3) is None and "nadie" not in ind and ind.ficha("nadie") is None
    assert [g["id"] for g in ind.grupos(A1)] == ["rg1", "rg2"] and ind.grupos(A3) == []
    # los nombres son los de todo MusicBrainz, con sus alias: [] quiere decir que no está
    assert ind.por_nombre("The Otros") == ind.por_nombre("otro grupo") == [A2] and ind.por_nombre("sin pareja") == [A3] and ind.por_nombre("zzz") == ind.por_nombre("") == []


@pytest.mark.parametrize("volcado", ["artistas", "grupos"])
def test_con_menos_filas_de_las_debidas_se_queda_el_indice_anterior(volcados, indice, volcado):
    from scraper.volcado_artistas import construir
    antes = indice.ruta.read_bytes()
    indice.cfg["volcados"][volcado]["minimo_filas"] = 100
    with pytest.raises(ValueError, match=volcado):
        construir(indice.cfg, {"artistas": volcados[0], "grupos": volcados[1]}, {A1}, str(indice.ruta), "otro")
    assert indice.ruta.read_bytes() == antes and not list(indice.ruta.parent.glob("*.nuevo"))


def test_un_indice_cortado_viejo_o_ausente_no_se_carga(indice, tmp_path):
    from scraper.volcado_artistas import IndiceArtistas
    (tmp_path / "corto.db").write_bytes(indice.ruta.read_bytes()[:3000])
    (tmp_path / "viejo.db").write_bytes(gzip.compress(b'{"_cabecera": {}}'))
    otro = shutil.copy(indice.ruta, tmp_path / "otro.db")
    with sqlite3.connect(otro) as db:
        db.execute("UPDATE meta SET v = '1' WHERE k = 'formato'")
    assert [IndiceArtistas.cargar(str(tmp_path / n)) for n in ("corto.db", "viejo.db", "otro.db", "no.db")] == [None] * 4


def test_si_falta_el_indice_se_avisa(tmp_path, capsys):
    """Sin él cada artista va por la API, a uno por segundo (26-dic: 2 h 50 min), y la carga no decía por qué."""
    from datetime import date
    assert artistas._indice_volcado({}, {"indice_volcado_artistas": str(tmp_path / "no.db")}, date(2026, 12, 27)) is None
    assert "::warning title=Falta el índice de artistas" in capsys.readouterr().out


def test_artistas_no_consulta_musicbrainz_para_los_que_estan_en_el_indice(indice, tmp_path, monkeypatch):
    class Nav:
        llamadas = []
        registro_guardado = staticmethod(lambda url: None)

        def get(self, url, **k):
            Nav.llamadas.append(url)
            raise ConnectionError("sin red en la prueba")

    discos = [{"artista": "Los Conocidos", "mbid_artistas": [A1]}, {"artista": "Otro Grupo", "mbid_artistas": [A2]}]
    R = {"cache_artistas": str(tmp_path / "artistas.json"), "indice_volcado_artistas": str(indice.ruta)}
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
        e.pop("wd_visto"), e.pop("rg_total"), e.pop("copia_discografia"), e.update(discografia=[])
    json.dump(cache, open(tmp_path / "artistas.json", "w"))
    artistas._discografias({**c, "wd_max_por_ejecucion": 0}, R, discos, Nav())
    cache = json.load(open(tmp_path / "artistas.json"))
    assert Nav.llamadas == [] and all(e["wd_visto"] == artistas_ficha.VERSION_FICHA and "rg_total" in e and e["discografia"] for e in cache.values())
    # N9.690: leída hoy de una copia anterior y a cero (Beastie Boys): con otra copia se relee, sin esperar los 60 días y sin preguntar
    for e in cache.values():
        e.update(discografia=[], rg_total=0, rg_leidos=0, copia_discografia="20000101-000000")
    json.dump(cache, open(tmp_path / "artistas.json", "w"))
    artistas._discografias(c, R, discos, Nav())
    cache = json.load(open(tmp_path / "artistas.json"))
    assert Nav.llamadas == [] and all(e["discografia"] and e["copia_discografia"] > "2026" for e in cache.values())


def test_la_recogida_toma_el_artista_de_la_copia_sin_preguntar(indice, tmp_path):
    """N9.675: cada artista nuevo era una pregunta a MusicBrainz, aunque la copia lo trajera."""
    from scraper.musicbrainz import MusicBrainz

    class Nav:
        def get(self, url, **k):
            raise AssertionError(f"no hacía falta pedir {url}")
    mb = MusicBrainz(Nav(), str(tmp_path / "mb.json"), fichas=indice.ind)
    a = mb.artista(A1)
    assert a == {"nombre": "Los Conocidos", "pais": "US", "generos": ["country rock"], "etiquetas": ["rock"], "volcado": "20261219-001001",
                 "enlaces": {"wikidata": "https://www.wikidata.org/wiki/Q123", "bandcamp": "https://a.bandcamp.com/", "instagram": "https://www.instagram.com/a"}} and mb.artista(A1) == a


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
    """El camino del workflow (`python -m scraper.volcado_artistas`): flujos de red simulados con los dos tar.xz pequeños; nada se baja de verdad."""
    from scraper import volcado_artistas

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
    salida = tmp_path / "vol.db"
    assert volcado_artistas.bajar_y_construir(Nav(), cfg, "20261219-001001", {A1, A2}, str(salida)) == 0
    assert [u.rsplit("/", 1)[1] for u in Nav.pedidas] == ["artist.tar.xz", "release-group.tar.xz"]
    ind = volcado_artistas.IndiceArtistas.cargar(str(salida))
    assert ind.volcado == "20261219-001001" and len(ind.grupos(A1)) == 2
    # un volcado por debajo del mínimo: código 1 y el índice anterior intacto
    antes = salida.read_bytes()
    cfg["volcados"]["artistas"]["minimo_filas"] = 1000
    assert volcado_artistas.bajar_y_construir(Nav(), cfg, "otro", {A1}, str(salida)) == 1 and salida.read_bytes() == antes


def test_van_los_artistas_con_disco_reciente_y_los_nuestros(tmp_path, capsys):
    from scraper.volcado_artistas import ids_que_interesan
    from scraper.volcado_mb import escribir_reducido
    (tmp_path / "d.json").write_text(json.dumps([{"artista": "Con", "mbid_artistas": [A1]}, {"artista": "Los Sin Mbid"}]))
    (tmp_path / "b.json").write_text(json.dumps({"x": {"m": A2}, "y": {"m": None}}))
    escribir_reducido([_rg(1, A3), _rg(2, A1)], str(tmp_path / "mb.gz"))
    R = {"discos": str(tmp_path / "d.json"), "cache_artistas_busqueda": str(tmp_path / "b.json"), "cache_artistas": str(tmp_path / "no.json"), "indice_volcado_mb": str(tmp_path / "mb.gz")}
    assert ids_que_interesan({"rutas": R}) == {A1, A2, A3} and "2 artistas nuestros y 1 más" in capsys.readouterr().out
    assert ids_que_interesan({"rutas": {**R, "indice_volcado_mb": str(tmp_path / "no.gz")}}) == {A1, A2} and "!! Sin el índice de discos" in capsys.readouterr().out
