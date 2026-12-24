"""Servicios externos sin red: MusicBrainz, Bandcamp, Deezer y el radar, con respuestas
de ejemplo. Escenarios: coincidencia, homónimos, sin resultado, caché, red caída, bloqueo, límites."""
import datetime as dt
import json

import pytest

from scraper.bandcamp import Bandcamp
from scraper.servicios import Extras
from scraper.http import Bloqueado, Respuesta
from scraper.musicbrainz import MusicBrainz
from scraper.radar import TOPE, _paginas, _trozos_mensuales


class Nav:
    """Responde según una función url → valor (texto, (estado, texto), dict→JSON o excepción)."""

    def __init__(self, fn):
        self.fn, self.pedidas = fn, []

    def get(self, url, usar_cache=True, acepta=None, guardar=True):
        self.pedidas.append(url)
        v = self.fn(url)
        if isinstance(v, Exception):
            raise v
        if v is None:
            return Respuesta(url, 404, "")
        if isinstance(v, tuple):
            return Respuesta(url, v[0], v[1])
        return Respuesta(url, 200, v if isinstance(v, str) else json.dumps(v))


def rg(id_, titulo, artista, fecha="2026-10-03", tipo="Album", sec=()):
    return {"id": id_, "title": titulo, "primary-type": tipo, "secondary-types": list(sec), "first-release-date": fecha,
            "artist-credit": [{"name": artista, "artist": {"id": "a-" + artista.lower()}}]}


# ------------------------------------------------------------------ MusicBrainz
def mb(tmp_path, fn):
    return MusicBrainz(Nav(fn), str(tmp_path / "mb.json"), 0.86, dias_reintento=10)


def test_mb_elige_la_coincidencia_y_descarta_parecidos(tmp_path):
    m = mb(tmp_path, lambda u: {"release-groups": [rg("x", "Hard Headed", "Margo Price"),
                                                   rg("ok", "Hard Headed Woman", "Margo Price"),
                                                   rg("y", "Hard Headed Woman", "Margot Prize Tribute Band")]}
           if "release-group" in u else {"releases": []})
    r = m.buscar("Margo Price", "Hard Headed Woman", completar=False)
    assert r["rg"] == "ok" and r["primera_fecha"] == "2026-10-03"


def test_mb_disco_y_sencillo_con_el_mismo_nombre_elige_el_disco(tmp_path):
    sencillo, disco = rg("s", "Dream Chaser", "Willie Nelson"), rg("a", "Dream Chaser", "Willie Nelson")
    sencillo["primary-type"], disco["primary-type"] = "Single", "Album"
    m = mb(tmp_path, lambda u: {"release-groups": [sencillo, disco]} if "release-group" in u else {"releases": []})
    r = m.buscar("Willie Nelson", "Dream Chaser", completar=False)
    assert r["rg"] == "a" and r["tipo"] == "Album"


def test_mb_mismo_titulo_y_nombre_de_pila_abreviado(tmp_path):
    # como la búsqueda real: con artist:"Michael Hurley" no sale; solo con el apellido
    resp = lambda u: ({"release-groups": [rg("a", "First Songs", "Mike Hurley", fecha="1964")]} if "%22hurley%22" in u.lower()
                      else {"release-groups": []}) if "release-group" in u else {"releases": []}
    m = mb(tmp_path, resp)
    r = m.buscar("Michael Hurley", "First Songs", completar=False)
    assert r and r["rg"] == "a" and r["primera_fecha"] == "1964"         # es un disco de 1964: no es novedad
    m2 = mb(tmp_path / "otro", lambda u: {"release-groups": [rg("b", "First Songs", "Mike Hurley")]} if "release-group" in u else {"releases": []})
    assert m2.buscar("Robert Hurley", "First Songs", completar=False) is None   # otra inicial: otro artista


def test_mb_sin_resultado_se_recuerda_y_se_reintenta_pasados_n_dias(tmp_path):
    m = mb(tmp_path, lambda u: {"release-groups": []})
    assert m.buscar("Nadie", "Nada") is None
    n = len(m.nav.pedidas)
    assert m.buscar("Nadie", "Nada") is None and len(m.nav.pedidas) == n          # no repite
    clave = next(iter(m.cache))
    m.cache[clave]["no_encontrado"] = (dt.date.today() - dt.timedelta(days=11)).isoformat()
    m.buscar("Nadie", "Nada")
    assert len(m.nav.pedidas) > n                                                  # pasados 10 días, sí


def test_mb_red_caida_no_se_guarda_como_no_encontrado(tmp_path):
    m = mb(tmp_path, lambda u: ConnectionError("timeout"))
    assert m.buscar("A", "B") is None and not m.cache


def test_mb_bloqueo_para_las_consultas(tmp_path):
    m = mb(tmp_path, lambda u: Bloqueado("musicbrainz.org: 403"))
    assert m.buscar("A", "B") is None and m.bloqueado
    n = len(m.nav.pedidas)
    m.buscar("C", "D")
    assert len(m.nav.pedidas) == n


def test_mb_intercambiable_prueba_artista_y_titulo_al_reves(tmp_path):
    m = mb(tmp_path, lambda u: {"release-groups": [rg("ok", "Pieces", "Ian Noe")]} if "Pieces" in u and "Ian" in u
           and u.index("Pieces") < u.index("Ian") else {"release-groups": []})
    assert m.buscar("Pieces", "Ian Noe", intercambiable=True, completar=False)["rg"] == "ok"


