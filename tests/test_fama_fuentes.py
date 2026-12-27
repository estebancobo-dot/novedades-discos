"""N9.626: la fama y la popularidad con las webs en marcha, bloqueadas, caídas, sin tiempo y con el cupo gastado (sin red)."""
import datetime as dt
import json
import threading
from types import SimpleNamespace

import pytest

from scraper import artistas_fama as A
from scraper.artistas_estado import Plazo
from scraper.http import Bloqueado, Prohibido

HOY = dt.date.today().isoformat()
HACE = lambda n: (dt.date.today() - dt.timedelta(days=n)).isoformat()


@pytest.fixture(autouse=True)
def _hoy():
    """El día de cada prueba, no el de cuando arrancó la tanda: el 25-dic cruzó la medianoche y seis salieron en rojo."""
    global HOY
    HOY = dt.date.today().isoformat()


class Nav:
    """Contesta con lo que diga `dar(url, cuerpo)`; una excepción se lanza y un número es el estado HTTP."""
    def __init__(self, dar):
        self.dar, self.pedidas = dar, []

    def _r(self, url, cuerpo=None):
        self.pedidas.append(url.split(".com/")[-1] if cuerpo is None else list(cuerpo.values())[0])
        x = self.dar(url, cuerpo)
        if isinstance(x, Exception):
            raise x
        return SimpleNamespace(estado=x if isinstance(x, int) else 200, texto=json.dumps(x))

    def post_json(self, url, cuerpo):
        return self._r(url, cuerpo)

    def get(self, url, **k):
        return self._r(url)


@pytest.fixture(autouse=True)
def _sin_cache(monkeypatch):
    monkeypatch.setattr(A, "_cache_http", lambda nav, url: None)


def _sin_tiempo():
    p = Plazo(1)
    p.cortado = True
    return p


# ------------------------------------------------------------------------------------------------ ListenBrainz
def _lb(dar, n=5, plazo=None, fama=None, **cfg):
    fama, nav = fama or {"lb": {}}, Nav(dar)
    discos = [{"mbid_artistas": [f"m{i}", "invitado"]} for i in range(n)] + [{}, {"mbid_artistas": ["m0"]}]
    return A._fama_lb({"lote": 2, **cfg}, discos, nav, fama, threading.Lock(), plazo), fama, nav.pedidas


def test_oyentes_en_lotes_solo_del_artista_principal():
    motivo, fama, lotes = _lb(lambda u, c: [{"artist_mbid": m, "total_user_count": 9} for m in c["artist_mbids"]] + [{"total_user_count": 1}])
    assert motivo is None and lotes == [["m0", "m1"], ["m2", "m3"], ["m4"]]
    assert fama["lb"] == dict.fromkeys(["m0", "m1", "m2", "m3", "m4"], 9) and fama["lb_fecha"]["m4"] == HOY


@pytest.mark.parametrize("error", [Bloqueado("captcha"), Prohibido("robots")])
def test_si_una_web_bloquea_se_para_a_la_primera_y_se_devuelve_el_motivo(error, tmp_path):
    motivo, fama, lotes = _lb(lambda u, c: error)
    assert motivo == str(error) and len(lotes) == 1 and fama["lb"] == {}
    f = {"dz": {}, "dz_disco": {}}
    nav, d = Nav(lambda u, c: error), [{"deezer": {"id": 1}}, {"deezer": {"id": 2}}]
    assert A._fama_dz({"enlazar_wikidata": False}, d, nav, f, threading.Lock(), str(tmp_path / "f")) == str(error) and len(nav.pedidas) == 1
    f["dz_disco"], nav = {"1": 7, "2": 8}, Nav(lambda u, c: error)
    assert A._fama_dz({"enlazar_wikidata": False}, d, nav, f, threading.Lock(), str(tmp_path / "f")) == str(error) and nav.pedidas == ["artist/7"]


def test_un_lote_sin_respuesta_no_corta_los_demas_y_queda_pendiente():
    plazo = Plazo()
    motivo, fama, lotes = _lb(lambda u, c: 500 if "m2" in c["artist_mbids"] else [{"artist_mbid": m} for m in c["artist_mbids"]], plazo=plazo)
    assert motivo is None and len(lotes) == 3 and fama["lb"] == {"m0": 0, "m1": 0, "m4": 0} and plazo.pendientes == 2


def test_lo_reciente_no_se_vuelve_a_pedir_y_sin_tiempo_no_se_pide_nada():
    fama = {"lb": {"m0": 3}, "lb_fecha": {"m0": HACE(1), "m1": HACE(60)}}
    assert _lb(lambda u, c: [], n=2, fama=fama)[2] == [["m1"]]
    plazo = _sin_tiempo()
    assert _lb(lambda u, c: [], plazo=plazo)[2] == [] and plazo.pendientes == 5


