"""validar: aporte único, Crawl-delay y alcance de la lectura (comprobaciones nuevas)."""
import datetime as dt
from types import SimpleNamespace

from scraper import validar


def _c(discos, fuentes, cfg=None, ventana=("2026-01-01", "2027-06-01")):
    return SimpleNamespace(
        hoy=dt.date(2026, 12, 12), umb={}, discos=discos, fuentes=fuentes,
        estado_fuentes={"ventana": list(ventana)},
        config=cfg or {"peticiones": {"intervalo_por_defecto": 2, "crawl_delay_maximo": 30}})


def test_aporte_unico():
    f = {"a": {"activa": True, "rol": "listado"}, "b": {"activa": True, "rol": "resena"}}
    d = [{"fecha": "2026-12-01", "fuentes": [{"id": "a"}, {"id": "b"}]}, {"fecha": "2026-12-02", "fuentes": [{"id": "a"}]}]
    r = validar.COMPROBACIONES["fuente_con_aporte_unico"](_c(d, f))
    assert r["estado"] == "aviso" and any(e.startswith("b:") for e in r["ejemplos"])


def test_crawl_delay():
    cfg = {"peticiones": {"intervalo_por_defecto": 2, "crawl_delay_maximo": 5, "crawl_delay_conocido": {"x.com": 10}}}
    assert validar.COMPROBACIONES["intervalo_y_crawl_delay"](_c([], {}, cfg))["estado"] == "fallo"
    cfg["peticiones"]["crawl_delay_maximo"] = 30
    assert validar.COMPROBACIONES["intervalo_y_crawl_delay"](_c([], {}, cfg))["estado"] == "ok"


def test_lectura_llega_a_ventana():
    cfg = {"peticiones": {}, "recogida": {}}
    f = {"a": {"activa": True, "rol": "listado", "paginacion": {"plantilla": "https://x/{n}"}}}
    corto = [{"fecha": "2026-12-01", "fuentes": [{"id": "a", "fecha": "2026-11-01"}]}]
    largo = [{"fecha": "2026-12-01", "fuentes": [{"id": "a", "fecha": "2026-01-10"}]}]
    assert validar.COMPROBACIONES["lectura_llega_al_inicio_de_ventana"](_c(corto, f, cfg))["estado"] == "aviso"
    assert validar.COMPROBACIONES["lectura_llega_al_inicio_de_ventana"](_c(largo, f, cfg))["estado"] == "ok"
    # N9.543: una fuente de una sola página o por años enteros no puede llegar más atrás: no es un aviso
    for sin_paginas in ({}, {"paginacion": {"anios": {"plantilla": "https://x/{anio}"}}}):
        una = {"a": {"activa": True, "rol": "listado", **sin_paginas}}
        assert validar.COMPROBACIONES["lectura_llega_al_inicio_de_ventana"](_c(corto, una, cfg))["estado"] == "ok"


def test_reglas_y_cache_al_dia(monkeypatch, en_validar):
    """N9.99: aviso con discos de versión de reglas vieja, o con páginas bajadas dos veces (N9.679); ok con la actual y sin repetir."""
    from scraper import clasificar
    monkeypatch.setattr(clasificar, "version_reglas", lambda *a, **k: "actual123456")
    en_validar("_leer", lambda rel, defecto=None: {"modo": "diaria", "contadores": {"x.com": {"red": 90, "cache": 10, "repetidas": 9}}})
    base = dict(tax_datos={}, mapeo={}, rutas={}, umb={})
    c = _c([{"artista": "A", "titulo": "T", "version_reglas": "vieja0000000"}], {})
    c.__dict__.update(base)
    r = validar.COMPROBACIONES["reglas_y_cache_al_dia"](c)
    assert r["estado"] == "aviso" and "reglas de otra versión" in r["detalle"] and "9 páginas" in r["detalle"] and "x.com: 9 de 90" in r["ejemplos"]
    c = _c([{"artista": "A", "titulo": "T", "version_reglas": "actual123456"}], {})
    c.__dict__.update(base, umb={"reglas_y_cache_al_dia": {"repetidas_max_pct": 10}})
    assert validar.COMPROBACIONES["reglas_y_cache_al_dia"](c)["estado"] == "ok"


def test_fuente_apagada_con_nota():
    f = {"a": {"activa": False, "nota": "sin discos"}, "b": {"activa": False}, "c": {"activa": True}}
    r = validar.COMPROBACIONES["fuente_apagada_con_nota"](_c([], f))
    assert r["estado"] == "fallo" and r["ejemplos"] == ["b"]
    f["b"]["nota"] = "x"
    assert validar.COMPROBACIONES["fuente_apagada_con_nota"](_c([], f))["estado"] == "ok"
    from scraper.config import cargar_yaml
    real = {x["id"]: x for x in cargar_yaml("data/fuentes.yaml")["fuentes"]}
    assert validar.COMPROBACIONES["fuente_apagada_con_nota"](_c([], real))["estado"] == "ok"


