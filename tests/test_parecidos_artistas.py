"""N9.31: artistas parecidos de ListenBrainz (guardado, límite por ejecución, parada ante 429, solo los que están en la web)."""
import scraper.artistas as A
from scraper import artistas_parecidos


def _cfg(tmp_path, maximo=2):
    return {"rutas": {"parecidos_artistas": str(tmp_path / "p.json")}, "identificacion": {"user_agent_musicbrainz": "t/1"},
            "artistas": {"parecidos": {"activo": True, "maximo": maximo, "pausa": 0, "refrescar_dias": 90, "guardar": 2, "algoritmo": "alg"}}}


DISCOS = [{"mbid_artistas": [m]} for m in ("a", "b", "c")]


def test_guarda_parecidos_y_respeta_el_maximo(tmp_path, monkeypatch):
    llamadas = []
    def falso(nav, url, cuerpo=None):
        llamadas.append(url)
        return [{"artist_mbid": "x", "name": "X"}, {"artist_mbid": "y", "name": "Y"}, {"artist_mbid": "z", "name": "Z"}]
    monkeypatch.setattr(artistas_parecidos, "_json_lb", falso)
    monkeypatch.setattr(artistas_parecidos, "ruta", lambda r: r)
    d = artistas_parecidos.parecidos_artistas(_cfg(tmp_path), DISCOS, None)
    assert len(llamadas) == 2 and all("algorithm=alg" in u for u in llamadas)      # máximo 2 por ejecución
    assert d["a"]["p"] == [{"m": "x", "n": "X"}, {"m": "y", "n": "Y"}]               # guarda 2
    d = artistas_parecidos.parecidos_artistas(_cfg(tmp_path), DISCOS, None)                                  # la siguiente sigue por el que falta
    assert set(d) == {"a", "b", "c"} and len(llamadas) == 3


def test_para_ante_429(tmp_path, monkeypatch):
    n = []
    def falso(nav, url, cuerpo=None):
        n.append(1); raise A.Bloqueado("HTTP 429")
    monkeypatch.setattr(artistas_parecidos, "_json_lb", falso)
    monkeypatch.setattr(artistas_parecidos, "ruta", lambda r: r)
    artistas_parecidos.parecidos_artistas(_cfg(tmp_path, 5), DISCOS, None)
    assert len(n) == 1
