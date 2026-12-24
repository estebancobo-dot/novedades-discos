"""N9.81-H: rendimiento de recoger medido con red simulada (llamadas por disco antes/después), cortacircuitos, caché sin fecha,
candidatos partidos a prueba de cortes y lectura de Bandcamp adelantada."""
import datetime as dt
import json
import os
import time

import pytest
import requests

from scraper import candidatos_io, recoger
from scraper.config import cargar_config
from scraper.http import Caida, Respuesta
from scraper.musicbrainz import MusicBrainz
from scraper.util import dias_escalonados
from scraper.volcado_mb import Indice, escribir_reducido
from tests.red_falsa import Red, navegador


class NavMB:
    """MusicBrainz simulado: cuenta las llamadas a la API. `conocidos` = discos que sí existen."""

    def __init__(self, conocidos=()):
        self.n = 0
        self.conocidos = set(conocidos)

    def get(self, url, usar_cache=True, acepta=None, guardar=True):
        self.n += 1
        import urllib.parse
        q = urllib.parse.unquote(url)
        for a, t in self.conocidos:
            if f'"{t}"' in q and a in q:
                return Respuesta(url, 200, json.dumps({"release-groups": [
                    {"id": f"id-{t}", "title": t, "primary-type": "Album", "first-release-date": "2026-01-01",
                     "artist-credit": [{"name": a, "joinphrase": "", "artist": {"id": f"art-{a}"}}]}]}))
        return Respuesta(url, 200, json.dumps({"release-groups": []}))


def _disco_n(i):
    return f"Banda Numero {i}", f"Disco Raro {i}"


def test_no_encontrados_con_espera_progresiva_hacen_menos_llamadas(tmp_path):
    """100 discos que nunca existen, una pasada cada 5 días durante 120 días: antes 10-20 días fijos, ahora se duplica hasta ×4."""
    llamadas = {}
    for nombre, factor in (("antes", 1), ("despues", 4)):
        nav = NavMB()
        m = MusicBrainz(nav, str(tmp_path / f"{nombre}.json"), 0.86, 10, 10, factor_reintento_max=factor)
        for dia in range(0, 120, 5):
            # el tiempo avanza: se retrasan las fechas guardadas en vez de tocar el reloj
            for v in m.cache.values():
                v["no_encontrado"] = (dt.date.fromisoformat(v["no_encontrado"]) - dt.timedelta(days=5 if dia else 0)).isoformat()
            for i in range(100):
                m.buscar(*_disco_n(i), completar=False)
        llamadas[nombre] = nav.n
    assert llamadas["despues"] < llamadas["antes"] * 0.7, llamadas      # medido: ~40 % menos
    # y lo guardado antes de esta versión (sin `intentos`) se lee igual: cuenta como un intento
    m = MusicBrainz(NavMB(), str(tmp_path / "viejo.json"), 0.86, 10, 10, factor_reintento_max=4)
    k = "rg:banda numero 1|disco raro 1"
    m.cache[k] = {"no_encontrado": (dt.date.today() - dt.timedelta(days=dias_escalonados(10, 10, k))).isoformat()}
    m.buscar(*_disco_n(1), completar=False)
    assert m.cache[k]["intentos"] == 2


def test_el_indice_local_evita_la_api_solo_en_aciertos(tmp_path):
    rgs = [{"id": f"loc{i}", "title": f"Disco Local {i}", "primary-type": "Album", "first-release-date": "2026-03-01",
            "artist-credit": [{"name": f"Artista Local {i}", "joinphrase": "", "artist": {"id": f"al{i}"}}]} for i in range(50)]
    ruta = str(tmp_path / "indice.json.gz")
    escribir_reducido(iter(rgs), ruta)
    ind = Indice.cargar(ruta)
    assert len(ind) == 50
    nav = NavMB()
    m = MusicBrainz(nav, str(tmp_path / "mb.json"), 0.86, local=ind)
    for i in range(50):
        assert m.buscar(f"Artista Local {i}", f"Disco Local {i}", completar=False)["rg"] == f"loc{i}"
    assert nav.n == 0 and m.desde_local == 50                          # antes: 50 búsquedas a ≥1,1 s = 55 s
    assert m.buscar("Nadie", "Nada", completar=False) is None and nav.n >= 1   # lo que no está en el índice sigue yendo a la API
    # un índice incompleto nunca marca «no encontrado» por sí solo: sin acierto local se pregunta a la API
    assert m.cache["rg:nadie|nada"]["no_encontrado"]


