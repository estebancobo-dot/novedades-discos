"""N9.103-3.14: lógica de recomprobación de enlaces de reseñas. Sin red."""
import datetime as dt

from scraper import medios_enlaces as me

HOY = dt.date(2026, 12, 20)


def _discos(*urls):
    return [{"id": f"d{i}", "resenas": [{"url": u}]} for i, u in enumerate(urls)]


def test_primera_pasada_mira_los_nunca_vistos_y_dedupe():
    d = _discos("https://a.com/1", "https://a.com/1", "ftp://x/1", "", "https://b.com/2")
    out = me.enlaces_a_recomprobar(d, {}, HOY)
    assert [x["url"] for x in out] == ["https://a.com/1", "https://b.com/2"] and out[0]["web"] == "a.com"


def test_segunda_pasada_sin_llamadas_inutiles():
    d = _discos("https://a.com/1", "https://b.com/2")
    est = {}
    for x in me.enlaces_a_recomprobar(d, est, HOY):
        assert me.anotar(est, x["url"], 200, HOY) == "ok"
    assert me.enlaces_a_recomprobar(d, est, HOY + dt.timedelta(days=30)) == []          # no se repite antes de cada_dias (90)
    assert len(me.enlaces_a_recomprobar(d, est, HOY + dt.timedelta(days=91))) == 2


def test_un_404_se_reintenta_pronto_y_dos_lo_dan_por_muerto_y_no_se_mira_mas():
    d = _discos("https://a.com/1")
    est = {}
    assert me.anotar(est, "https://a.com/1", 404, HOY) == "roto"
    assert me.enlaces_a_recomprobar(d, est, HOY + dt.timedelta(days=3)) == []
    assert len(me.enlaces_a_recomprobar(d, est, HOY + dt.timedelta(days=8))) == 1
    assert me.anotar(est, "https://a.com/1", 410, HOY + dt.timedelta(days=8)) == "muerto"
    assert me.enlaces_a_recomprobar(d, est, HOY + dt.timedelta(days=900)) == []        # cada_dias_muerto 0 = nunca
    assert me.muertos(est) == {"https://a.com/1"}
    assert len(me.enlaces_a_recomprobar(d, est, HOY + dt.timedelta(days=900), {"cada_dias_muerto": 365})) == 1


def test_un_200_tras_un_fallo_lo_rehabilita():
    est = {}
    me.anotar(est, "u", 404, HOY)
    assert me.anotar(est, "u", 200, HOY) == "ok" and est["u"]["fallos"] == 0 and not me.muertos(est)


def test_bloqueo_no_cuenta_como_roto_y_veta_la_web():
    est = {}
    assert me.anotar(est, "https://a.com/1", 429, HOY) == "bloqueo" and est == {}
    assert me.webs_a_vetar({"https://www.a.com/1": 403, "https://b.com/1": 200}) == {"a.com"}
    d = _discos("https://www.a.com/1", "https://b.com/2")
    assert [x["web"] for x in me.enlaces_a_recomprobar(d, {}, HOY, vetadas={"a.com"})] == ["b.com"]


def test_error_pasajero_se_reintenta_pronto_sin_sumar_fallos():
    d = _discos("https://a.com/1")
    est = {}
    assert me.anotar(est, "https://a.com/1", 503, HOY) == "pasajero" and not est["https://a.com/1"].get("fallos")
    assert len(me.enlaces_a_recomprobar(d, est, HOY + dt.timedelta(days=8))) == 1
    assert me.enlaces_a_recomprobar(d, est, HOY + dt.timedelta(days=2)) == []


def test_topes_total_y_por_web_y_orden():
    d = _discos(*[f"https://a.com/{i}" for i in range(5)], "https://b.com/1", "https://c.com/1")
    out = me.enlaces_a_recomprobar(d, {}, HOY, {"max_por_web": 2, "max_enlaces": 3})
    assert [x["url"] for x in out] == ["https://a.com/0", "https://a.com/1", "https://b.com/1"]
    est = {"https://c.com/1": {"fecha": "2026-12-01", "fallos": 1}}                     # los que fallaron van primero
    out = me.enlaces_a_recomprobar(_discos("https://b.com/1", "https://c.com/1"), est, HOY)
    assert out[0]["url"] == "https://c.com/1"


def test_ignorar_wikipedia_y_agregadores():
    cfg = {"ignorar": [r"^https?://([a-z]+\.)?wikipedia\.org/"]}
    d = _discos("https://en.wikipedia.org/wiki/X", "https://b.com/1")
    assert [x["web"] for x in me.enlaces_a_recomprobar(d, {}, HOY, cfg)] == ["b.com"]


def test_config_real_valida():
    from scraper.config import cargar_config
    c = cargar_config()["enlaces_resenas"]
    assert c["activo"] is False and c["max_enlaces"] > 0 and c["max_por_web"] > 0 and c["fallos_para_muerto"] >= 2
