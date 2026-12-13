"""N9.102-P4: candidatos, discos y descartados en el almacén con doble escritura (scraper/datos_io.py)."""
import hashlib
import json
import os
import subprocess
import sys
import textwrap

sys.path.insert(0, os.path.dirname(__file__))
from test_extremo_a_extremo import RAIZ, _montar, _ejecutar        # noqa: E402

from scraper import almacen, candidatos_io, datos_io               # noqa: E402


def _cfg(tmp, doble=True):
    return {"almacen": {"activo": True, "tablas": ["candidato", "disco", "descartado"], "doble_escritura": doble},
            "rutas": {"candidatos": str(tmp / "candidatos.json"), "discos": str(tmp / "discos.json"),
                      "descartados": str(tmp / "descartados.json"), "almacen_datos": str(tmp / "ad.db")}}


def _sha(p):
    return hashlib.sha1(open(p, "rb").read()).hexdigest()


def _c(i, mes):
    return {"id": f"{mes}-{i}", "artista": "A", "titulo": f"T{i}", "fecha": f"{mes}-05"}


def test_candidatos_solo_reescribe_los_meses_que_cambian_y_conserva_el_orden(tmp_path):
    cfg = _cfg(tmp_path)
    lista = [_c(1, "2026-02"), _c(2, "2026-01"), _c(3, "2026-02"), {"id": "x", "titulo": "sin fecha"}]
    datos_io.escribir(cfg, "candidato", lista)
    esperado = candidatos_io.leer(cfg["rutas"]["candidatos"])
    assert datos_io.leer(cfg, "candidato") == esperado
    lista2 = [dict(d) for d in lista]
    lista2[1]["titulo"] = "cambiado"                       # solo cambia 2026-01
    r = datos_io.escribir(cfg, "candidato", lista2)
    assert r["meses_tocados"] == ["2026-01"] and r["cambiadas"] == 1
    assert datos_io.leer(cfg, "candidato") == candidatos_io.leer(cfg["rutas"]["candidatos"])
    assert datos_io.escribir(cfg, "candidato", lista2)["cambiadas"] == 0


def test_json_cambiado_por_fuera_manda_y_borrado_vacia(tmp_path):
    cfg = _cfg(tmp_path)
    datos_io.escribir(cfg, "disco", [{"id": "a"}, {"id": "b"}])
    (tmp_path / "discos.json").write_text(json.dumps([{"id": "z"}]), encoding="utf-8")   # p. ej. mapear
    assert datos_io.leer(cfg, "disco") == [{"id": "z"}]
    os.remove(tmp_path / "discos.json")
    assert not datos_io.existe(cfg, "disco")


def test_discos_identico_por_las_dos_vias_y_sin_almacen_como_antes(tmp_path):
    cfg = _cfg(tmp_path)
    discos = [{"id": str(i), "artista": "Ñandú", "fecha": "2026-01-0%d" % (i % 9 + 1)} for i in range(50)]
    datos_io.escribir(cfg, "disco", discos)
    with almacen.abrir(cfg["rutas"]["almacen_datos"]) as a:
        a.exportar_json("disco", str(tmp_path / "export.json"))
    assert _sha(tmp_path / "export.json") == _sha(tmp_path / "discos.json")
    sin = {"rutas": dict(cfg["rutas"], discos=str(tmp_path / "s.json"))}                   # sin sección almacen: solo JSON
    datos_io.escribir(sin, "disco", discos)
    assert json.load(open(tmp_path / "s.json", encoding="utf-8")) == discos and not datos_io.usa(sin)


def test_cadena_real_discos_identicos_por_las_dos_vias(tmp_path):
    tmp = _montar(str(tmp_path))
    _ejecutar(tmp, "scraper.recoger", "--sin-mb", "--sin-bandcamp")
    _ejecutar(tmp, "scraper.clasificar")
    db = os.path.join(tmp, "data/almacen_datos.db")
    assert os.path.exists(db)
    with almacen.abrir(db) as a:
        assert a.contar("disco") >= 1 and a.contar("candidato") >= 1
        a.exportar_json("disco", os.path.join(tmp, "e_discos.json"))
        a.exportar_json("descartado", os.path.join(tmp, "e_desc.json"))
        assert a.leer("candidato", por_mes=True) == candidatos_io.leer(os.path.join(tmp, "data/candidatos.json"))
    assert _sha(os.path.join(tmp, "e_discos.json")) == _sha(os.path.join(tmp, "data/discos.json"))
    assert _sha(os.path.join(tmp, "e_desc.json")) == _sha(os.path.join(tmp, "data/descartados.json"))


def test_cortar_a_mitad_de_la_escritura_y_reanudar_no_pierde_ni_duplica(tmp_path):
    tmp = _montar(str(tmp_path))
    _ejecutar(tmp, "scraper.recoger", "--sin-mb", "--sin-bandcamp")
    cfg = {"almacen": {"activo": True, "tablas": ["candidato", "disco", "descartado"], "doble_escritura": True},
           "rutas": {"candidatos": os.path.join(tmp, "data/candidatos.json"), "discos": os.path.join(tmp, "data/discos.json"),
                     "descartados": os.path.join(tmp, "data/descartados.json"), "almacen_datos": os.path.join(tmp, "data/almacen_datos.db")}}
    antes = datos_io.leer(cfg, "candidato")
    ids = sorted(d["id"] for d in antes)
    assert antes and len(ids) == len(set(ids))
    almacen.cerrar_todos()
    # una segunda recogida que muere (os._exit) a mitad de la transacción del almacén
    guion = textwrap.dedent("""
        import os, sys
        from scraper import almacen, recoger
        def corta(self, meta):          # dentro de la transacción del almacén, antes del COMMIT
            os._exit(9)
        almacen.Almacen._poner_meta = corta
        sys.argv = ["recoger", "--sin-mb", "--sin-bandcamp", "--fusionar"]
        recoger.main()
    """)
    env = dict(os.environ, NOVEDADES_RAIZ=str(tmp), PYTHONPATH=RAIZ)
    r = subprocess.run([sys.executable, "-c", guion], cwd=RAIZ, env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 9, r.stderr[-2000:]
    despues = datos_io.leer(cfg, "candidato")                  # sin pérdidas ni duplicados tras el corte
    assert sorted(d["id"] for d in despues) == ids
    almacen.cerrar_todos()
    _ejecutar(tmp, "scraper.recoger", "--sin-mb", "--sin-bandcamp", "--fusionar")        # reanudar
    final = datos_io.leer(cfg, "candidato")
    assert sorted(d["id"] for d in final) == ids
    with almacen.abrir(cfg["rutas"]["almacen_datos"]) as a:
        assert a.leer("candidato", por_mes=True) == candidatos_io.leer(cfg["rutas"]["candidatos"])
