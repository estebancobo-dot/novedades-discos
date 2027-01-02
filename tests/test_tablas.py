"""N9.692: cada medio y cada lista del año se guarda una vez; los discos apuntan, y al leerlos tienen el nombre de siempre."""
import copy
import json

import pytest

from scraper import candidatos_io, tablas
from scraper.config import cargar_yaml

REV = next(f for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f.get("rol") == "resena" and " – " in f["nombre"])
DZ = "https://cdn-images.dzcdn.net/images/cover/abc/{0}x{0}-000000-80-0-0.jpg"


def discos():
    men = {"id": REV["id"], "nombre": REV["nombre"], "rol": REV["rol"], "url": "https://r/1"}
    return [
        {"id": "a", "fecha": "2026-01-02", "imagenes": [], "fuentes": [men, {**men, "nombre": "Otro nombre"}, {"id": "no_esta", "nombre": "Una que se borró", "rol": "listado", "url": "u"}],
         "resenas": [{"fuente": REV["id"], "nombre": REV["nombre"], "url": "u", "nota": "8/10"}, {"fuente": "wikipedia:q", "nombre": "Q Magazine"}, {"fuente": "x", "nombre": "El Diario de Ana"}],
         "listas_anuales": ["Mojo: Top 50", "Una desconocida"]},
        {"id": "b", "fecha": "2025-03-02", "imagenes": [], "fuentes": [], "resenas": [{"fuente": "y", "nombre": "El Diario de Ana"}, {"fuente": "z", "nombre": "The El Diario de Ana"}, {"fuente": "z", "nombre": "'"}],
         "listas_anuales": ["Mojo: Top 50"], "deezer": {"id": 1, "portada": DZ.format(250), "portada_grande": DZ.format(1000)}},
        {"id": "c", "fecha": None, "fuentes": None, "resenas": 5, "listas_anuales": None}, "esto no es un disco"]


LISTAS = {"2025": {"k": {"artista": "A", "titulo": "T", "listas": ["Mojo: Top 50", "Uncut: Top 75"], "familias": ["folk"], "puestos": {"Mojo: Top 50": 3}}}, "2026": {"k": {"artista": "A", "titulo": "U", "listas": ["Mojo: Top 50"], "familias": []}}}


@pytest.fixture
def p(tmp_path):
    tablas.escribir_listas(str(tmp_path / "listas_anuales.json"), copy.deepcopy(LISTAS))
    candidatos_io.escribir(str(tmp_path / "discos.json"), discos())
    return tmp_path


def crudo(p):
    return {d["id"]: d for f in sorted((p / "discos").iterdir()) for d in map(json.loads, f.read_text(encoding="utf-8").splitlines()) if isinstance(d, dict)}


def test_al_leer_esta_todo_y_con_el_mismo_orden(p):
    leidos = {d["id"]: d for d in candidatos_io.leer(str(p / "discos.json")) if isinstance(d, dict)}
    for d in discos()[:3]:
        if isinstance(d["resenas"], list):
            tablas.con_medio([d])
        d.get("deezer", {}).pop("portada_grande", None)
        leidos[d["id"]].pop("portada", None)
        assert json.dumps(leidos[d["id"]]) == json.dumps(d)
    assert tablas.leer_listas(str(p / "listas_anuales.json")) == LISTAS


def test_en_el_fichero_solo_queda_lo_que_la_tabla_no_sabe(p):
    c, medios, listas = crudo(p), json.loads((p / "medios_vistos.json").read_text()), json.loads((p / "listas_vistas.json").read_text())
    assert [x.get("nombre") for x in c["a"]["fuentes"]] == [None, "Otro nombre", "Una que se borró"] and "rol" not in c["a"]["fuentes"][0] and c["a"]["fuentes"][2]["rol"] == "listado"
    assert [(x["medio_id"], x.get("nombre")) for x in c["a"]["resenas"]] == [(tablas.medio_id(REV["nombre"]), None), ("q", "Q Magazine"), ("el-diario-de-ana", None)]
    assert [x.get("nombre") for x in c["b"]["resenas"]] == [None, "The El Diario de Ana", "'"]      # escrito de otra forma, o que no se entiende: se queda
    assert medios["el-diario-de-ana"] == {"nombre": "El Diario de Ana", "formas": ["El Diario de Ana", "The El Diario de Ana"]} and medios["q"]["nombre"] == "Q"
    assert " – " not in medios[tablas.medio_id(REV["nombre"])]["nombre"]
    (i25, i26), u = (next(i for i, x in listas.items() if x == {"anio": a, "nombre": "Mojo: Top 50"}) for a in ("2025", "2026")), json.loads((p / "listas_anuales.json").read_text())
    assert i25.startswith("2025-mojo-top-50-") and c["a"]["listas_anuales"] == [i26, "Una desconocida"] and c["b"]["listas_anuales"] == [i25]
    assert u["2025"]["k"]["puestos"] == {i25: 3} and len(u["2025"]["k"]["listas"]) == 2 and len(listas) == 3
    assert "portada_grande" not in c["b"]["deezer"]


