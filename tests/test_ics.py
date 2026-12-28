"""N9.106-C10: formato iCalendar (RFC 5545) de los .ics generados, sin red."""
import re

from scraper import web

DISCOS = [
    {"id": "a", "fecha": "2099-01-01", "artista": "Artista, Uno; Dos", "titulo": "Un título muy largo " * 6, "familias": ["country"], "sello": "Sello"},
    {"id": "b", "fecha": "2099-02-01", "artista": "Otro", "titulo": "T", "familias": ["rock"], "sello": None},
    {"id": "c", "fecha": "2000-01-01", "artista": "Pasado", "titulo": "P", "familias": ["rock"], "sello": None},
    {"id": "d", "fecha": "2099-12-31", "fecha_exacta": False, "artista": "Sin Día", "titulo": "S", "familias": ["rock"], "sello": None},
]
FAM = {"country": {"nombre": "C"}, "rock": {"nombre": "R"}}


def _generar(tmp_path):
    web._ics(str(tmp_path), DISCOS, FAM, "2026-12-13")
    return tmp_path / "cal"


def _desplegar(txt):
    assert txt.endswith("\r\n") and "\n" not in txt.replace("\r\n", "")
    return txt.replace("\r\n ", "").split("\r\n")[:-1]


def test_cabecera_y_campos_de_refresco(tmp_path):
    ls = _desplegar((_generar(tmp_path) / "todo.ics").read_bytes().decode("utf-8"))
    assert ls[0] == "BEGIN:VCALENDAR" and ls[-1] == "END:VCALENDAR"
    for x in ("VERSION:2.0", "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"):
        assert x in ls


def test_eventos_validos_rfc5545(tmp_path):
    ls = _desplegar((_generar(tmp_path) / "todo.ics").read_bytes().decode("utf-8"))
    assert ls.count("BEGIN:VEVENT") == ls.count("END:VEVENT") == 2          # el pasado no entra
    for campo in ("UID", "DTSTAMP", "LAST-MODIFIED", "SEQUENCE", "DTSTART;VALUE=DATE", "DTEND;VALUE=DATE", "SUMMARY"):
        assert sum(1 for x in ls if x.startswith(campo + ":")) == 2, campo
    assert all(re.fullmatch(r"\d{8}T\d{6}Z", x.split(":")[1]) for x in ls if x.startswith(("DTSTAMP", "LAST-MODIFIED")))
    assert all(int(x.split(":")[1]) > 0 for x in ls if x.startswith("SEQUENCE"))
    assert "SUMMARY:Artista\\, Uno\\; Dos – Un título muy largo Un título muy largo Un título muy largo Un título muy largo Un título muy largo Un título muy largo " in ls


def test_lineas_plegadas_a_75_octetos(tmp_path):
    txt = (_generar(tmp_path) / "todo.ics").read_bytes().decode("utf-8")
    assert all(len(l.encode("utf-8")) <= 75 for l in txt.split("\r\n"))
    assert "\r\n " in txt


def test_ics_por_artista_solo_con_proximo(tmp_path):
    cal = _generar(tmp_path)
    nombres = sorted(p.name for p in (cal / "a").iterdir())
    assert nombres == [web.clave_archivo("Artista, Uno; Dos") + ".ics", "otro.ics"]      # «Pasado» no tiene próximo; de «Sin Día» solo se sabe el año (N9.704)
    assert "Sin Día" not in _desplegar((cal / "todo.ics").read_bytes().decode("utf-8")) and "Otro – T" in (cal / "todo.ics").read_bytes().decode("utf-8")
    ls = _desplegar((cal / "a" / "otro.ics").read_bytes().decode("utf-8"))
    assert ls.count("BEGIN:VEVENT") == 1 and "X-WR-CALNAME:Próximos discos · Otro" in ls
    assert "REFRESH-INTERVAL;VALUE=DURATION:PT6H" in ls


def test_el_artista_que_ya_no_tiene_nada_por_salir_pierde_su_calendario(tmp_path):
    cal = _generar(tmp_path)
    assert (cal / "a" / "otro.ics").exists()
    web._ics(str(tmp_path), DISCOS, FAM, "2199-01-01")
    assert (cal / "a").is_dir() and not list((cal / "a").iterdir())


def test_estable_y_sequence_crece(tmp_path):
    a = (_generar(tmp_path) / "todo.ics").read_bytes().decode("utf-8")
    assert a == (_generar(tmp_path) / "todo.ics").read_bytes().decode("utf-8")
    web._ics(str(tmp_path), DISCOS, FAM, "2026-12-14")
    s = lambda t: int(re.search(r"SEQUENCE:(\d+)", t).group(1))
    assert s((tmp_path / "cal/todo.ics").read_bytes().decode("utf-8")) == s(a) + 1
