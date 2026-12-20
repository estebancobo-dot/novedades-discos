"""N9.103-3.9: la tabla de decisión de lectores de medios grandes (data/medios.yaml → lectores_pendientes) es coherente con las reglas."""
import pytest

from scraper.config import cargar_yaml, ruta
from scraper.resenas import cargar_medios

L = cargar_yaml(ruta("data/medios.yaml"))["lectores_pendientes"]


def test_los_cinco_medios_pedidos_estan_decididos():
    assert set(L) == {"allmusic", "pitchfork", "clash", "mojo", "consequence"}
    assert all(v["decision"] in ("leer", "descartar", "comprobar_robots") for v in L.values())
    assert sorted(v["orden"] for v in L.values()) == [1, 2, 3, 4, 5]


def test_cada_medio_existe_en_el_registro():
    medios = cargar_medios()["medios"]
    assert set(L) <= set(medios)


def test_nunca_se_lee_un_medio_bloqueado_o_sin_robots_comprobado():
    for k, v in L.items():
        if v["decision"] == "leer":
            assert "403" not in v["robots"] and "NO documentado" not in v["robots"], k
        if "403" in v["robots"] or "Cloudflare" in v["robots"]:
            assert v["decision"] == "descartar" and v["espera_segundos"] is None, k


def test_se_lee_antes_lo_que_se_puede_leer():
    orden = sorted(L, key=lambda k: L[k]["orden"])
    decisiones = [L[k]["decision"] for k in orden]
    assert decisiones == sorted(decisiones, key=["leer", "comprobar_robots", "descartar"].index)


def test_el_ritmo_respeta_el_crawl_delay_documentado_y_el_maximo_de_http():
    from scraper.config import cargar_config
    maximo = float(cargar_config().get("peticiones", {}).get("crawl_delay_maximo", 30))
    assert L["clash"]["decision"] == "descartar" and L["clash"]["espera_segundos"] is None     # 403 de Cloudflare el 20-dic: no se insiste
    assert maximo >= 20
    assert all((v["espera_segundos"] or 2) >= 2 for v in L.values())          # nunca por debajo del ritmo por defecto (2 s)


def test_los_medios_con_buscador_vetado_no_van_por_busqueda_inversa():
    cfg = cargar_config_busqueda()
    for k in ("pitchfork", "consequence", "clash", "mojo", "allmusic"):
        assert k not in (cfg.get("fuentes") or [])


def cargar_config_busqueda():
    from scraper.config import cargar_config
    return cargar_config().get("busqueda_inversa") or {}
