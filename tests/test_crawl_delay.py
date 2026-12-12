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