# ------------------------------------------------------------------------------------------------------- Deezer
def _dz(tmp_path, dar, discos, plazo=None, fama=None, **cfg):
    fama, nav = fama or {"dz": {}, "dz_disco": {}}, Nav(dar)
    m = A._fama_dz({"enlazar_wikidata": False, **cfg}, discos, nav, fama, threading.Lock(), str(tmp_path / "f.json"), plazo)
    return m, fama, nav.pedidas


def _web(u, c):
    if "/tracks" in u:
        return {"data": [{"artist": {"id": 7, "name": "Ella"}}]} if "/album/1/" in u else 404
    return {"nb_fan": 50, "name": "Ella", "picture_big": f"https://x/artist/{'a' * 32}/5.jpg"}


def test_del_disco_a_su_artista_y_de_ahi_a_sus_seguidores(tmp_path):
    plazo = Plazo()
    m, fama, pedidas = _dz(tmp_path, _web, [{"artista": "Ella", "deezer": {"id": 1}}, {"deezer": {"id": 2}}, {"artista": "sin Deezer"}], plazo)
    assert pedidas == ["album/1/tracks?limit=100", "artist/7", "album/2/tracks?limit=100"] and m is None and plazo.pendientes == 0
    assert fama == {"dz_disco": {"1": 7}, "dz": {"7": {"fans": 50, "foto": "a" * 32, "n": "Ella", "fecha": HOY}}, "dz_mb": {}, "dz_titulos": {}}


def test_deezer_respeta_el_cupo_el_tiempo_y_la_caducidad(tmp_path):
    ds = [{"deezer": {"id": i}} for i in (1, 2, 3)]
    guardada = lambda dias: {"dz_disco": {"1": 7, "2": 8, "3": 9}, "dz": {"7": {"fans": 1, "foto": "", "fecha": HACE(dias)}}}
    plazo = Plazo()
    assert _dz(tmp_path, _web, ds, plazo, guardada(90), max_consultas_deezer=1)[2] == ["artist/8"] and plazo.pendientes == 1
    assert _dz(tmp_path, _web, ds, None, guardada(91))[2] == ["artist/7", "artist/8", "artist/9"]
    plazo = _sin_tiempo()
    assert _dz(tmp_path, _web, ds, plazo, guardada(91))[2] == [] and plazo.pendientes == 1


def test_un_artista_de_deezer_sin_respuesta_o_borrado_no_corta_los_demas(tmp_path):
    ds = [{"deezer": {"id": i}} for i in (1, 2, 3)]
    fama = {"dz_disco": {"1": 7, "2": 8, "3": 9}, "dz": {}}
    _dz(tmp_path, lambda u, c: ConnectionError("x") if u.endswith("/7") else {"error": {}} if u.endswith("/8") else _web(u, c), ds, None, fama)
    assert list(fama["dz"]) == ["9"]


def test_a_quien_se_queda_sin_foto_se_le_busca_en_wikidata(monkeypatch, tmp_path):
    ds = [{"mbid_artistas": ["con"], "deezer": {"id": 1}}, {"mbid_artistas": ["con"]}, {"mbid_artistas": ["queen"]}, {"mbid_artistas": ["nadie"]}, {}]
    vistos = []
    monkeypatch.setattr(A.W, "deezer_y_foto_por_mbid", lambda nav, ms: vistos.append(ms) or {"queen": {"id": 412}, "con": {"img": "Con.jpg"}})
    fama = {"dz_disco": {"1": 7}, "dz": {"7": {"fans": 1, "foto": "", "n": "Con", "fecha": HOY}}}
    _, fama, pedidas = _dz(tmp_path, _web, ds, None, fama, enlazar_wikidata=True)
    assert vistos == [["con", "queen", "nadie"]] and pedidas == ["artist/412"] and fama["dz"]["412"]["fans"] == 50
    assert fama["dz_mb"] == {"con": {"f": HOY, "img": "Con.jpg"}, "queen": {"f": HOY, "id": 412, "img": ""}, "nadie": {"f": HOY, "img": ""}}
    _dz(tmp_path, _web, ds, None, fama, enlazar_wikidata=True)
    assert len(vistos) == 1                                                     # ya preguntado: no se repite


