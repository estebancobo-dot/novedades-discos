"""Cliente HTTP educado: bloqueos, 429/503, ritmo con varios hilos, caché y escritura atómica."""
import http.server
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from scraper.config import cargar_config
from scraper.http import Bloqueado, Navegador, Prohibido, guardar_json
from tests.red_falsa import Red, envejecer, navegador


@pytest.fixture
def nav(tmp_path, monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)          # las esperas no hacen falta en la prueba
    return navegador(tmp_path)


def test_detecta_verificacion_anti_bots(nav):
    assert nav.es_bloqueo(200, "<html><title>Just a moment...</title>", {})
    assert nav.es_bloqueo(200, "ok", {"cf-mitigated": "challenge"})
    assert nav.es_bloqueo(403, "prohibido", {})
    assert not nav.es_bloqueo(200, "<title>Reseñas</title>", {})


def test_bloqueo_marca_la_web_y_no_vuelve_a_pedir(nav):
    red = Red(nav, [(200, "<title>Just a moment...</title>")])
    with pytest.raises(Bloqueado):
        nav.get("https://web.example/a")
    with pytest.raises(Bloqueado):
        nav.get("https://web.example/b")                    # ya no se pide: se deja la web
    assert red.llamadas == 1


def test_429_espera_y_reintenta_antes_de_bloquear(nav):
    red = Red(nav, [(429, "", {"Retry-After": "3"}), (200, "bien")])
    r = nav.get("https://web.example/api")
    assert r.estado == 200 and r.texto == "bien" and red.llamadas == 2


@pytest.mark.parametrize("dice, espera", [("3", 3), ("100", 100), ("fecha", 40), ("mañana", None), (None, None)])
def test_se_espera_lo_que_pide_la_web(tmp_path, monkeypatch, dice, espera):
    """Con más de 60 segundos no se esperaba y la web se daba por bloqueada toda la carga; con la hora en vez de los segundos, no se le hacía caso."""
    from email.utils import formatdate
    n, dormido = navegador(tmp_path), []
    monkeypatch.setattr("scraper.http.time.sleep", dormido.append)
    cab = {} if dice is None else {"Retry-After": formatdate(time.time() + 40, usegmt=True) if dice == "fecha" else dice}
    Red(n, [(429, "", cab), (200, "bien")])
    assert n.get("https://web.example/api").texto == "bien"
    assert abs(max(dormido) - (espera or n.p["espera_429_seg"])) <= 1.5


def test_429_persistente_acaba_en_bloqueo(nav):
    red = Red(nav, [(429,)] * 3)
    with pytest.raises(Bloqueado):
        nav.get("https://web.example/api")
    assert red.llamadas == 3                         # 1 + 2 reintentos


def test_503_de_musicbrainz_se_reintenta(nav):
    Red(nav, [(503,), (503,), (200, "{}")])
    assert nav.get("https://musicbrainz.org/ws/2/x").estado == 200


def test_cache_evita_repetir_peticion(nav):
    red = Red(nav, [(200, "uno")])
    assert nav.get("https://web.example/c").texto == "uno"
    assert nav.get("https://web.example/c").desde_cache
    assert red.llamadas == 1


def test_404_no_se_guarda_ni_bloquea(nav):
    nav.caducidad = {**nav.caducidad, "horas_404": 0}                                   # con la caché de 404 apagada, el siguiente intento vuelve a preguntar
    Red(nav, [(404, "no"), (200, "ya")])
    assert nav.get("https://web.example/d").estado == 404
    assert nav.get("https://web.example/d").estado == 200


def test_404_se_recuerda_el_tiempo_configurado(nav):
    """F3-12/F3-44: una página que da 404 (año sin publicar) no se vuelve a pedir dentro de `cache_404_horas`."""
    assert nav.caducidad["horas_404"] > 0
    red = Red(nav, [(404, "no")])
    assert nav.get("https://web.example/futuro").estado == 404
    r = nav.get("https://web.example/futuro")
    assert r.estado == 404 and r.desde_cache and red.llamadas == 1
    assert nav.contadores["web.example"]["404_cache"] == 1


def test_406_es_bloqueo(nav):
    """F1-07: PopMatters responde 406 a los clientes automáticos: se deja la web."""
    assert nav.es_bloqueo(406, "Not Acceptable", {})


