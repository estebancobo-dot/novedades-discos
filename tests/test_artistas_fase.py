"""N9.86: caducidad escalonada, tope de recarga por wd_visto, fallos no repetidos, parecidos desde main y aviso por bloqueo."""
import datetime as dt
import json

from scraper import artistas
from scraper import artistas_ficha
from scraper.http import Bloqueado


def test_caducidad_escalonada():
    hoy = dt.date(2026, 12, 20)
    f = (hoy - dt.timedelta(days=61)).isoformat()
    sin = artistas_ficha.caducado(f, 60, "x", hoy, 0)
    assert sin
    r = [artistas_ficha.caducado(f, 60, f"m{i}", hoy, 14) for i in range(200)]
    assert 0 < sum(r) < 200            # se reparte: unos caducan y otros aún no
    assert artistas_ficha.caducado(None, 60, "x", hoy, 14)


def _montar(tmp_path, monkeypatch, cache, respuestas, bloquear=False):
    cfg = {"artistas": {"wd_max_por_ejecucion": 1, "popularidad": {"activo": False}, "fama": {"activo": False},
                        "parecidos": {"activo": False}},
           "rutas": {"discos": "d.json", "cache_artistas": "c.json", "artistas": "a.json"},
           "identificacion": {"user_agent_musicbrainz": "t"}}
    monkeypatch.setattr(artistas, "cargar_config", lambda: cfg)
    monkeypatch.setattr(artistas, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "d.json").write_text(json.dumps([{"mbid_artistas": ["A"]}, {"mbid_artistas": ["A"]}, {"mbid_artistas": ["B"]}]))
    (tmp_path / "c.json").write_text(json.dumps(cache))
    llamadas = []

    class Pag:
        def __init__(s, t): s.estado, s.texto = (200, t) if t else (404, "")

    class Nav:
        def __init__(s, *a): pass
        def _ruta_cache(s, u): return str(tmp_path / "nada")
        def get(s, url, **k):
            llamadas.append(url)
            if bloquear:
                raise Bloqueado("403")
            return Pag(respuestas(url))
    monkeypatch.setattr(artistas, "Navegador", Nav)
    return llamadas


def test_wd_tope_y_fallo(tmp_path, monkeypatch):
    hoy = dt.date.today().isoformat()
    cache = {"A": {"origen": {}, "fecha_discografia": hoy}, "B": {"origen": {}, "fecha_discografia": hoy}}
    ll = _montar(tmp_path, monkeypatch, cache,
                 lambda u: None if "artist/B" in u else json.dumps({"name": "A", "type": "Group"}))
    assert artistas.main([]) == 0
    fichas = [u for u in ll if "/artist/" in u]
    assert len(fichas) == 1 and "/artist/A" in fichas[0]        # tope 1 y el de más discos primero
    c = json.load(open(tmp_path / "c.json"))
    assert c["A"]["wd_visto"] and "fallo" not in c["A"]


def test_fallo_no_se_repite_y_bloqueo_avisa(tmp_path, monkeypatch):
    hoy = dt.date.today().isoformat()
    ll = _montar(tmp_path, monkeypatch, {"A": {"fallo": hoy, "fecha_discografia": hoy}}, lambda u: None)
    artistas.main([])
    assert not any("/artist/A" in u for u in ll)
    ll = _montar(tmp_path, monkeypatch, {}, lambda u: None, bloquear=True)
    assert artistas.main([]) == 1
