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
    d = nav.registro_guardado(url)                # N9.102-P3: del almacén (o del fichero si está apagado)
    d["fecha"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=horas)).isoformat()
    nav._guardar_registro(url, d)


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
    assert nav.registro_guardado(url)["etag"] == "x"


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
    import json as _j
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
    nav.sesion = SesionFalsa([RespuestaFalsa(500), RespuestaFalsa(502), RespuestaFalsa(200, "ok")])
    assert nav.get("https://web.example/x").texto == "ok"
    assert len(esperas) == 2 and esperas[0] < esperas[1]       # exponencial (con algo de azar, nunca baja)


def test_5xx_persistente_devuelve_el_estado_y_no_se_guarda(nav):
    nav.sesion = SesionFalsa([RespuestaFalsa(503)] * 3)
    assert nav.get("https://web.example/x").estado == 503 and nav.sesion.llamadas == 3     # 1 + 2 reintentos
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
    malos = [f for f in glob.glob("scraper/*.py") if "urlopen" in open(f, encoding="utf-8").read()]
    assert malos == []


def test_n9103_contadores_miden_ms_bytes_y_hallados(nav):
    """N9.103-1.1/2.1: por web, peticiones reales con su tiempo, bytes y qué contestaron (200 hallado, 404 no hallado)."""
    nav.cache_404_seg = 0
    nav.sesion = SesionFalsa([RespuestaFalsa(200, "hola"), RespuestaFalsa(404, "no")])
    nav.get("https://web.example/a")
    nav.get("https://web.example/b")
    c = nav.contadores["web.example"]
    assert c["red"] == 2 and c["hallados"] == 1 and c["no_hallados"] == 1
    assert c["bytes"] >= 4 and c["ms"] >= 0


def test_n9103_metricas_por_fuente(monkeypatch, tmp_path):
    from scraper import pipeline
    est = {"fuentes": {"a": {"web": "https://web.example/x", "items": 5, "paginas": 2}}}
    monkeypatch.setattr(pipeline, "cargar_estado", lambda p: est)
    r = pipeline.metricas_por_fuente({"web.example": {"red": 3, "hallados": 2, "ms": 10}}, {"rutas": {"estado_fuentes": "data/estado_fuentes.json"}})
    assert r["a"]["items"] == 5 and r["a"]["red"] == 3 and r["a"]["hallados"] == 2
    est["fuentes"]["a"]["web"] = "https://www.web.example/x"          # las peticiones se cuentan sin «www.»
    assert pipeline.metricas_por_fuente({"web.example": {"red": 3}}, {"rutas": {"estado_fuentes": "x"}})["a"]["red"] == 3


def test_cada_intervalo_de_config_se_aplica_a_su_web(tmp_path):
    """N9.132: una clave con «www.» no se aplicaba nunca, porque la web se cuenta sin él."""
    cfg = cargar_config()
    cfg["peticiones"] = {**cfg["peticiones"], "intervalos": {**cfg["peticiones"]["intervalos"], "www.x.org": 7.0}}
    n = Navegador(cfg, str(tmp_path))
    for k, v in cfg["peticiones"]["intervalos"].items():
        assert n._intervalo(n._host(f"https://{k}/x")) == v, k
    assert n._intervalo(n._host("https://x.org/a")) == 7.0


@pytest.mark.parametrize("respuestas,lee", [
    ([(404, "")], True), ([(200, "User-agent: *\nDisallow:")], True), ([(503, "")], False), ([(403, "")], False),
    (["red", "red", "red"], False), (["red", (200, "User-agent: *\nDisallow: /b")], True)])
def test_sin_saber_que_permite_robots_no_se_lee(nav, respuestas, lee):
    """N9.81-B-R9: un corte de red al bajar robots.txt ya no cuenta como permiso; antes se reintenta."""
    import requests

    from scraper.http import Caida

    class Sesion(SesionFalsa):
        def get(self, url, **k):
            r = super().get(url)
            if r == "red":
                raise requests.ConnectionError("corte")
            return RespuestaFalsa(*r, url=url)

    nav.robots, nav.sesion = True, Sesion(respuestas)
    if lee:
        assert nav._permitido("https://web.example/a")
    else:
        with pytest.raises(Bloqueado if respuestas[0] == (403, "") else Caida):      # N9.655: sin respuesta es una web caída, no una prohibida
            nav.get("https://web.example/a")


def test_las_respuestas_de_musicbrainz_no_se_guardan_dos_veces(nav, tmp_path):
    """N9.81-B-R11: lo que sirve de cada respuesta ya va a la caché de MusicBrainz; la página entera se guardaba otra vez."""
    from scraper.musicbrainz import MusicBrainz

    class R:
        status_code, url, encoding, headers = 200, "https://musicbrainz.org/ws/2/x", "utf-8", {}
        text = '{"release-groups": []}'
        content = text.encode()

    nav.sesion = SesionFalsa([R(), R()])
    guardadas = []
    nav._guardar_registro = lambda url, reg: guardadas.append(url)
    mb = MusicBrainz(nav, str(tmp_path / "mb.json"))
    assert mb._json("release-group?query=x") == {"release-groups": []} and guardadas == []
    nav.get("https://revista.example/x")
    assert guardadas == ["https://revista.example/x"]
