"""N9.106-B1/B3/B4/B9/B10/B11: almacén con tablas STRICT, instantánea consistente, métricas, idempotencia, límites y contrato ODCS."""
import json
import sqlite3

import pytest

from scraper import almacen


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
