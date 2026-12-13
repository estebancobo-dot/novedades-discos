"""Prototipo del volcado de MusicBrainz (A6/R5): lectura en streaming de un .tar.xz y emparejado exacto."""
import io
import json
import lzma
import tarfile

from scraper.volcado_mb import indexar, lineas_volcado


def _volcado(tmp_path, n=50):
    filas = [{"id": f"id{i}", "title": f"Disco {i}", "primary-type": "Album", "first-release-date": "2026",
              "artist-credit": [{"name": f"Artista {i}", "joinphrase": ""}]} for i in range(n)]
    datos = ("\n".join(json.dumps(f) for f in filas) + "\n").encode()
    p = tmp_path / "release-group.tar.xz"
    with tarfile.open(p, "w:xz") as t:
        info = tarfile.TarInfo("mbdump/release-group")
        info.size = len(datos)
        t.addfile(info, io.BytesIO(datos))
    return p, filas


def test_lee_y_empareja(tmp_path):
    p, filas = _volcado(tmp_path)
    idx = indexar(lineas_volcado(str(p), trozo=64))
    assert sum(len(v) for v in idx.values()) == len(filas)
    assert idx[("disco 7", "artista 7")][0]["id"] == "id7"


def test_un_trozo_cortado_no_falla(tmp_path):
    p, filas = _volcado(tmp_path, 3000)
    corto = tmp_path / "parte.xz"
    corto.write_bytes(p.read_bytes()[: p.stat().st_size // 3])
    leidos = list(lineas_volcado(str(corto), trozo=4096))
    assert 0 < len(leidos) < 3000 and leidos[0]["id"] == "id0"


def test_indice_reducido_se_guarda_se_carga_y_empareja_sin_api(tmp_path):
    from scraper.musicbrainz import MusicBrainz
    from scraper.volcado_mb import buscar_local, cargar_indice, guardar_indice
    p, filas = _volcado(tmp_path, 20)
    idx = indexar(lineas_volcado(str(p), trozo=64))
    ruta = tmp_path / "indice.jsonl.gz"
    assert guardar_indice(idx, str(ruta)) == 20 and not (tmp_path / "indice.jsonl.gz.tmp").exists()
    idx2 = cargar_indice(str(ruta))
    mb = MusicBrainz.__new__(MusicBrainz)
    mb.umbral = 0.86
    r = buscar_local(idx2, "Artista 7", "Disco 7", mb._elegir)
    assert r["rg"] == "id7" and r["tipo"] == "Album" and r["primera_fecha"] == "2026" and r["puntuacion"] > 0.9
    # sin pareja exacta no hay respuesta (se iría a la API): el índice nunca dice «no encontrado»
    assert buscar_local(idx2, "Nadie", "Nada", mb._elegir) is None


def test_flujo_cortado_falla_si_se_exige_el_final(tmp_path):
    """A6: una descarga cortada no puede dar un índice «bueno» a medias."""
    import pytest

    from scraper.volcado_mb import lineas_flujo
    p, _ = _volcado(tmp_path, 3000)
    entero = p.read_bytes()
    assert len(list(lineas_flujo(io.BytesIO(entero), trozo=4096, exigir_fin=True))) == 3000
    with pytest.raises(Exception):
        list(lineas_flujo(io.BytesIO(entero[: len(entero) // 2]), trozo=4096, exigir_fin=True))


def test_escribir_reducido_filtra_por_tipo_y_anio_y_se_lee_con_cargar_indice(tmp_path):
    from scraper.volcado_mb import cargar_indice, escribir_reducido
    rgs = [
        {"id": "a", "title": "Nuevo", "primary-type": "Album", "first-release-date": "2025-03-01", "artist-credit": [{"name": "X", "joinphrase": "", "artist": {"id": "x1", "aliases": ["basura"]}}]},
        {"id": "b", "title": "Viejo", "primary-type": "Album", "first-release-date": "1999", "artist-credit": [{"name": "X"}]},
        {"id": "c", "title": "Sencillo", "primary-type": "Single", "first-release-date": "2025", "artist-credit": [{"name": "X"}]},
        {"id": "d", "title": "Sin fecha", "primary-type": "EP", "artist-credit": [{"name": "X"}]},
    ]
    ruta = str(tmp_path / "i.jsonl.gz")
    assert escribir_reducido(iter(rgs), ruta, 2023, {"Album", "EP"}) == (4, 2) and not (tmp_path / "i.jsonl.gz.tmp").exists()
    idx = cargar_indice(ruta)
    assert sorted(f["id"] for v in idx.values() for f in v) == ["a", "d"]
    assert idx[("nuevo", "x")][0]["artist-credit"][0]["artist"] == {"id": "x1"}          # sin alias ni nada más


def test_musicbrainz_usa_el_indice_antes_de_la_api_y_no_inventa_no_encontrado(tmp_path):
    from scraper.musicbrainz import MusicBrainz
    from scraper.volcado_mb import Indice, indexar

    class SinRed:
        def get(self, *a, **k):
            raise AssertionError("no debería llamar a la API")

    idx = indexar([{"id": "id9", "title": "Disco 9", "primary-type": "Album", "first-release-date": "2026-01-01",
                    "artist-credit": [{"name": "Artista 9", "joinphrase": "", "artist": {"id": "a9"}}]}])
    mb = MusicBrainz(SinRed(), str(tmp_path / "mb.json"), local=Indice(idx))
    r = mb.buscar("Artista 9", "Disco 9", completar=False)
    assert r["rg"] == "id9" and r["artistas_id"] == ["a9"] and mb.desde_local == 1
    assert mb.cache["rg:artista 9|disco 9"]["rg"] == "id9"
    # sin pareja en el índice se pregunta a la API (aquí cae: None) y no se guarda «no encontrado»
    class Cae:
        def get(self, *a, **k):
            raise ConnectionError("sin red")
    mb2 = MusicBrainz(Cae(), str(tmp_path / "mb2.json"), local=Indice(idx))
    assert mb2.buscar("Otro", "Nada", completar=False) is None and mb2.cache == {}


def test_tope_de_llamadas_reales_de_musicbrainz(tmp_path):
    from scraper.musicbrainz import MusicBrainz

    class R:
        estado, texto, desde_cache = 200, '{"release-groups": []}', False

    class Nav:
        n = 0
        def get(self, *a, **k):
            Nav.n += 1
            return R()

    mb = MusicBrainz(Nav(), str(tmp_path / "mb.json"), max_llamadas=2)
    for i in range(5):
        mb.buscar(f"A{i}", f"T{i}", completar=False)
    assert Nav.n == 2 and mb.llamadas_reales == 2


def test_indice_lee_la_lista_json_de_antes_y_el_jsonl_del_volcado(tmp_path):
    """Un cambio de formato lee lo ya guardado: `Indice.cargar` entiende la lista JSON (`guardar`) y el JSONL (`escribir_reducido`)."""
    from scraper.volcado_mb import Indice, escribir_reducido, indexar
    rgs = [{"id": "r1", "title": "Disco", "primary-type": "Album", "first-release-date": "2026", "artist-credit": [{"name": "Grupo", "joinphrase": "", "artist": {"id": "a1"}}]}]
    lista = tmp_path / "lista.json.gz"
    Indice(indexar(rgs)).guardar(str(lista))
    jsonl = tmp_path / "filas.jsonl.gz"
    escribir_reducido(iter(rgs), str(jsonl))
    for p in (lista, jsonl):
        ind = Indice.cargar(str(p))
        assert len(ind) == 1 and ind.candidatos("Grupo", "Disco")[0]["id"] == "r1"
