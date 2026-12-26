"""N9.102-P4: candidatos, discos y descartados en el almacén con doble escritura (scraper/datos_io.py)."""
import hashlib
import json
import os
import subprocess
import sys
import textwrap

import pytest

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
    (tmp_path / "discos.json").write_text(json.dumps([{"id": "z"}]), encoding="utf-8")   # lo cambia otro programa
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
        a.exportar_json("descartado", os.path.join(tmp, "e_desc.json"))
        for tabla, fichero in (("candidato", "candidatos"), ("disco", "discos")):
            assert a.leer(tabla, por_mes=True) == candidatos_io.leer(os.path.join(tmp, f"data/{fichero}.json"))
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


@pytest.mark.parametrize("doble", [True, False])
def test_no_se_guarda_una_lista_que_pierde_muchos_discos(tmp_path, doble):
    cfg = _cfg(tmp_path, doble)
    cfg["almacen"]["freno"] = {"tablas": ["candidato"], "desde": 5, "minimo": 0.8}
    diez = [_c(i, "2026-01") for i in range(10)]
    datos_io.escribir(cfg, "candidato", diez)
    for pocos in ([], diez[:7]):
        with pytest.raises(datos_io.PerdidaDeDatos, match="había 10"):
            datos_io.escribir(cfg, "candidato", pocos)
        assert len(datos_io.leer(cfg, "candidato")) == 10
    datos_io.escribir(cfg, "candidato", diez[:8])
    datos_io.escribir(cfg, "descartado", diez)
    datos_io.escribir(cfg, "descartado", [])                          # los descartados sí pueden quedarse en nada
    datos_io.escribir(cfg, "candidato", diez[:7])                     # 7 de 8: el mínimo se mide contra lo que hay
    datos_io.escribir(cfg, "candidato", diez[:6])
    cfg["almacen"]["freno"]["desde"] = 7
    datos_io.escribir(cfg, "candidato", [])                           # con tan pocos (pruebas, humo) no se mira


def test_el_almacen_dice_si_otro_proceso_lo_tiene_cogido(tmp_path):
    import sqlite3
    a = almacen.Almacen(str(tmp_path / "n.db"))
    a.c.execute("PRAGMA busy_timeout=50")
    a.sincronizar("candidato", [_c(1, "2026-01")])
    lector = sqlite3.connect(str(tmp_path / "n.db"), isolation_level=None)
    lector.execute("BEGIN")
    lector.execute("SELECT count(*) FROM candidato").fetchone()
    a.sincronizar("candidato", [_c(2, "2026-01")])
    assert a.checkpoint() is False
    lector.execute("COMMIT")
    assert a.checkpoint() is True
    lector.close()
    a.cerrar()


def test_una_fase_no_empieza_sin_lo_que_lee_ni_acaba_sin_lo_que_escribe(tmp_path):
    cfg = _cfg(tmp_path)
    with pytest.raises(almacen.ContratoIncumplido, match="antes"):
        datos_io.preparar(cfg, "clasificar")
    datos_io.escribir(cfg, "candidato", [_c(1, "2026-01")])
    datos_io.preparar(cfg, "clasificar")
    with pytest.raises(almacen.ContratoIncumplido, match="después"):
        datos_io.terminar(cfg, "clasificar")
    datos_io.escribir(cfg, "disco", [_c(1, "2026-01")])
    datos_io.terminar(cfg, "clasificar")
