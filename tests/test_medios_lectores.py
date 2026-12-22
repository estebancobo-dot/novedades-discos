"""N9.103-3.9: los medios que no se dejan leer (data/medios.yaml → lectores_pendientes) no se leen por ningún camino."""
from scraper.config import cargar_config, cargar_yaml, ruta

L = cargar_yaml(ruta("data/medios.yaml"))["lectores_pendientes"]


def test_nunca_se_lee_un_medio_bloqueado_o_sin_robots_comprobado():
    for k, v in L.items():
        if any(x in v["robots"] for x in ("403", "Cloudflare", "NO documentado")):
            assert v["decision"] != "leer", k


def test_los_medios_con_buscador_vetado_no_van_por_busqueda_inversa():
    assert not set(L) & set((cargar_config().get("busqueda_inversa") or {}).get("fuentes") or [])
