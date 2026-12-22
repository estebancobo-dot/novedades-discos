"""N9.106-B1/B3/B4/B9/B10/B11: almacén con tablas STRICT, instantánea consistente, métricas, idempotencia, límites y contrato ODCS."""
import hashlib
import json
import os
import sqlite3
import threading

import pytest

from scraper import almacen
from scraper.http import guardar_lineas


def disco(i, **kw):
    d = {"id": f"d{i}", "artista": f"A{i}", "titulo": f"T{i}", "fecha": "2026-05-%02d" % (i % 28 + 1), "estado": "publicado",
         "familias": ["country"], "fuentes": [{"fuente": "f1"}], "portada": "x.jpg"}
    d.update(kw)
    return d


def test_tablas_strict_y_checks(tmp_path):
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        assert a.version == almacen.VERSION >= 4
        for t in almacen.TABLAS:
            assert a.c.execute("SELECT strict FROM pragma_table_list(?)", (t,)).fetchone()[0] == 1
        ok = (0, "x", "2026-05", "A", "T", "2026-05-01", "publicado", "country", "{}")
        a.c.execute(f"INSERT INTO disco({almacen._COLS}) VALUES (?,?,?,?,?,?,?,?,?)", ok)
        malos = [ok[:6] + ("inventado",) + ok[7:], ok[:5] + ("01/05/2026",) + ok[6:], ok[:6] + (None,) + ok[7:], ok[:5] + (20260501,) + ok[6:]]
        for i, m in enumerate(malos, 1):
            with pytest.raises(sqlite3.IntegrityError):
                a.c.execute(f"INSERT INTO disco({almacen._COLS}) VALUES (?,?,?,?,?,?,?,?,?)", (i,) + m[1:])


def test_columnas_tolerantes():
    c = almacen.columnas({"id": "z", "fecha": "mañana", "estado": "raro"})
    assert c[4] == "" and c[5] == "desconocido"
    assert almacen.columnas({"familias": ["rock"]})[6] == "rock"
    assert almacen.columnas({"fecha": "2026-05", "estado": "proximamente"})[4:6] == ("2026-05", "proximamente")


def test_migracion_3_desde_v2_conserva_filas(tmp_path):
    p = str(tmp_path / "v2.db")
    c = sqlite3.connect(p, isolation_level=None)
    c.execute("BEGIN")
    almacen._m1(c); almacen._m2(c)
    for i in range(3):
        d = disco(i)
        c.execute("INSERT INTO disco(pos,clave,mes,json) VALUES (?,?,?,?)", (i, d["id"], almacen.mes_de(d), json.dumps(d)))
    c.execute("INSERT INTO disco(pos,clave,mes,json) VALUES (9,'',?,?)", (almacen.SIN_FECHA, json.dumps({"fecha": "rara"})))
    c.execute("PRAGMA user_version=2")
    c.execute("COMMIT")
    c.close()
    with almacen.abrir(p) as a:
        assert a.version == almacen.VERSION
        assert a.contar("disco") == 4
        assert [x.get("id") for x in a.leer("disco")] == ["d0", "d1", "d2", None]
        assert a.c.execute("SELECT estado, fecha, familia FROM disco WHERE pos=9").fetchone() == ("desconocido", "", "")
        assert a.c.execute("SELECT artista, estado, familia FROM disco WHERE pos=1").fetchone() == ("A1", "publicado", "country")


def test_ida_y_vuelta_json_mismo_hash(tmp_path):
    datos = [disco(i) for i in range(50)] + [{"id": "x", "estado": "cosa", "fecha": ""}]
    src = tmp_path / "in.json"
    guardar_lineas(str(src), datos)          # N9.487: el formato de data/discos.json
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        a.importar_json("disco", str(src))
        out = a.exportar_json("disco", str(tmp_path / "out.json"))
    h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    assert h(out) == h(src)


def test_sincronizar_con_columnas(tmp_path):
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        base = [disco(i) for i in range(10)]
        a.sincronizar("candidato", base, por_mes=True)
        base[3]["estado"] = "proximamente"
        r = a.sincronizar("candidato", base, por_mes=True)
        assert r["cambiadas"] >= 1
        assert a.c.execute("SELECT estado FROM candidato WHERE clave='d3'").fetchone()[0] == "proximamente"
        a.sincronizar("disco", base)
        assert a.sincronizar("disco", base)["cambiadas"] == 0