def test_mb_detalles_idioma_sello_pistas_enlaces_portada(tmp_path):
    rels = {"releases": [
        {"id": "r2", "status": "Official", "date": "2026-10-10", "text-representation": {"language": "eng"},
         "label-info": [{"label": {"name": "Tardío"}}], "media": [{"track-count": 3}]},
        {"id": "r1", "status": "Official", "date": "2026-10-03", "country": "US", "text-representation": {"language": "eng"},
         "label-info": [{"label": {"name": "Loma Vista"}}], "media": [{"track-count": 10}, {"track-count": 2}],
         "relations": [{"url": {"resource": "https://margoprice.bandcamp.com/album/hhw"}}],
         "cover-art-archive": {"front": True}},
        {"id": "r3", "status": "Bootleg", "date": "2026-01-01", "text-representation": {"language": "deu"}}]}
    m = mb(tmp_path, lambda u: {"release-groups": [rg("ok", "Hard Headed Woman", "Margo Price")]} if "release-group/" in u else rels)
    r = m.buscar("Margo Price", "Hard Headed Woman")
    assert (r["release"], r["idioma"], r["sellos"], r["pistas"]) == ("r1", "eng", ["Loma Vista"], 12)
    assert r["enlaces"]["bandcamp"].endswith("/album/hhw") and r["portada"].endswith("ok/front-250")


def test_mb_artista_generos_ordenados_y_cacheados(tmp_path):
    m = mb(tmp_path, lambda u: {"name": "Margo Price", "genres": [{"name": "americana", "count": 2}, {"name": "country", "count": 9}],
                                "tags": [{"name": "outlaw", "count": 3}, {"name": "spam", "count": 0}]})
    a = m.artista("abc")
    assert a["generos"] == ["country", "americana"] and a["etiquetas"] == ["outlaw"]
    m.artista("abc")
    assert len(m.nav.pedidas) == 1


# ------------------------------------------------------------------ Bandcamp
LD = '<script type="application/ld+json">{"name": "Hard Headed Woman", "byArtist": {"name": "Margo Price"}, ' \
     '"datePublished": "03 Oct 2026", "numTracks": 12, "keywords": "americana, country, Nashville", ' \
     '"image": ["https://f4.bcbits.com/img/a1_10.jpg"], "publisher": {"name": "Loma Vista"}}</script>'


def test_bandcamp_disco_directo(tmp_path):
    bc = Bandcamp(Nav(lambda u: LD), str(tmp_path / "bc.json"))
    d = bc.disco("Hard Headed Woman", "https://margo.bandcamp.com/album/hhw", None)
    assert d["pistas"] == 12 and d["etiquetas"] == ["americana", "country", "Nashville"] and d["sello"] == "Loma Vista"
    bc.disco("Hard Headed Woman", "https://margo.bandcamp.com/album/hhw", None)
    assert bc.abiertas == 1                                                  # caché


def test_bandcamp_por_pagina_de_artista(tmp_path):
    musica = '<a href="/album/otra-cosa">Otra cosa</a><a href="/album/hard-headed-woman"><p>Hard Headed Woman</p></a>'
    bc = Bandcamp(Nav(lambda u: musica if u.endswith("/music") else LD), str(tmp_path / "bc.json"))
    d = bc.disco("Hard Headed Woman", None, "https://margo.bandcamp.com")
    assert d["titulo"] == "Hard Headed Woman"
    assert bc.nav.pedidas == ["https://margo.bandcamp.com/music", "https://margo.bandcamp.com/album/hard-headed-woman"]


def test_bandcamp_sin_coincidencia_no_abre_nada_mas(tmp_path):
    bc = Bandcamp(Nav(lambda u: '<a href="/album/x">Algo distinto</a>'), str(tmp_path / "bc.json"))
    assert bc.disco("Hard Headed Woman", None, "https://margo.bandcamp.com") is None
    assert bc.nav.pedidas == ["https://margo.bandcamp.com/music"]


def test_bandcamp_bloqueo_y_limite(tmp_path):
    bc = Bandcamp(Nav(lambda u: Bloqueado("bandcamp.com: Client Challenge")), str(tmp_path / "bc.json"))
    assert bc.disco("T", "https://a.bandcamp.com/album/t", None) is None and bc.bloqueado
    bc2 = Bandcamp(Nav(lambda u: LD), str(tmp_path / "bc2.json"), maximo=1)
    bc2.disco("T", "https://a.bandcamp.com/album/t", None)
    assert bc2.disco("U", "https://a.bandcamp.com/album/u", None) is None and bc2.abiertas == 1


def test_bandcamp_pagina_sin_datos_estructurados(tmp_path):
    bc = Bandcamp(Nav(lambda u: "<html>sin json-ld</html>"), str(tmp_path / "bc.json"))
    assert bc.disco("T", "https://a.bandcamp.com/album/t", None) is None


