"""N9.586: una puesta al día suma a lo que ya se sabía de un disco; nunca quita ni empeora."""
import datetime as dt
import gzip
import json
import subprocess

import pytest

from scraper import fusion, recoger

HOY = dt.date(2026, 12, 23)


def disco(**k):
    return {"id": "a-t", "artista": "A", "titulo": "T", "fecha": "2025-12-08", "fecha_exacta": False, "fecha_origen": "reseña", "estado": "publicado",
            "familias": [], "etiquetas_originales": [], "etiquetas_musicbrainz_bandcamp": [], "descripciones": [], "fuentes": [], "resenas": [],
            "enlaces": {}, "mbid": None, "mbid_artistas": [], "requiere_subgenero": True, "primera_mencion": None, **k}


def completo(**k):
    return disco(**{**dict(fecha="2025-01-17", fecha_exacta=True, fecha_origen="musicbrainz", mbid="rg1", mbid_artistas=["ar1"], sello="Sub Pop", pistas=11,
                          portada="p.jpg", idioma="eng", tipo="álbum", tipo_verificado=True, creditos=[{"n": "x"}], descripciones=["Portland indie rock band"],
                          requiere_subgenero=False, familias=["hardrock"], etiquetas_musicbrainz_bandcamp=["indie rock"], etiquetas_extra=[{"etiqueta": "rock"}],
                          fuentes=[{"id": "loudwire", "nombre": "Loudwire", "rol": "listado"}], enlaces={"musicbrainz": "mb1"},
                          resenas=[{"fuente": "klof", "nota": 80, "url": "u"}], primera_mencion="2025-01-02"), **k})


def test_una_lista_del_anio_no_borra_lo_que_se_sabia():
    """El caso real de Flora Hibberd: solo la leyó una lista de diciembre y pasó de enero a diciembre, sin identificador ni descripción."""
    lista = {"id": "yearendlists", "nombre": "Year-end lists", "rol": "lista_anual"}
    viejo = completo()
    d = fusion.sumar(disco(fuentes=[lista], descripciones=["Best of 2025"], resenas=[{"fuente": "klof", "nota": None, "url": "u2"}]), viejo, HOY)
    for k in ("fecha", "fecha_exacta", "fecha_origen", "mbid", "mbid_artistas", "sello", "pistas", "portada", "idioma", "tipo", "tipo_verificado", "creditos",
              "familias", "etiquetas_musicbrainz_bandcamp", "etiquetas_extra", "enlaces", "primera_mencion", "requiere_subgenero"):
        assert d[k] == viejo[k], k
    assert d["descripciones"] == ["Portland indie rock band", "Best of 2025"]
    assert [x["id"] for x in d["fuentes"]] == ["yearendlists", "loudwire"]
    assert d["resenas"] == [{"fuente": "klof", "nota": 80, "url": "u2"}]


@pytest.mark.parametrize("nueva, vieja, gana", [
    (("2025-12-08", False, "reseña"), ("2025-01-17", True, "musicbrainz"), "vieja"),       # aproximada contra día exacto
    (("2025-01-01", False, "musicbrainz"), ("2025-08-29", True, "fuente"), "vieja"),       # MusicBrainz solo sabe el año
    (("2025-02-06", True, "deezer"), ("2025-01-01", False, "musicbrainz"), "nueva"),
    (("2026-01-30", True, "musicbrainz"), ("2026-01-27", False, "reseña"), "nueva"),
    (("2026-11-30", False, "reseña"), ("2026-05-08", False, "reseña"), "vieja"),           # una reseña posterior no retrasa el disco
    (("2026-12-10", True, "fuente"), ("2026-09-25", True, "fuente"), "vieja"),             # ya había salido: no es un aplazamiento
    (("2027-03-05", True, "fuente"), ("2027-01-15", True, "fuente"), "nueva"),             # aplazado
    (("2026-12-11", True, "musicbrainz"), ("2026-12-02", True, "musicbrainz"), "nueva"),   # MusicBrainz se corrige
])
def test_que_fecha_manda(nueva, vieja, gana):
    campos = ("fecha", "fecha_exacta", "fecha_origen")
    d = fusion.sumar(disco(mbid="rg1", **dict(zip(campos, nueva))), disco(mbid="rg1", **dict(zip(campos, vieja))), HOY)
    assert tuple(d[k] for k in campos) == (nueva if gana == "nueva" else vieja)
    assert d["estado"] == ("proximamente" if d["fecha"] > HOY.isoformat() else "publicado")