def test_instantanea_consistente_con_escritor_concurrente(tmp_path):
    p = str(tmp_path / "a.db")
    with almacen.abrir(p) as a:
        a.reemplazar("disco", [disco(i) for i in range(500)])
        parar = threading.Event()

        def escribir():
            b = sqlite3.connect(p, timeout=30, isolation_level=None)
            n = 1000
            while not parar.is_set():
                b.execute(f"INSERT INTO disco({almacen._COLS}) VALUES (?,?,?,?,?,?,?,?,?)", (n, "w", "2026-05", "W", "W", "2026-05-01", "publicado", "", "{}"))
                n += 1
            b.close()
        h = threading.Thread(target=escribir)
        h.start()
        try:
            snap = almacen.instantanea(a, str(tmp_path / "sub" / "snap.db"))
        finally:
            parar.set(); h.join()
    almacen.comprobar_integridad(snap)
    c = sqlite3.connect(snap)
    n = c.execute("SELECT COUNT(*) FROM disco").fetchone()[0]
    ids = {r[0] for r in c.execute("SELECT clave FROM disco WHERE clave!='w'")}
    c.close()
    assert n >= 500 and len(ids) == 500                       # los 500 de antes + los que entraron antes de empezar la lectura
    assert not os.path.exists(snap + ".tmp")
    assert almacen.verificar_descarga(snap) == almacen.VERSION


def test_instantanea_falla_si_no_pasa_integridad(tmp_path, monkeypatch):
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        a.reemplazar("disco", [disco(1)])
        def mal(path):
            raise almacen.IntegridadFallida("simulada")
        monkeypatch.setattr(almacen, "comprobar_integridad", mal)
        with pytest.raises(almacen.IntegridadFallida):
            almacen.instantanea(a, str(tmp_path / "s.db"))
    assert not os.path.exists(tmp_path / "s.db") and not os.path.exists(tmp_path / "s.db.tmp")


def test_integridad_detecta_fichero_corrupto(tmp_path):
    p = tmp_path / "x.db"
    p.write_bytes(b"esto no es sqlite" * 100)
    with pytest.raises(almacen.IntegridadFallida):
        almacen.verificar_descarga(str(p))


def test_verificar_descarga_rechaza_esquema_nuevo(tmp_path):
    p = str(tmp_path / "n.db")
    with almacen.abrir(p) as a:
        a.c.execute(f"PRAGMA user_version={almacen.VERSION + 1}")
    with pytest.raises(almacen.IntegridadFallida):
        almacen.verificar_descarga(p)


def test_metricas_y_regresion(tmp_path):
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        a.reemplazar("disco", [disco(i, familias=["country" if i % 2 else "rock"]) for i in range(100)])
        assert almacen.registrar_metricas(a, "2026-12-01") > 5
        m = almacen.metricas_de(a, "2026-12-01")
        assert m[("filas", "disco")] == 100 and m[("estado", "disco|publicado")] == 100
        assert m[("familia", "disco|country")] == 50 and m[("fuente", "disco|f1")] == 100 and m[("relleno", "disco|portada")] == 100
        assert almacen.comprobar_regresion(a, "2026-12-01") == []          # primera: sin anterior
        a.reemplazar("disco", [disco(i, familias=["country" if i % 2 else "rock"]) for i in range(90)])   # -10 % exacto: no pasa del umbral
        almacen.registrar_metricas(a, "2026-12-02")
        assert almacen.comprobar_regresion(a, "2026-12-02") == []
        a.reemplazar("disco", [disco(i) for i in range(75)])                # -17 % frente a 90
        almacen.registrar_metricas(a, "2026-12-03")
        r = almacen.comprobar_regresion(a, "2026-12-03")
        assert ("filas", "disco") in {(x["tipo"], x["clave"]) for x in r}
        assert all(x["caida_pct"] > 10 for x in r)
        # anotada con motivo: pasa; sin motivo: no vale
        base = {"tipo": "filas", "clave": "disco"}
        otras = [x for x in r if (x["tipo"], x["clave"]) != ("filas", "disco")]
        con = {"metricas": {"caida_maxima_pct": 10, "excepciones": [dict(base, motivo="depuración de duplicados")]}}
        sin = {"metricas": {"caida_maxima_pct": 10, "excepciones": [dict(base)]}}
        assert ("filas", "disco") not in {(x["tipo"], x["clave"]) for x in almacen.comprobar_regresion(a, "2026-12-03", con)}
        assert ("filas", "disco") in {(x["tipo"], x["clave"]) for x in almacen.comprobar_regresion(a, "2026-12-03", sin)}
        assert len(otras) >= 0