# ------------------------------------------------------------------ Deezer
def test_deezer_tipo_y_umbral(tmp_path):
    ex = Extras(Nav(lambda u: {"data": [
        {"id": 1, "title": "Hard Headed Woman (Single)", "artist": {"name": "Margo Price"}, "record_type": "single"},
        {"id": 2, "title": "Hard Headed Woman", "artist": {"name": "Margo Price"}, "record_type": "album", "nb_tracks": 12,
         "link": "https://www.deezer.com/album/2", "cover_medium": "c250", "cover_xl": "c1000"}]}), {}, str(tmp_path / "x.json"))
    d = ex.deezer("Margo Price", "Hard Headed Woman")
    assert (d["id"], d["tipo"], d["pistas"], d["portada_grande"]) == (2, "album", 12, "c1000")


def _album(i, titulo, tipo="album"):
    return {"id": i, "title": titulo, "artist": {"name": "Occams Laser"}, "record_type": tipo, "nb_tracks": 9, "link": f"https://www.deezer.com/album/{i}",
            "cover_medium": f"c{i}", "cover_xl": f"g{i}"}


def test_deezer_prefiere_el_album_a_su_sencillo_y_lo_vuelve_a_buscar(tmp_path):
    """N9.603: con el mismo nombre se cogía el primero, y si era el sencillo se guardaba para siempre."""
    sencillo, resultados = {**_album(1, "Bandoneon", "single"), "nb_tracks": 1}, []
    ex = Extras(Nav(lambda u: {"data": resultados}), {}, str(tmp_path / "x.json"))
    resultados[:] = [sencillo, _album(2, "Bandoneon")]
    assert ex.deezer("Occams Laser", "Bandoneon")["id"] == 2
    ex.cache.clear()
    resultados[:] = [sencillo]                                          # el álbum aún no está
    assert ex.deezer("Occams Laser", "Bandoneon")["id"] == 1
    n = len(ex.nav.pedidas)
    assert ex.deezer("Occams Laser", "Bandoneon")["id"] == 1 and len(ex.nav.pedidas) == n      # no se pregunta dos veces la misma semana
    next(iter(ex.cache.values()))["visto"] = "2026-01-01"
    resultados[:] = [sencillo, _album(2, "Bandoneon")]
    assert ex.deezer("Occams Laser", "Bandoneon")["id"] == 2


def test_deezer_por_el_enlace_de_musicbrainz_y_no_por_el_nombre(tmp_path):
    """22-dic: «Odyssey of Noise Vol. IV» y «Vol. V» tenían en la web la misma ficha de Deezer, la de otro volumen."""
    ex = Extras(Nav(lambda u: _album(915, "Odyssey of Noise Vol. IV") if u.endswith("/album/915") else {"data": [_album(172, "Odyssey of Noise Vol. II")]}),
                {}, str(tmp_path / "x.json"))
    d = ex.deezer_exacto("https://www.deezer.com/album/915", "Occams Laser", "Odyssey of Noise Vol. IV")
    assert (d["id"], d["pistas"], d["portada_grande"]) == (915, 9, "g915") and len(ex.nav.pedidas) == 1
    assert ex.deezer_exacto("https://www.deezer.com/album/915", "Occams Laser", "Odyssey of Noise Vol. IV") == d and len(ex.nav.pedidas) == 1
    assert ex.deezer_exacto(None, "A", "B") == {} and ex.deezer_exacto("https://www.deezer.com/artist/3", "A", "B") == {} and len(ex.nav.pedidas) == 1


def test_deezer_exacto_no_pide_nada_si_lo_buscado_por_nombre_ya_es_ese(tmp_path):
    ex = Extras(Nav(lambda u: {"data": [_album(2, "Disco")]}), {}, str(tmp_path / "x.json"))
    ex.deezer("Occams Laser", "Disco")
    n = len(ex.nav.pedidas)
    assert ex.deezer_exacto("https://www.deezer.com/es/album/2", "Occams Laser", "Disco")["id"] == 2 and len(ex.nav.pedidas) == n


def test_deezer_exacto_que_ya_no_existe_se_recuerda(tmp_path):
    ex = Extras(Nav(lambda u: {"error": {"code": 800}}), {}, str(tmp_path / "x.json"))
    for _ in range(2):
        assert ex.deezer_exacto("https://www.deezer.com/album/7", "A", "B") == {}
    assert len(ex.nav.pedidas) == 1


def test_al_cambiar_de_ficha_de_deezer_se_van_sus_canciones_y_su_portada():
    from scraper.servicios import poner_deezer
    viejo, nuevo = {"id": 1, "url": "u1", "portada": "p1"}, {"id": 2, "url": "u2", "portada": "p2"}
    d = {"deezer": viejo, "canciones": [{"t": "de otro disco"}], "portada": "p1", "enlaces": {"deezer": "u1"}}
    poner_deezer(d, nuevo)
    assert d == {"deezer": nuevo, "canciones": [], "portada": None, "enlaces": {"deezer": "u2"}}
    d = {"deezer": nuevo, "canciones": [{"t": "suya"}], "portada": "caa", "enlaces": {}}
    poner_deezer(d, dict(nuevo))
    assert d["canciones"] == [{"t": "suya"}] and d["portada"] == "caa"


def test_un_servicio_bloqueado_no_se_vuelve_a_pedir(tmp_path):
    ex = Extras(Nav(lambda u: Bloqueado("deezer: 403")), {}, str(tmp_path / "y.json"))
    assert ex.deezer("A", "B") == {} and "deezer" in ex.bloqueos
    ex.deezer("C", "D")
    assert len(ex.nav.pedidas) == 1


