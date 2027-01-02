"""N9.307: enriquecer y Bandcamp no pierden trabajo ni se atascan.
Vaciado en SIGTERM, un disco que falla no tira la fase, candidatos cada N discos, TheAudioDB «0» se refresca,
Discogs a 1,1 s solo con token, Bandcamp sin gastar tope con la caché y con caducidad en errores pasajeros."""
import datetime as dt
import json

from scraper import enriquecer as E
from scraper.bandcamp import Bandcamp


class Resp:
    def __init__(self, estado=200, texto="", desde_cache=False):
        self.estado, self.texto, self.desde_cache, self.url = estado, texto, desde_cache, "u"


class Nav:
    def __init__(self, f):
        self.f, self.urls, self.intervalos = f, [], {"api.discogs.com": 2.5}
        self.cabeceras_host = {}

    def get(self, url, usar_cache=True, acepta=None, guardar=True):
        self.urls.append(url)
        v = self.f(url)
        if isinstance(v, Exception):
            raise v
        return v


# ------------------------------------------------------------------ enriquecer.main de punta a punta (sin red)
class Rota(dict):
    def get(self, k, *a):
        if k == "enlaces":
            raise ValueError("fecha rota")
        return super().get(k, *a)


def _main(tmp_path, monkeypatch, n_discos=5, cada=2, tocar=lambda ee, candidatos: None):
    cfg = E.cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_etiquetas_extra=str(tmp_path / "extra.json"), estado_fuentes=str(tmp_path / "estado.json"))
    ee = cfg["enriquecimiento"]["etiquetas_extra"]
    for s in ("deezer", "wikidata", "discogs", "theaudiodb"):
        ee[s] = {"activo": False}
    ee["tidal"] = {"comprobar": False}
    ee["guardar_candidatos_cada"] = cada
    cfg["enriquecimiento"]["resenas_agregadores"] = []
    monkeypatch.setattr(E, "cargar_config", lambda: cfg)
    monkeypatch.setattr(E, "ruta", lambda r: r if r.startswith("/") else E.os.path.join(E.RAIZ, r))
    monkeypatch.setattr(E, "Navegador", lambda c, r: Nav(lambda u: Resp(404)))
    monkeypatch.setattr(E.cache_almacen, "musicbrainz", lambda c: {})
    candidatos = [{"artista": f"A{i}", "titulo": f"T{i}", "subgeneros": []} for i in range(n_discos)]
    candidatos[1] = Rota(candidatos[1])
    tocar(ee, candidatos)
    escrituras, vaciadores = [], []
    monkeypatch.setattr(E.datos_io, "preparar", lambda c, f: None)
    monkeypatch.setattr(E.datos_io, "leer", lambda c, t: candidatos)
    monkeypatch.setattr(E.datos_io, "escribir", lambda c, t, filas: escrituras.append(len(list(filas))))
    monkeypatch.setattr(E.datos_io, "terminar", lambda c, f: None)
    monkeypatch.setattr(E, "registrar", lambda f: vaciadores.append(f))
    E.main()
    return escrituras, vaciadores, json.loads((tmp_path / "estado.json").read_text())


def test_main_vacia_en_sigterm_aparta_el_disco_roto_y_escribe_candidatos_por_bloques(tmp_path, monkeypatch):
    escrituras, vaciadores, estado = _main(tmp_path, monkeypatch)
    assert [v.__self__.__class__.__name__ for v in vaciadores] == ["Extras", "Bandcamp"]      # SIGTERM vacía la caché de etiquetas extra y la de Bandcamp (N9.596)
    assert len(escrituras) == 3                                                   # 5 discos, bloques de 2: 2 puntos de control + la escritura final
    ee = estado["etiquetas_extra"]
    assert ee["discos_con_error"] == 1 and "ValueError" in ee["errores_disco"][0]["motivo"] and "A1" in ee["errores_disco"][0]["disco"]


def test_theaudiodb_solo_se_pregunta_por_lo_que_nadie_mas_resolvio(tmp_path, monkeypatch):
    """N9.81-B-E2: el tope de consultas se gastaba siempre en los mismos, aunque ya tuvieran su estilo."""
    preguntados = []
    monkeypatch.setattr(E.Extras, "theaudiodb", lambda self, artista, mbid=None: preguntados.append(artista) or [])

    def tocar(ee, candidatos):
        ee["theaudiodb"] = {"activo": True}
        candidatos[0]["etiquetas_extra"] = [{"etiqueta": "outlaw country", "origen": "wikidata"}]
    _, _, estado = _main(tmp_path, monkeypatch, tocar=tocar)
    assert sorted(preguntados) == ["A2", "A3", "A4"], preguntados          # A0 ya tiene estilo; A1 es el disco roto


