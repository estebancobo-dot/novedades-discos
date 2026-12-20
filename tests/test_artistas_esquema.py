"""N9.103-5.4 (diseño): el esquema es SQL válido y admite una ficha real de artista, con procedencia por campo."""
import sqlite3

from scraper import artistas_esquema as E


def test_esquema_valido_y_con_las_tablas_del_diseno():
    con = sqlite3.connect(":memory:")
    E.crear(con)
    nombres = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    assert nombres == set(E.TABLAS) and len(nombres) == 10


def test_campo_con_procedencia_y_acuerdo_por_consulta():
    con = sqlite3.connect(":memory:")
    E.crear(con)
    con.executemany("insert into artista_campo values (?,?,?,?,?)", [
        ("m1", "pais", "US", "musicbrainz", "2026-12-01"), ("m1", "pais", "US", "wikidata", "2026-12-02"),
        ("m2", "pais", "GB", "musicbrainz", "2026-12-01"), ("m2", "pais", "US", "wikidata", "2026-12-02"),
        ("m3", "pais", "DE", "wikidata", "2026-12-02")])
    iguales, comparables = con.execute(
        "select sum(a.valor=b.valor), count(*) from artista_campo a join artista_campo b on a.mbid=b.mbid and a.campo=b.campo "
        "where a.campo='pais' and a.fuente='musicbrainz' and b.fuente='wikidata'").fetchone()
    assert (iguales, comparables) == (1, 2)
    sin_pais_mb = con.execute("select count(*) from artista_campo b where campo='pais' and fuente='wikidata' and not exists "
                              "(select 1 from artista_campo a where a.mbid=b.mbid and a.campo='pais' and a.fuente='musicbrainz')").fetchone()[0]
    assert sin_pais_mb == 1
    assert E.PRIORIDAD_FUENTES[0] == "musicbrainz"


def test_fama_distingue_sin_dato_de_no_preguntado():
    con = sqlite3.connect(":memory:")
    E.crear(con)
    con.execute("insert into artista_fama values ('m1','listenbrainz',NULL,'2026-12-01')")          # preguntado, sin dato
    assert con.execute("select valor is null from artista_fama where mbid='m1'").fetchone() == (1,)
    assert con.execute("select count(*) from artista_fama where mbid='m2'").fetchone() == (0,)      # no preguntado