def test_enriquecer_no_lleva_cifras_ni_claves_escritas():
    """N9.413: el parecido, los días de Tidal y la dirección con clave salen de data/config.yaml."""
    from pathlib import Path

    from scraper.config import cargar_config
    c = cargar_config()["enriquecimiento"]["etiquetas_extra"]
    assert c["similitud_minima"] and c["tidal"]["dias_vivo"] and c["tidal"]["dias_muerto"] and "{artista}" in c["theaudiodb"]["url"]
    codigo = "".join(p.read_text(encoding="utf-8") for p in [Path("scraper/enriquecer.py"), *Path("scraper/servicios").glob("*.py")])
    assert "theaudiodb.com" not in codigo and codigo.count("0.86") == 1


# ------------------------------------------------------------------ radar de MusicBrainz
def test_trozos_mensuales_cubren_todo_sin_huecos():
    t = list(_trozos_mensuales(dt.date(2026, 1, 15), dt.date(2026, 4, 3)))
    assert t[0][0] == dt.date(2026, 1, 15) and t[-1][1] == dt.date(2026, 4, 3)
    assert all(b + dt.timedelta(days=1) == c for (_, b), (c, _) in zip(t, t[1:]))
    assert t[1] == (dt.date(2026, 2, 1), dt.date(2026, 2, 28))


def test_radar_divide_el_tramo_si_pasa_del_tope():
    def fn(u):
        n = 700 if "2026-03-01%20TO%202026-03-31" in u else 150
        return {"count": n, "release-groups": [{"id": u[-12:]}]}
    nav = Nav(fn)
    filas = _paginas(nav, dt.date(2026, 3, 1), dt.date(2026, 3, 31), "primarytype:album")
    assert len(nav.pedidas) == 1 + 2 * 2          # tramo entero (700 > 500) → dos mitades de 150 (2 páginas cada una)
    assert len(filas) == 4 and TOPE == 500


def test_captcha_de_siteground_es_un_bloqueo(tmp_path):
    from tests.red_falsa import navegador
    nav = navegador(tmp_path)
    pagina = '<html><head><meta http-equiv="refresh" content="0;/.well-known/sgcaptcha/?r=%2Ffeed%2F"></meta></head></html>'
    assert nav.es_bloqueo(202, pagina, {})


def test_canciones_de_deezer_en_orden(tmp_path):
    import json
    from scraper.servicios import Extras

    class Resp:
        estado = 200
        texto = json.dumps({"data": [
            {"id": 22, "title": "Dos", "title_short": "Dos", "duration": 200, "rank": 500, "track_position": 2, "disk_number": 1},
            {"id": 11, "title": "Uno (Remastered)", "title_short": "Uno", "duration": 185, "rank": 900, "track_position": 1, "disk_number": 1},
            {"id": 33, "title": "Tres", "duration": 90, "track_position": 1, "disk_number": 2}]})

    class Nav:
        def registro_guardado(self, url): return None
        def get(self, url, acepta=None):
            assert url.startswith("https://api.deezer.com/album/42/tracks")
            return Resp()

    ex = Extras(Nav(), {}, str(tmp_path / "c.json"))
    # con el identificador de cada canción (su enlace en Deezer: deezer.com/track/<i>)
    assert ex.canciones_deezer(42) == [{"t": "Uno", "s": 185, "i": 11, "r": 900}, {"t": "Dos", "s": 200, "i": 22, "r": 500}, {"t": "Tres", "s": 90, "i": 33, "r": None}]
    assert ex.canciones_deezer(None) == []


def test_deezer_no_encontrado_caduca_y_prueba_busqueda_libre(tmp_path):
    import datetime as dt
    import json
    from scraper.servicios import Extras
    pedidas = []

    class Resp:
        def __init__(self, datos): self.estado, self.texto = 200, json.dumps({"data": datos})

    class Nav:
        def get(self, url, acepta=None):
            pedidas.append(url)
            if "artist%3A" in url:            # la exacta no encuentra nada
                return Resp([])
            return Resp([{"id": 7, "title": "Sepia", "artist": {"name": "Peter Gallway"}, "record_type": "album",
                          "cover_medium": "https://x/c.jpg", "nb_tracks": 10}])

    ex = Extras(Nav(), {"deezer": {"reintentar_dias": 7}}, str(tmp_path / "c.json"))
    k = "dz:peter gallway|sepia"
    ex.cache[k] = {"_no": (dt.date.today() - dt.timedelta(days=3)).isoformat()}
    assert ex.deezer("Peter Gallway", "Sepia") == {} and not pedidas          # reciente: no se pregunta
    ex.cache[k] = {}                                                          # antiguo (sin fecha): se vuelve a preguntar
    r = ex.deezer("Peter Gallway", "Sepia")
    assert r["id"] == 7 and len(pedidas) == 2                                # exacta y luego libre


