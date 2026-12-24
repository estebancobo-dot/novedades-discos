"""N0.20: lector del volcado de MusicBrainz con un paquete diminuto inventado (mismo formato de columnas)."""
import io
import tarfile

import pytest

from scraper import universo


def _tar(tablas):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:bz2") as t:
        for n, filas in tablas.items():
            d = ("\n".join("\t".join(f) for f in filas) + "\n").encode()
            i = tarfile.TarInfo("mbdump/" + n); i.size = len(d); t.addfile(i, io.BytesIO(d))
    b.seek(0)
    return tarfile.open(fileobj=b, mode="r|bz2")


def test_resumen_cuenta_albumes_y_etiquetas_nuestras():
    t = _tar({
        "release_group": [["1", "gid-a", "Disco A", "10", "1", "", "0", "x"], ["2", "gid-b", "Disco B", "11", "1", "", "0", "x"],
                           ["3", "gid-c", "Single C", "10", "2", "", "0", "x"], ["4", "gid-d", "Live D", "10", "1", "", "0", "x"]],
        "release_group_meta": [["1", "1", "2026", "11", "13", "\\N", "0"], ["2", "1", "2026", "11", "20", "\\N", "0"],
                               ["3", "1", "2026", "11", "1", "\\N", "0"], ["4", "1", "2020", "1", "1", "\\N", "0"]],
        "release_group_secondary_type_join": [["2", "6", "x"]],
        "release_group_tag": [["1", "7", "3", "x"], ["1", "8", "1", "x"]],
        "tag": [["7", "country", "5"], ["8", "polka", "1"]],
        "artist_credit": [["10", "Artista Uno", "1"], ["11", "Artista Dos", "1"]],
    })
    r = universo.resumen(*universo.leer([t], 2025), lambda e: e == "country")
    assert r["meses"]["2026-11"] == {"albumes": 1, "con_etiquetas_nuestras": 1}      # B tiene tipo secundario, C es single, D es de 2020
    assert r["discos"][0]["mbid"] == "gid-a" and r["discos"][0]["artista"] == "Artista Uno" and r["discos"][0]["etiquetas"] == ["country"]


def test_una_descarga_cortada_se_vuelve_a_intentar(monkeypatch):
    """El 8-dic se cortó («unexpected end of data») y el recuento del mes se quedó sin hacer hasta relanzarlo a mano."""
    veces = []

    def leer(tar, desde):
        veces.append(1)
        if len(veces) < 3:
            raise tarfile.ReadError("unexpected end of data")
        return "leído"
    monkeypatch.setattr(universo, "leer", leer)
    assert universo._leer_con_reintento([lambda: None], 2025) == "leído" and len(veces) == 3
    veces.clear()
    with pytest.raises(tarfile.ReadError):
        universo._leer_con_reintento([lambda: None], 2025, veces=2)
