"""Lectores nuevos de la auditoría N9.81-F (13-dic-2026): Shopify, variantes, páginas por año. Sin red."""
import datetime as dt
import json
from pathlib import Path

import yaml

from scraper.lectores import deduplicar_variantes, leer_fuente, Item

RAIZ = Path(__file__).resolve().parent.parent
FUENTES = {f["id"]: f for f in yaml.safe_load((RAIZ / "data" / "fuentes.yaml").read_text(encoding="utf8"))["fuentes"]}


def _prod(titulo, tipo="Vinyl", fecha="2026-05-01", handle=None):
    return {"title": titulo, "product_type": tipo, "published_at": fecha + "T10:00:00-05:00", "vendor": "Sello",
            "handle": handle or titulo.lower().replace(" ", "-"), "tags": ["2026"]}


def _cfg(**extra):
    c = {"id": "tienda", "nombre": "T", "lector": "shopify", "rol": "sello", "familia": "country", "sello": "Sello",
         "fecha_es": "alta", "urls": ["https://t.example/collections/nuevos"],
         "shopify": {"limit": 250, "max_paginas": 3, "tipos_excluidos": ["Merch"]},
         "patrones": [r"^(?P<artista>[^\n]+?) - (?P<titulo>[^\n\[]+?)\s*(?:\[(?P<extra>[^\]\n]*)\]?)?$"],
         "excluir": r"(?i)koozie|tote"}
    c.update(extra)
    return c


def test_shopify_variantes_merch_y_fecha(nav_falso, hoy):
    prods = [_prod("Ratboys - Singin to an Empty Chair [Color Vinyl]"), _prod("Ratboys - Singin to an Empty Chair [CD]", "CD"),
             _prod("Ratboys - Singin to an Empty Chair [SIGNED]"), _prod("New West Koozie", "Merch"),
             _prod("Otra Banda - Disco Viejo", fecha="2024-03-01"), _prod("Banda B - Segundo")]
    nav = nav_falso({"https://t.example/collections/nuevos/products.json?limit=250&page=1": json.dumps({"products": prods})})
    res = leer_fuente(nav, _cfg(), hoy, dt.date(2025, 1, 1))
    assert res.estado == "ok"
    assert sorted(i.artista for i in res.items) == ["Banda B", "Ratboys"]          # 3 variantes → 1; merch fuera; viejo fuera
    assert res.duplicados == 2 and res.anteriores == 1
    assert all(i.fecha and i.fecha_tipo == "alta" for i in res.items)                # fecha en todos


def test_shopify_pagina_siguiente_si_la_primera_viene_llena(nav_falso, hoy):
    p1 = [_prod(f"A{i} - Disco {i}") for i in range(2)]
    nav = nav_falso({"https://t.example/collections/nuevos/products.json?limit=2&page=1": json.dumps({"products": p1}),
                     "https://t.example/collections/nuevos/products.json?limit=2&page=2": json.dumps({"products": [_prod("Z - Fin")]})})
    cfg = _cfg(shopify={"limit": 2, "max_paginas": 5, "tipos_excluidos": []})
    res = leer_fuente(nav, cfg, hoy)
    assert len(res.items) == 3 and res.paginas == 2


def test_shopify_error_http_no_es_vacia_sin_detalle(nav_falso, hoy):
    nav = nav_falso({"https://t.example/collections/nuevos/products.json?limit=250&page=1": (403, "")})
    res = leer_fuente(nav, _cfg(), hoy)
    assert res.estado == "vacia" and "HTTP 403" in res.detalle and res.fin == "error_http"


def test_deduplicar_variantes_cuenta_repetidos():
    a = [Item("x", "Banda", "Disco", dt.date(2026, 5, 2)), Item("x", "BANDA", "disco!", dt.date(2026, 5, 1)),
         Item("x", "Otra", "Cosa")]
    unicos, rep = deduplicar_variantes(a)
    assert len(unicos) == 2 and rep == 1 and unicos[0].fecha == dt.date(2026, 5, 1)


def test_tiendas_de_sellos_leen_products_json():
    for i in ("newwest", "ohboy", "frontiers"):      # F2-11 / F2-12 / F2-13
        f = FUENTES[i]
        assert f["lector"] == "shopify" and f["fecha_es"] == "alta" and "Merch" in f["shopify"]["tipos_excluidos"], i


def test_paginas_por_anio_paran_en_el_primer_404(nav_falso, hoy):
    base = "https://y.example/category/{anio}-albums"
    pag = "https://y.example/category/{anio}-albums/page/{n}"
    item = lambda n: f"[{n}] x"                                                    # noqa: E731
    paginas = {base.format(anio=2025): "<p>sin patron</p>", pag.format(anio=2025, n=2): (200, "<p>otra</p>")}
    nav = nav_falso(paginas)       # la 3 da 404 → la 4 ... la 8 no se piden
    cfg = {"id": "ye", "nombre": "Y", "lector": "texto", "rol": "lista_anual", "familia": "todas", "urls": [],
           "paginacion": {"anios": {"plantilla": base, "plantilla_pagina": pag, "paginas": 8, "desde": 2025, "hasta": 2025}},
           "patrones": [r"(?P<artista>zzz) (?P<titulo>zzz)"]}
    leer_fuente(nav, cfg, hoy)
    pedidas = [u for u in nav.pedidas if "/page/" in u]
    assert pedidas == [pag.format(anio=2025, n=2), pag.format(anio=2025, n=3)]