@pytest.mark.parametrize("fallo,lotes", [(Bloqueado("captcha"), 1), (ConnectionError("x"), 1), (None, 2)])
def test_si_wikidata_falla_no_se_apunta_como_preguntado(monkeypatch, fallo, lotes):
    vistos = []

    def pedir(nav, ms):
        vistos.append(ms)
        if fallo:
            raise fallo
    monkeypatch.setattr(A.W, "deezer_y_foto_por_mbid", pedir)
    fama, ds = {"dz_disco": {}}, [{"mbid_artistas": ["a"]}, {"mbid_artistas": ["b"]}]
    A.enlazar_deezer({"lote_enlace": 1}, None, A.Enlaces(ds, fama, {}), threading.Lock())
    assert len(vistos) == lotes and fama["dz_mb"] == {}


def test_las_dos_webs_se_guardan_en_un_fichero_y_se_puede_apagar(tmp_path):
    cfg = {"rutas": {"fama_artistas": str(tmp_path / "fama.json")}, "artistas": {"fama": {"enlazar_wikidata": False}}}
    ds = [{"artista": "Ella", "mbid_artistas": ["m"], "deezer": {"id": 1}}]
    dar = lambda u, c: [{"artist_mbid": "m", "total_user_count": 4}] if c else _web(u, c)
    f = A.fama_artistas(cfg, ds, Nav(dar))
    assert f["lb"] == {"m": 4} and f["dz"]["7"]["fans"] == 50 and json.loads((tmp_path / "fama.json").read_text()) == f
    cfg["artistas"]["fama"]["activo"], nav = False, Nav(dar)
    assert A.fama_artistas(cfg, ds, nav) == f and nav.pedidas == []


# -------------------------------------------------------------------------------------------------- popularidad
def _pop(tmp_path, dar, n=3, plazo=None, pop=None, est=None, **cfg):
    R = {"popularidad": str(tmp_path / "p.json"), "popularidad_estado": str(tmp_path / "e.json")}
    for k, v in (("p", pop), ("e", est)):
        if v is not None:
            (tmp_path / f"{k}.json").write_text(json.dumps(v))
    nav = Nav(dar)
    m = A._popularidad({"popularidad": {"lote": 1, **cfg}}, R, [{"mbid": f"d{i}"} for i in range(n)] + [{"mbid": "d0"}, {}], nav, plazo)
    return m, *(json.loads((tmp_path / f"{k}.json").read_text()) if (tmp_path / f"{k}.json").exists() else None for k in "pe"), nav.pedidas


def _escuchas(u, c):
    m = c["release_group_mbids"][0]
    return [{"release_group_mbid": m, "total_user_count": 5, "total_listen_count": 80}] if m == "d1" else []


def test_popularidad_distingue_sin_dato_de_no_preguntado(tmp_path):
    plazo = Plazo()
    m, pop, est, lotes = _pop(tmp_path, lambda u, c: 503 if c["release_group_mbids"] == ["d2"] else _escuchas(u, c), plazo=plazo)
    assert m is None and lotes == [["d0"], ["d1"], ["d2"]] and pop == {"d1": {"oyentes": 5, "escuchas": 80}}
    assert est == {"d0": {"f": HOY, "r": "sin_dato"}, "d1": {"f": HOY, "r": "dato"}} and plazo.pendientes == 1
    assert _pop(tmp_path, _escuchas)[3] == [["d2"]]                             # solo se repite el que no contestó


def test_popularidad_bloqueada_para_y_guarda_lo_que_ya_tenia(tmp_path):
    m, pop, est, lotes = _pop(tmp_path, lambda u, c: Bloqueado("captcha") if c["release_group_mbids"] == ["d1"] else _escuchas(u, c))
    assert m == "captcha" and len(lotes) == 2 and list(est) == ["d0"] and pop == {}


def test_popularidad_apagada_sin_tiempo_o_con_dato_de_antes_del_estado(tmp_path):
    assert _pop(tmp_path, _escuchas, activo=False) == (None, None, None, [])
    plazo = _sin_tiempo()
    assert _pop(tmp_path, _escuchas, plazo=plazo)[3] == [] and plazo.pendientes == 3
    m, pop, est, lotes = _pop(tmp_path, _escuchas, pop={"d0": {"oyentes": 1}}, est={"d1": {"f": HACE(89), "r": "sin_dato"}, "d2": {"f": HACE(200), "r": "dato"}})
    assert lotes == [["d2"]] and est["d0"]["r"] == "dato" and HACE(30) < est["d0"]["f"] <= HOY and pop["d0"] == {"oyentes": 1}


def test_popularidad_guarda_a_medias_cada_tantos_lotes(tmp_path):
    vistos = []

    def dar(u, c):
        p = tmp_path / "e.json"
        vistos.append(len(json.loads(p.read_text())) if p.exists() else 0)
        return _escuchas(u, c)
    _pop(tmp_path, dar, n=5, guardar_cada_lotes=2)
    assert vistos == [0, 0, 2, 2, 4]
