"""N9.102-P2: almacén SQLite (scraper/almacen.py) y contratos por fase (data/contratos.yaml)."""
import hashlib
import json
import subprocess
import sys
import textwrap

import pytest

from scraper.http import guardar_lineas
from scraper import almacen
from scraper.config import RAIZ, cargar_yaml


def _discos(n=50):
    return [{"id": f"d{i}", "artista": f"Año ñandú {i}", "titulo": "Ünï ✓", "fecha": f"2026-01-{i % 28 + 1:02d}", "x": {"a": [1, 2]}}
            for i in range(n)] + [{"artista": "sin id", "titulo": "t"}]


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def test_ida_y_vuelta_de_discos_con_el_mismo_hash(tmp_path):
    origen = tmp_path / "discos.json"
    guardar_lineas(str(origen), _discos())          # N9.487: el formato de data/discos.json, un registro por línea
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        assert a.importar_json("disco", str(origen)) == 51
        assert a.contar("disco") == 51
        a.exportar_json("disco", str(tmp_path / "fuera.json"))
    assert _sha(tmp_path / "fuera.json") == _sha(origen)


def test_ida_y_vuelta_con_el_fichero_real_si_esta_superpuesto(tmp_path):
    import os
    p = os.path.join(RAIZ, "data", "discos.json")
    if not os.path.exists(p):
        pytest.skip("data/discos.json vive en la rama datos")
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        a.importar_json("disco", p)
        a.exportar_json("disco", str(tmp_path / "o.json"))
    with open(p, encoding="utf-8") as f, open(tmp_path / "o.json", encoding="utf-8") as g:
        assert json.load(g) == json.load(f)          # el contenido; el fichero publicado puede tener aún el formato con sangrías


def test_migraciones_versionadas_y_reapertura(tmp_path):
    db = str(tmp_path / "a.db")
    with almacen.abrir(db) as a:
        assert a.version == almacen.VERSION >= 1
        a.anadir("candidato", [{"id": "x"}])
    with almacen.abrir(db) as a:      # reabrir no repite migraciones ni pierde datos
        assert a.version == almacen.VERSION
        assert a.leer("candidato") == [{"id": "x"}]
    with almacen.abrir(db) as a:
        a.c.execute(f"PRAGMA user_version={almacen.VERSION + 1}")
    with pytest.raises(RuntimeError):
        almacen.abrir(db)


def test_migracion_que_falla_no_cambia_la_version(tmp_path, monkeypatch):
    def mala(c):
        c.execute("CREATE TABLE nueva (x)")
        raise RuntimeError("boom")
    monkeypatch.setattr(almacen, "MIGRACIONES", almacen.MIGRACIONES + [mala])
    monkeypatch.setattr(almacen, "VERSION", len(almacen.MIGRACIONES))
    db = str(tmp_path / "a.db")
    with pytest.raises(RuntimeError):
        almacen.abrir(db)
    monkeypatch.undo()
    with almacen.abrir(db) as a:
        assert a.version == almacen.VERSION
        assert not a.c.execute("SELECT 1 FROM sqlite_master WHERE name='nueva'").fetchall()


def test_fallo_a_mitad_de_un_lote_no_deja_nada_a_medias(tmp_path):
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        a.reemplazar("disco", _discos(10))

        def roto():
            for i in range(20000):     # más de un lote interno: parte ya se ha insertado
                if i == 12000:
                    raise OSError("corte")
                yield {"id": f"n{i}"}
        with pytest.raises(OSError):
            a.reemplazar("disco", roto())
        assert a.leer("disco") == _discos(10)
        with pytest.raises(OSError):
            a.anadir("disco", roto())
        assert a.contar("disco") == 11


