"""Cliente HTTP educado: bloqueos, 429/503, ritmo con varios hilos, caché y escritura atómica."""
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from scraper.config import cargar_config
from scraper.http import Bloqueado, Navegador, guardar_json


class RespuestaFalsa:
    def __init__(self, estado, texto="", cabeceras=None, url="https://web.example/x"):
        self.status_code, self.text, self.headers, self.url = estado, texto, cabeceras or {}, url
        self.encoding, self.apparent_encoding = "utf-8", "utf-8"


class SesionFalsa:
    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.llamadas = 0

    def get(self, url, headers=None, timeout=None, stream=False):
        self.llamadas += 1
        return self.respuestas.pop(0)


@pytest.fixture
def nav(tmp_path, monkeypatch):
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalo_por_defecto=0.0, intervalos={}, respetar_robots_txt=False)
    n = Navegador(cfg, str(tmp_path))
    monkeypatch.setattr(time, "sleep", lambda s: None)          # las esperas no hacen falta en la prueba
    return n


def test_detecta_verificacion_anti_bots(nav):
    assert nav.es_bloqueo(200, "<html><title>Just a moment...</title>", {})
    assert nav.es_bloqueo(200, "ok", {"cf-mitigated": "challenge"})
    assert nav.es_bloqueo(403, "prohibido", {})
    assert not nav.es_bloqueo(200, "<title>Reseñas</title>", {})


def test_bloqueo_marca_la_web_y_no_vuelve_a_pedir(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(200, "<title>Just a moment...</title>")])
    with pytest.raises(Bloqueado):
        nav.get("https://web.example/a")
    with pytest.raises(Bloqueado):
        nav.get("https://web.example/b")                    # ya no se pide: se deja la web
    assert nav.sesion.llamadas == 1


def test_429_espera_y_reintenta_antes_de_bloquear(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(429, cabeceras={"Retry-After": "3"}), RespuestaFalsa(200, "bien")])
    r = nav.get("https://web.example/api")
    assert r.estado == 200 and r.texto == "bien" and nav.sesion.llamadas == 2


def test_429_persistente_acaba_en_bloqueo(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(429)] * 3)
    with pytest.raises(Bloqueado):
        nav.get("https://web.example/api")
    assert nav.sesion.llamadas == 3                         # 1 + 2 reintentos


def test_503_de_musicbrainz_se_reintenta(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(503), RespuestaFalsa(503), RespuestaFalsa(200, "{}")])
    assert nav.get("https://musicbrainz.org/ws/2/x").estado == 200


def test_cache_evita_repetir_peticion(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(200, "uno")])
    assert nav.get("https://web.example/c").texto == "uno"
    assert nav.get("https://web.example/c").desde_cache
    assert nav.sesion.llamadas == 1


def test_404_no_se_guarda_ni_bloquea(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(404, "no"), RespuestaFalsa(200, "ya")])
    assert nav.get("https://web.example/d").estado == 404
    assert nav.get("https://web.example/d").estado == 200


def test_ritmo_con_hilos_nunca_baja_del_intervalo(tmp_path):
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalos={"lento.example": 0.2})
    n = Navegador(cfg, str(tmp_path))
    inicios, candado = [], threading.Lock()

    def tarea(_):
        n._esperar("lento.example")
        with candado:
            inicios.append(time.time())
        time.sleep(0.5)                                     # respuesta lenta

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(tarea, range(8)))
    inicios.sort()
    assert min(b - a for a, b in zip(inicios, inicios[1:])) >= 0.19


def test_guardar_json_es_atomico(tmp_path):
    p = tmp_path / "datos.json"
    guardar_json(str(p), {"a": 1})
    assert json.loads(p.read_text()) == {"a": 1}
    with pytest.raises(TypeError):
        guardar_json(str(p), {"no serializable": object()})
    assert json.loads(p.read_text()) == {"a": 1}            # el archivo bueno sigue intacto
    assert not [f for f in os.listdir(tmp_path) if f.endswith(".tmp")]    # sin restos


