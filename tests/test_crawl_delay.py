"""F2-01: el Crawl-delay de robots.txt se respeta (con tope configurable)."""
import time

from tests.red_falsa import Red, navegador


def _nav(tmp_path, pide, maximo=30):
    n = navegador(tmp_path, intervalo_por_defecto=0.05, crawl_delay_maximo=maximo, respetar_robots_txt=True, apis_documentadas=[])
    return n, Red(n, lambda p: f"User-agent: *\nCrawl-delay: {pide}\n" if p.url.endswith("/robots.txt") else "ok")


def test_crawl_delay_sube_el_intervalo(tmp_path):
    n, _ = _nav(tmp_path, 10)
    assert n._permitido("https://ejemplo.com/a")
    assert n._intervalo("ejemplo.com") == 10.0
    assert n._intervalo("otra.com") == 0.05


def test_crawl_delay_con_tope(tmp_path):
    n, _ = _nav(tmp_path, 20, maximo=15)
    n._permitido("https://ejemplo.com/a")
    assert n._intervalo("ejemplo.com") == 15.0


def test_esperar_separa_peticiones_al_menos_el_crawl_delay(tmp_path):
    """F2-01: con un robots.txt que pide 0,4 s donde lo normal son 0,05, las páginas salen a 0,4 s una de otra (medido con el reloj)."""
    n, red = _nav(tmp_path, 0.4)
    salidas, contesta = [], red.guion
    red.guion = lambda p: salidas.append(time.time()) or contesta(p)
    for i in range(3):
        n.get(f"https://ejemplo.com/{i}")
    paginas = salidas[1:]
    assert min(b - a for a, b in zip(paginas, paginas[1:])) >= 0.39


def test_validar_intervalo_efectivo_menor_que_crawl_delay_falla():
    """F2-01: `intervalo_y_crawl_delay` falla si el tope deja el intervalo por debajo de lo que pide robots.txt."""
    from scraper import validar
    class C:
        config = {"peticiones": {"crawl_delay_conocido": {"a.com": 10}, "crawl_delay_maximo": 30, "intervalo_por_defecto": 2, "intervalos": {}}}
    assert validar.intervalo_y_crawl_delay(C)["estado"] == "ok"
    C.config = {"peticiones": {"crawl_delay_conocido": {"a.com": 10}, "crawl_delay_maximo": 5, "intervalo_por_defecto": 2, "intervalos": {}}}
    assert validar.intervalo_y_crawl_delay(C)["estado"] == "fallo"