def test_proceso_cortado_en_seco_a_mitad_de_una_insercion(tmp_path):
    db = str(tmp_path / "a.db")
    with almacen.abrir(db) as a:
        a.reemplazar("disco", _discos(10))
    codigo = textwrap.dedent(f"""
        import os, sys
        sys.path.insert(0, {RAIZ!r})
        from scraper import almacen
        a = almacen.abrir({db!r})
        def gen():
            for i in range(20000):
                if i == 12000:
                    os._exit(9)          # como un kill -9 con la transacción abierta
                yield {{"id": f"n{{i}}"}}
        a.reemplazar("disco", gen())
    """)
    r = subprocess.run([sys.executable, "-c", codigo], capture_output=True)
    assert r.returncode == 9, r.stderr
    with almacen.abrir(db) as a:
        assert a.leer("disco") == _discos(10)      # sin pérdida y sin filas a medias
        assert a.c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_exportar_es_atomico(tmp_path, monkeypatch):
    destino = tmp_path / "d.json"
    destino.write_text("[1]")
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        a.reemplazar("disco", _discos(3))
        monkeypatch.setattr(almacen.os, "replace", lambda *x: (_ for _ in ()).throw(OSError("corte")))
        with pytest.raises(OSError):
            a.exportar_json("disco", str(destino))
    assert destino.read_text() == "[1]"
    assert [f.name for f in tmp_path.iterdir() if f.suffix == ".tmp"] == []


def test_cache_con_caducidad(tmp_path):
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        a.cache_poner("mb", "k1", {"v": 1}, ttl=100)
        a.cache_poner("mb", "k2", [1, 2])          # sin caducidad
        assert a.cache_leer("mb", "k1") == {"v": 1}
        assert a.cache_leer("mb", "k1", ahora=2e12) is None     # caducada
        assert a.cache_todo("mb", ahora=2e12) == {"k2": [1, 2]}
        assert a.cache_leer("mb", "nada", "def") == "def"
        assert a.cache_purgar(ahora=2e12) == 1
        assert a.cache_contar("mb") == 1
        assert a.cache_poner_muchos("otro", {"a": 1, "b": 2}) == 2


def test_contrato_incumplido_antes_y_despues(tmp_path):
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        with pytest.raises(almacen.ContratoIncumplido) as e:
            a.exigir("clasificar")
        assert "tabla:candidato" in e.value.faltan and e.value.momento == "antes"
        a.reemplazar("candidato", [{"id": "c"}])
        a.exigir("clasificar")                              # ahora se cumple
        with pytest.raises(almacen.ContratoIncumplido) as e:
            a.verificar("clasificar")                       # no escribió `disco`
        assert e.value.momento == "después"
        a.anadir("disco", [{"id": "d"}])
        a.verificar("clasificar")
        with pytest.raises(KeyError):
            a.exigir("no_existe")


def test_cada_fase_del_pipeline_tiene_contrato_bien_formado():
    from scraper.pipeline import FASES
    fases = cargar_yaml("data/contratos.yaml")["fases"]
    assert {f[0] for f in FASES} == set(fases)
    for nombre, c in fases.items():
        assert set(c) == {"lee", "escribe"}, nombre
        for e in c["lee"] + c["escribe"]:
            tipo, _, n = e.partition(":")
            assert tipo in ("tabla", "cache", "fichero") and n, (nombre, e)
            assert tipo != "tabla" or n in almacen.TABLAS, (nombre, e)


def test_n9103_19_contrato_de_claves_de_item_y_candidato_versionado():
    """N9.103-1.9: si cambian las claves de Item o del candidato sin subir la versión y su huella en data/contratos.yaml, falla."""
    from scraper import recoger
    c = cargar_yaml("data/contratos.yaml")["claves"]
    item, cand = recoger.claves_item(), recoger.claves_candidato()
    huella = recoger.huella_contrato(item, cand)
    ayuda = (f"Cambiaron las claves: actualiza data/contratos.yaml (listas), sube `version` (ahora {c['version']}) "
             f"y apunta versiones[{c['version'] + 1}] = {huella}")
    assert c["item"] == item and c["candidato"] == cand, ayuda
    assert c["version"] == max(c["versiones"]), "la versión vigente debe ser la última de `versiones`"
    assert str(c["versiones"][c["version"]]) == huella, ayuda
    assert recoger.huella_contrato(item, cand + ["nueva"]) != huella       # la huella detecta cualquier clave nueva