def test_sello_y_fecha_de_deezer_solo_del_disco_completo():
    """R26: el sello y la fecha exacta de Deezer, solo si es el disco (no el sencillo) y la fecha cae cerca."""
    from scraper.servicios import completar_con_deezer

    class Ex:
        def __init__(self, det): self.det = det
        def deezer_disco(self, i): return self.det

    base = lambda **k: {"sello": None, "fecha": "2026-11-27", "fecha_exacta": False, "deezer": {"id": 1, "tipo": "album"}, **k}
    d = base()
    assert completar_con_deezer(d, Ex({"tipo": "album", "sello": "Thirty Tigers", "fecha": "2026-11-14"}), {})
    assert d["sello"] == "Thirty Tigers" and d["fecha"] == "2026-11-14" and d["fecha_exacta"] and d["fecha_origen"] == "deezer"
    d = base()                                       # fecha lejana (otra edición): no se toca
    completar_con_deezer(d, Ex({"tipo": "album", "fecha": "2019-03-01"}), {})
    assert d["fecha"] == "2026-11-27" and not d["fecha_exacta"]
    d = base(deezer={"id": 1, "tipo": "single"})     # el sencillo de adelanto: nada
    assert not completar_con_deezer(d, Ex({"tipo": "single", "sello": "X", "fecha": "2026-11-20"}), {})
    assert d["sello"] is None
    d = base(sello="Propio")                         # lo que ya hay no se cambia
    completar_con_deezer(d, Ex({"tipo": "album", "sello": "Otro", "fecha": "2026-11-20"}), {})
    assert d["sello"] == "Propio" and d["fecha"] == "2026-11-20"


def test_radar_deezer_mira_los_artistas_relacionados(tmp_path, monkeypatch):
    """30-nov: Caitlyn Smith no la nombraba ninguna fuente; Deezer la relaciona con dos de los nuestros → su disco entra."""
    import scraper.radar as radar
    mb = tmp_path / "mb.json"
    mb.write_text(json.dumps({"art:1": {"nombre": "Kacey Musgraves"}, "art:2": {"nombre": "Maren Morris"}}))
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: (set(), {"kacey musgraves", "maren morris"}))
    monkeypatch.setattr(radar, "ruta", lambda p: str(p))
    config = {"rutas": {"cache_musicbrainz": str(mb), "cache_radar_deezer": str(tmp_path / "rd.json"), "almacen": str(tmp_path / "nada.db")}}
    ids = {"kacey": 10, "maren": 20}

    def fn(u):
        if "search/artist" in u:
            n = "Kacey Musgraves" if "Kacey" in u else "Maren Morris"
            return {"data": [{"id": ids[n.split()[0].lower()], "name": n}]}
        if u.endswith("/related?limit=20"):
            otro = {"name": "Solo Uno", "id": 77} if "/10/" in u else {"name": "Otro", "id": 88}
            return {"data": [{"id": 99, "name": "Caitlyn Smith"}, otro]}
        if "/artist/99/albums" in u:
            return {"data": [{"title": "Peace in My Mind", "record_type": "album", "release_date": "2026-10-16", "link": "x"}]}
        return {"data": []}

    cfg = {"id": "radar_deezer", "vecinos": {"activo": True, "min_coincidencias": 2}}
    res = radar.leer_radar_deezer(Nav(fn), cfg, dt.date(2026, 11, 30), desde=dt.date(2026, 1, 1), config=config)
    assert [(i.artista, i.titulo) for i in res.items] == [("Caitlyn Smith", "Peace in My Mind")]   # 77 y 88: solo 1 vez
    guardado = json.loads((tmp_path / "rd.json").read_text())
    assert guardado["ids"] == {"kacey musgraves": 10, "maren morris": 20} and "10" in guardado["relacionados"]


def test_deezer_vuelve_a_buscar_si_se_busco_antes_de_salir(tmp_path):
    """4-dic: un disco buscado cuando aún no había salido se vuelve a buscar en cuanto sale (sin esperar 7 días)."""
    import datetime as dt
    hoy = dt.date.today()
    ex = Extras(Nav(lambda u: {"data": [{"id": 5, "title": "T", "artist": {"name": "A"}, "record_type": "album", "nb_tracks": 9,
                                         "cover_medium": "c", "cover_xl": "x", "link": "l", "release_date": hoy.isoformat()}]}),
                {"deezer": {"reintentar_dias": 7}}, str(tmp_path / "c.json"))
    k = "dz:a|t"
    ex.cache[k] = {"_no": (hoy - dt.timedelta(days=2)).isoformat()}
    assert ex.deezer("A", "T", fecha=(hoy - dt.timedelta(days=5)).isoformat()) == {}          # ya había salido: espera
    assert ex.deezer("A", "T", fecha=(hoy - dt.timedelta(days=1)).isoformat()).get("id") == 5   # salió después: se busca


def test_radar_acepta_discos_con_etiqueta_de_interes_en_el_propio_disco():
    """N0.16: un disco etiquetado «synthwave» entra aunque su artista sea desconocido."""
    from scraper.radar import etiqueta_de_interes
    assert etiqueta_de_interes({"tags": [{"name": "Synthwave", "count": 2}]}, {"synthwave"})
    assert not etiqueta_de_interes({"tags": [{"name": "rock", "count": 1}]}, {"synthwave"})
    assert not etiqueta_de_interes({}, {"synthwave"})
    assert not etiqueta_de_interes({"tags": [{"name": "synthwave"}]}, set())


