"""N9.310: el índice del volcado trae etiquetas, géneros, fecha, tipo y crédito del artista; con él, radar_musicbrainz no llama a musicbrainz.org."""
import datetime as dt
import io
import json
import lzma
import tarfile

import pytest

HOY = dt.date(2026, 3, 10)


def _rg(i, fecha, tags=(), tipo="Album", sec=(), artista=None, pais="US"):
    return {"id": f"rg{i:03d}", "title": f"Disco {i}", "primary-type": tipo, "secondary-types": list(sec), "first-release-date": fecha,
            "tags": [{"name": t, "count": 2} for t in tags], "genres": [{"name": t, "count": 1} for t in tags[:1]],
            "artist-credit": [{"name": artista or f"Grupo {i}", "joinphrase": "",
                               "artist": {"id": f"art{i:03d}", "country": pais, "genres": [{"name": "country rock", "count": 3}]}}]}


MUESTRA = [_rg(1, "2026-03-05", ["synthwave"]), _rg(2, "2026-03-06", ["pop"]), _rg(3, "2026-03-07", [], artista="Conocido"),
           _rg(4, "2026-03-08", ["synthwave"], sec=["Live"]), _rg(5, "2026-03-09", ["synthwave"], tipo="EP"),
           _rg(6, "2025-12-01", ["synthwave"]), _rg(7, "2026-04", ["synthwave"]), _rg(8, "2026", ["synthwave"])]


def _volcado(tmp_path, filas):
    datos = ("\n".join(json.dumps(f) for f in filas) + "\n").encode()
    p = tmp_path / "release-group.tar.xz"
    with tarfile.open(p, "w:xz") as t:
        info = tarfile.TarInfo("mbdump/release-group")
        info.size = len(datos)
        t.addfile(info, io.BytesIO(datos))
    return p


def _indice(tmp_path):
    from scraper.volcado_mb import escribir_reducido, lineas_volcado
    ruta = tmp_path / "indice.jsonl.gz"
    escribir_reducido(lineas_volcado(str(_volcado(tmp_path, MUESTRA))), str(ruta), 2023, {"Album", "EP"})
    return ruta


def test_el_indice_conserva_etiquetas_generos_y_credito_del_artista(tmp_path):
    from scraper.volcado_mb import Indice
    ind = Indice.cargar(str(_indice(tmp_path)))
    fila = ind.por_id("rg001")
    assert fila["tags"] == ["synthwave"] and fila["genres"] == ["synthwave"]
    assert fila["first-release-date"] == "2026-03-05" and fila["primary-type"] == "Album"
    cred = fila["artist-credit"][0]
    assert cred["name"] == "Grupo 1" and cred["artist"] == {"id": "art001", "country": "US", "genres": ["country rock"]}


class _SinRed:
    def get(self, *a, **k):
        raise AssertionError("radar_musicbrainz no debe llamar a musicbrainz.org con el índice")


def _config(tmp_path, ruta):
    return {"rutas": {"indice_volcado_mb": str(ruta)}, "volcados": {"desde_anio": 2023}}


def _cfg():
    return {"id": "radar_musicbrainz", "tipos": "primarytype:album", "dias_adelante": 60, "hilos": 1,
            "etiquetas_disco": ["synthwave"], "desde_indice": True, "tipos_indice": ["Album"]}


def test_radar_con_indice_hace_cero_peticiones(tmp_path, monkeypatch):
    from scraper import radar
    ruta = _indice(tmp_path)
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: (set(), {"conocido"}))
    res = radar.leer_radar(_SinRed(), _cfg(), HOY, dt.date(2026, 3, 1), _config(tmp_path, ruta))
    assert res.paginas == 0 and "índice" in res.detalle
    # synthwave (1), «Conocido» por nombre (3), y los de fecha parcial dentro del rango; fuera: pop, Live, EP, de 2025 y año suelto
    assert sorted(i.mbid for i in res.items) == ["rg001", "rg003", "rg007"]
    it = next(i for i in res.items if i.mbid == "rg001")
    assert (it.artista, it.titulo, it.fecha, it.tipo) == ("Grupo 1", "Disco 1", dt.date(2026, 3, 5), "Album")
    assert it.url.endswith("/release-group/rg001")


def test_el_indice_da_lo_mismo_que_la_api_en_una_muestra(tmp_path, monkeypatch):
    """Equivalencia (≥ 99 % en 300 en la medida real): con las mismas filas, API simulada e índice dan los mismos items."""
    from scraper import radar
    ruta = _indice(tmp_path)
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: ({"art002"}, {"conocido"}))
    filas_api = [r for r in MUESTRA if r["primary-type"] == "Album" and "2026-03-01" <= (r["first-release-date"] + "-01-01")[:10] <= "2026-05-10"]
    monkeypatch.setattr(radar, "_paginas", lambda *a, **k: filas_api)
    cfg_api = dict(_cfg(), desde_indice=False)
    api = radar.leer_radar(object(), cfg_api, HOY, dt.date(2026, 3, 1), _config(tmp_path, ruta))
    monkeypatch.setattr(radar, "_paginas", lambda *a, **k: pytest.fail("no debe pedir a la API"))
    loc = radar.leer_radar(_SinRed(), _cfg(), HOY, dt.date(2026, 3, 1), _config(tmp_path, ruta))
    clave = lambda r: sorted((i.mbid, i.artista, i.titulo, i.fecha, i.tipo) for i in r.items)
    comunes = set(clave(api)) & set(clave(loc))
    assert len(comunes) / max(len(clave(api)), 1) >= 0.99


def test_sin_formato_nuevo_o_con_ventana_anterior_se_usa_la_api(tmp_path, monkeypatch):
    from scraper import radar
    ruta = _indice(tmp_path)
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: (set(), {"conocido"}))
    llamadas = []
    monkeypatch.setattr(radar, "_paginas", lambda *a, **k: llamadas.append(1) or [])
    conf = _config(tmp_path, ruta)
    from scraper.volcado_mb import escribir_reducido
    antiguo = tmp_path / "antiguo.jsonl.gz"                                   # índice de antes: sin etiquetas
    escribir_reducido([{k: v for k, v in r.items() if k not in ("tags", "genres")} for r in MUESTRA], str(antiguo))
    radar.leer_radar(object(), _cfg(), HOY, dt.date(2026, 3, 1), _config(tmp_path, antiguo))
    radar.leer_radar(object(), _cfg(), HOY, dt.date(2020, 1, 1), conf)        # ventana anterior a lo que guarda el índice
    assert llamadas and len(llamadas) >= 2
