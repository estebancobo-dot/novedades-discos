"""N9.490: un sello escrito de varias formas es uno solo, sin juntar los que son distintos."""
import json

import yaml

from scraper import sellos
from scraper.web.sellos import apuntar, clave_sello, finales_de, nombres_de_sello, parecidos_sin_revisar


def _cfg():
    with open("data/sellos.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _de(*sellos):
    return nombres_de_sello([{"sello": s} for s in sellos], _cfg())


def test_junta_finales_mayusculas_e_iguales_y_ensena_la_forma_con_mas_discos():
    r = _de("Nuclear Blast", "Nuclear Blast", "Nuclear Blast Records", "New West Records, LLC", "New West Records", "New West Records", "Frontiers", "Season Of Mist", "Season of Mist", "Season of Mist")
    assert r["Nuclear Blast Records"] == "Nuclear Blast" and r["New West Records, LLC"] == "New West Records"
    assert r["Frontiers"] == "Frontiers Music Srl" and r["Season Of Mist"] == "Season of Mist"


def test_no_junta_sellos_distintos_ni_inventa_uno_donde_no_hay():
    r = _de("Warner Records", "Warner Music Group", "Sub Pop", "Pop", "Records", "[no label]", None)
    assert len({r["Warner Records"], r["Warner Music Group"], r["Sub Pop"], r["Pop"], r["Records"]}) == 5
    assert r["[no label]"] is None and r.get(None) is None


def test_los_nombres_fijos_no_se_repiten_entre_grupos():
    todos = [n for g in _cfg()["iguales"] for n in g]
    assert len(todos) == len(set(todos)), json.dumps(todos)


def test_sin_sello_y_un_sello_entre_corchetes():
    r = _de("[no label]", "Self-Released", "independent", "N/A", "[PIAS]", "[PIAS] Recordings", "One Little Independent")
    assert [r[x] for x in ("[no label]", "Self-Released", "independent", "N/A")] == [None] * 4
    assert r["[PIAS]"] == r["[PIAS] Recordings"] == "[PIAS]" and r["One Little Independent"] == "One Little Independent"
    assert _de("Independent", "Independent", "Independent Co.")["Independent Co."] == "Independent Co."


def test_los_parecidos_se_revisan_y_lo_decidido_no_se_contradice():
    """N9.619: si aparecen dos nombres que solo se diferencian en «Music» o «UK», salen a revisar hasta que alguien decida."""
    s = lambda *n: [{"sello": x} for x in n]
    assert parecidos_sin_revisar(s("Nuevo Sello Music", "Nuevo Sello Productions", "Otro"), _cfg()) == [["Nuevo Sello Music", "Nuevo Sello Productions"]]
    assert parecidos_sin_revisar(s("Warner Records", "Warner Music Group", "Osmose", "Osmose Productions"), _cfg()) == []
    fin = finales_de(_cfg())
    juntos = [{clave_sello(n, fin) for n in g} for g in _cfg()["iguales"]]
    assert not [g for g in _cfg()["distintos"] if any({clave_sello(n, fin) for n in g} <= j for j in juntos)]


def test_cada_disco_apunta_a_su_sello_y_guarda_el_nombre_tal_como_vino():
    """N9.692: 8.791 formas de escribir 8.329 sellos."""
    ds = [{"sello": s} for s in ("Nuclear Blast", "Nuclear Blast", "Nuclear Blast Records", "Frontiers", "[no label]", None)]
    info = {"nuclearblast": {"f": "2026-12-01", "pais": "DE", "formas": ["NUCLEAR BLAST"]}, "sindiscos": {"f": "2026-12-01"}}
    apuntar(ds, info, _cfg())
    assert [d.get("sello_id") for d in ds] == ["nuclearblast"] * 3 + ["frontiersmusic", None, None] and ds[2]["sello"] == "Nuclear Blast Records" and "sello_id" not in ds[4]
    assert info["nuclearblast"] == {"f": "2026-12-01", "pais": "DE", "nombre": "Nuclear Blast", "formas": ["NUCLEAR BLAST", "Nuclear Blast", "Nuclear Blast Records"]}
    assert info["frontiersmusic"] == {"nombre": "Frontiers Music Srl", "formas": ["Frontiers"]} and info["sindiscos"] == {"f": "2026-12-01"}
    otra_vez = json.loads(json.dumps([ds, info]))
    apuntar(ds, info, _cfg())
    assert [ds, info] == otra_vez
    ds[3]["sello"] = None
    apuntar(ds, info, _cfg())
    assert "sello_id" not in ds[3], "si se averigua que no era de ese sello, deja de apuntar"


def test_la_tabla_de_sellos_se_escribe_solo_si_cambia(tmp_path, monkeypatch):
    p = tmp_path / "sellos_info.json"
    config = {"rutas": {"discos": str(tmp_path / "discos.json"), "sellos_info": "data/sellos_info.json"}}
    sellos.apuntar_discos(config, [{"sello": "Sub Pop"}])
    assert json.loads(p.read_text()) == {"subpop": {"nombre": "Sub Pop", "formas": ["Sub Pop"]}}
    monkeypatch.setattr(sellos, "_guardar", lambda *a: 1 / 0)
    sellos.apuntar_discos(config, [{"sello": "Sub Pop"}])
    d = {"sello": "Otro"}
    sellos.apuntar_discos({"rutas": {}}, [d])
    assert d["sello_id"] == "otro"