def test_radar_listenbrainz_filtra_por_genero_artista_y_descarta_grabaciones():
    """N0.20: solo álbumes con etiqueta de nuestros géneros o artista conocido; sin conciertos antiguos ni recopilatorios."""
    import datetime as dt
    import json
    from types import SimpleNamespace
    from unittest import mock

    from scraper import radar
    filas = [
        {"release_group_primary_type": "Album", "release_group_mbid": "1", "artist_credit_name": "Synth Kid", "artist_mbids": [],
         "release_name": "Neon Drive", "release_date": "2026-11-20", "release_tags": ["synthwave", "electronic"]},
        {"release_group_primary_type": "Album", "release_group_mbid": "2", "artist_credit_name": "Nadie", "artist_mbids": [],
         "release_name": "Sin etiqueta", "release_date": "2026-11-20", "release_tags": []},
        {"release_group_primary_type": "Album", "release_group_mbid": "3", "artist_credit_name": "Grateful Dead", "artist_mbids": ["x"],
         "release_name": "1992‐03‐11: Nassau Coliseum", "release_date": "2026-11-20", "release_tags": []},
        {"release_group_primary_type": "Single", "release_group_mbid": "4", "artist_credit_name": "Synth Kid", "artist_mbids": [],
         "release_name": "Single", "release_date": "2026-11-20", "release_tags": ["synthwave"]},
        {"release_group_primary_type": "Album", "release_group_mbid": "5", "artist_credit_name": "Various Artists", "artist_mbids": ["x"],
         "release_name": "Mixtape", "release_date": "2026-11-20", "release_tags": ["synthwave"]},
    ]
    nav = SimpleNamespace(get=lambda url, acepta=None: SimpleNamespace(estado=200, texto=json.dumps({"payload": {"releases": filas}})))
    config = {"rutas": {"taxonomia": "data/taxonomia.yaml"}}
    with mock.patch.object(radar, "artistas_de_interes", return_value=({"x"}, set())):
        res = radar.leer_radar_listenbrainz(nav, {"id": "lb", "dias_atras": 7, "dias_adelante": 0, "dias_por_peticion": 7},
                                            dt.date(2026, 11, 27), None, config)
    assert [i.titulo for i in res.items] == ["Neon Drive"]


def test_deezer_no_esta_solo_se_reintenta_entre_fecha_menos_7_y_mas_14(tmp_path):
    """N9.103-2.11: fuera de la ventana de la fecha de lanzamiento no se vuelve a preguntar; dentro, cada `reintentar_dias`."""
    import datetime as dt
    hoy = dt.date.today()
    cfg = {"deezer": {"reintentar_dias": 7, "ventana_reintento": {"antes_dias": 7, "despues_dias": 14}}}
    pedidas = []

    def resp(u):
        pedidas.append(u)
        return {"data": []}
    ex = Extras(Nav(resp), cfg, str(tmp_path / "c.json"))
    antiguo = (hoy - dt.timedelta(days=10)).isoformat()
    k = "dz:a|t"
    ex.cache[k] = {"_no": antiguo}
    f = lambda dias: (hoy + dt.timedelta(days=dias)).isoformat()
    assert ex.deezer("A", "T", fecha=f(-60)) == {} and not pedidas          # salió hace 60 días: fuera de ventana, no se pregunta
    assert ex.deezer("A", "T", fecha=f(-15)) == {} and not pedidas          # hace 15 (> 14): tampoco
    assert ex.deezer("A", "T", fecha=f(30)) == {} and not pedidas           # sale en 30 días (< -7): aún no
    ex.cache[k] = {"_no": antiguo}
    ex.deezer("A", "T", fecha=f(-10)); n1 = len(pedidas)                    # salió hace 10: dentro: se pregunta
    assert n1 > 0
    ex.cache[k] = {"_no": antiguo}
    ex.deezer("A", "T", fecha=f(5)); assert len(pedidas) > n1               # sale en 5 días (≥ -7): dentro
    ex.cache[k] = {"_no": (hoy - dt.timedelta(days=2)).isoformat()}
    n2 = len(pedidas)
    ex.deezer("A", "T", fecha=f(-10)); assert len(pedidas) == n2            # dentro, pero preguntado hace 2 días (< 7)


def test_etiquetas_extra_acumulativas_e_idempotentes():
    """N9.103-2.3: dos pasadas con TheAudioDB a distinto tope dan lo mismo y no se pierde nada."""
    from scraper.enriquecer import fusionar_etiquetas_extra as f
    base = [{"etiqueta": "Outlaw Country", "origen": "wikidata"}, {"etiqueta": "alt-country", "origen": "theaudiodb"}]
    sin_tadb = [{"etiqueta": "outlaw country", "origen": "wikidata"}, {"etiqueta": "Americana", "origen": "deezer"}]
    con_tadb = sin_tadb + [{"etiqueta": "Alt-Country", "origen": "theaudiodb"}]
    a = f(base, sin_tadb)                      # pasada con tope agotado: no pierde la de TheAudioDB
    b = f(base, con_tadb)                      # pasada con la consulta hecha
    assert {(x["etiqueta"].lower(), x["origen"]) for x in a} == {(x["etiqueta"].lower(), x["origen"]) for x in b}
    assert f(a, sin_tadb) == a and f(f(a, sin_tadb), sin_tadb) == a            # idempotente
    assert f(None, []) == [] and len(f(None, con_tadb)) == 3


