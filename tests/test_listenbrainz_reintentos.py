"""11-dic: los lotes de ListenBrainz que se cortan (Errno 104) se reintentan en vez de perderse."""
import io
import json
import urllib.request

from scraper import artistas


def test_reintenta_tras_un_corte(monkeypatch):
    llamadas = []

    class Resp(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def falso(req, timeout=0):
        llamadas.append(1)
        if len(llamadas) < 3:
            raise ConnectionResetError(104, "Connection reset by peer")
        return Resp(json.dumps([{"artist_mbid": "x", "total_user_count": 5}]).encode())

    monkeypatch.setattr(urllib.request, "urlopen", falso)
    monkeypatch.setattr(artistas.time, "sleep", lambda s: None)
    assert artistas._abrir_con_reintentos(object())[0]["total_user_count"] == 5 and len(llamadas) == 3


def test_si_siempre_falla_lanza_el_ultimo_error(monkeypatch):
    def falso(req, timeout=0):
        raise ConnectionResetError(104, "reset")
    monkeypatch.setattr(urllib.request, "urlopen", falso)
    monkeypatch.setattr(artistas.time, "sleep", lambda s: None)
    try:
        artistas._abrir_con_reintentos(object())
        assert False
    except ConnectionResetError:
        pass