def test_peticion_condicional_etag_y_304(nav):
    """E1/F1-25/F2-04/F3-11: con la copia caducada se reenvía ETag y Last-Modified; un 304 renueva la copia sin descargar."""
    url = "https://web.example/feed"
    red = Red(nav, [(200, "<rss/>", {"ETag": '"abc"', "Last-Modified": "Sat, 01 Jan 2026 00:00:00 GMT"})])
    assert nav.get(url).texto == "<rss/>"
    envejecer(nav, url, 48)
    red.guion = [(304, "")]
    r = nav.get(url)
    assert r.estado == 200 and r.texto == "<rss/>" and r.desde_cache and r.revalidada
    enviada = red.enviadas[-1].headers
    assert enviada["If-None-Match"] == '"abc"' and enviada["If-Modified-Since"].startswith("Sat, 01 Jan 2026")
    assert nav.contadores["web.example"]["304"] == 1
    assert nav.get(url).desde_cache and red.llamadas == 2        # la fecha interna se renovó: ya es vigente


def test_sin_validadores_no_hay_peticion_condicional_y_200_reemplaza(nav):
    url = "https://web.example/sinetag"
    red = Red(nav, [(200, "uno")])
    nav.get(url)
    envejecer(nav, url, 48)
    red.guion = [(200, "dos", {"ETag": "x"})]
    assert nav.get(url).texto == "dos"
    assert "If-None-Match" not in red.enviadas[-1].headers
    assert nav._previa(url).headers["ETag"] == "x" and nav.registro_guardado(url)["texto"] == "dos"


def test_5xx_de_cualquier_web_se_reintenta_con_retroceso_exponencial_y_aleatorio(nav, monkeypatch):
    esperas = []
    monkeypatch.setattr(time, "sleep", lambda s: esperas.append(s))
    Red(nav, [(502,), (500,), (200, "ok")])
    assert nav.get("https://web.example/x5").texto == "ok"
    base = nav.p["espera_503_seg"]
    assert len(esperas) == 2
    assert base <= esperas[0] <= base * 1.25 + 1e-9 and 2 * base <= esperas[1] <= 2 * base * 1.25 + 1e-9


def test_5xx_persistente_se_devuelve_tras_los_reintentos(nav):
    red = Red(nav, [(500,)] * 5)
    assert nav.get("https://web.example/x6").estado == 500
    assert red.llamadas == 1 + nav.p["reintentos_5xx"]


def test_dominio_suspendido_o_redirigido_es_una_caida(nav):
    """F3-02: una redirección a una página de suspensión o a otro dominio es un error, no datos; y no se guarda."""
    from scraper.http import Caida
    destinos = {"/lista": "https://web.example/cgi-sys/suspendedpage.cgi", "/lista2": "https://otro-dominio.com/", "/lista3": "https://www.web.example/buena"}
    Red(nav, lambda p: (302, "", {"Location": destinos[p.path_url]}) if p.path_url in destinos else "ok")
    with pytest.raises(Caida):
        nav.get("https://web.example/lista")
    with pytest.raises(ConnectionError):                    # Caida es un ConnectionError: leer_fuente la deja en «error»
        nav.get("https://web.example/lista2")
    assert nav.registro_guardado("https://web.example/lista") is None and nav.registro_guardado("https://web.example/lista2") is None
    r = nav.get("https://web.example/lista3")               # www y http→https no son caída
    assert r.texto == "ok" and r.url == "https://www.web.example/buena" and nav.get("https://web.example/lista3").desde_cache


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
    """Se guardó antes de conocer la señal: se quita y se pide otra vez; no cuenta como bloqueo de hoy."""
    url = "https://web.example/lista"
    red = Red(nav, ["<p>Please wait while your request is being verified...</p>", "contenido bueno"])
    textos, nav.bloqueo = nav.bloqueo, {**nav.bloqueo, "textos": []}
    nav.get(url)
    nav.bloqueo = textos
    assert nav.get(url).texto == "contenido bueno" and red.llamadas == 2 and not nav.hosts_bloqueados


# ---- N9.81-A8 / E5: una sola capa HTTP -------------------------------------------------------------------------

def test_5xx_de_cualquier_web_se_reintenta_con_retroceso(nav):
    esperas = []
    time.sleep = lambda s: esperas.append(s)
    Red(nav, [(500,), (502,), (200, "ok")])
    assert nav.get("https://web.example/x").texto == "ok"
    assert len(esperas) == 2 and esperas[0] < esperas[1]       # exponencial (con algo de azar, nunca baja)


def test_5xx_persistente_devuelve_el_estado_y_no_se_guarda(nav):
    red = Red(nav, [(503,)] * 3)
    assert nav.get("https://web.example/x").estado == 503 and red.llamadas == 3     # 1 + 2 reintentos
    assert nav.registro_guardado("https://web.example/x") is None