def _radar_deezer_de_prueba(tmp_path, monkeypatch, nombres, albumes_de, cfg_extra, hoy, previo=None):
    import urllib.parse
    import zlib
    import scraper.radar as radar
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: (set(), {n.lower() for n in nombres}))
    monkeypatch.setattr(radar, "ruta", lambda p: str(p))
    monkeypatch.setattr(radar.cache_almacen, "musicbrainz", lambda c: {f"art:{i}": {"nombre": n} for i, n in enumerate(nombres)})
    p_rd = tmp_path / "rd.json"
    if previo is not None:
        p_rd.write_text(json.dumps(previo))
    llamadas = []

    def fn(u):
        llamadas.append(u)
        if "search/artist" in u:
            n = urllib.parse.unquote(u.split("q=")[1])
            return {"data": [{"id": zlib.crc32(n.encode()) % 10000, "name": n}]}
        for n, albs in albumes_de.items():
            if f"/artist/{zlib.crc32(n.encode()) % 10000}/albums" in u:
                return {"data": albs}
        return {"data": []}
    cfg = {"id": "radar_deezer", "hilos": 1, **cfg_extra}
    config = {"rutas": {"cache_radar_deezer": str(p_rd)}}
    res = radar.leer_radar_deezer(Nav(fn), cfg, hoy, desde=dt.date(2026, 1, 1), config=config)
    return res, llamadas, json.loads(p_rd.read_text())


def test_radar_deezer_respeta_presupuesto_y_continua_por_los_menos_recientes(tmp_path, monkeypatch):
    """N9.103-1.5: con tope de peticiones no se pasa; la carga siguiente empieza por los artistas consultados hace más."""
    hoy = dt.date(2026, 12, 13)
    nombres = [f"Artista {c}" for c in "abcdef"]
    res, llamadas, rd = _radar_deezer_de_prueba(tmp_path, monkeypatch, nombres, {}, {"presupuesto_peticiones": 6}, hoy)
    assert len(llamadas) <= 7 and res.paginas == len(llamadas) and "presupuesto" in res.detalle     # tope blando: termina el artista en curso
    hechos = set(rd["consultado"])
    assert 0 < len(hechos) < 6
    res2, _, rd2 = _radar_deezer_de_prueba(tmp_path, monkeypatch, nombres, {}, {"presupuesto_peticiones": 6}, hoy + dt.timedelta(days=1),
                                           previo=rd)
    assert hechos <= set(rd2["consultado"]) and len(rd2["consultado"]) > len(hechos)           # sigue con otros, no repite


def test_radar_deezer_da_lo_mismo_con_varios_a_la_vez(tmp_path, monkeypatch):
    """N9.401: cuatro a la vez, mismos discos en el mismo orden y lo mismo recordado. El ritmo no cambia: lo pone scraper/http.py."""
    nombres = [f"Artista {c}" for c in "abcdefghij"]
    con = {n: [{"title": f"Disco de {n}", "record_type": "album", "release_date": "2026-12-01", "link": "x"}] for n in nombres[::2]}
    (tmp_path / "1").mkdir(), (tmp_path / "4").mkdir()
    uno, cuatro = [_radar_deezer_de_prueba(tmp_path / str(h), monkeypatch, nombres, con, {"hilos": h}, dt.date(2026, 12, 13)) for h in (1, 4)]
    assert [i.titulo for i in uno[0].items] == [i.titulo for i in cuatro[0].items] and len(uno[0].items) == 5
    assert uno[2] == cuatro[2] and uno[0].paginas == cuatro[0].paginas == 20


def test_radar_deezer_recuerda_sin_novedades_y_no_pierde_los_que_si_tienen(tmp_path, monkeypatch):
    hoy = dt.date(2026, 12, 13)
    con = {"Con Disco": [{"title": "Nuevo", "record_type": "album", "release_date": "2026-12-01", "link": "x"}]}
    res, ll1, rd = _radar_deezer_de_prueba(tmp_path, monkeypatch, ["Con Disco", "Sin Disco"], con, {"sin_novedades_dias": 14}, hoy)
    assert [i.titulo for i in res.items] == ["Nuevo"] and len(rd["sin_novedades"]) == 1
    res2, ll2, _ = _radar_deezer_de_prueba(tmp_path, monkeypatch, ["Con Disco", "Sin Disco"], con, {"sin_novedades_dias": 14},
                                           hoy + dt.timedelta(days=3), previo=rd)
    assert [i.titulo for i in res2.items] == ["Nuevo"]                                         # el que tiene novedades se sigue leyendo
    assert len(ll2) == len(ll1) - 3                      # sin las 2 búsquedas de id (ya guardados) ni el álbum de «Sin Disco»


def test_radar_deezer_da_la_vuelta_a_todos_los_artistas(tmp_path, monkeypatch):
    """N9.652: con más artistas que el tope se cortaba la lista por orden alfabético y de la K en adelante no se preguntaba nunca."""
    nombres = [f"Artista {c}" for c in "abcdefghij"]
    con = {"Artista j": [{"title": "Entre visitas", "record_type": "album", "release_date": "2025-03-01", "link": "x"}]}
    rd, vistos, titulos, hoy = None, set(), [], dt.date(2026, 12, 5)
    for semana in range(4):
        res, _, rd = _radar_deezer_de_prueba(tmp_path, monkeypatch, nombres, con, {"max_artistas": 3, "ventana_entera": True, "_anio_ventana": 2025,
                                                                                   "dias_entre_consultas": 5}, hoy + dt.timedelta(weeks=semana), previo=rd)
        vistos |= set(rd["consultado"])
        titulos += [i.titulo for i in res.items]
    assert len(vistos) == 10 and titulos == ["Entre visitas"]      # salió antes del tramo de la carga corta, y entra igual


