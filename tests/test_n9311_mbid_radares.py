"""N9.311: un disco de radar que ya trae su mbid se consulta por gid (una ficha), no con búsqueda Lucene por nombre."""
import datetime as dt
import json

GID = "11111111-2222-3333-4444-555555555555"
FICHA = {"id": GID, "title": "Disco Uno", "primary-type": "Album", "secondary-types": [], "first-release-date": "2026-03-01",
         "artist-credit": [{"name": "Grupo Uno", "joinphrase": "", "artist": {"id": "aaaa"}}]}


class _R:
    estado, desde_cache = 200, False

    def __init__(self, cuerpo):
        self.texto = json.dumps(cuerpo)


class _Nav:
    def __init__(self):
        self.urls = []

    def get(self, url, **k):
        self.urls.append(url)
        return _R(FICHA)


def test_item_guarda_el_mbid_y_el_contrato_lo_sabe():
    from scraper import recoger
    from scraper.lectores import Item
    assert Item("f", "A", "T").mbid is None
    assert "mbid" in recoger.claves_item()


def test_radar_musicbrainz_pone_el_mbid_en_el_item(monkeypatch):
    from scraper import radar
    fila = {"id": GID, "title": "Disco Uno", "primary-type": "Album", "first-release-date": "2026-03-01",
            "artist-credit": [{"name": "Grupo Uno", "artist": {"id": "aaaa"}}]}
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: ({"aaaa"}, set()))
    monkeypatch.setattr(radar, "_paginas", lambda *a, **k: [fila])
    res = radar.leer_radar(None, {"id": "radar_musicbrainz", "hilos": 1}, dt.date(2026, 3, 10), dt.date(2026, 3, 1), {})
    assert [i.mbid for i in res.items] == [GID]


def test_por_gid_no_hace_busqueda_lucene(tmp_path):
    from scraper.musicbrainz import MusicBrainz
    nav = _Nav()
    mb = MusicBrainz(nav, str(tmp_path / "mb.json"))
    r = mb.por_gid(GID, completar=False)
    assert r["rg"] == GID and r["artistas_id"] == ["aaaa"] and r["tipo"] == "Album"
    assert len(nav.urls) == 1 and "query=" not in nav.urls[0] and GID in nav.urls[0]
    assert mb.por_gid(GID, completar=False) == r and len(nav.urls) == 1        # la segunda sale de la caché


def test_por_gid_usa_el_indice_local_sin_red(tmp_path):
    from scraper.musicbrainz import MusicBrainz
    from scraper.volcado_mb import Indice, indexar
    nav = _Nav()
    mb = MusicBrainz(nav, str(tmp_path / "mb.json"), local=Indice(indexar([FICHA])))
    assert mb.por_gid(GID, completar=False)["rg"] == GID and nav.urls == []


def test_recoger_elige_el_mbid_del_grupo():
    from scraper import recoger
    from scraper.lectores import Item
    a, b = Item("f1", "A", "T"), Item("f2", "A", "T", mbid=GID)
    assert recoger.mbid_rg_de({"items": [a, b]}) == GID and recoger.mbid_rg_de({"items": [a]}) is None
