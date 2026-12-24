"""N9.657d: discos nuevos sacados de los titulares de las revistas y del índice de MusicBrainz (scraper/titulares.py), sin peticiones."""
import datetime as dt
import json

import pytest

from scraper import titulares as T
from scraper.config import cargar_config
from scraper.volcado_mb import escribir_reducido

HOY = dt.date(2026, 12, 24)


def grupo(n, artista, titulo, fecha="2026-05-01", tipo="Album", sec=(), quien=None, **k):
    return {"id": f"rg{n}", "title": titulo, "primary-type": tipo, "secondary-types": list(sec), "first-release-date": fecha, "tags": [{"name": "doom metal"}],
            "artist-credit": [{"name": artista, "artist": {"id": quien or f"a-{artista}", "name": artista}}], **k}


@pytest.fixture
def leer(tmp_path):
    cfg = cargar_config()
    cfg["rutas"] = {**cfg["rutas"], "indice_volcado_mb": str(tmp_path / "mb.gz"), "discos": str(tmp_path / "d.json")}
    cfg["busqueda_inversa"] = {**cfg["busqueda_inversa"], "carpeta": str(tmp_path / "r"), "fuentes": [], "solo_titulares": [{"id": "wp", "nombre": "WP", "web": "https://wp.example"}],
                               "por_mapa": [{"id": "mapa", "nombre": "Mapa", "mapa": ["https://m.example/s.xml"], "resena": "/review/"}]}
    (tmp_path / "r").mkdir()

    def f(posts, grupos, discos=(), wp=(), **fuente):
        (tmp_path / "r" / "mapa.json").write_text(json.dumps({"posts": [{"url": f"https://m.example/review/{i}", "titular": t, "fecha": None, "visto": v} for i, (t, v) in enumerate(posts)]}))
        (tmp_path / "r" / "wp.json").write_text(json.dumps({"posts": [{"url": f"https://wp.example/{i}", "titular": t, "fecha": "2026-05-02", "categorias": c} for i, (t, c) in enumerate(wp)]}))
        if grupos is not None:
            escribir_reducido(grupos, str(tmp_path / "mb.gz"))
        (tmp_path / "d.json").write_text(json.dumps(list(discos)))
        return T.leer_titulares(None, {"id": "titulares_revistas", **fuente}, HOY, None, cfg)
    return f


def test_solo_salen_los_albumes_de_estos_anios_que_una_revista_resena(leer):
    r = leer([("neon macaw letters to nora album review", "2026-05-02"), ("roar by iron vale album review", "2026-05-02"), ("neon macaw announce tour", "2026-05-02"),
              ("old ghost first light", "2026-05-02"), ("small one short ep", "2026-05-02"), ("live band on stage", "2026-05-02"), ("run the jewels run the jewels 3", "2026-05-02")],
             [grupo(1, "Neon Macaw", "Letters to Nora"), grupo(2, "Iron Vale", "Roar", "2025-03-01"), grupo(3, "Old Ghost", "First Light", "2019-03-01"),
              grupo(4, "Small One", "Short", tipo="EP"), grupo(5, "Live Band", "On Stage", sec=["Live"]), grupo(6, "Rún", "Rún"), grupo(7, "Neon Macaw", "Tour")])
    assert {(i.artista, i.titulo, i.fecha, i.mbid, i.genero) for i in r.items} == {("Neon Macaw", "Letters to Nora", dt.date(2026, 5, 1), "rg1", "doom metal"),
                                                                                    ("Iron Vale", "Roar", dt.date(2025, 3, 1), "rg2", "doom metal")}
    assert r.leidas == 7 and "mapa 2" in r.detalle


def test_dos_artistas_con_el_mismo_nombre_y_disco_no_se_adivina(leer):
    assert not leer([("neon macaw letters", "2026-05-02")], [grupo(1, "Neon Macaw", "Letters", quien="x"), grupo(2, "Neon Macaw", "Letters", quien="y")]).items
    assert len(leer([("neon macaw letters", "2026-05-02")], [grupo(1, "Neon Macaw", "Letters"), grupo(2, "Neon Macaw", "Letters")]).items) == 1


def test_lo_que_ya_trae_otra_fuente_no_se_repite_y_lo_suyo_no_desaparece(leer):
    de = lambda *f: [{"id": "d", "artista": "Neon Macaw", "titulo": "Letters", "fecha": "2026-05-01", "mbid": "rg1", "fuentes": [{"id": x} for x in f]}]
    n = lambda d: len(leer([("neon macaw letters", "2026-05-02")], [grupo(1, "Neon Macaw", "Letters")], d).items)
    assert n([]) == 1 and n(de("klof")) == 0 and n(de("klof", "titulares_revistas")) == 0 and n(de("titulares_revistas")) == 1


def test_en_una_revista_de_wordpress_manda_la_seccion(leer):
    r = leer([], [grupo(1, "Neon Macaw", "Letters"), grupo(2, "Iron Vale", "Roar")], wp=[("Neon Macaw – Letters", ["album-reviews"]), ("Iron Vale – Roar", ["news"])])
    assert [i.titulo for i in r.items] == ["Letters"]


def test_solo_el_anio_y_ventana_corta(leer):
    posts = [("neon macaw letters", "2026-12-20"), ("iron vale roar", "2026-12-20")]
    g = [grupo(1, "Neon Macaw", "Letters", "2026"), grupo(2, "Iron Vale", "Roar", "2026-12-18")]
    assert {i.titulo: i.fecha for i in leer(posts, g).items} == {"Letters": None, "Roar": dt.date(2026, 12, 18)}
    assert [i.titulo for i in leer(posts, g, dias_atras=28).items] == ["Roar"]


def test_sin_titulares_o_sin_indice_se_dice(leer):
    assert "sin titulares" in leer([], []).detalle
    with pytest.raises(ConnectionError, match="índice de MusicBrainz"):
        leer([("neon macaw letters", "2026-05-02")], None)
