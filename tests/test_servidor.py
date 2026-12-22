"""N9.485: el SQL de scraper/servidor.py deja la base igual que los discos, entera o solo con los cambios."""
import sqlite3
from pathlib import Path

from scraper.servidor import generar

ESQUEMA = (Path(__file__).parent.parent / "servidor" / "esquema.sql").read_text(encoding="utf-8")
CAB = {"ponderacion": {"media": 7, "peso": 2}, "medios": [{"id": "medio-a"}, {"id": "medio-b"}]}


def disco(i, **mas):
    return {"id": i, "artista": "Björk", "titulo": f"It's {i}", "fecha": "2026-01-02", "sello": "One Little", "familias": ["pop"], "subgeneros": ["art-pop"],
            "nota": 8.0, "n_notas": 2, "medios": [1], "n_resenas": 2, "puntos": 1.5, "fama": 9, **mas}


def estado(c):
    return (sorted(c.execute("select id, ponderada, tarjeta from discos").fetchall()),
            sorted(c.execute("select d.id, tipo, valor from filtro join discos d using(n)").fetchall()),
            sorted(c.execute("select d.id from busca join discos d on d.n=busca.rowid where busca match 'bjo* one*'").fetchall()))


def test_solo_los_cambios_deja_lo_mismo_que_la_carga_entera():
    antes, despues = [disco("a"), disco("b"), disco("c")], [disco("a"), disco("b", titulo="Otro", medios=[0]), disco("d")]
    c = sqlite3.connect(":memory:")
    c.executescript(ESQUEMA + "\n".join(generar(antes, CAB)[0]))
    actual = [dict(zip(("n", "id", "huella"), x)) for x in c.execute("select n, id, huella from discos")]
    sql, cuenta = generar(despues, CAB, actual)
    c.executescript("\n".join(sql))
    assert cuenta == {"nuevos": 1, "cambiados": 1, "borrados": 1, "iguales": 1}
    entera = sqlite3.connect(":memory:")
    entera.executescript(ESQUEMA + "\n".join(generar(despues, CAB)[0]))
    assert estado(c) == estado(entera)
    assert len(estado(c)[2]) == 3