def test_mb_mide_el_tiempo_dentro_de_las_llamadas(tmp_path):
    class Lenta(NavMB):
        def get(self, *a, **k):
            time.sleep(0.02)
            return super().get(*a, **k)
    m = MusicBrainz(Lenta(), str(tmp_path / "mb.json"), 0.86)
    m.buscar("A", "B", completar=False)
    assert m.llamadas_reales >= 1 and m.seg_en_get >= 0.02


# ------------------------------------------------------------------ http
@pytest.fixture
def nav(tmp_path, monkeypatch):
    n = navegador(tmp_path, cortacircuitos_fallos=3, cortacircuitos_por_host={})
    n.dormido = []
    monkeypatch.setattr(time, "sleep", lambda s: n.dormido.append(s))
    return n


def test_cortacircuitos_salta_el_resto_de_un_servidor_caido(nav):
    def contesta(p):
        return requests.ConnectionError("caído") if "muerta" in p.url else "ok"
    red = Red(nav, contesta)
    for i in range(3):
        with pytest.raises(ConnectionError):
            nav.get(f"https://muerta.example/p{i}")
    n = red.llamadas
    with pytest.raises(Caida):                       # la 4.ª ya no sale a la red
        nav.get("https://muerta.example/p4")
    assert red.llamadas == n and "muerta.example" in nav.hosts_caidos
    assert nav.get("https://viva.example/a").estado == 200         # otro servidor sigue funcionando


def test_el_retroceso_total_de_una_peticion_tiene_tope(nav):
    red = Red(nav, lambda p: (503,))
    nav.get("https://musicbrainz.org/ws/2/x")
    assert 1 < red.llamadas <= 1 + nav.p["reintentos_503"]
    # antes: 5 reintentos con 3·2^n ≈ 93-116 s por URL de un servidor muerto
    assert nav.p["espera_total_max_seg"] <= 60
    assert max(nav.dormido) <= 60


# ------------------------------------------------------------ candidatos
def test_candidatos_se_recuperan_tras_un_corte_entre_los_renombrados(tmp_path):
    p = str(tmp_path / "candidatos.json")
    candidatos_io.escribir(p, [{"id": "a", "fecha": "2026-01-02"}, {"id": "b", "fecha": "2026-02-02"}])
    d = candidatos_io.carpeta(p)
    viejo = f"{d}.123.viejo"
    os.rename(d, viejo)                                    # corte: la carpeta quedó sin su nombre
    os.makedirs(f"{d}.123.nuevo")
    hace = time.time() - 600
    for x in (viejo, f"{d}.123.nuevo"):
        os.utime(x, (hace, hace))
    assert sorted(x["id"] for x in candidatos_io.leer(p)) == ["a", "b"]
    assert os.path.isdir(d) and not os.path.exists(viejo) and not os.path.exists(f"{d}.123.nuevo")


def test_migrar_parte_el_fichero_unico_en_trozos(tmp_path):
    p = str(tmp_path / "candidatos.json")
    with open(p, "w") as f:
        json.dump([{"id": "a", "fecha": "2026-01-02"}, {"id": "b", "fecha": "2026-02-02"}, {"id": "c"}], f)
    assert candidatos_io.migrar(p) and not os.path.exists(p)
    assert sorted(os.listdir(candidatos_io.carpeta(p))) == ["2026-01.jsonl.gz", "2026-02.jsonl.gz", "sin-fecha.jsonl.gz"]
    assert not candidatos_io.migrar(p)


# ------------------------------------------------------ recoger / Bandcamp
def test_bandcamp_adelantado_usa_los_mismos_argumentos_que_disco():
    from scraper.lectores import Item
    it = Item(fuente="f", artista="Banda", titulo="Disco", fecha=None, fecha_tipo="lanzamiento")
    d = {"items": [it], "mb": {"titulo": "Disco", "enlaces": {"bandcamp": "https://x.bandcamp.com/album/disco"}}, "mb_artistas": []}
    assert recoger._args_bandcamp(d, {"f": {"rol": "listado"}}) == ("Disco", "https://x.bandcamp.com/album/disco", None)
    d["mb"]["enlaces"] = {}
    d["mb_artistas"] = [{"enlaces": {"bandcamp": "https://x.bandcamp.com"}}]
    assert recoger._args_bandcamp(d, {"f": {"rol": "listado"}}) == ("Disco", None, "https://x.bandcamp.com")
    d["mb_artistas"] = []
    assert recoger._args_bandcamp(d, {"f": {"rol": "listado"}}) is None


def test_la_config_trae_los_ajustes_de_n981h():
    c = cargar_config()
    assert int(c["peticiones"]["hilos_musicbrainz"]) >= 8
    assert int(c["recogida"]["factor_reintento_musicbrainz_max"]) >= 2
    assert float(c["peticiones"]["espera_total_max_seg"]) <= 60 and int(c["peticiones"]["cortacircuitos_fallos"]) >= 1
