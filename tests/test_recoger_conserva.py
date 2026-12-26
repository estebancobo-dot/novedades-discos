"""N9.403: un fallo suelto (un disco, un mes, un artista) no tira lo que ya se ha leído."""
import datetime as dt
from types import SimpleNamespace

import pytest

from scraper import radar, recoger
from scraper.http import Bloqueado
from scraper.lectores import Item

HOY = dt.date(2026, 3, 10)


def _disco(clave, mbid=None, fecha=None):
    return {"clave": clave, "items": [Item(fuente="f", artista=clave, titulo="T", mbid=mbid, fecha=fecha)]}


def test_se_empareja_primero_lo_que_trae_identificador_y_lo_mas_reciente():
    ds = [_disco("sin-fecha"), _disco("viejo", None, dt.date(2025, 1, 1)), _disco("nuevo", None, dt.date(2026, 1, 1)), _disco("con-id", "x", dt.date(2024, 1, 1))]
    assert [d["clave"] for d in recoger.orden_emparejado(ds)] == ["con-id", "nuevo", "viejo", "sin-fecha"]


def _contexto(discos):
    from scraper.config import cargar_config
    config = {**cargar_config(), "enriquecimiento": {}}
    return SimpleNamespace(args=[], config=config, discos=discos, nav=None, por_id={"f": {}}, rec={}, reglas={})


def test_un_disco_que_falla_no_para_a_los_demas(monkeypatch, capsys):
    ds = [_disco(str(i)) for i in range(30)]
    monkeypatch.setattr(recoger, "mbid_rg_de", lambda d: 1 / 0 if d.get("roto") and "mb" not in d else None)
    monkeypatch.setattr(recoger, "orden_emparejado", list)
    ds[3]["roto"] = True
    recoger.fase_enriquecer(_contexto(ds))
    assert all(d["mb"] is None and d["mb_artistas"] == [] for d in ds) and "1 de 30" in capsys.readouterr().out
    for d in ds:
        d.pop("mb")
        d["roto"] = True
    with pytest.raises(ZeroDivisionError):            # si fallan todos no son discos raros: la carga tiene que parar
        recoger.fase_enriquecer(_contexto(ds))


@pytest.mark.parametrize("error", [ConnectionError("sin respuesta"), Bloqueado("429")])
def test_un_mes_que_falla_no_tira_los_otros(monkeypatch, error):
    fila = {"id": "g", "title": "Uno", "first-release-date": "2026-03-01", "artist-credit": [{"name": "A", "artist": {"id": "a"}}]}
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: ({"a"}, set()))

    def paginas(nav, lo, hi, tipos):
        if lo.month != 3 or todos_mal:
            raise error
        return [fila]
    monkeypatch.setattr(radar, "_paginas", paginas)
    todos_mal = False
    res = radar.leer_radar(None, {"id": "r", "hilos": 1, "dias_adelante": 60}, HOY, dt.date(2026, 3, 1), {})
    assert [i.titulo for i in res.items] == ["Uno"] and "se conserva lo leído" in res.aviso
    todos_mal = True
    with pytest.raises(type(error)):                  # sin nada leído, la fuente sale como caída o bloqueada
        radar.leer_radar(None, {"id": "r", "hilos": 1}, HOY, dt.date(2026, 3, 1), {})


def test_un_artista_que_falla_en_deezer_no_tira_a_los_demas(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(radar, "artistas_de_interes", lambda c: (set(), {"bueno", "malo"}))
    monkeypatch.setattr(radar, "ruta", str)
    monkeypatch.setattr(radar.cache_almacen, "musicbrainz", lambda c: {"art:1": {"nombre": "Bueno"}, "art:2": {"nombre": "Malo"}})

    class Nav:
        def get(self, url, **k):
            if "Malo" in url or caido:
                raise ConnectionError("sin respuesta")
            datos = [{"id": 1, "name": "Bueno"}] if "search" in url else [{"title": "Uno", "record_type": "album", "release_date": "2026-03-01", "link": "x"}]
            return SimpleNamespace(estado=200, desde_cache=False, texto=json.dumps({"data": datos}))
    cfg, config = {"id": "d", "hilos": 1}, {"rutas": {"cache_radar_deezer": str(tmp_path / "rd.json")}}
    caido = False
    res = radar.leer_radar_deezer(Nav(), cfg, HOY, dt.date(2026, 1, 1), config)
    assert [i.titulo for i in res.items] == ["Uno"] and "se conserva lo leído" in res.aviso
    caido = True
    (tmp_path / "rd.json").unlink()
    with pytest.raises(ConnectionError):
        radar.leer_radar_deezer(Nav(), cfg, HOY, dt.date(2026, 1, 1), config)


def test_una_lista_que_ahora_se_lee_bien_quita_su_version_sucia():
    """25-dic: Heavy Harmonies dejaba el sello pegado al título; corregido el lector, la versión vieja seguía y contaba como disco que falta."""
    e = lambda a, t, *listas: {"artista": a, "titulo": t, "listas": list(listas)}
    guardadas = {"d1": {**e("Dynazty", "Game of Faces (Nuclear Blast)", "HH"), "puestos": {"HH": 3}}, "d2": e("Dynazty", "Game of Faces", "HH"),
                 "g": e("Ghost", "Skeleta (Loma Vista)", "HH", "NME"), "w": e("Weezer", "Weezer (Blue)", "HH"), "o": e("Otro", "Ya no sale (Sello)", "HH")}
    leidas = {"d2": e("Dynazty", "Game of Faces", "HH"), "g2": e("Ghost", "Skeleta", "HH"), "w": e("Weezer", "Weezer (Blue)", "HH"), "w2": e("Weezer", "Weezer", "HH")}
    assert recoger.quitar_mal_escritos(guardadas, leidas) == 1
    assert sorted(guardadas) == ["d2", "g", "o", "w"] and guardadas["g"]["listas"] == ["NME"]      # la otra lista sí lo escribe así; lo que hoy no sale se queda