# ------------------------------------------------------------------ TheAudioDB «0» y Discogs con token
def test_theaudiodb_entrada_antigua_sin_fecha_se_vuelve_a_pedir_y_se_fecha(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"tadb:banda x": ["Blues"]}))
    ex = E.Extras(Nav(lambda u: Resp(200, json.dumps({"artists": [{"strArtist": "Banda X", "strGenre": "Rock"}]}))), {"theaudiodb": {"url": "https://tadb.example/?s={artista}"}}, str(p))
    assert ex.theaudiodb("Banda X") == ["Rock"] and len(ex.nav.urls) == 1
    assert ex.tadb_fecha("Banda X") == dt.date.today().isoformat()


def test_theaudiodb_fecha_rota_no_tumba_y_peticion_fallida_conserva_lo_anterior(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"tadb:banda x": {"v": ["Blues"], "f": "ayer"}}))
    ex = E.Extras(Nav(lambda u: Resp(500)), {"theaudiodb": {"url": "https://tadb.example/?s={artista}"}}, str(p))
    assert ex.theaudiodb("Banda X") == ["Blues"]


def test_discogs_a_1_1_s_solo_con_token(monkeypatch):
    cfg = {"discogs": {"variable_token": "DISCOGS_TOKEN", "intervalo_con_token": 1.1}}
    nav = Nav(lambda u: None)
    monkeypatch.delenv("DISCOGS_TOKEN", raising=False)
    assert E.aplicar_intervalo_con_clave(nav, cfg) is None and nav.intervalos["api.discogs.com"] == 2.5
    monkeypatch.setenv("DISCOGS_TOKEN", "x")
    assert E.aplicar_intervalo_con_clave(nav, cfg) == 1.1 and nav.intervalos["api.discogs.com"] == 1.1
    assert E.aplicar_intervalo_con_clave(Nav(None), {"discogs": {"variable_token": "DISCOGS_TOKEN"}}) is None     # sin ajuste en config: nada


def test_la_clave_de_discogs_va_en_la_cabecera_y_no_se_guarda(tmp_path, monkeypatch):
    """22-dic: iba en la dirección, la dirección se guarda con cada página y la caché estuvo en git hasta el 13-dic: la clave quedó a la vista."""
    from tests.red_falsa import Red, navegador
    monkeypatch.setenv("DISCOGS_TOKEN", "clave-secreta")
    nav = navegador(tmp_path)
    E.aplicar_intervalo_con_clave(nav, {"discogs": {"variable_token": "DISCOGS_TOKEN"}})
    nav.intervalos = {}
    red = Red(nav, lambda p: '{"styles": ["Folk Rock"]}')
    nav.get("https://api.discogs.com/masters/1")
    nav.get("https://www.deezer.com/x", usar_cache=False)
    assert red.enviadas[0].headers["Authorization"] == "Discogs token=clave-secreta" and "Authorization" not in red.enviadas[1].headers
    assert "clave-secreta" not in red.enviadas[0].url and nav.get("https://api.discogs.com/masters/1").desde_cache
    guardado = b"".join(f.read_bytes() for f in (tmp_path / "http").iterdir())
    assert b"masters/1" in guardado and b"clave-secreta" not in guardado


# ------------------------------------------------------------------ Bandcamp
LD = '<script type="application/ld+json">{"name": "T", "numTracks": 3, "keywords": "folk"}</script>'
URL = "https://a.bandcamp.com/album/t"


def test_bandcamp_las_lecturas_de_cache_no_gastan_el_tope(tmp_path):
    bc = Bandcamp(Nav(lambda u: Resp(200, LD, desde_cache=True)), str(tmp_path / "b.json"), maximo=1)
    for i in range(4):
        assert bc.disco("T", f"https://a.bandcamp.com/album/t{i}", None)["pistas"] == 3
    assert bc.abiertas == 0
    bc2 = Bandcamp(Nav(lambda u: Resp(200, LD)), str(tmp_path / "b2.json"), maximo=1)
    bc2.disco("T", URL, None)
    assert bc2.abiertas == 1 and bc2.disco("U", URL + "2", None) is None          # las de red sí cuentan