def test_disco_solo_de_fuente_prohibida():
    c = _c([{"artista": "A", "titulo": "T", "fuentes": [{"id": "hh"}]}, {"artista": "B", "titulo": "U", "fuentes": [{"id": "hh"}, {"id": "ok"}]}], {})
    c.estado_fuentes = {"fuentes": {"hh": {"estado": "prohibida"}, "ok": {"estado": "ok"}}}
    r = validar.COMPROBACIONES["disco_solo_de_fuente_prohibida"](c)
    assert r["estado"] == "fallo" and r["valor"] == 1
    c.estado_fuentes = {"fuentes": {"hh": {"estado": "ok"}}}
    assert validar.COMPROBACIONES["disco_solo_de_fuente_prohibida"](c)["estado"] == "ok"


# ---------------------------------------------------------------- salud de las fuentes (N9.81-F, 13-dic-2026)
def _discos_con_fechas(i, fechas):
    return [{"fuentes": [{"id": i, "fecha": f}]} for f in fechas]


def test_frescura_holler_falla_y_melodicrock_avisa():
    """F1-36 / F2-30: holler parada 13 meses falla; una revista con cadencia mensual que lleva 100 días sin nada, avisa."""
    hoy = dt.date(2026, 12, 13)
    discos = (_discos_con_fechas("holler", ["2025-09-01", "2025-09-15", "2025-10-01", "2025-10-28", "2025-11-11"]) +
              _discos_con_fechas("melodicrock", ["2026-01-01", "2026-02-01", "2026-03-01", "2026-04-01", "2026-09-01"]) +
              _discos_con_fechas("viva", ["2026-11-01", "2026-11-20", "2026-12-01", "2026-12-10"]))
    f = {i: {"activa": True, "rol": "resena"} for i in ("holler", "melodicrock", "viva")}
    avisos, fallos = validar.fuentes_sin_frescura(discos, f, hoy)
    assert any(x.startswith("holler") for x in fallos) and any(x.startswith("melodicrock") for x in avisos)
    assert not any("viva" in x for x in avisos + fallos)
    f["holler"]["frescura_revisada"] = {"fecha": "2026-12-01", "dice": "sigue viva"}      # N9.572: mirada a mano hace poco: avisa y dice por qué
    avisos, fallos = validar.fuentes_sin_frescura(discos, f, hoy)
    assert not fallos and any("sigue viva" in x for x in avisos)
    f["holler"]["frescura_revisada"]["fecha"] = "2026-05-01"        # y caduca: hay que volver a mirarla
    assert validar.fuentes_sin_frescura(discos, f, hoy)[1]
    f["holler"]["activa"] = False                                   # apagada: ya no se vigila
    assert not validar.fuentes_sin_frescura(discos, f, hoy)[1]
    r = validar.COMPROBACIONES["frescura_fuente"](_c(discos, {i: {**v, "activa": True} for i, v in f.items()}))
    assert r["estado"] in ("aviso", "fallo")


def test_caida_de_items_con_lecturas_simuladas():
    """F3-04 / F1-43: yearendlists pasa de ~30.000 a 2 items: salta; una fuente estable no."""
    est = {"yearendlists": {"historial_items": [["completa", 32895], ["completa", 31000], ["completa", 2]]},
           "estable": {"historial_items": [["incremental", 40], ["incremental", 38], ["incremental", 41]]},
           "marcada": {"aviso_caida": "3 items frente a una media de 50", "historial_items": []}}
    mal = validar.caidas_de_items(est, {})
    assert [m.split(":")[0] for m in mal] == ["yearendlists", "marcada"]
    c = _c([], {})
    c.estado_fuentes = {"fuentes": est}
    assert validar.COMPROBACIONES["caida_de_items"](c)["estado"] == "aviso"


def test_acierto_casi_nulo_senala_a_quietus_dyingscene_blabbermouth():
    est = {"quietus": {"items": 1, "leidas": 32}, "dyingscene": {"items": 0, "leidas": 10}, "blabbermouth": {"items": 0, "leidas": 30},
           "bueno": {"items": 30, "leidas": 100}, "pocas": {"items": 0, "leidas": 3}, "scm_noticias": {"items": 1, "leidas": 1000}}
    f = {"scm_noticias": {"acierto_minimo": 0.0005}}
    mal = validar.aciertos_bajos(est, f)
    assert sorted(m.split(":")[0] for m in mal) == ["blabbermouth", "dyingscene", "quietus"]


def test_url_del_anio_en_curso():
    f = {"scm_radar": {"anio_escrito": "x", "urls": ["https://x/for-2026/"]}, "otra": {"urls": ["https://x/"]}}
    assert validar.sin_url_del_anio(f, dt.date(2026, 12, 13)) == []
    assert validar.sin_url_del_anio(f, dt.date(2027, 1, 5))[0].startswith("scm_radar")      # en enero hay que añadir la de 2027