def _cfg_texto(**extra):
    c = {"id": "t", "nombre": "T", "lector": "texto", "rol": "listado", "familia": "country", "urls": ["https://x.example/a"],
         "texto": {"desde": "START", "hasta": "END"}, "patrones": [r"^(?P<artista>[^–\n]+) – (?P<titulo>[^\n]+)$"]}
    c.update(extra)
    return c


def test_marcador_que_falta_da_estado_aviso(nav_falso, hoy):
    ok = leer_fuente(nav_falso({"https://x.example/a": "<p>START</p><p>Ana – Disco</p><p>END</p>"}), _cfg_texto(), hoy)
    assert ok.estado == "ok" and len(ok.items) == 1                                   # F1-28: con marcadores, normal
    mal = leer_fuente(nav_falso({"https://x.example/a": "<p>Ana – Disco</p>"}), _cfg_texto(), hoy)
    assert mal.estado == "aviso" and "marcador" in mal.detalle and len(mal.items) == 1


def test_tolerancia_de_marcadores_en_paginas_semanales(nav_falso, hoy):
    cfg = _cfg_texto(urls=["https://x.example/a", "https://x.example/b"], marcadores_tolerancia=0.5)
    nav = nav_falso({"https://x.example/a": "<p>START</p><p>Ana – Uno</p><p>END</p>", "https://x.example/b": "<p>Bea – Dos</p>"})
    assert leer_fuente(nav, cfg, hoy).estado == "ok"                                  # 1 de 2 páginas sin marcador ≤ 50 %


def test_sin_coincidencias_se_distingue_de_vacia(nav_falso, hoy):
    rss = ('<?xml version="1.0"?><rss><channel><item><title>Noticia sin patrón</title><link>https://x.example/1</link>'
           '<pubDate>Fri, 20 Nov 2026 10:00:00 +0000</pubDate></item></channel></rss>')
    cfg = {"id": "r", "nombre": "R", "lector": "rss", "rol": "resena", "familia": "country", "urls": ["https://x.example/feed"],
           "patrones": [r"^(?P<artista>.+?) – (?P<titulo>.+)$"]}
    res = leer_fuente(nav_falso({"https://x.example/feed": rss}), cfg, hoy)
    assert res.estado == "sin_coincidencias" and res.leidas == 1                      # F1-37
    assert leer_fuente(nav_falso({}), cfg, hoy).estado == "vacia"


def test_ventana_menos_uno_y_cache_de_anios_cerrados(hoy):
    from scraper.lectores import _urls, horas_cache
    cfg = {"_anio_ventana": 2025, "paginacion": {"anios": {"plantilla": "https://x/{anio}", "desde": "ventana-1", "hasta": "actual"}}}
    assert [u[-4:] for u in _urls(cfg, hoy)] == ["2024", "2025", "2026"]               # F3-06
    f = {"cache_cerrada_horas": 8760}
    assert horas_cache(f, "https://www.y.com/category/2024-albums/page/2", hoy) == 8760.0   # F3-05: año cerrado
    assert horas_cache(f, "https://www.y.com/2025/lista-de-2025", hoy) == 8760.0
    assert horas_cache(f, "https://www.y.com/category/2026-albums", hoy) is None            # el año en curso se relee
    assert horas_cache({}, "https://www.y.com/2024/x", hoy) is None


def test_cache_larga_en_navegador(tmp_path):
    import datetime as dt
    from scraper.http import Navegador
    from scraper.config import cargar_config
    nav = Navegador(cargar_config(), str(tmp_path))
    vieja = {"fecha": (nav._ahora() - dt.timedelta(days=30)).isoformat(), "estado": 200}
    assert not nav._vigente(vieja) and nav._vigente(vieja, None, 8760)                        # F3-05: segunda lectura sin peticiones
    assert not nav._vigente({**vieja, "estado": 500}, None, 8760)


def test_dyingscene_solo_reseñas_con_titulo_entre_comillas():
    import re
    pat = re.compile(FUENTES["dyingscene"]["patrones"][0].replace("{{T}}", FUENTES_T))
    buenos = ["Dying Scene Album Review: Pulley – “Rise of the Underdog”", "DS Album Review: Chat Pile – “Who Loves the Sun”"]
    malos = ["DS Show Review: Northcote & Fire Next Time (The Buckingham)", "DS Book Club: “Blitzkrieg Bop” by Alli Patton",
             "DS Album Review: The Brickbats Are Back To Let The Good Times Rot", "DS Premiere: The Brickabrats – “Boris The Spider”"]
    assert all(pat.search(t) for t in buenos) and not any(pat.search(t) for t in malos)    # F2-07


FUENTES_T = yaml.safe_load((RAIZ / "data" / "fuentes.yaml").read_text(encoding="utf8"))["macros"]["T"]