def test_bandcamp_una_pagina_apuntada_vacia_se_lee_una_vez_mas_y_dice_por_que(tmp_path):
    """28-dic: 242 discos enlazaban a una página apuntada vacía, sin saber si no existía o si aquel día no se pudo leer."""
    casos = {URL + "1": (Resp(200, LD), "url"), URL + "2": (Resp(404), "_no_existe"), URL + "3": (Resp(200, "<html>sin datos</html>"), "_sin_datos"), URL + "4": (Resp(503), "_no")}
    bc = Bandcamp(Nav(lambda u: casos[u][0]), str(tmp_path / "b.json"))
    bc.cache = {u: {} for u in casos} | {"https://a.bandcamp.com/|T": {}}
    for _ in range(2):
        for u in casos:
            assert (bc.disco("T", u, None) is not None) == (casos[u][1] == "url")
        assert bc.disco("T", None, "https://a.bandcamp.com/") is None          # buscado en la página del artista y no estaba: no se repite
    assert sorted(bc.nav.urls) == sorted(casos) and all(k in bc.cache[u] for u, (_, k) in casos.items())
    assert [u for u in [*casos, "https://sin.bandcamp.com/album/leer"] if not bc.vive("T", u)] == [URL + "2"] and len(bc.nav.urls) == 4          # ni repite ni abre páginas nuevas


def test_bandcamp_error_pasajero_caduca_y_el_404_es_definitivo(tmp_path):
    respuestas = [Resp(500)]
    bc = Bandcamp(Nav(lambda u: respuestas[0]), str(tmp_path / "b.json"), reintento_error_dias=30)
    assert bc.disco("T", URL, None) is None and "_no" in bc.cache[URL]            # apuntado con fecha, no como «no existe»
    respuestas[0] = Resp(200, LD)
    assert bc.disco("T", URL, None) is None and len(bc.nav.urls) == 1             # aún no toca reintentar
    bc.cache[URL]["_no"] = (dt.date.today() - dt.timedelta(days=31)).isoformat()   # caducó
    assert bc.disco("T", URL, None)["pistas"] == 3 and len(bc.nav.urls) == 2
    bc404 = Bandcamp(Nav(lambda u: Resp(404)), str(tmp_path / "c.json"))
    assert bc404.disco("T", URL, None) is None and "_no_existe" in bc404.cache[URL]          # 404: definitivo
    assert bc404.disco("T", URL, None) is None and len(bc404.nav.urls) == 1
    bcc = Bandcamp(Nav(lambda u: ConnectionError("timeout")), str(tmp_path / "d.json"))
    bcc.disco("T", URL, None)
    assert "_no" in bcc.cache[URL]


def test_las_respuestas_guardadas_no_se_reescriben_cada_cien_discos(tmp_path, monkeypatch):
    """N9.103-2.15: 25 MB a disco cada 100 discos; ahora una vez por minuto, y `guardar` (al parar o terminar) escribe siempre."""
    import time

    from scraper import enriquecer
    reloj = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: reloj[0])
    ex = enriquecer.Extras(None, {"guardar_cada_seg": 60}, str(tmp_path / "e.json"))
    ex.cache["dz:a"] = 1
    escritas = []
    for _ in range(20):
        reloj[0] += 10
        escritas.append(ex.guardar_a_ratos())
    assert escritas.count(True) == 3
    ex.cache["dz:b"] = 2
    ex.guardar()
    assert '"dz:b"' in (tmp_path / "e.json").read_text(encoding="utf-8")


def test_un_disco_que_ya_tiene_genero_tambien_busca_su_portada_en_la_resena(tmp_path, monkeypatch):
    """N9.576: «Empath» entró con género y salía antes de mirar la foto de su reseña: se quedaba sin portada en la primera pantalla."""
    foto = "https://distortedsoundmag.com/wp-content/uploads/2026/12/Empath-Empath.jpg"
    disco = {"artista": "Empath", "titulo": "Empath", "subgeneros": [], "etiquetas_originales": ["Progressive Rock"], "fuentes": [],
             "resenas": [{"fuente": "distortedsound", "url": "https://distortedsoundmag.com/album-review-empath-empath/"}]}
    monkeypatch.setattr(E, "clasificar_disco", lambda d, tax, *a: {"subgeneros": [next(iter(tax.sub))]})
    monkeypatch.setattr(E, "portada_de_resena", lambda d, *a: (foto, d["resenas"][0]["url"]) if d.get("resenas") else None)
    _main(tmp_path, monkeypatch, tocar=lambda ee, candidatos: candidatos.append(disco))
    assert disco["portada"] == foto and [(x["via"], x["pagina"]) for x in disco["imagenes"]] == [("resena", disco["resenas"][0]["url"])]