def test_confundido_con_otro_disco_se_queda_el_de_antes_y_lo_nuevo_se_aprovecha():
    otro = disco(mbid="rg2", titulo="T (Live)", fecha="2026-12-04", fecha_exacta=True, fecha_origen="musicbrainz", pistas=4, enlaces={"musicbrainz": "mb2"},
                 etiquetas_musicbrainz_bandcamp=["jazz"])
    d = fusion.sumar(otro, completo(), HOY)
    assert (d["mbid"], d["titulo"], d["fecha"], d["pistas"], d["enlaces"], d["etiquetas_musicbrainz_bandcamp"]) == (
        "rg1", "T", "2025-01-17", 11, {"musicbrainz": "mb1"}, ["indie rock"])
    d = fusion.sumar(disco(mbid="rg9", sello="Nuevo", titulo="Bien escrito"), disco(sello="Viejo"), HOY)      # antes sin identificar: entra lo nuevo
    assert (d["mbid"], d["sello"], d["titulo"]) == ("rg9", "Nuevo", "Bien escrito")


def test_la_recogida_usa_esta_fusion_y_conserva_los_no_leidos():
    fuera, sigue = completo(id="viejo", fecha="2024-01-01"), completo(id="sigue")
    r = {d["id"]: d for d in recoger._fusionar([disco()], {"a-t": completo(), "viejo": fuera, "sigue": sigue}, dt.date(2025, 1, 1), HOY)}
    assert set(r) == {"a-t", "sigue"} and r["a-t"]["mbid"] == "rg1" and r["sigue"] is sigue