def test_pagina_de_verificacion_en_cache_no_se_reutiliza(nav):
    import hashlib, json as _j
    url = "https://web.example/lista"
    ruta = nav._ruta_cache(url)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w") as f:
        _j.dump({"url": url, "estado": 200, "texto": "<p>Please wait while your request is being verified...</p>"}, f)
    nav.sesion = SesionFalsa([RespuestaFalsa(200, "contenido bueno")])
    assert nav.get(url).texto == "contenido bueno" and nav.sesion.llamadas == 1


# ---- N9.81-A8 / E5: una sola capa HTTP -------------------------------------------------------------------------

class SesionMixta(SesionFalsa):
    def post(self, url, data=None, headers=None, timeout=None):
        self.llamadas += 1
        self.ultimo_post = (url, data, headers)
        return self.respuestas.pop(0)


def test_5xx_de_cualquier_web_se_reintenta_con_retroceso(nav):
    esperas = []
    time.sleep = lambda s: esperas.append(s)
    nav.sesion = SesionFalsa([RespuestaFalsa(500), RespuestaFalsa(502), RespuestaFalsa(504), RespuestaFalsa(200, "ok")])
    assert nav.get("https://web.example/x").texto == "ok"
    assert len(esperas) == 3 and esperas[0] < esperas[1] < esperas[2]       # exponencial (con algo de azar, nunca baja)


def test_5xx_persistente_devuelve_el_estado_y_no_se_guarda(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(503)] * 4)
    assert nav.get("https://web.example/x").estado == 503 and nav.sesion.llamadas == 4     # 1 + 3 reintentos
    assert not os.listdir(nav.dir_cache)


def test_post_json_usa_ritmo_bloqueo_y_agente_de_musicbrainz(nav):
    nav.sesion = SesionMixta([RespuestaFalsa(200, "[1]"), RespuestaFalsa(403, "no")])
    r = nav.post_json("https://api.listenbrainz.org/1/popularity/artist", {"artist_mbids": ["a"]})
    assert r.estado == 200 and json.loads(nav.sesion.ultimo_post[1]) == {"artist_mbids": ["a"]}
    assert nav.sesion.ultimo_post[2]["User-Agent"] == nav.ua_mb and nav.sesion.ultimo_post[2]["Content-Type"] == "application/json"
    with pytest.raises(Bloqueado):
        nav.post_json("https://api.listenbrainz.org/1/popularity/artist", {})
    with pytest.raises(Bloqueado):
        nav.post_json("https://api.listenbrainz.org/1/popularity/artist", {})
    assert nav.sesion.llamadas == 2


def test_cupo_agotado_espera_lo_que_diga_la_cabecera(nav):
    esperas = []
    time.sleep = lambda s: esperas.append(s)
    nav.sesion = SesionFalsa([RespuestaFalsa(200, "{}", {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset-In": "7"})])
    nav.get("https://web.example/c")
    assert 7.0 in esperas


def test_intervalo_gana_la_clave_mas_especifica(nav):
    nav.intervalos = {"api.listenbrainz.org": 1.0, "labs.api.listenbrainz.org": 0.6}
    assert nav._intervalo("labs.api.listenbrainz.org") == 0.6 and nav._intervalo("api.listenbrainz.org") == 1.0


def test_flujo_para_ante_bloqueo_y_error(nav):
    class R(RespuestaFalsa):
        raw = object()
        def close(self): pass
    nav.sesion = SesionFalsa([R(200), R(404), R(403)])
    assert nav.flujo("https://data.example/f.tar").raw is R.raw
    with pytest.raises(ConnectionError):
        nav.flujo("https://data.example/g.tar")
    with pytest.raises(Bloqueado):
        nav.flujo("https://data.example/h.tar")


def test_ningun_modulo_usa_urllib_directo():
    """A8: toda petición pasa por Navegador (portadas.py lo migra otro agente; se excluye hasta entonces)."""
    import glob
    malos = [f for f in glob.glob("scraper/*.py") if f not in ("scraper/portadas.py",) and "urlopen" in open(f, encoding="utf-8").read()]
    assert malos == []