def test_regresion_clave_desaparecida_y_cifras_pequenas():
    prev = {("fuente", "disco|f1"): 50.0, ("fuente", "disco|f2"): 5.0}
    assert [x["clave"] for x in almacen.regresiones(prev, {})] == ["disco|f1"]     # f2 < mínimo: ruido
    assert almacen.regresiones(prev, {("fuente", "disco|f1"): 46.0}) == []


def test_idempotencia_detecta_fase_que_cambia(tmp_path):
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        datos = [disco(i) for i in range(20)]
        fija = lambda: a.sincronizar("disco", datos)
        h1, h2, v = almacen.comprobar_idempotencia(a, fija)
        assert v == "idempotente" and h1 == h2 and h1
        contador = {"n": 0}
        def mala():
            contador["n"] += 1
            a.anadir("candidato", [disco(1000 + contador["n"])])
        assert almacen.comprobar_idempotencia(a, mala)[2] == "cambia"
        a.cache_poner("x", "k", 1, ttl=5)
        h = almacen.huella_tablas(a)
        a.c.execute("UPDATE cache SET creado=creado+100, caduca=caduca+100")      # el reloj no cambia la huella
        assert almacen.huella_tablas(a) == h


def test_alarmas_de_limites(tmp_path):
    p = str(tmp_path / "a.db")
    with almacen.abrir(p) as a:
        a.reemplazar("disco", [disco(1)])
    contrato = {"limites": {"aviso_pct": 70, "topes": {"almacen_bytes": 1000, "peticiones_api_hora": 1000}}}
    tam = os.path.getsize(p)
    assert almacen.alarmas_limites(p, {"limites": {"aviso_pct": 70, "topes": {"almacen_bytes": tam * 100}}}) == []
    al = almacen.alarmas_limites(p, {"limites": {"aviso_pct": 70, "topes": {"almacen_bytes": int(tam / 0.8)}}})
    assert [x["nivel"] for x in al] == ["aviso"]
    assert almacen.alarmas_limites(p, {"limites": {"topes": {"almacen_bytes": tam}}})[0]["nivel"] == "error"
    al = almacen.alarmas_limites(p, contrato, medidas={"almacen_bytes": 10, "peticiones_api_hora": 700})
    assert [(x["limite"], x["nivel"]) for x in al] == [("peticiones_api_hora", "aviso")]


def test_contrato_real_tiene_limites_de_2gib_y_70pct():
    c = almacen._leer_contratos()
    assert c["limites"]["topes"]["almacen_bytes"] == 2 * almacen.GIB and c["limites"]["aviso_pct"] == 70


def test_contrato_odcs_valido_y_coincide_con_las_tablas(tmp_path):
    assert almacen.validar_contrato_odcs() == []
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        assert almacen.verificar_esquema(a) == []
    malo = {"odcs": {"apiVersion": "v3.0.0", "kind": "Otro", "version": "1", "status": "x", "extra": 1,
                     "schema": [{"name": "disco", "properties": [{"name": "c", "logicalType": "texto"}]}]}}
    assert len(almacen.validar_contrato_odcs(malo)) >= 3
    assert almacen.validar_contrato_odcs({}) == ["falta el bloque `odcs`"]


def test_verificar_esquema_detecta_columna_que_falta(tmp_path):
    c = {"odcs": {"schema": [{"name": "disco", "properties": [{"name": "isrc", "logicalType": "string", "physicalType": "TEXT"},
                                                              {"name": "json", "logicalType": "object", "physicalType": "BLOB", "required": True}]}]}}
    with almacen.abrir(str(tmp_path / "a.db")) as a:
        e = almacen.verificar_esquema(a, c)
    assert any("isrc" in x for x in e) and any("BLOB" in x for x in e)
