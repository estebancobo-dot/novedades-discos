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

    def get(self, url, headers=None, timeout=None):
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
    nav.cache_404_seg = 0                                   # con la caché de 404 apagada, el siguiente intento vuelve a preguntar
    nav.sesion = SesionFalsa([RespuestaFalsa(404, "no"), RespuestaFalsa(200, "ya")])
    assert nav.get("https://web.example/d").estado == 404
    assert nav.get("https://web.example/d").estado == 200


def test_404_se_recuerda_el_tiempo_configurado(nav):
    """F3-12/F3-44: una página que da 404 (año sin publicar) no se vuelve a pedir dentro de `cache_404_horas`."""
    assert nav.cache_404_seg > 0
    nav.sesion = SesionFalsa([RespuestaFalsa(404, "no")])
    assert nav.get("https://web.example/futuro").estado == 404
    r = nav.get("https://web.example/futuro")
    assert r.estado == 404 and r.desde_cache and nav.sesion.llamadas == 1
    assert nav.contadores["web.example"]["404_cache"] == 1


def test_406_es_bloqueo(nav):
    """F1-07: PopMatters responde 406 a los clientes automáticos: se deja la web."""
    assert nav.es_bloqueo(406, "Not Acceptable", {})


class SesionConCabeceras(SesionFalsa):
    def __init__(self, respuestas):
        super().__init__(respuestas)
        self.enviadas = []

    def get(self, url, headers=None, timeout=None):
        self.enviadas.append(dict(headers or {}))
        return super().get(url, headers, timeout)


def _caducar(nav, url, horas=48):
    import datetime as dt
    ruta = nav._ruta_cache(url)
    d = json.load(open(ruta))
    d["fecha"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=horas)).isoformat()
    json.dump(d, open(ruta, "w"))


def test_peticion_condicional_etag_y_304(nav):
    """E1/F1-25/F2-04/F3-11: con la copia caducada se reenvía ETag y Last-Modified; un 304 renueva la copia sin descargar."""
    url = "https://web.example/feed"
    nav.sesion = SesionConCabeceras([RespuestaFalsa(200, "<rss/>", {"ETag": '"abc"', "Last-Modified": "Sat, 01 Jan 2026 00:00:00 GMT"})])
    assert nav.get(url).texto == "<rss/>"
    _caducar(nav, url)
    nav.sesion.respuestas = [RespuestaFalsa(304, "")]
    r = nav.get(url)
    assert r.estado == 200 and r.texto == "<rss/>" and r.desde_cache and r.revalidada
    enviada = nav.sesion.enviadas[-1]
    assert enviada["If-None-Match"] == '"abc"' and enviada["If-Modified-Since"].startswith("Sat, 01 Jan 2026")
    assert nav.contadores["web.example"]["304"] == 1
    assert nav.get(url).desde_cache and nav.sesion.llamadas == 2        # la fecha interna se renovó: ya es vigente


def test_sin_validadores_no_hay_peticion_condicional_y_200_reemplaza(nav):
    url = "https://web.example/sinetag"
    nav.sesion = SesionConCabeceras([RespuestaFalsa(200, "uno")])
    nav.get(url)
    _caducar(nav, url)
    nav.sesion.respuestas = [RespuestaFalsa(200, "dos", {"ETag": "x"})]
    assert nav.get(url).texto == "dos"
    assert "If-None-Match" not in nav.sesion.enviadas[-1]
    assert json.load(open(nav._ruta_cache(url)))["etag"] == "x"


def test_5xx_de_cualquier_web_se_reintenta_con_retroceso_exponencial_y_aleatorio(nav, monkeypatch):
    esperas = []
    monkeypatch.setattr(time, "sleep", lambda s: esperas.append(s))
    nav.sesion = SesionFalsa([RespuestaFalsa(502), RespuestaFalsa(500), RespuestaFalsa(200, "ok")])
    assert nav.get("https://web.example/x5").texto == "ok"
    base = nav.espera_503
    assert len(esperas) == 2
    assert base <= esperas[0] <= base * 1.25 + 1e-9 and 2 * base <= esperas[1] <= 2 * base * 1.25 + 1e-9


def test_5xx_persistente_se_devuelve_tras_los_reintentos(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(500)] * 5)
    assert nav.get("https://web.example/x6").estado == 500
    assert nav.sesion.llamadas == 1 + nav.reintentos_5xx


class RespuestaConHistorial(RespuestaFalsa):
    history = [object()]


def test_dominio_suspendido_o_redirigido_es_una_caida(nav):
    """F3-02: una redirección a una página de suspensión o a otro dominio es un error, no datos; y no se guarda."""
    from scraper.http import Caida
    nav.sesion = SesionFalsa([RespuestaConHistorial(200, "suspendida", url="https://web.example/cgi-sys/suspendedpage.cgi")])
    with pytest.raises(Caida):
        nav.get("https://web.example/lista")
    nav.sesion = SesionFalsa([RespuestaConHistorial(200, "otra web", url="https://otro-dominio.com/")])
    with pytest.raises(ConnectionError):                    # Caida es un ConnectionError: leer_fuente la deja en «error»
        nav.get("https://web.example/lista2")
    assert not os.path.exists(nav._ruta_cache("https://web.example/lista"))
    nav.sesion = SesionFalsa([RespuestaConHistorial(200, "ok", url="https://www.web.example/lista3")])     # www y http→https no son caída
    assert nav.get("https://web.example/lista3").texto == "ok"


def test_dos_webs_con_ritmos_distintos_no_se_esperan_entre_si(tmp_path):
    """E4: el cubo de fichas es por web; la espera de una web lenta no retrasa a la rápida y ninguna baja de su intervalo."""
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http=str(tmp_path / "http"))
    cfg["peticiones"] = dict(cfg["peticiones"], intervalos={"lenta.example": 0.3, "rapida.example": 0.05})
    n = Navegador(cfg, str(tmp_path))
    inicios, candado = {"lenta.example": [], "rapida.example": []}, threading.Lock()

    def tarea(h):
        n._esperar(h)
        with candado:
            inicios[h].append(time.time())

    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(tarea, ["lenta.example"] * 4 + ["rapida.example"] * 8))
    for h, minimo in (("lenta.example", 0.3), ("rapida.example", 0.05)):
        v = sorted(inicios[h])
        assert min(b - a for a, b in zip(v, v[1:])) >= minimo - 0.01
    assert max(inicios["rapida.example"]) - t0 < 0.05 * 8 + 0.3          # la rápida no espera a la lenta (0,9 s)
    assert max(inicios["lenta.example"]) - t0 >= 0.9 - 0.02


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