def test_la_ficha_que_se_guarda_no_cambia_en_la_memoria(tmp_path):
    ds = discos()
    candidatos_io.escribir(str(tmp_path / "discos.json"), ds)
    tablas.con_medio(antes := discos())
    assert ds == antes


def test_repetir_no_cambia_nada_y_la_tabla_no_pierde_filas(p):
    huellas = {f: f.read_bytes() for f in p.rglob("*") if f.is_file()}
    ds = candidatos_io.leer(str(p / "discos.json"))
    assert candidatos_io.al_dia_en_disco(str(p / "discos.json"), ds)
    candidatos_io.escribir(str(p / "discos.json"), ds)
    tablas.escribir_listas(str(p / "listas_anuales.json"), tablas.leer_listas(str(p / "listas_anuales.json")))
    assert huellas == {f: f.read_bytes() for f in p.rglob("*") if f.is_file()}
    candidatos_io.escribir(str(p / "discos.json"), ds[:0] + [{"id": "z", "fecha": "2026-05-01", "resenas": [{"fuente": "z", "nombre": "Nuevo"}]}])
    assert {"el-diario-de-ana", "q", "nuevo"} <= json.loads((p / "medios_vistos.json").read_text()).keys()


def test_sin_las_tablas_se_lee_igual_con_el_identificador(p):
    """Los repositorios de portadas bajan solo los discos."""
    (p / "medios_vistos.json").unlink()
    (p / "listas_vistas.json").unlink()
    d = {d["id"]: d for d in candidatos_io.leer(str(p / "discos.json")) if isinstance(d, dict)}["a"]
    assert [r["nombre"] for r in d["resenas"]] == [REV["nombre"], "Q Magazine", "el-diario-de-ana"] and d["listas_anuales"][1] == "Una desconocida"


def test_cortado_entre_las_tablas_y_los_datos_no_deja_un_disco_apuntando_a_nada(tmp_path, monkeypatch):
    monkeypatch.setattr(candidatos_io.os, "rename", lambda *a: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        candidatos_io.escribir(str(tmp_path / "discos.json"), discos())
    assert (tmp_path / "medios_vistos.json").exists() and not (tmp_path / "discos").exists()


def test_dos_listas_que_empiezan_igual_no_comparten_identificador(tmp_path):
    t = tablas.Tablas(str(tmp_path))
    ids = [t.id_lista(n, "2026", nueva=True) for n in ("Rolling Stone: The Best Albums A", "Rolling Stone: The Best Albums B", "Rolling Stone: The Best Albums A")]
    assert ids[0] == ids[2] != ids[1] and t.nombre_lista(ids[1]).endswith("B")
    assert t.id_lista("Rolling Stone: The Best Albums A", "2024") == ids[0] and t.id_lista("Rolling Stone: The Best Albums A", "") == ids[0]


def test_si_una_fuente_se_borra_de_la_lista_sus_menciones_no_se_quedan_sin_nombre(p, monkeypatch):
    candidatos_io.escribir(str(p / "discos.json"), discos()[:1])
    monkeypatch.setattr(tablas, "_fuentes", lambda fichero: {})
    assert [x["nombre"] for x in candidatos_io.leer(str(p / "discos.json"))[0]["fuentes"]] == [REV["id"], "Otro nombre", "Una que se borró"]
