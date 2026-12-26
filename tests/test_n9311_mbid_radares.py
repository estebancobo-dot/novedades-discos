"""N9.311: un disco de radar que ya trae su mbid se consulta por gid (una ficha), no con búsqueda Lucene por nombre."""
import datetime as dt
import json

GID = "11111111-2222-3333-4444-555555555555"
FICHA = {"id": GID, "title": "Disco Uno", "primary-type": "Album", "secondary-types": [], "first-release-date": "2026-03-01",
         "artist-credit": [{"name": "Grupo Uno", "joinphrase": "", "artist": {"id": "aaaa"}}]}


class _R:
    estado, desde_cache = 200, False

    def __init__(self, cuerpo):
        self.texto = json.dumps(cuerpo)


class _Nav:
    def __init__(self):
        self.urls = []

    def get(self, url, **k):
        self.urls.append(url)
        return _R(FICHA)


def test_item_guarda_el_mbid_y_el_contrato_lo_sabe():
    from scraper import recoger
    from scraper.lectores import Item
    assert Item("f", "A", "T").mbid is None
    assert "mbid" in recoger.claves_item()


def test_radar_musicbrainz_pone_el_mbid_en_el_item(monkeypatch):
    from scraper import radar
    fila = {"id": GID, "title": "Disco Uno", "primary-type": "Album", "first-release-date": "2026-03-01",
            "artist-credit": [{"name": "Grupo Uno", "artist": {"id": "aaaa"}}]}
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: ({"aaaa"}, set()))
    monkeypatch.setattr(radar, "_paginas", lambda *a, **k: [fila])
    res = radar.leer_radar(None, {"id": "radar_musicbrainz", "hilos": 1}, dt.date(2026, 3, 10), dt.date(2026, 3, 1), {})
    assert [i.mbid for i in res.items] == [GID]


def test_por_gid_no_hace_busqueda_lucene(tmp_path):
    from scraper.musicbrainz import MusicBrainz
    nav = _Nav()
    mb = MusicBrainz(nav, str(tmp_path / "mb.json"))
    r = mb.por_gid(GID, completar=False)
    assert r["rg"] == GID and r["artistas_id"] == ["aaaa"] and r["tipo"] == "Album"
    assert len(nav.urls) == 1 and "query=" not in nav.urls[0] and GID in nav.urls[0]
    assert mb.por_gid(GID, completar=False) == r and len(nav.urls) == 1        # la segunda sale de la caché


def test_por_gid_usa_el_indice_local_sin_red(tmp_path):
    from scraper.musicbrainz import MusicBrainz
    from scraper.volcado_mb import Indice, indexar
    nav = _Nav()
    mb = MusicBrainz(nav, str(tmp_path / "mb.json"), local=Indice(indexar([FICHA])))
    assert mb.por_gid(GID, completar=False)["rg"] == GID and nav.urls == []


def test_recoger_elige_el_mbid_del_grupo():
    from scraper import recoger
    from scraper.lectores import Item
    a, b = Item("f1", "A", "T"), Item("f2", "A", "T", mbid=GID)
    assert recoger.mbid_rg_de({"items": [a, b]}) == GID and recoger.mbid_rg_de({"items": [a]}) is None


def test_no_se_vuelve_a_pedir_lo_guardado_con_otra_clave(tmp_path):
    """N9.475: la carga del 21-dic pidió 6.285 discos por id y 6.181 ya estaban completos, guardados por nombre (`rg:`)."""
    from scraper.musicbrainz import MusicBrainz
    completo = {"rg": GID, "titulo": "Disco Uno", "artistas_id": ["aaaa"], "tipo": "Album", "release": "r1", "idioma": "eng", "sellos": ["S"],
                "pistas": 10, "pais": "US", "fecha_release": "2026-03-01", "enlaces": {"bandcamp": "https://x"}, "creditos": [], "portada": None}
    ruta = tmp_path / "mb.json"
    ruta.write_text(json.dumps({"rg:grupo uno|disco uno": completo, "art:zz": {"nombre": "Z"}, "rg:nada|nada": {"no_encontrado": "2026-12-01"}}))
    nav = _Nav()
    mb = MusicBrainz(nav, str(ruta))
    assert mb.por_gid(GID) == completo and nav.urls == [] and mb.reutilizados == 1
    assert f"gid:{GID}" not in mb.cache                       # tampoco se guarda dos veces
    # al revés: por nombre, con los detalles ya guardados por id
    otro = MusicBrainz(nav, str(tmp_path / "vacia.json"))
    otro.cache[f"gid:{GID}"] = otro._por_rg[GID] = completo
    sin_detalle = {"rg": GID, "titulo": "Disco Uno"}
    assert otro.completar(sin_detalle)["enlaces"] == completo["enlaces"] and sin_detalle["release"] == "r1" and nav.urls == []


def test_un_disco_sin_detalles_se_pide_una_sola_vez(tmp_path):
    from scraper.musicbrainz import MusicBrainz

    class Nav(_Nav):
        def get(self, url, **k):
            self.urls.append(url)
            return _R({"releases": [{"id": "r1", "text-representation": {"language": "eng"}}]} if "/release?" in url else FICHA)
    nav = Nav()
    mb = MusicBrainz(nav, str(tmp_path / "mb.json"))
    assert mb.por_gid(GID)["release"] == "r1" and len(nav.urls) == 2
    assert mb.completar({"rg": GID})["release"] == "r1" and len(nav.urls) == 2