def test_reparar_desde_una_copia_guardada_en_git(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(fusion, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data/candidatos").mkdir(parents=True)
    (tmp_path / "data/candidatos/2025-01.jsonl.gz").write_bytes(gzip.compress((json.dumps(completo()) + "\n").encode()))
    git = lambda *a: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", *a], cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q"), git("add", "."), git("commit", "-qm", "copia")
    buenos = fusion.candidatos_de(git("rev-parse", "HEAD"))
    actuales = [disco(), disco(id="nuevo")]
    assert fusion.reparar(actuales, buenos, HOY) == 1 and actuales[0]["mbid"] == "rg1" and len(actuales) == 2
    assert fusion.reparar(actuales, buenos, HOY) == 0           # repetirlo no cambia nada
    guardado = {"candidato": [disco()]}
    monkeypatch.setattr(fusion, "cargar_config", lambda: {"rutas": {"estado_fuentes": "e.json"}, "recogida": {"reparar_desde": "HEAD"}})
    monkeypatch.setattr(fusion.datos_io, "leer", lambda c, t: guardado[t])
    monkeypatch.setattr(fusion.datos_io, "escribir", lambda c, t, x: guardado.update({t: x}))
    (tmp_path / "e.json").write_text('{"fuentes": {"klof": 1}}')
    assert fusion.main() == 0 and guardado["candidato"][0]["mbid"] == "rg1"
    assert json.loads((tmp_path / "e.json").read_text()) == {"fuentes": {"klof": 1}, "reparado_desde": "HEAD"}
    guardado["candidato"] = []
    assert fusion.main() == 0 and guardado["candidato"] == [] and "ya se repararon" in capsys.readouterr().out      # una sola vez


def test_un_uno_de_enero_de_relleno_no_pisa_una_fecha_buena():
    """N9.593: «Metalite – Discovery» salió el 25 de septiembre y MusicBrainz decía 1 de enero."""
    relleno, buena = disco(fecha="2026-01-01", fecha_exacta=True, fecha_origen="musicbrainz"), disco(fecha="2026-09-25", fecha_exacta=True, fecha_origen="fuente")
    assert not fusion.conviene_fecha_nueva(relleno, buena, HOY) and fusion.conviene_fecha_nueva(buena, relleno, HOY)
    solo_anio, resena = {**relleno, "fecha_exacta": False}, disco(fecha="2026-08-20", fecha_exacta=False, fecha_origen="reseña")
    assert not fusion.conviene_fecha_nueva(solo_anio, resena, HOY) and fusion.conviene_fecha_nueva(resena, solo_anio, HOY)


def test_cuando_los_dos_traen_datos_se_suman_los_dos():
    """N9.626: rompiendo el código a propósito, nadie se enteraba si se perdían las etiquetas, las familias o la primera mención de una de las dos partes."""
    hoy = disco(mbid="rg1", etiquetas_originales=["Reviews", "folk"], etiquetas_musicbrainz_bandcamp=["alt-country"], familias=["metal"], descripciones=["hoy"], enlaces={"spotify": "s2", "tidal": "t"},
                fuentes=[{"id": "klof", "nombre": "KLOF", "rol": "resena"}, {"id": "loudwire", "nombre": "hoy", "rol": "listado"}], primera_mencion="2025-03-01", listas_anuales=["Mojo"], sello="Hoy", portada="",
                resenas=[{"fuente": "nueva", "nota": 70}, {"fuente": "klof", "nota": 90, "frase": None}])
    ayer = completo(etiquetas_originales=["folk", "Feb25"], descripciones=["Mojo", "ayer"], enlaces={"spotify": "s1", "bandcamp": "b"}, resenas=[{"fuente": "klof", "nota": 80, "frase": "bien"}, {"fuente": "otra", "nota": 60}])
    d = fusion.sumar(hoy, ayer, HOY)
    assert d["etiquetas_originales"] == ["Reviews", "folk", "Feb25"] and d["etiquetas_musicbrainz_bandcamp"] == ["alt-country", "indie rock"]
    assert d["familias"] == ["hardrock", "metal"] and d["enlaces"] == {"spotify": "s2", "tidal": "t", "bandcamp": "b"}
    assert [(x["id"], x["nombre"]) for x in d["fuentes"]] == [("klof", "KLOF"), ("loudwire", "hoy")]
    assert d["resenas"] == [{"fuente": "nueva", "nota": 70}, {"fuente": "klof", "nota": 90, "frase": "bien"}, {"fuente": "otra", "nota": 60}]
    assert d["descripciones"] == ["ayer", "hoy", "Mojo"]                                   # el nombre de una lista del año, al final
    assert d["primera_mencion"] == "2025-01-02" and (d["sello"], d["portada"]) == ("Hoy", "p.jpg")
    assert fusion.sumar(disco(primera_mencion="2024-12-01"), completo(), HOY)["primera_mencion"] == "2024-12-01"
    assert len(fusion.sumar(disco(descripciones=list("abcd")), completo(descripciones=list("efgh")), HOY)["descripciones"]) == 5
    assert fusion.sumar(disco(requiere_subgenero=True), disco(requiere_subgenero=True), HOY)["requiere_subgenero"] is True
    assert fusion.sumar(disco(requiere_subgenero=False), disco(requiere_subgenero=True), HOY)["requiere_subgenero"] is False


@pytest.mark.parametrize("d, seguridad", [
    (dict(fecha="2025-02-06", fecha_exacta=True, fecha_origen="musicbrainz"), 3), (dict(fecha="2025-02-06", fecha_exacta=True, fecha_origen="deezer"), 2),
    (dict(fecha="2025-02-06", fecha_exacta=False, fecha_origen="musicbrainz"), 1), (dict(fecha="2025-01-01", fecha_exacta=True, fecha_origen="deezer"), 1),
    (dict(fecha="2025-01-01", fecha_exacta=False, fecha_origen="musicbrainz"), 0), (dict(fecha="2025-01-01", fecha_exacta=True, fecha_origen="fuente"), 2), (dict(fecha=None), 1)])
def test_cuanto_se_fia_de_cada_fecha(d, seguridad):
    assert fusion.seguridad_fecha(d) == seguridad


def test_el_dia_de_una_lista_de_fin_de_ano_no_es_la_fecha_del_disco():
    lista = {"id": "l", "rol": "lista_anual"}
    v = {"fecha": "2025-12-04", "fecha_exacta": False, "fecha_origen": "reseña", "fuentes": [lista]}
    n = {"fecha": "2025-01-01", "fecha_exacta": False, "fecha_origen": "lista", "fuentes": [lista]}
    assert fusion.conviene_fecha_nueva(n, v, dt.date(2026, 12, 24)) and not fusion.conviene_fecha_nueva(n, {**v, "resenas": [{"fuente": "x"}]}, dt.date(2026, 12, 24))


def test_la_misma_resena_y_la_misma_fuente_una_sola_vez():
    """144 discos llevaban la misma reseña dos veces: una con la nota y otra, de la búsqueda inversa, sin ella."""
    a = {"fuente": "rev", "nombre": "Rev", "url": "u", "nota": "6/10", "fecha": "2026-01-02"}
    b = {"fuente": "rev", "nombre": "Rev", "url": "u", "nota": None, "frase": "Muy bien", "via": "busqueda_inversa"}
    otra = {"fuente": "rev", "nombre": "Rev", "url": "u2"}
    medio = {"fuente": "rev", "nombre": "Otro medio", "url": "u"}                      # una página que junta varios medios
    assert fusion.sin_repetir([a, b, otra, medio]) == [{**a, "frase": "Muy bien", "via": "busqueda_inversa"}, otra, medio]
    assert fusion.sin_repetir([b, a])[0]["nota"] == "6/10" and a["fecha"] == "2026-01-02" and "frase" not in a
    f = [{"id": "w", "url": "1", "fecha": None}, {"id": "w", "url": "2", "fecha": "2026-01-01", "salida": "2026-02-02"}, {"id": "z", "url": "1"}]
    assert fusion.sin_repetir(f) == [{"id": "w", "url": "1", "fecha": None, "salida": "2026-02-02"}, f[2]]
    nuevo, viejo = completo(), completo()
    nuevo["resenas"], viejo["resenas"] = [dict(a), dict(b)], []
    assert len(fusion.sumar(nuevo, viejo, dt.date(2026, 6, 1))["resenas"]) == 1
