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
