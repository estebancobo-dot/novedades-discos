"""Fechas parciales de MusicBrainz y lecturas de fuentes guardadas entre ejecuciones."""
import datetime as dt
import json
from scraper.lectores import Item, ResultadoFuente
from scraper.recoger import _fecha_mb, _fin_periodo, _huella, cargar_lectura, guardar_lectura


def _res():
    it = Item(fuente="f", artista="A", titulo="T", fecha=dt.date(2026, 11, 1),
              fecha_publicacion=dt.date(2026, 11, 2), etiquetas=["x"], resenas_extra=[{"medio": "M", "nota": "8/10"}])
    return ResultadoFuente("f", "ok", "", 3, [it])


def test_fechas_mb_parciales():
    assert _fecha_mb("2026-09-25") == (dt.date(2026, 9, 25), True)
    assert _fecha_mb("2026-09") == (dt.date(2026, 9, 1), False)
    assert _fecha_mb("2026") == (dt.date(2026, 1, 1), False)
    assert _fecha_mb("raro") == (None, False) and _fecha_mb(None) == (None, False)
    assert _fin_periodo("2026") == dt.date(2026, 12, 31)
    assert _fin_periodo("2026-02") == dt.date(2026, 2, 28)
    assert _fin_periodo("2026-12") == dt.date(2026, 12, 31)


def test_lectura_guardada_ida_y_vuelta(tmp_path):
    h = _huella({"id": "f", "urls": ["u"]}, dt.date(2026, 1, 1))
    guardar_lectura(str(tmp_path), _res(), h)
    r = cargar_lectura(str(tmp_path), "f", h, 30)
    assert r is not None and r.items[0].fecha == dt.date(2026, 11, 1) and r.items[0].resenas_extra[0]["medio"] == "M"


def test_lectura_guardada_se_descarta_si_cambia_algo(tmp_path):
    h = _huella({"id": "f", "urls": ["u"]}, dt.date(2026, 1, 1))
    guardar_lectura(str(tmp_path), _res(), h)
    assert cargar_lectura(str(tmp_path), "f", _huella({"id": "f", "urls": ["otra"]}, dt.date(2026, 1, 1)), 30) is None
    assert cargar_lectura(str(tmp_path), "f", h, 0) is None                     # --refrescar
    p = tmp_path / "f.json"
    d = json.loads(p.read_text())
    d["leida"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=31)).isoformat()
    p.write_text(json.dumps(d))
    assert cargar_lectura(str(tmp_path), "f", h, 30) is None                    # caducada
    p.write_text("{roto")
    assert cargar_lectura(str(tmp_path), "f", h, 30) is None                    # dañada: se relee


def test_lectura_con_error_vacia_o_bloqueada_no_se_reutiliza(tmp_path):
    h = "h"
    for estado in ("error", "vacia", "bloqueada", "prohibida"):
        guardar_lectura(str(tmp_path), ResultadoFuente("f", estado, "x"), h)
        assert cargar_lectura(str(tmp_path), "f", h, 30) is None, estado