def test_un_volcado_nuevo_pone_al_dia_la_fecha_guardada_sin_red(tmp_path):
    """N9.514: un disco guardado con fecha «2026» que luego se retrasa al 1-mar se corrige desde el índice; con el mismo volcado no se toca."""
    from scraper.musicbrainz import MusicBrainz
    from scraper.volcado_mb import Indice, indexar
    ruta = tmp_path / "mb.json"
    ruta.write_text(json.dumps({"rg:grupo uno|disco uno": {"rg": GID, "titulo": "Disco Uno", "primera_fecha": "2026", "release": "r1", "creditos": []}}))
    ind = Indice(indexar([FICHA]))
    ind.version = "v2"
    nav = _Nav()
    mb = MusicBrainz(nav, str(ruta), local=ind)
    r = mb.buscar("Grupo Uno", "Disco Uno")
    assert r["primera_fecha"] == "2026-03-01" and r["volcado"] == "v2" and r["release"] == "r1" and nav.urls == []
    r["primera_fecha"] = "2026-04-01"                       # leído de la API después de ese volcado: no se pisa
    assert mb.por_gid(GID)["primera_fecha"] == "2026-04-01"
    sin = MusicBrainz(nav, str(ruta))                       # sin índice todo sigue como antes
    assert sin.buscar("Grupo Uno", "Disco Uno")["primera_fecha"] == "2026"


def test_salta_la_alarma_si_se_pide_lo_que_ya_estaba_guardado(tmp_path, monkeypatch):
    """N9.476: sin el arreglo N9.475 (`_guardado`) la alarma salta en las primeras 100 peticiones; con él, no se pide nada."""
    from scraper.musicbrainz import MusicBrainz, alarma_repetidas
    ids = [f"{n:08x}-2222-3333-4444-555555555555" for n in range(120)]
    ruta = tmp_path / "mb.json"
    ruta.write_text(json.dumps({f"rg:a|{i}": {"rg": i, "titulo": "T", "release": "r1", "creditos": []} for i in ids}))
    bien = MusicBrainz(_Nav(), str(ruta))
    for i in ids:
        bien.por_gid(i)
    assert bien.llamadas_reales == 0 and alarma_repetidas(bien) is None
    mal = MusicBrainz(_Nav(), str(ruta))
    monkeypatch.setattr(mal, "_guardado", lambda rg: None)
    for i in ids:
        mal.por_gid(i, completar=False)
    assert mal.repetidas == 120 and "120 de 120" in alarma_repetidas(mal)
    nuevos = MusicBrainz(_Nav(), str(tmp_path / "vacia.json"))
    for i in ids:
        nuevos.por_gid(i, completar=False)
    assert nuevos.llamadas_reales == 120 and alarma_repetidas(nuevos) is None       # pedir lo nuevo es normal


def test_aviso_si_una_fase_tarda_mucho_mas_que_la_ultima_vez():
    from scraper.pipeline import aviso_lentitud
    assert aviso_lentitud("recoger", 5 * 3600, 2955) == "recoger lleva 300 min y lo más que ha tardado en las últimas cargas son 49"
    assert aviso_lentitud("recoger", 3000, 2955) is None and aviso_lentitud("web", 90, 30) is None and aviso_lentitud("x", 9999, None) is None


def test_el_sencillo_que_se_llama_como_el_album_no_ocupa_su_sitio(tmp_path):
    """N9.603: MusicBrainz solo tiene el sencillo de adelanto y el disco del mismo nombre sale semanas después. (Con «Arion – Like The Phoenix I Will Rise» era mentira:
    un calendario anunció el sencillo como disco; eso lo quita `consolidar.canciones_sueltas`.)"""
    import datetime as dt

    from scraper.musicbrainz import MusicBrainz
    from scraper.recoger import sencillo_previo
    from scraper.volcado_mb import Indice, indexar
    m = {"tipo": "Single", "primera_fecha": "2025-01-17"}
    assert sencillo_previo(m, dt.date(2025, 2, 28), 21)
    assert not sencillo_previo(m, dt.date(2025, 1, 24), 21) and not sencillo_previo(m, None, 21)           # casi el mismo día, o sin fecha: es un sencillo
    assert not sencillo_previo({**m, "tipo": "Album"}, dt.date(2025, 2, 28), 21) and not sencillo_previo({**m, "primera_fecha": "2025"}, dt.date(2025, 2, 28), 21)
    rg = lambda i, tipo: {"id": i, "title": "Bandoneon", "primary-type": tipo, "first-release-date": "2025-01-17", "artist-credit": [{"name": "Azar", "artist": {"id": "a1", "name": "Azar"}}]}
    mb = MusicBrainz(None, str(tmp_path / "mb.json"), local=Indice(indexar([rg("s", "Single")])))
    assert mb.buscar("Azar", "Bandoneon", completar=False)["rg"] == "s"
    mb.local = Indice(indexar([rg("s", "Single"), rg("d", "Album")]))                                      # el volcado siguiente ya trae el álbum
    assert mb.buscar("Azar", "Bandoneon", completar=False)["rg"] == "d"