def test_radar_deezer_no_confunde_a_dos_con_el_mismo_nombre(tmp_path, monkeypatch):
    """N9.652: de los que se llaman igual se elige el que tiene un disco de los nuestros; si ninguno lo tiene, no entra nada suyo."""
    import scraper.radar as radar
    disco = lambda t, f: {"title": t, "record_type": "album", "release_date": f, "link": "x"}
    p_d = tmp_path / "discos.json"
    p_d.write_text(json.dumps([{"artista": a, "titulo": t, "fecha": "1987-01-01", "subgeneros": ["x"], "fuentes": [{"id": i}]} for a, t, i in
                               (("Vorn", "Aurora", "klof"), ("Vorn", "Antiguo", "klof"), ("Under", "Malign", "klof"), ("Solo Radar", "Uno", "radar_listenbrainz"))]))
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: (set(), {"vorn", "under", "solo radar"}))
    monkeypatch.setattr(radar, "ruta", lambda p: str(p))
    monkeypatch.setattr(radar.cache_almacen, "musicbrainz", lambda c: {})

    def fn(u):
        if "search/artist" in u:
            return {"data": [{"id": i, "name": "VORN"} for i in (1, 2)] if "Vorn" in u else [{"id": 3, "name": "Under"}]}
        return {"data": {"1": [disco("Checkmate", "2026-01-09")], "2": [disco("Aurora (Deluxe)", "2024-01-01"), disco("Nuevo", "2026-02-01"), disco("Nuevo (2026 Mix)", "2026-06-01"), disco("Antiguo", "2026-01-28")],
                         "3": [disco("Frio Y Serio", "2025-03-21")]}[u.split("/artist/")[1].split("/")[0]]}
    cfg = {"id": "radar_deezer", "hilos": 1, "solo_con_apoyo": True}
    res = radar.leer_radar_deezer(Nav(fn), cfg, dt.date(2026, 12, 1), dt.date(2025, 1, 1), {"rutas": {"cache_radar_deezer": str(tmp_path / "rd.json"), "discos": str(p_d)}})
    assert [(i.artista, i.titulo) for i in res.items] == [("Vorn", "Nuevo")] and "1 con el nombre de otro" in res.detalle
    assert json.loads((tmp_path / "rd.json").read_text())["ids"] == {"vorn": 2, "under": 3}      # «Solo Radar» no lo nombra ninguna revista: no se pregunta


def test_radar_deezer_reconoce_un_disco_que_ya_esta_con_otra_firma():
    from scraper.radar import como_se_llama
    firmas = {"something soft": [("2025-05-16", "M(h)aol")], "homegrown": [("2025-07-18", "Cole Quest")], "closer to the bone": [("2025-02-07", "Tommy Castro & the Painkillers")]}
    quien = lambda t, f, a: como_se_llama(t, dt.date.fromisoformat(f), a, firmas)
    assert quien("Something Soft", "2025-05-16", "Mhaol") == "M(h)aol" and quien("Closer To The Bone", "2025-02-07", "Tommy Castro") == "Tommy Castro & the Painkillers"
    assert quien("Homegrown", "2025-07-18", "Darius Rucker") == "Darius Rucker" and quien("Something Soft", "2026-05-16", "Otro") == "Otro"      # una palabra sola, o un año después, es otro disco


def test_radar_deezer_guarda_lo_preguntado_aunque_se_corte_y_aguanta_un_fichero_roto(tmp_path, monkeypatch):
    """N9.511: un bloqueo a mitad no pierde los números de artista ya averiguados, y un fichero a medias no deja la fuente rota."""
    import scraper.radar as radar
    from scraper.http import Bloqueado
    p_rd = tmp_path / "rd.json"
    p_rd.write_text('{"ids": {"a')
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: (set(), {"ana", "bea"}))
    monkeypatch.setattr(radar, "ruta", lambda p: str(p))
    monkeypatch.setattr(radar.cache_almacen, "musicbrainz", lambda c: {"art:1": {"nombre": "Ana"}, "art:2": {"nombre": "Bea"}})

    def fn(u):
        if "q=Bea" in u:
            raise Bloqueado("deezer")
        return {"data": [{"id": 5, "name": "Ana"}]} if "search/artist" in u else {"data": []}
    with pytest.raises(Bloqueado):
        radar.leer_radar_deezer(Nav(fn), {"id": "radar_deezer"}, dt.date(2026, 12, 1), config={"rutas": {"cache_radar_deezer": str(p_rd)}})
    assert json.loads(p_rd.read_text())["ids"] == {"ana": 5}


def test_la_fecha_de_deezer_vale_siempre_si_solo_se_sabia_el_ano_por_una_lista():
    from scraper.servicios import completar_con_deezer
    ex = type("Ex", (), {"deezer_disco": lambda self, i: {"tipo": "album", "fecha": "2025-10-03"}})()
    d = {"fecha": "2025-01-01", "fecha_exacta": False, "fecha_origen": "lista", "deezer": {"id": 1, "tipo": "album"}}
    assert completar_con_deezer(d, ex, {}) and (d["fecha"], d["fecha_exacta"], d["fecha_origen"]) == ("2025-10-03", True, "deezer")