# ---------------------------------------------------------------- N9.103-1.1 / 1.6: aportación y métricas por fuente
def test_fuente_sin_aportacion_marca_las_que_recoger_avisa_y_ignora_las_apagadas():
    est = {"popmatters": {"aporta": {"discos": 0}, "aviso_aportacion": "3 cargas seguidas sin aportar nada"},
           "glide": {"aporta": {"discos": 0}, "aviso_aportacion": "3 cargas seguidas sin aportar nada"},
           "bueno": {"aporta": {"discos": 5}, "aviso_aportacion": None}}
    mal = validar.fuentes_sin_aportacion(est, {"popmatters": {"activa": True}, "glide": {"activa": False}, "bueno": {}})
    assert len(mal) == 1 and mal[0].startswith("popmatters:")
    c = _c([], {"popmatters": {}}); c.estado_fuentes = {"fuentes": est}
    assert validar.COMPROBACIONES["fuente_sin_aportacion"](c)["estado"] == "aviso"
    c.estado_fuentes = {"fuentes": {"x": {"items": 3}}}                       # carga anterior a N9.103-1.6: no hay dato, no hay «ok»
    assert validar.COMPROBACIONES["fuente_sin_aportacion"](c)["estado"] == "sin_datos"


def test_metricas_de_carga_fallan_si_falta_por_fuente():
    fuentes = {"a": {}, "b": {}, "c": {"activa": False}}
    assert validar.metricas_sin_por_fuente(None, fuentes)[0] == "sin_datos"
    assert validar.metricas_sin_por_fuente({"ejecuciones": [{"inicio": "x"}]}, fuentes)[0] == "fallo"
    assert validar.metricas_sin_por_fuente({"ejecuciones": [{"inicio": "x", "por_fuente": {}}]}, fuentes)[0] == "fallo"
    est, _, ej = validar.metricas_sin_por_fuente({"ejecuciones": [{"por_fuente": {"a": {}}}]}, fuentes)
    assert est == "aviso" and ej == ["b"]
    assert validar.metricas_sin_por_fuente({"ejecuciones": [{"por_fuente": {"a": {}, "b": {}}}]}, fuentes)[0] == "ok"


def test_un_listado_sin_fecha_propia_tambien_se_vigila_y_dice_los_meses_perdidos():
    """N9.582: Pause & Play llevaba seis semanas parada y cinco meses de cada año vacíos, y ninguna alarma lo veía."""
    hoy = dt.date(2026, 12, 22)
    d = lambda f: {"fecha": f, "fuentes": [{"id": "pp"}]}
    discos = [d(f"2026-{m:02d}-{x:02d}") for m in (1, 2, 4, 5, 6, 8, 9, 10) for x in range(1, 11)] + [d("2026-07-03")]
    avisos, fallos = validar.fuentes_sin_frescura(discos, {"pp": {"rol": "listado"}}, hoy)
    assert not fallos and any("2026-03, 2026-07" in a for a in avisos) and any("último item 2026-10-10" in a for a in avisos)
    # un calendario que solo se lee desde un año no pierde meses del anterior, aunque se le crucen discos sueltos
    viejos = [d("2025-06-01"), *(d(f"2026-{m:02d}-{x:02d}") for m in range(1, 11) for x in range(1, 11))]
    fe = {"rol": "listado", "paginacion": {"anios": {"desde": 2026}}}
    assert not any("casi nada" in a for a in validar.fuentes_sin_frescura(viejos, {"pp": fe}, hoy)[0])
    assert any("casi nada en 2025-06, 2025-07" in a for a in validar.fuentes_sin_frescura(viejos, {"pp": {"rol": "listado"}}, hoy)[0])
    # diciembre, el mes en curso y las fuentes pequeñas no cuentan
    assert validar.meses_perdidos({"2025-11": 20, "2026-01": 20, "2026-12": 0}, hoy) == []
    assert validar.meses_perdidos({"2026-01": 3, "2026-03": 3}, hoy) == []


def test_muchos_discos_de_una_sola_fuente_el_mismo_dia_por_venir_avisa():
    """N9.589: 47 rumores («Bob Dylan – untitled») el 28-may-2027 y 23 discos de 2027 el 25-dic-2026, sin que nada avisara."""
    hoy = dt.date(2026, 12, 23)
    d = lambda fecha, *f, **k: {"fecha": fecha, "fuentes": [{"id": x} for x in f], **k}
    normal = [d("2027-01-15", "cal")] * 5 + [d("2027-01-22", "cal")] * 4
    assert validar.fechas_amontonadas(normal, hoy) == []
    malos = validar.fechas_amontonadas(normal + [d("2027-05-28", "cal")] * 20, hoy)
    assert len(malos) == 1 and malos[0].startswith("cal: 20 discos") and "2027-05-28" in malos[0]
    assert validar.fechas_amontonadas(normal + [d("2027-05-28", "cal", "otra")] * 20 + [d("2027-05-28", "cal", mbid="x")] * 20 + [d("2026-04-18", "cal")] * 40, hoy) == []
