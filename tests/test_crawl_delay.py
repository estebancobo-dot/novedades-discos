"""F2-01: el Crawl-delay de robots.txt se respeta (con tope configurable)."""
from unittest import mock

from scraper.config import cargar_config
from scraper.http import Navegador


def _nav(tmp_path, maximo=30):
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalo_por_defecto=2.0, intervalos={}, crawl_delay_maximo=maximo,
                             respetar_robots_txt=True, apis_documentadas=[])
    return Navegador(cfg, str(tmp_path))


def _robots(texto):
    r = mock.Mock(status_code=200, text=texto)
    return r


def test_crawl_delay_sube_el_intervalo(tmp_path):
    n = _nav(tmp_path)
    with mock.patch.object(n.sesion, "get", return_value=_robots("User-agent: *\nCrawl-delay: 10\n")), \
         mock.patch.object(n, "_esperar"):
        assert n._permitido("https://ejemplo.com/a")
    assert n._intervalo("ejemplo.com") == 10.0
    assert n._intervalo("otra.com") == 2.0


def test_crawl_delay_con_tope(tmp_path):
    n = _nav(tmp_path, maximo=15)
    with mock.patch.object(n.sesion, "get", return_value=_robots("User-agent: *\nCrawl-delay: 20\n")), \
         mock.patch.object(n, "_esperar"):
        n._permitido("https://ejemplo.com/a")
    assert n._intervalo("ejemplo.com") == 15.0


def test_esperar_separa_peticiones_al_menos_el_crawl_delay(tmp_path):
    """F2-01: con un robots simulado que exige 10 s, el hueco reservado entre dos peticiones a la misma web es ≥ 10 s (sin dormir de verdad)."""
    n = _nav(tmp_path)
    with mock.patch.object(n.sesion, "get", return_value=_robots("User-agent: *\nCrawl-delay: 10\n")), \
         mock.patch.object(n, "_esperar"):
        n._permitido("https://ejemplo.com/a")
    # dos reservas seguidas: la segunda empieza ≥ 10 s después de la primera (no 2 s)
    n.ultimo["web.test"] = 1000.0
    with mock.patch("scraper.http.time.sleep"), mock.patch("scraper.http.time.time", return_value=1000.0):
        n.crawl_delay["web.test"] = 10.0
        n._esperar("web.test")
    assert n.ultimo["web.test"] >= 1010.0


def test_validar_intervalo_efectivo_menor_que_crawl_delay_falla():
    """F2-01: `intervalo_y_crawl_delay` falla si el tope deja el intervalo por debajo de lo que pide robots.txt."""
    from scraper import validar
    class C:
        config = {"peticiones": {"crawl_delay_conocido": {"a.com": 10}, "crawl_delay_maximo": 30, "intervalo_por_defecto": 2, "intervalos": {}}}
    assert validar.intervalo_y_crawl_delay(C)["estado"] == "ok"
    C.config = {"peticiones": {"crawl_delay_conocido": {"a.com": 10}, "crawl_delay_maximo": 5, "intervalo_por_defecto": 2, "intervalos": {}}}
    assert validar.intervalo_y_crawl_delay(C)["estado"] == "fallo"
