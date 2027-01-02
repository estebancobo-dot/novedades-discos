"""N9.692: los datos guardados pasan solos al formato de hoy, al empezar la carga; cortado a mitad o repetido da lo mismo, y no se pierde nada."""
import json

import pytest

from scraper import candidatos_io, datos_io, fotos, migrar

CAA = "https://coverartarchive.org/release-group/aaaaaaaa-0000-0000-0000-000000000000/front-250"
BC, RV, DZ = "https://f4.bcbits.com/img/a123_2.jpg", "https://r.example/a.jpg", "https://cdn-images.dzcdn.net/images/cover/abc/250x250-000000-80-0-0.jpg"
PAG = "https://x.bandcamp.com/album/y"
VIEJOS = [
    {"id": "a", "fecha": "2026-01-02", "portada": CAA, "enlaces": {"bandcamp": PAG}, "deezer": {"id": 1, "portada": DZ}},
    {"id": "b", "fecha": "2026-01-03", "portada": RV, "portada_origen": "resena"},
    {"id": "c", "fecha": "2026-02-03", "portada": DZ, "deezer": {"id": 2, "portada": DZ}, "portada_origen": "resena"},
    {"id": "d", "fecha": "2026-02-03", "portada": None}]


@pytest.fixture
def config(tmp_path, monkeypatch):
    r = {k: str(tmp_path / f"{k}.json") for k in ("candidatos", "discos", "descartados", "cache_bandcamp")}
    (tmp_path / "cache_bandcamp.json").write_text(json.dumps({PAG: {"portada": BC}}))
    monkeypatch.setattr(migrar, "cargar_config", lambda: pytest.fail("la de esta prueba"))
    candidatos_io.escribir(r["candidatos"], VIEJOS)
    candidatos_io.escribir(r["discos"], VIEJOS[:3])
    return {"rutas": r, "almacen": {"por_mes": ["disco"]}}


def todo(config):
    """Lo que hay en los ficheros, tal cual."""
    return [{d["id"]: d for t in candidatos_io._trozos(config["rutas"][k]) for d in map(json.loads, open(t, encoding="utf-8"))} for k in ("candidatos", "discos")]


def test_las_fotos_de_antes_se_quedan_todas(config):
    assert migrar.main(config=config) == 0
    c, d = todo(config)
    assert set(c) == set("abcd") and d == {k: c[k] for k in "abc"}
    assert c["a"]["imagenes"] == [{"u": fotos.corta(CAA)}, {"u": BC, "pagina": PAG}] and c["a"]["portada"] == CAA
    assert c["b"]["imagenes"] == [{"u": RV, "via": "resena"}] and c["c"]["imagenes"] == c["d"]["imagenes"] == [] and c["c"]["portada"] == DZ and c["d"]["portada"] is None
    assert not any("portada_origen" in x for x in c.values())
    for v in VIEJOS:
        assert {k: x for k, x in c[v["id"]].items() if k != "imagenes"} == {k: x for k, x in v.items() if k != "portada_origen"}, "lo demás, igual"


def test_repetida_no_escribe_y_cortada_sigue_donde_estaba(config, monkeypatch):
    de_verdad, escritos = datos_io.escribir, []

    def se_corta(cfg, t, filas, **k):
        if escritos:
            raise KeyboardInterrupt
        escritos.append(t)
        return de_verdad(cfg, t, filas, **k)
    monkeypatch.setattr(datos_io, "escribir", se_corta)
    with pytest.raises(KeyboardInterrupt):
        migrar.main(config=config)
    c, d = todo(config)
    assert "imagenes" in c["a"] and d == {v["id"]: v for v in VIEJOS[:3]}, "cada conjunto, entero o nada"
    monkeypatch.setattr(datos_io, "escribir", de_verdad)
    migrar.main(config=config)
    hecho = todo(config)
    assert hecho[0] == c and hecho[1] == {k: c[k] for k in "abc"}
    monkeypatch.setattr(datos_io, "escribir", lambda *a, **k: pytest.fail("no había nada que cambiar"))
    migrar.main(config=config)


def test_los_sellos_los_medios_y_las_listas_pasan_a_su_tabla(config, tmp_path):
    r = config["rutas"]
    r.update(sellos_info=str(tmp_path / "sellos_info.json"), listas_anuales=str(tmp_path / "listas_anuales.json"))
    listas = {"2026": {"k": {"artista": "A", "titulo": "T", "listas": ["Mojo: Top 50"], "familias": [], "puestos": {"Mojo: Top 50": 3}}}}
    (tmp_path / "listas_anuales.json").write_text(json.dumps(listas))
    viejo = {**VIEJOS[1], "sello": "Sub Pop Records", "listas_anuales": ["Mojo: Top 50"], "resenas": [{"fuente": "x", "nombre": "El Diario de Ana", "url": None}]}
    (tmp_path / "discos" / "2026-01.jsonl").write_text(json.dumps(viejo) + "\n")
    migrar.main(config=config)
    abre = lambda n: json.loads((tmp_path / f"{n}.json").read_text())
    d, (i,) = todo(config)[1]["b"], abre("listas_vistas")
    assert (d["sello"], d["sello_id"], d["listas_anuales"]) == ("Sub Pop Records", "subpop", [i]) and d["resenas"] == [{"fuente": "x", "url": None, "medio_id": "el-diario-de-ana"}]
    assert abre("sellos_info")["subpop"]["formas"] == ["Sub Pop Records"] and abre("medios_vistos")["el-diario-de-ana"]["nombre"] == "El Diario de Ana" and abre("listas_anuales")["2026"]["k"]["puestos"] == {i: 3}
    leido = next(x for x in candidatos_io.leer(r["discos"]) if x["id"] == "b")
    assert leido["listas_anuales"] == ["Mojo: Top 50"] and leido["resenas"][0]["nombre"] == "El Diario de Ana"


def test_sin_migrar_se_lee_igual(config):
    """La carga que empezó con el programa de antes, o las Pruebas con los datos de antes: quien lee no nota la diferencia, salvo la foto de Bandcamp que pone la migración."""
    leidos = {d["id"]: d for d in candidatos_io.leer(config["rutas"]["candidatos"])}
    migrar.main(config=config)
    c, _ = todo(config)
    c["a"]["imagenes"].pop()
    assert leidos == c


def test_sin_datos_no_hace_nada(tmp_path):
    migrar.main(config={"rutas": {k: str(tmp_path / f"{k}.json") for k in ("candidatos", "discos")}, "almacen": {"activo": True, "tablas": ["candidato"]}})
    assert list(tmp_path.iterdir()) == []
