"""N9.315: huella de lectura sin la fecha de hoy; ListenBrainz con ventanas de 90 días y sin guardar la respuesta enorme en la caché HTTP."""
import datetime as dt
import json
from types import SimpleNamespace
from unittest import mock

import pytest

from scraper import radar
from scraper.recoger import _huella, ventana_huella
from scraper.config import cargar_fuentes, cargar_config


def test_huella_igual_en_distinta_fecha():
    config = {"recogida": {"dias_relectura_incremental": 21}, "ventana": {"meses_atras": 6}, "reglas": {"margen_dias": 14}}
    f = {"id": "x", "urls": ["u"]}
    for inc in (True, False):
        v = ventana_huella(config, [], inc)           # no depende de hoy: la misma el 20 y el 21
        assert _huella(f, v) == _huella(f, ventana_huella(config, [], inc))
    assert _huella(f, ventana_huella(config, [], True)) != _huella(f, ventana_huella(config, [], False))
    assert _huella(f, ventana_huella(config, [], True)) != _huella(f, ventana_huella({**config, "recogida": {"dias_relectura_incremental": 30}}, [], True))


def _lb(cfg, hoy):
    pedidas = []

    def get(url, acepta=None, **kw):
        pedidas.append((url, kw))
        return SimpleNamespace(estado=200, texto=json.dumps({"payload": {"releases": []}}))
    config = {"rutas": {"taxonomia": "data/taxonomia.yaml"}}
    with mock.patch.object(radar, "artistas_de_interes", return_value=(set(), set())):
        radar.leer_radar_listenbrainz(SimpleNamespace(get=get), {"id": "lb", **cfg}, hoy, None, config)
    return pedidas


def test_una_peticion_de_90_dias_sustituye_a_13_y_no_va_a_la_cache():
    hoy = dt.date(2026, 12, 21)
    viejo = _lb({"dias_atras": 0, "dias_adelante": 89, "dias_por_peticion": 7}, hoy)
    nuevo = _lb({"dias_atras": 0, "dias_adelante": 89, "dias_por_peticion": 90, "guardar_en_cache": False}, hoy)
    assert len(viejo) == 13 and len(nuevo) == 1
    assert "days=90" in nuevo[0][0] and nuevo[0][1].get("guardar") is False


def test_un_tramo_sin_leer_avisa_y_si_no_se_lee_ninguno_es_un_error():
    disco = {"release_group_primary_type": "Album", "release_group_mbid": "m", "artist_credit_name": "Grupo", "release_name": "Disco", "release_tags": ["rock"], "release_date": "2026-12-25",
             "artist_mbids": ["a1"]}
    def leer(respuestas):
        def get(url, **k):
            x = respuestas.pop(0)
            if isinstance(x, Exception):
                raise x
            return SimpleNamespace(estado=200, texto=x)
        with mock.patch.object(radar, "artistas_de_interes", return_value=({"a1"}, set())):
            return radar.leer_radar_listenbrainz(SimpleNamespace(get=get), {"id": "lb", "dias_atras": 0, "dias_adelante": 13, "dias_por_peticion": 7}, dt.date(2026, 12, 21), None,
                                                 {"rutas": {"taxonomia": "data/taxonomia.yaml"}})
    bien = json.dumps({"payload": {"releases": [disco]}})
    r = leer([bien, ConnectionError("cortada")])
    assert len(r.items) == 1 and r.aviso.startswith("1 tramos de fechas sin leer")
    assert not leer([bien, bien]).aviso
    with pytest.raises(ConnectionError):
        leer(["upstream error", ConnectionError("cortada")])


def test_fuentes_yaml_de_listenbrainz():
    f = next(x for x in cargar_fuentes(cargar_config()) if x["id"] == "radar_listenbrainz")
    assert f["dias_por_peticion"] == 90 and f["guardar_en_cache"] is False