def test_post_json_usa_ritmo_bloqueo_y_agente_de_musicbrainz(nav):
    red = Red(nav, [(200, "[1]"), (403, "no")])
    r = nav.post_json("https://api.listenbrainz.org/1/popularity/artist", {"artist_mbids": ["a"]})
    assert r.estado == 200 and json.loads(red.enviadas[0].body) == {"artist_mbids": ["a"]}
    assert red.enviadas[0].headers["User-Agent"] == nav.identificacion["user_agent_musicbrainz"] and red.enviadas[0].headers["Content-Type"] == "application/json"
    with pytest.raises(Bloqueado):
        nav.post_json("https://api.listenbrainz.org/1/popularity/artist", {})
    with pytest.raises(Bloqueado):
        nav.post_json("https://api.listenbrainz.org/1/popularity/artist", {})
    assert red.llamadas == 2


def test_cupo_agotado_espera_lo_que_diga_la_cabecera(nav):
    esperas = []
    time.sleep = lambda s: esperas.append(s)
    Red(nav, [(200, "{}", {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset-In": "7"})])
    nav.get("https://web.example/c")
    assert 7.0 in esperas


def test_intervalo_gana_la_clave_mas_especifica(nav):
    nav.intervalos = {"api.listenbrainz.org": 1.0, "labs.api.listenbrainz.org": 0.6}
    assert nav._intervalo("labs.api.listenbrainz.org") == 0.6 and nav._intervalo("api.listenbrainz.org") == 1.0


def test_flujo_para_ante_bloqueo_y_error(nav):
    Red(nav, ["trozos", (404,), (403,)])
    assert nav.flujo("https://data.example/f.tar").raw.read() == b"trozos"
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
    nav.caducidad = {**nav.caducidad, "horas_404": 0}
    Red(nav, [(200, "hola"), (404, "no")])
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

    nav.robots = True
    Red(nav, [requests.ConnectionError("corte") if r == "red" else r for r in respuestas] + [(503,)] * 2)
    if lee:
        assert nav._permitido("https://web.example/a")
    else:
        with pytest.raises(Bloqueado if respuestas[0] == (403, "") else Caida):      # N9.655: sin respuesta es una web caída, no una prohibida
            nav.get("https://web.example/a")


def test_las_respuestas_de_musicbrainz_no_se_guardan_dos_veces(nav, tmp_path):
    """N9.81-B-R11: lo que sirve de cada respuesta ya va a la caché de MusicBrainz; la página entera se guardaba otra vez."""
    from scraper.musicbrainz import MusicBrainz

    Red(nav, lambda p: '{"release-groups": []}')
    mb = MusicBrainz(nav, str(tmp_path / "mb.json"))
    assert mb._json("release-group?query=x") == {"release-groups": []} and len(nav.guardada.cache.responses) == 0
    nav.get("https://revista.example/x")
    assert len(nav.guardada.cache.responses) == 1
    red = Red(nav, lambda p: '{"name": "Wilco"}')        # N9.668: la ficha del artista sí se guarda: la lee después la fase `artistas`
    mb.artista("9e53f84d-ef44-4c16-9677-5fd4d78cbd7d")
    from scraper.artistas import _cache_http
    from scraper.musicbrainz import url_ficha
    assert red.llamadas == 1 and _cache_http(nav, url_ficha("9e53f84d-ef44-4c16-9677-5fd4d78cbd7d"))["name"] == "Wilco" and red.llamadas == 1


def test_cada_404_caduca_con_su_regla_y_una_lista_cerrada_dura_mas(tmp_path):
    """F3-05/F3-12: 20 h para una página normal, 1 h para un 404 y un año para la lista de un año cerrado."""
    n = navegador(tmp_path)
    n.caducidad = {"horas": 20, "horas_404": 1}
    red = Red(n, lambda p: (404, "no") if "nada" in p.url else "ok")
    for u, horas, h in (("nada", 2, None), ("normal", 21, None), ("cerrada", 24 * 30, 8760)):
        url = f"https://web.example/{u}"
        n.get(url, cache_horas=h)
        antes = red.llamadas
        assert n.get(url, cache_horas=h).desde_cache
        envejecer(n, url, horas)
        assert n.get(url, cache_horas=h).desde_cache is (u == "cerrada")
        assert red.llamadas == antes + (u != "cerrada")


@pytest.mark.parametrize("guardar", [True, False])
def test_si_se_piden_datos_y_llega_otra_cosa_se_repite_y_una_verificacion_no(tmp_path, guardar):
    """ListenBrainz contestó 9 veces «200» sin datos (8 al 24-dic) y esos discos se perdían."""
    n = navegador(tmp_path, espera_red_seg=0)
    red = Red(n, ["upstream error", '{"a": 1}'])
    assert n.get("https://api.example/x", acepta="application/json", guardar=guardar).texto == '{"a": 1}' and red.llamadas == 2
    red = Red(n, lambda p: "<html>no es lo pedido")                   # si insiste, se entrega lo que dio, como siempre
    assert n.get("https://api.example/y", acepta="application/json", guardar=guardar).texto.startswith("<html>") and red.llamadas == 3
    red = Red(n, lambda p: "<title>Just a moment...</title>")
    with pytest.raises(Bloqueado):
        n.get("https://otra.example/z", acepta="application/json", guardar=guardar)
    assert red.llamadas == 1


def test_la_misma_pagina_pedida_con_otras_cabeceras_es_la_misma_copia(nav):
    red = Red(nav, lambda p: (200, "{}", {"Vary": "Accept, User-Agent, Cookie"}))
    nav.get("https://web.example/v", acepta="application/json")
    assert nav.get("https://web.example/v").desde_cache and red.llamadas == 1


@pytest.mark.parametrize("robots, permite", [(b"", True), (b"\xef\xbb\xbfUser-agent: *\nDisallow: /x", False), (b"# cami\xf3n\nUser-agent: *\nDisallow: /x", False)])
def test_robots_vacio_permite_todo_y_con_marca_invisible_se_respeta(tmp_path, monkeypatch, robots, permite):
    """24-dic, prueba de humo: dos revistas con robots.txt de 0 bytes dejaron de leerse, porque un «200» en blanco se tomaba siempre por un fallo."""
    pedidas = []

    class Sitio(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            pedidas.append(self.path)
            cuerpo = robots if self.path == "/robots.txt" else b"bien"
            self.send_response(200)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sitio) as s:
        threading.Thread(target=s.serve_forever, daemon=True).start()
        nav = navegador(tmp_path, espera_red_seg=0.01, respetar_robots_txt=True)
        if permite:
            assert nav.get("http" + f"://127.0.0.1:{s.server_port}/x").texto == "bien" and pedidas == ["/robots.txt", "/x"]
        else:
            with pytest.raises(Prohibido):
                nav.get("http" + f"://127.0.0.1:{s.server_port}/x")
            assert pedidas == ["/robots.txt"]
        s.shutdown()


@pytest.mark.parametrize("guardar", [True, False])
@pytest.mark.parametrize("fallo, insiste", [("cortada", True), ("muda", True), ("vacia", True), ("siempre_vacia", False)])
def test_una_pagina_cortada_muda_o_vacia_se_vuelve_a_pedir(tmp_path, monkeypatch, fallo, insiste, guardar):
    """24-dic: con un servidor de verdad (la red simulada no enseña un corte a mitad de página). La pieza antigua reintentaba los cortes y la nueva, al principio, no."""
    pedidas = []

    class Sitio(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            pedidas.append(self.path)
            falla = len(pedidas) == 1 or fallo == "siempre_vacia"
            if falla and fallo == "muda":                 # cierra sin contestar
                return
            self.send_response(200)
            self.send_header("Content-Length", "5000" if falla and fallo == "cortada" else "0" if falla else "4")
            self.end_headers()
            self.wfile.write(b"" if falla and fallo != "cortada" else b"bien")

    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sitio) as s:
        threading.Thread(target=s.serve_forever, daemon=True).start()
        nav, url = navegador(tmp_path, espera_red_seg=0.01), "http" + f"://127.0.0.1:{s.server_port}/x"
        if insiste:
            assert nav.get(url, guardar=guardar).texto == "bien" and len(pedidas) == 2
        else:
            with pytest.raises(ConnectionError, match="sin contenido"):
                nav.get(url, guardar=guardar)
            assert len(pedidas) == nav.p["reintentos_red"] + 1 and nav.registro_guardado(url) is None      # y nunca se guarda una página en blanco
        s.shutdown()


def test_muchos_hilos_a_la_vez_encuentran_siempre_la_pagina_guardada(tmp_path):
    """N9.666: ni una petición de más, y cada uno recibe la suya."""
    n = navegador(tmp_path)
    red = Red(n, lambda p: "x" * 3000 + p.url)
    urls = [f"https://a{i}.example/p" for i in range(12)]
    for u in urls:
        n.get(u)
    with ThreadPoolExecutor(8) as ex:
        textos = list(ex.map(lambda i: n.get(urls[i // 40 % 12]).texto.endswith(urls[i // 40 % 12]), range(2400)))
    assert all(textos) and red.llamadas == 12


def test_se_cuentan_las_paginas_bajadas_dos_veces(nav):
    """N9.679: pedir a la red la misma dirección dos veces en una fase es gasto; un reintento o una página guardada, no."""
    Red(nav, lambda p: "bien")
    nav.get("https://web.example/a")
    nav.get("https://web.example/a")                          # de la caché
    nav.get("https://web.example/b", usar_cache=False)
    assert "repetidas" not in nav.contadores["web.example"]
    nav.get("https://web.example/a", usar_cache=False)
    assert nav.contadores["web.example"]["repetidas"] == 1
