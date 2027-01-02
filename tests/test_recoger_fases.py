"""N9.626: las fases de la recogida, una a una y sin red: qué disco entra, cuál se descarta y con qué motivo, qué se lee, qué se reintenta y qué se guarda."""
import datetime as dt
import json
import re
import sys
from collections import defaultdict
from types import SimpleNamespace

import pytest

from scraper import datos_io, recoger
from scraper.lectores import Item, ResultadoFuente
from scraper.recogida import disco as reglas_disco
from scraper.tablas import leer_listas

HOY = dt.date(2026, 12, 23)
D = dt.date
RX = {"rx_ep": r"(?i)\bEP\b", "rx_ep_desc": r"(?i)\bnew EP\b", "rx_generico": r"(?i)various artists$", "rx_homo": r"(?i)^(self[- ]?titled|s/t)$",
      "rx_no_disco": r"(?i)signs to", "rx_pistas": r"(?i)\b(\d+|one|two|seven|twelve|dozen)[- ](?:song|track)", "rx_reed": r"(?i)\b(reissue|box set)\b",
      "rx_reed_desc": r"(?i)\breissue\b", "rx_resto": r"(?i)\s+finds\b"}


def contexto(*items, fuentes=None, rec=None, **k):
    por_id = {"lis": {"id": "lis", "nombre": "Lista", "rol": "listado", "familia": "country"}, "rev": {"id": "rev", "nombre": "Rev", "rol": "resena", "familia": "folk"},
              "mix": {"id": "mix", "nombre": "Mix", "rol": "listado", "familia": "todas", "mixta": True},
              **{f["id"]: f for f in fuentes or []}}
    base = dict(items=list(items), por_id=por_id, corta=30, desde=D(2026, 1, 1), hasta=D(2027, 6, 30), hoy=HOY, margen=dt.timedelta(days=14), rec=rec or {},
                **{n: re.compile(p) for n, p in RX.items()})
    return SimpleNamespace(**{**base, **k})


def agrupar(*items, **k):
    c = contexto(*items, **k)
    recoger.fase_agrupar(c)
    return c


def motivo(*items, **k):
    """El motivo con el que se descarta el grupo, o None si pasa."""
    c = agrupar(*items, **k)
    assert len(c.descartados) + len(c.discos) == 1
    return c.descartados[0]["motivo"] if c.descartados else None


def it(titulo="Long Gone", fecha=D(2026, 11, 6), fuente="lis", artista="Ruby Hollow", **k):
    return Item(fuente, artista, titulo, fecha, **k)


# ------------------------------------------------------------------ agrupar: qué dice la fuente
def test_el_mismo_disco_de_dos_fuentes_es_un_solo_grupo_con_la_fecha_mas_temprana_de_cada_clase():
    a, b = it(), it("LONG GONE", D(2026, 11, 4), artista="ruby hollow")
    r = it(fecha=D(2026, 11, 20), fuente="rev", fecha_tipo="publicacion")
    r2 = it(fecha=D(2026, 11, 25), fuente="rev", fecha_tipo="publicacion", fecha_publicacion=D(2026, 11, 18))
    c = agrupar(a, b, r, r2, it("Otro", None))
    assert [d["clave"] for d in c.discos] == ["ruby hollow|long gone", "ruby hollow|otro"] and c.descartados == [] and c.menciones == []
    d, otro = c.discos
    assert d["items"] == [a, b, r, r2] and (d["fecha_fuente"], d["fecha_pub"]) == (D(2026, 11, 4), D(2026, 11, 18))
    assert (d["ep_fuente"], d["reedicion_fuente"]) == (False, False) and (otro["fecha_fuente"], otro["fecha_pub"]) == (None, None)


def test_un_ep_o_una_reedicion_se_descarta_por_lo_que_dice_la_fuente():
    ep, reed = "EP (según la fuente)", "reedición o formato especial (según la fuente)"
    assert motivo(it(tipo="EP")) == motivo(it("Pickup Lines EP")) == motivo(it(extra="4-track EP")) == ep
    assert motivo(it(extra="Their new EP is a slow and beautiful thing")) == ep
    assert motivo(it(extra="Known for an EP that everybody loved long ago")) is None          # en una descripción larga hay que decir que ESTE es un EP
    assert motivo(it(), it(tipo="EP")) == ep                                                    # basta con que lo diga una de las fuentes
    assert motivo(it(tipo="Reissue")) == motivo(it("Long Gone (Reissue)")) == motivo(it(genero="box set")) == motivo(it(extra="Box Set")) == reed
    assert motivo(it(extra="A reissue of their much loved first album")) == reed
    assert motivo(it(extra="Box set with CD, splatter vinyl and a book")) is None             # los formatos en que se vende el disco nuevo
    assert motivo(it(extra="x" * 30 + " EP")) is None and motivo(it(extra="x" * 27 + " EP")) == ep      # 30 letras: el límite de nota corta


def test_la_ventana_se_mide_con_la_fecha_de_salida_y_su_margen():
    assert motivo(it(fecha=D(2025, 12, 18))) is None                                            # justo en el margen de 14 días
    assert motivo(it(fecha=D(2025, 12, 17))) == "fuera de la ventana (salió el 2025-12-17)"
    assert motivo(it(fecha=D(2025, 1, 1)), it(fecha=D(2026, 2, 1))) is None                    # manda la fecha más tardía que da alguna fuente
    m = lambda f, **k: motivo(it(fecha=f, fecha_tipo="publicacion"), **k)
    assert m(D(2025, 11, 2)) is None and m(D(2025, 11, 1)) == "mencionado solo antes de la ventana (2025-11-01)"
    assert m(D(2025, 11, 1), rec={"dias_mencion_antes_ventana": 61}) is None
    assert motivo(it(fecha=D(2025, 1, 1), fecha_tipo="publicacion"), it()) is None              # con fecha de salida, la mención antigua no cuenta


def test_lo_que_no_es_un_disco_no_llega_a_agruparse():
    c = agrupar(it("Joan Shelley signs to No Quarter"), it("Best of Folk", artista="Various Artists"), it("Titular", mencion="Un titular"))
    assert c.discos == [] and [m.mencion for m in c.menciones] == ["Un titular"]
    assert [d["motivo"] for d in c.descartados] == ["no es un disco: titular de noticia (estreno, fichaje, anuncio)", "no es un disco de un artista: recopilatorio de varios («Various Artists»)"]
    c = agrupar(it("Joan Shelley signs to No Quarter"), it("Best of Folk", artista="Various Artists"), it("s/t", artista=None), rx_no_disco=None, rx_generico=None, rx_resto=None)
    assert len(c.discos) == 3 and c.descartados == []                                            # sin esas reglas en la configuración, no se aplican


def test_se_arreglan_el_artista_del_titular_y_el_titulo_homonimo():
    c = agrupar(it("Him Place", artista="Jack Barksdale Finds", etiquetas=["jack barksdale"]), it("Self-Titled", artista="Ten"),
                it("Dos", artista="Ray Bull Finds", nombres=["ray bull"]), it("Tres", artista="Sin Etiqueta Finds"))
    assert [(d["items"][0].artista, d["items"][0].titulo) for d in c.discos] == [("Jack Barksdale", "Him Place"), ("Ten", "Ten"), ("Ray Bull", "Dos"), ("Sin Etiqueta Finds", "Tres")]
    assert [d["clave"] for d in c.discos][1] == "ten|ten"


def test_el_numero_de_canciones_sale_del_texto_si_la_fuente_no_lo_da():
    n = lambda **k: agrupar(it(**k)).discos[0]["items"][0].pistas
    assert n(extra="A 12-song set") == 12 and n(tipo="Seven track album") == 7 and n(genero="two song") == 2
    assert n(extra="A 12-song set", pistas=9) == 9 and n(extra="a dozen songs") is None and n(extra="a dozen-song set") is None and n() is None


# ------------------------------------------------------------------ listas de fin de año
ANUAL = [{"id": "la", "nombre": "Los 50", "rol": "lista_anual", "familia": "folk", "con_puesto": True}, {"id": "ln", "nombre": "Numerada", "rol": "lista_anual", "con_puesto": "numerado"},
         {"id": "lp", "nombre": "Por item", "rol": "lista_anual", "lista_por_item": True}]


def test_las_listas_de_fin_de_ano_se_guardan_aparte_con_su_puesto():
    a = [it("Uno", fuente="la", anio=2026), it("Dos", fuente="la", anio=2026), it("Uno", fuente="la", anio=2026), it("Tres", fuente="la", anio=2026), it("Uno", fuente="la", anio=2020)]
    b = [it("Uno", fuente="ln", anio=2026, puesto=50), it("Dos", fuente="ln", anio=2026)]
    p = [it("Uno", fuente="lp", anio=2026, extra="Mojo"), it("Dos", fuente="lp", anio=2026)]
    c = agrupar(*a, *b, *p, it("Sin año", fuente="la"), fuentes=ANUAL)
    assert c.listas["2026"] == {
        "ruby hollow|uno": {"artista": "Ruby Hollow", "titulo": "Uno", "listas": ["Los 50", "Numerada", "Mojo"], "familias": ["folk"], "puestos": {"Los 50": 1, "Numerada": 50}},
        "ruby hollow|dos": {"artista": "Ruby Hollow", "titulo": "Dos", "listas": ["Los 50", "Numerada", "Por item"], "familias": ["folk"], "puestos": {"Los 50": 2}},
        "ruby hollow|tres": {"artista": "Ruby Hollow", "titulo": "Tres", "listas": ["Los 50"], "familias": ["folk"], "puestos": {"Los 50": 3}}}
    assert set(c.listas) == {"2026", "2020"} and c.listas["2020"]["ruby hollow|uno"]["puestos"] == {"Los 50": 1}
    assert {d["clave"] for d in c.discos} == {"ruby hollow|uno", "ruby hollow|dos", "ruby hollow|tres"}          # las del año de la ventana también descubren discos
    assert all(i.fecha_tipo == "publicacion" for d in c.discos for i in d["items"])                              # la fecha es la de la lista, no la de salida


def test_descubrir_en_las_listas_se_puede_apagar_y_no_mira_otros_anos():
    solo = lambda anio, **k: len(agrupar(it(fuente="la", anio=anio), fuentes=ANUAL, **k).discos)
    assert [solo(2025), solo(2026), solo(2027), solo(2028)] == [0, 1, 1, 0]
    assert solo(2026, rec={"descubrir_en_listas_anuales": False}) == 0


def test_lo_que_sale_en_una_lista_de_lo_mejor_entra_de_cualquier_genero_y_con_su_ano(monkeypatch):
    """N9.665 (mensaje 597)."""
    uno = lambda **k: agrupar(it(fuente="la", anio=2026, fecha=None, extra="Big techno beats"), fuentes=ANUAL, **k).discos[0]
    d = uno()
    assert (d["elegido"], d["anio_lista"]) == (True, 2026) and uno(rec={"listas_de_cualquier_genero": False})["elegido"] is False
    assert agrupar(it(), fuentes=ANUAL).discos[0]["elegido"] is False
    fecha = lambda d: [(x["fecha"], x["fecha_exacta"], x["fecha_origen"]) for x in reglas([d], monkeypatch=monkeypatch, fuentes=ANUAL).salida]
    base = {"mb": None, "mb_artistas": [], "fecha_fuente": None}
    assert fecha({**d, **base, "fecha_pub": D(2026, 12, 4)}) == [("2026-01-01", False, "lista")]          # el día en que se publicó la lista no es el del disco
    assert fecha({**d, **base, "fecha_pub": None, "mb": {"primera_fecha": "2026-05-08"}}) == [("2026-05-08", True, "musicbrainz")]


# ------------------------------------------------------------------ reglas: fecha definitiva y descartes con MusicBrainz
class BandcampFalso:
    abiertas = 0

    def __init__(self):
        self.guardados = 0

    def guardar(self):
        self.guardados += 1


def reglas(discos, reg=None, monkeypatch=None, previos=None, **k):
    k = {"desde": D(2026, 1, 1), "bc": None, **k}
    c = contexto(reglas={"tipos_secundarios_excluidos": ["Compilation", "Demo"], **(reg or {})}, discos=discos, descartados=[], config={}, **k)
    monkeypatch.setattr(recoger, "_cargar_previos", lambda config, t: dict((previos or {}).get(t) or {}))
    recoger.fase_reglas(c)
    return c


def disco(mb=None, fuente=D(2026, 11, 6), pub=None, artista="Ruby Hollow", titulo="Long Gone", pistas=None, **k):
    return {"clave": f"{artista}|{titulo}", "items": [it(titulo, artista=artista, pistas=pistas)], "mb": mb, "mb_artistas": [], "fecha_fuente": fuente, "fecha_pub": pub, **k}


@pytest.fixture
def veredicto(monkeypatch):
    def f(d, reg=None):
        c = reglas([d], reg, monkeypatch)
        assert len(c.salida) + len(c.descartados) == 1
        return c.descartados[0]["motivo"] if c.descartados else (c.salida[0]["fecha"], c.salida[0]["fecha_exacta"], c.salida[0]["fecha_origen"])
    return f


def test_que_fecha_se_elige(veredicto):
    f = lambda primera, **k: veredicto(disco({"primera_fecha": primera}, **k))
    assert f("2026-10-02") == ("2026-10-02", True, "musicbrainz")                                # día exacto de MusicBrainz
    assert f("2026-10") == f(None) == ("2026-11-06", True, "fuente")                             # aproximada: mejor el día que da la fuente
    assert f("2026-01-01") == ("2026-11-06", True, "fuente")                                     # «1 de enero» quiere decir «este año»
    assert f("2026-01-01", fuente=None) == ("2026-01-01", True, "musicbrainz")
    assert f("2026-10", fuente=None, pub=D(2026, 11, 20)) == ("2026-10-01", False, "musicbrainz")
    assert f(None, fuente=None, pub=D(2026, 11, 20)) == ("2026-11-20", False, "reseña")
    assert f(None, fuente=None) == "sin fecha conocida"


def test_la_ventana_con_la_fecha_definitiva(veredicto):
    f = lambda primera, **k: veredicto(disco({"primera_fecha": primera}, **k))
    assert f("2025-12-31") == "no es nuevo: MusicBrainz lo fecha el 2025-12-31" and f("2026-01-01", fuente=None)[0] == "2026-01-01"
    assert f("2025-06") == "no es nuevo: MusicBrainz lo fecha el 2025-06" and f("2026") == ("2026-11-06", True, "fuente")
    assert f(None, fuente=D(2025, 12, 31)) == "fuera de la ventana (2025-12-31)" and f(None, fuente=D(2026, 1, 1))[0] == "2026-01-01"
    assert f(None, fuente=D(2027, 7, 1)) == "demasiado lejos en el futuro (2027-07-01)" and f(None, fuente=D(2027, 6, 30))[0] == "2027-06-30"


def test_un_disco_homonimo_antiguo_no_es_el_debut_de_ahora(veredicto):
    viejo = {"primera_fecha": "1998-05-01", "tipo": "Album", "rg": "g"}
    assert veredicto(disco(dict(viejo), artista="Ten", titulo="TEN")) == ("2026-11-06", True, "fuente")
    assert veredicto(disco(dict(viejo))) == "no es nuevo: MusicBrainz lo fecha el 1998-05-01"                # con otro título sí es el mismo disco
    assert veredicto(disco(dict(viejo), artista="Ten", titulo="Ten", fuente=None)).startswith("no es nuevo")
    assert veredicto(disco(dict(viejo), artista="Ten", titulo="Ten", fuente=D(2025, 12, 18))) == "fuera de la ventana (2025-12-18)"      # dentro del margen: vale la fecha de la fuente
    assert veredicto(disco(dict(viejo), artista="Ten", titulo="Ten", fuente=D(2025, 12, 17))).startswith("no es nuevo")                   # tampoco la fuente lo da por nuevo
    assert veredicto(disco({"primera_fecha": "2025-12-20"}, artista="Ten", titulo="Ten")).startswith("no es nuevo")                   # tan cerca es el mismo disco


def test_el_sencillo_de_adelanto_no_descarta_el_disco(veredicto):
    assert veredicto(disco({"primera_fecha": "2026-10-16", "tipo": "Single"})) == ("2026-11-06", True, "fuente")          # 21 días antes: es su adelanto
    assert veredicto(disco({"primera_fecha": "2026-10-17", "tipo": "Single"})) == "SINGLE según MusicBrainz"
    assert veredicto(disco({"primera_fecha": "2026-10-17", "tipo": "Single"}), {"dias_adelanto": 5}) == ("2026-11-06", True, "fuente")


def test_descartes_por_tipo_pistas_alfabeto_e_idioma(veredicto):
    f = lambda mb=None, reg=None, **k: veredicto(disco(mb, **k), reg)
    vale = ("2026-11-06", True, "fuente")
    assert f({"tipo": "EP"}) == "EP según MusicBrainz" and f({"tipo": "Album"}) == vale
    assert f({"tipos_secundarios": ["Live", "Demo", "Compilation"]}) == "tipo excluido: Compilation, Demo" and f({"tipos_secundarios": ["Live"]}) == vale
    assert f({"pistas": 6}) == "probable EP (6 pistas)" and f({"pistas": 7}) == vale and f({"pistas": 4, "tipo": "Album"}) == vale
    assert f(pistas=5) == "probable EP (5 pistas)" and f(pistas=5, reg={"pistas_max_ep": 4}) == vale and f({"pistas": 9}, pistas=5) == vale
    assert f(titulo="夜の歌声と風", artista="Abc", reg={"max_no_latino": 0.5}) == "alfabeto no latino (no es un disco en inglés)"
    assert f(titulo="夜の歌", artista="Abc", reg={"max_no_latino": 0.5}) == vale and f(titulo="夜の歌声と風", artista="Abc") == vale      # justo la mitad entra; sin regla, también
    assert f({"idioma": "spa"}) == "idioma spa" and [f({"idioma": x}) for x in ("eng", "zxx", "mul")] == [vale] * 3
    assert f({"idioma": "spa"}, {"idiomas_permitidos": ["spa"]}) == vale
    assert f(reg={"idioma_desconocido": "descartar"}) == "idioma sin verificar" and f({"idioma": "eng"}, {"idioma_desconocido": "descartar"}) == vale
    assert f(ajeno="según MusicBrainz: techno") == "otro género (según MusicBrainz: techno)"


def test_las_reglas_apuntan_todos_los_discos_y_guardan_bandcamp_cada_tantos(monkeypatch):
    bc = BandcampFalso()

    def abre(*a):
        bc.abiertas += 1
    bc.disco = abre
    ds = [disco({"enlaces": {"bandcamp": f"https://r.bandcamp.com/album/{i}"}}, titulo=f"Disco {i}") for i in range(5)]
    ds.insert(1, disco(titulo="Lejos", ajeno="x"))
    ds.insert(3, disco({"tipo": "EP"}, titulo="Corto"))
    previos = {"candidato": {"ruby-hollow-disco-0": {"detectado": "2026-02-02"}, "solo-c": {}}, "disco": {"ruby-hollow-disco-0": {"detectado": "2026-01-01"}}}
    c = reglas(ds, None, monkeypatch, previos, bc=bc, rec={"guardar_bandcamp_cada": 2, "descripciones_max": 5})
    assert [d["titulo"] for d in c.salida] == [f"Disco {i}" for i in range(5)] and [d["titulo"] for d in c.descartados] == ["Lejos", "Corto"]
    assert bc.guardados == 3                                          # a las 2 páginas abiertas, a las 4 y al acabar
    quieto = BandcampFalso()
    quieto.disco = lambda *a: None
    reglas([disco(titulo=f"Disco {i}") for i in range(9)], None, monkeypatch, bc=quieto, rec={"guardar_bandcamp_cada": 2, "descripciones_max": 5})
    assert quieto.guardados == 1                                      # sin abrir páginas nuevas no se reescribe la caché
    assert c.salida[0]["detectado"] == "2026-01-01" and set(c.previos) == {"ruby-hollow-disco-0", "solo-c"}          # lo publicado manda sobre lo recogido


def test_la_ficha_lleva_las_canciones_y_la_pagina_de_bandcamp_y_no_mas_descripciones_del_tope(monkeypatch):
    bc = BandcampFalso()
    bc.disco = lambda *a: {"url": "https://r.bandcamp.com/album/x", "portada": "bc.jpg"}
    d = disco({"enlaces": {"bandcamp": "https://r.bandcamp.com/album/x"}}, pistas=9)
    d["items"] += [it(extra=f"Texto largo número {i} de la reseña", fuente="rev") for i in range(7)]
    s = reglas([d], None, monkeypatch, bc=bc).salida[0]
    assert (s["pistas"], s["portada"], len(s["descripciones"])) == (9, "bc.jpg", 5)
    assert len(reglas([d], None, monkeypatch, bc=bc, rec={"descripciones_max": 2}).salida[0]["descripciones"]) == 2


# ------------------------------------------------------------------ menciones
def test_una_mencion_suma_su_fuente_al_disco_y_se_cuenta_por_fuente():
    c = contexto(reglas={}, salida=[], estado={"fuentes": {"rev": {}, "lis": {}}})
    c.salida = [{"artista": "Ruby Hollow", "titulo": "Long Gone", "fecha": "2026-11-06", "fuentes": [], "resenas": [], "etiquetas_originales": []}]
    m = lambda t, f: Item(f, "", "", mencion=t, url="u", fecha_publicacion=D(2026, 11, 10))
    c.menciones = [m("Ruby Hollow shares Long Gone", "rev"), m("Nada que ver", "rev"), m("Ruby Hollow: Long Gone", "mix"), m("Ruby Hollow drops Long Gone", "mix"), m("Otra cosa", "rev")]
    recoger.fase_menciones(c)
    assert [f["id"] for f in c.salida[0]["fuentes"]] == ["rev", "mix"] and c.salida[0]["primera_mencion"] == "2026-11-10"
    assert c.sin_pareja == 2 and dict(c.men_fuente) == {"rev": {"total": 3, "emparejadas": 1, "sin_pareja": 2}, "mix": {"total": 2, "emparejadas": 2, "sin_pareja": 0}}
    assert c.estado == {"fuentes": {"rev": {"menciones": {"total": 3, "emparejadas": 1, "sin_pareja": 2}}, "lis": {}}}


# ------------------------------------------------------------------ leer
@pytest.fixture
def leer(monkeypatch, tmp_path):
    """Ejecuta fase_leer con un lector falso: `respuestas` es {id: [resultado o excepción de cada vez que se lee]}. Devuelve el contexto y a quién se leyó."""
    monkeypatch.setattr(recoger, "ruta", lambda r: str(tmp_path / r))
    monkeypatch.setattr(recoger, "identidad_ejecucion", lambda modo: {"modo": modo})

    def f(respuestas, previo=None, discos=(), args=(), rec=None, fuentes=None, nav=None, **k):
        leidas = []
        monkeypatch.setattr(datos_io, "leer", lambda c, t, d=None: list(discos) if "rutas" in c and t == "disco" else 1 / 0)
        if previo is not None:
            (tmp_path / "estado.json").write_text(json.dumps({"fuentes": previo}), encoding="utf-8")

        def leer_fuente(nav_, fu, hoy, desde):
            assert (nav_, hoy) == (nav, HOY)
            leidas.append((fu["id"], fu.get("con_nota"), desde))
            r = respuestas[fu["id"]].pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        monkeypatch.setattr(recoger, "leer_fuente", leer_fuente)
        c = SimpleNamespace(**{**dict(args=list(args), config={"rutas": {"cache_lecturas": "lecturas", "estado_fuentes": "estado.json"}, "peticiones": {}}, hasta=D(2027, 1, 1), hoy=HOY,
                                      fuentes=fuentes or [{"id": x, "nombre": x.upper(), "web": f"https://www.{x}.example", "familia": "folk", "rol": "listado"} for x in respuestas],
                                      incremental=False, lectura_desde=D(2025, 12, 18), desde=D(2026, 1, 1), margen=dt.timedelta(days=14), nav=nav, rec=rec or {}, ventana_desde=D(2026, 1, 1), huella_ventana=["v"]), **k})
        recoger.fase_leer(c)
        c.leidas = leidas
        return c
    return f


def ok(id_, n=1, **k):
    return ResultadoFuente(id_, "ok", items=[Item(id_, "A", f"T{i}", D(2026, 12, 1)) for i in range(n)], **k)


def test_leer_apunta_el_estado_completo_de_cada_fuente(leer):
    r = ok("a", 2, detalle=" bien ", paginas=3, fin="fecha", fecha_min=D(2025, 12, 1), leidas=9, duplicados=1, anteriores=4, aviso="ojo")
    c = leer({"a": [r]}, nav=SimpleNamespace(robots_info={"a.example": {"estado": 200}}))
    f = c.estado["fuentes"]["a"]
    momento = f.pop("historial_leida")
    assert dt.datetime.fromisoformat(momento).tzinfo and f == {
        "nombre": "A", "web": "https://www.a.example", "familia": "folk", "rol": "listado", "estado": "ok", "detalle": "bien", "paginas": 3, "items": 2, "fin": "fecha",
        "fecha_min": "2025-12-01", "lectura_desde": "2025-12-18", "leida_bien": momento[:10], "leidas": 9, "duplicados": 1, "anteriores": 4, "aviso": "ojo", "robots_info": {"estado": 200}, "aviso_caida": None,
        "historial_items": [["completa", 2]], "historial_aporta": []}
    assert {k: v for k, v in c.estado.items() if k != "fuentes"} == {
        "fecha": "2026-12-23", "ventana": ["2026-01-01", "2027-01-01"], "ejecucion": {"modo": "completa"}, "lectura_desde": "2025-12-18", "bloqueadas_nuevas": {}}
    assert [i.titulo for i in c.items] == ["T0", "T1"] and c.leidas == [("a", None, D(2025, 12, 18))]


def test_cada_fuente_se_relee_desde_su_ultima_lectura_buena(leer, tmp_path):
    """N9.675: 21 días como poco; tras un mes caída, desde donde se quedó; una nunca leída, la ventana entera. Lo que falla no mueve la fecha."""
    antes = {"al_dia": {"leida_bien": "2026-12-19"}, "caida": {"leida_bien": "2026-11-20", "lectura_desde": "2026-12-01"}, "vieja": {"lectura_desde": "2026-11-28"},
             "sigue_mal": {"leida_bien": "2026-11-20"}, "olvidada": {"leida_bien": "2020-01-01"}}
    (tmp_path / "estado.json").write_text(json.dumps({"fuentes": antes}), encoding="utf-8")
    r = {x: [ok(x)] for x in ("al_dia", "caida", "vieja", "olvidada", "nueva")}
    c = leer({**r, "sigue_mal": [ResultadoFuente("sigue_mal", "caida")]}, incremental=True, lectura_desde=D(2026, 12, 2), desde=D(2026, 1, 1), margen=dt.timedelta(days=14))
    assert {i: d for i, _, d in c.leidas} == {"al_dia": D(2026, 12, 2), "caida": D(2026, 11, 6), "vieja": D(2026, 11, 28), "sigue_mal": D(2026, 11, 6),
                                             "olvidada": D(2025, 12, 18), "nueva": D(2025, 12, 18)}
    f = c.estado["fuentes"]
    assert f["sigue_mal"]["leida_bien"] == "2026-11-20" and f["caida"]["leida_bien"] > "2026-12" and f["caida"]["lectura_desde"] == "2026-11-06"


def test_una_lectura_con_hueco_o_cortada_no_cuenta_como_buena():
    from scraper.recogida.lecturas import leida_bien
    hoy, antes = D(2026, 12, 23), {"leida_bien": "2026-11-20"}
    assert leida_bien(antes, ok("a"), D(2026, 11, 6), hoy) == "2026-12-23" == leida_bien(None, ok("a"), D(2026, 12, 2), hoy)
    assert leida_bien(antes, ok("a"), D(2026, 12, 2), hoy) == "2026-11-20"                                                          # --fechas: deja un hueco
    assert leida_bien(antes, ok("a", fin="error_http", fecha_min=D(2026, 12, 9)), D(2026, 11, 6), hoy) == "2026-11-20"              # cortada a la mitad
    assert leida_bien(antes, ok("a", fin="error_http", fecha_min=D(2026, 11, 1)), D(2026, 11, 6), hoy) == "2026-12-23"
    assert leida_bien(None, ResultadoFuente("a", "bloqueada"), D(2026, 12, 2), hoy) is None
    # la web cortó a media paginación («aviso»): de lo que falta entre lo leído y donde se quedó la última buena no se había enterado nadie
    cortada = lambda hasta: ResultadoFuente("a", "aviso", items=ok("a").items, fin="cortada", fecha_min=hasta)
    assert leida_bien(antes, cortada(D(2026, 12, 9)), D(2026, 11, 6), hoy) == leida_bien(antes, cortada(None), D(2026, 11, 6), hoy) == "2026-11-20"
    assert leida_bien(antes, cortada(D(2026, 11, 6)), D(2026, 11, 6), hoy) == "2026-12-23"


def test_reanudar_despues_de_medianoche_no_relee_las_fuentes(leer, tmp_path):
    """La fecha de inicio de cada fuente iba en la huella: el día 23 era «hoy - 21» y el 24 «última buena - 14», y la carga reanudada lo leía todo otra vez."""
    (tmp_path / "estado.json").write_text(json.dumps({"fuentes": {"a": {"leida_bien": "2026-12-16"}}}), encoding="utf-8")
    dia = lambda n, **k: leer({"a": [ok("a")]}, incremental=True, lectura_desde=D(2026, 12, n - 21), rec={"horas_validez_lecturas": 30}, **k)
    assert [x[2] for x in dia(23).leidas] == [D(2026, 12, 2)]
    assert dia(24).leidas == []
    (tmp_path / "estado.json").write_text(json.dumps({"fuentes": {"a": {"leida_bien": "2026-11-20"}}}), encoding="utf-8")
    assert [x[2] for x in dia(24).leidas] == [D(2026, 11, 6)]          # hace falta leer desde antes: lo guardado no llega


def test_un_disco_anunciado_cambia_de_dia_aunque_hoy_no_se_lea():
    from scraper.recogida.disco import fechas_de_la_copia
    base = {"fecha_origen": "musicbrainz", "fecha_exacta": True, "estado": "proximamente"}
    D_ = [{**base, "mbid": m, "fecha": f} for m, f in (("a", "2027-01-08"), ("b", "2027-01-08"), ("c", "2026-03-01"), ("d", "2027-01-08"), ("x", "2027-01-08"))]
    D_ += [{**base, "mbid": "a", "fecha": "2027-01-08", "fecha_origen": "fuente"}, {**base, "fecha": "2027-01-08"}]
    dias = {"a": "2027-02-26", "b": "2026-12-20", "c": "2026-04-01", "d": "2027"}
    indice = SimpleNamespace(por_id=lambda i: {"first-release-date": dias[i]} if i in dias else None)
    assert fechas_de_la_copia(D_, indice, D(2026, 12, 23), 21) == 2
    assert [(d["fecha"], d["estado"]) for d in D_] == [("2027-02-26", "proximamente"), ("2026-12-20", "publicado"), ("2026-03-01", "proximamente")] + [("2027-01-08", "proximamente")] * 4


def test_una_fuente_que_revienta_queda_en_error_y_las_demas_siguen(leer):
    c = leer({"a": [ValueError("x" * 300)], "b": [ok("b")]})
    a, b = c.estado["fuentes"]["a"], c.estado["fuentes"]["b"]
    assert (a["estado"], a["detalle"], a["items"]) == ("error", "ValueError: " + "x" * 200, 0) and (b["estado"], b["items"]) == ("ok", 1)


def test_lo_ya_leido_se_reutiliza_salvo_que_se_pida_releer(leer):
    leer({"a": [ok("a", 2)]})
    c = leer({"a": []})                                               # sin respuestas: si la leyera otra vez, fallaría
    assert c.leidas == [] and c.estado["fuentes"]["a"]["detalle"] == "(lectura guardada)" and len(c.items) == 2
    assert leer({"a": [ok("a", 1)]}, args=["--refrescar"]).leidas != [] and leer({"a": [ok("a", 1)]}, rec={"horas_validez_lecturas": 0}).leidas != []
    assert leer({"a": [ok("a", 1)]}, huella_ventana=["otra"]).leidas != []


def test_una_fuente_que_vuelve_vacia_y_antes_tenia_discos_se_reintenta_una_vez(leer):
    vacia = lambda id_, e="vacia": ResultadoFuente(id_, e)
    c = leer({"a": [vacia("a"), ok("a", 3, detalle="bien")], "b": [vacia("b", "error"), vacia("b")], "c": [vacia("c")], "d": [vacia("d", "bloqueada")], "e": [vacia("e"), OSError("red")]},
             previo={"a": {"items": 5}, "b": {"items": 5}, "c": {"items": 0}, "d": {"items": 5, "estado": "ok"}, "e": {"items": 1}})
    e = c.estado["fuentes"]
    assert sorted(x[0] for x in c.leidas) == ["a", "a", "b", "b", "c", "d", "e", "e"]          # ni las que nunca dieron nada ni las bloqueadas se repiten
    assert (e["a"]["estado"], e["a"]["items"], e["a"]["detalle"]) == ("ok", 3, "bien (al reintentar)") and e["b"]["estado"] == "error" and e["e"]["estado"] == "vacia"
    assert c.estado["bloqueadas_nuevas"] == {"D": "bloqueada: "}
    assert leer({"a": []}).estado["fuentes"]["a"]["items"] == 3                                   # el reintento bueno es lo que queda guardado


def test_aviso_de_caida_e_historial_que_no_cuenta_dos_veces(leer):
    antes = {"historial_items": [["completa", 40], ["incremental", 9]], "historial_leida": "t0", "historial_aporta": [3], "robots_info": {"estado": 404}}
    c = leer({"a": [ok("a", 2)]}, previo={"a": antes})
    f = c.estado["fuentes"]["a"]
    assert f["aviso_caida"].startswith("2 items frente a una media de 40") and f["historial_items"] == [["completa", 40], ["incremental", 9], ["completa", 2]]
    assert f["historial_aporta"] == [3] and f["robots_info"] == {"estado": 404}                  # la lectura guardada no pidió robots.txt: vale lo que se supo antes
    guardada = leer({"a": []}, previo={"a": f}).estado["fuentes"]["a"]
    assert guardada["historial_items"] == f["historial_items"] and guardada["historial_leida"] == f["historial_leida"] and "aviso_caida" not in guardada
    tramo = leer({"a": [ok("a")]}, previo={"a": antes}, args=["--refrescar", "--fechas=2026-01-01:2026-01-31"]).estado["fuentes"]["a"]
    assert tramo["historial_items"] == antes["historial_items"] and "aviso_caida" not in tramo      # un tramo no se compara con la lectura entera
    inc = leer({"a": [ok("a")]}, previo={"a": antes}, args=["--refrescar"], incremental=True)
    assert inc.estado["fuentes"]["a"]["historial_items"][-1] == ["incremental", 1] and inc.estado["ejecucion"] == {"modo": "incremental"}


def test_cuantas_fuentes_a_la_vez_y_por_donde_va(leer, monkeypatch):
    hilos, avance, real = [], [], recoger.ThreadPoolExecutor
    monkeypatch.setattr(recoger, "ThreadPoolExecutor", lambda max_workers: hilos.append(max_workers) or real(1))
    monkeypatch.setattr(recoger, "volcar_unidades", lambda *a, **k: avance.append((*a, k["forzar"])))
    rutas = {"rutas": {"cache_lecturas": "l", "estado_fuentes": "estado.json"}}
    leer({"a": [ok("a")], "b": [ok("b")]}, config={**rutas, "peticiones": {"hilos_fuentes": 6}})
    assert hilos == [6] and avance == [(1, 2, "fuentes", False), (2, 2, "fuentes", True)]
    leer({"a": [ok("a")]}, config={**rutas, "peticiones": {}}, huella_ventana=["x"])
    assert hilos == [6, 1]


def test_el_aviso_de_caida_usa_los_limites_de_la_configuracion(leer):
    antes = {"a": {"historial_items": [["completa", 40]]}}
    f = lambda n, h, **k: leer({"a": [ok("a", n)]}, previo=antes, huella_ventana=[h], rec={"caida_fuente": k}).estado["fuentes"]["a"]["aviso_caida"]
    assert f(25, 1) is None and f(25, 2, fraccion_minima=0.9) and f(2, 3, minimo_media=41) is None


def test_las_resenas_con_la_nota_ya_guardada_no_se_vuelven_a_abrir(leer):
    fuentes = [{"id": "a", "nombre": "A", "detalle": {"campos": {"nota": "x"}}}, {"id": "b", "nombre": "B", "detalle": {"campos": {"extra": "x"}}}, {"id": "c", "nombre": "C"}]
    r = lambda f, u, **k: {"fuente": f, "url": u, **k}
    discos = [{"resenas": [r("a", "a1", nota="8"), r("a", "a2"), r("a", None, nota="8"), r("b", "b1", nota="8"), r("b", "b2", nota="8", frase="F"), r("c", "c1", nota="8")]}, {}]
    c = leer({x: [ok(x)] for x in "abc"}, discos=discos, fuentes=fuentes)
    assert {x[0]: x[1] for x in c.leidas} == {"a": {"a1"}, "b": {"b2"}, "c": None}          # la ficha de «b» da también la frase: sin ella hay que volver


# ------------------------------------------------------------------ escribir
class MB:
    consultas, llamadas_reales, desde_cache, desde_local, seg_en_get, bloqueado = 10, 4, 5, 1, 6.0, None


@pytest.fixture
def escribir(monkeypatch, tmp_path):
    monkeypatch.setattr(recoger, "ruta", lambda r: str(tmp_path / r))
    guardado = {}
    monkeypatch.setattr(datos_io, "escribir", lambda c, t, filas, default=None: guardado.__setitem__(t, json.loads(json.dumps(list(filas), default=default))))
    monkeypatch.setattr(datos_io, "existe", lambda c, t: t in guardado)
    monkeypatch.setattr(datos_io, "leer", lambda c, t, *a: guardado[t])
    monkeypatch.setattr(datos_io, "terminar", lambda c, f: guardado.__setitem__("fin", f))

    def f(salida, estado=None, antes=None, listas=None, **k):
        if antes is not None:
            (tmp_path / "estado.json").write_text(antes if isinstance(antes, str) else json.dumps(antes), encoding="utf-8")
        men = defaultdict(dict, k.pop("men_fuente", {}))
        c = SimpleNamespace(**{**dict(bc=None, config={"rutas": {"estado_fuentes": "estado.json", "listas_anuales": "listas.json"}}, descartados=[], hilos=2, lecturas=[], mb=None, men_fuente=men,
                                      menciones=[], items=[], nav=SimpleNamespace(hosts_caidos={"h": 1}, hosts_bloqueados={"b": "403"}, peticiones=7), p_estado_prev=str(tmp_path / "estado.json"), previos={},
                                      seg_mb=12.6, sin_pareja=0, solo=None, fusionar=False, incremental=False, hoy=HOY, ventana_desde=D(2026, 1, 1), desde=D(2026, 1, 1), salida=salida, lectura_desde=D(2026, 1, 1), hasta=D(2027, 6, 1),
                                      estado={"fecha": "2026-12-23", "fuentes": {}, **(estado or {})}, listas=listas or {}), **k})
        assert recoger.fase_escribir(c) == 0 and guardado["fin"] == "recoger"
        lee = lambda n: json.loads((tmp_path / n).read_text(encoding="utf-8")) if (tmp_path / n).exists() else None
        return SimpleNamespace(discos=guardado["candidato"], descartados=guardado["descartado"], estado=lee("estado.json"), listas=leer_listas(str(tmp_path / "listas.json")) or None)
    return f


def sal(id_, fecha="2026-11-06", artista="Ruby Hollow", titulo=None, **k):
    return {"id": id_, "artista": artista, "titulo": titulo or id_, "fecha": fecha, "fecha_exacta": True, "fecha_origen": "fuente", "fuentes": [], "resenas": [], **k}


def test_los_discos_salen_del_mas_nuevo_al_mas_viejo_y_los_descartes_por_motivo(escribir):
    r = escribir([sal("a", "2026-01-05"), sal("b", artista="abba"), sal("c", artista="Zz")], descartados=[{"motivo": "z"}, {"motivo": "a"}])
    assert [d["id"] for d in r.discos] == ["c", "b", "a"] and [d["motivo"] for d in r.descartados] == ["a", "z"] and r.listas is None


def test_el_estado_apunta_consultas_bloqueos_y_menciones(escribir):
    r = escribir([], mb=MB(), bc=SimpleNamespace(abiertas=3, bloqueado="429"), menciones=[1, 2, 3], sin_pareja=1, men_fuente={"z": {"total": 1}, "a": {"total": 2}})
    assert r.estado == {"fecha": "2026-12-23", "fuentes": {}, "hosts_caidos": {"h": 1}, "hosts_bloqueados": {"b": "403"}, "peticiones": 7, "bandcamp": {"paginas": 3, "bloqueado": "429"},
                        "musicbrainz": {"consultas": 10, "llamadas_reales": 4, "desde_cache": 5, "bloqueado": None, "desde_volcado": 1, "desde_copia": 0, "segundos_fase": 13, "segundos_por_llamada": 1.5, "hilos": 2},
                        "menciones": {"total": 3, "sin_pareja": 1, "emparejadas": 2, "por_fuente": {"a": {"total": 2}, "z": {"total": 1}}},
                        "rastro": {"candidatos": 0, "faltaban_al_empezar": 0, "total": 0, "ejemplos": []}}
    r = escribir([])
    assert r.estado["musicbrainz"] == {"consultas": 0, "llamadas_reales": 0, "desde_cache": 0, "bloqueado": None, "desde_volcado": 0, "desde_copia": 0, "segundos_fase": 13, "segundos_por_llamada": 0, "hilos": 2}
    assert r.estado["bandcamp"] == {"paginas": 0, "bloqueado": None}


def test_las_listas_de_fin_de_ano_se_suman_a_las_guardadas_y_marcan_su_disco(escribir):
    k = "ruby hollow|uno"
    lista = lambda *n, fam=(), **p: {"artista": "Ruby Hollow", "titulo": "Uno", "listas": list(n), "familias": list(fam), **p}
    escribir([], listas={"2026": {k: lista("Mojo", fam=["folk"], puestos={"Mojo": 1})}, "2025": {k: lista("Vieja")}})
    r = escribir([sal("Uno"), sal("otro")], listas={"2026": {k: lista("Mojo", "Uncut", fam=["folk", "blues"], puestos={"Uncut": 7}), "x|y": lista("Mojo")}})
    assert r.listas == {"2025": {k: lista("Vieja")}, "2026": {k: lista("Mojo", "Uncut", fam=["folk", "blues"], puestos={"Mojo": 1, "Uncut": 7}), "x|y": lista("Mojo")}}
    assert {d["id"]: d.get("listas_anuales") for d in r.discos} == {"Uno": ["Mojo", "Uncut"], "otro": None}


def test_una_carga_parcial_no_borra_ni_discos_ni_descartes_ni_el_estado_de_las_demas_fuentes(escribir):
    x = lambda t, *f, m="EP": {"artista": "A", "titulo": t, "fecha": "2026-05-01", "fuentes": list(f), "motivo": m}
    escribir([], descartados=[x("uno", "a"), x("dos", "b")])
    r = escribir([sal("nuevo")], fusionar=True, solo=["b"], previos={"viejo": sal("viejo", "2026-02-02"), "caduco": sal("caduco", "2025-12-31")}, descartados=[x("tres", "b", m="A")],
                 estado={"fuentes": {"b": {"n": 2}}}, antes={"fecha": "2026-12-20", "fuentes": {"a": {"n": 1}, "b": {"n": 1}}, "hosts_bloqueados": {"otro": "captcha", "b": "viejo"}})
    assert [d["id"] for d in r.discos] == ["nuevo", "viejo"] and [(d["titulo"], d["motivo"]) for d in r.descartados] == [("tres", "A"), ("uno", "EP"), ("caduco", "fuera de la ventana (2025-12-31)")]
    assert r.estado["fuentes"] == {"a": {"n": 1}, "b": {"n": 2}} and (r.estado["fecha"], r.estado["fecha_lectura_parcial"]) == ("2026-12-20", "2026-12-23")
    assert r.estado["hosts_bloqueados"] == {"otro": "captcha", "b": "403"}


def test_un_disco_con_la_fecha_corregida_a_antes_de_la_ventana_no_desaparece(escribir):
    """N9.679: caso real del 23-dic (Sam Graber Band, Ar Lewi, Evan Rotella…): el candidato caía por fecha y su descarte se borraba en la misma carga."""
    previos = {"caduco": sal("caduco", "2024-12-12", fuentes=[{"id": "a"}]), "sigue": sal("sigue")}
    x = lambda t, m: {"artista": "Ruby Hollow", "titulo": t, "fecha": "2024-12-12", "fuentes": ["a"], "motivo": m}
    escribir([], descartados=[x("caduco", "clasificación: fuera de la ventana 2025-01-01 – 2027-06-26 (2024-12-12)"), x("de antes", "fuera de la ventana (2024-12-12)")])
    for _ in range(2):                              # tampoco en la carga siguiente
        r = escribir([], fusionar=True, previos=previos)
        assert [d["id"] for d in r.discos] == ["sigue"]
        assert sorted((d["titulo"], d["motivo"]) for d in r.descartados) == [(t, "fuera de la ventana (2024-12-12)") for t in ("caduco", "de antes")]
        assert r.estado["rastro"] == {"candidatos": 1, "faltaban_al_empezar": 0, "total": 0, "ejemplos": []}
        previos = {"sigue": sal("sigue")}


def test_se_avisa_de_lo_leido_que_se_pierde_y_de_los_candidatos_que_ya_no_estaban(escribir, capsys):
    """N9.679: el 14-dic se borraron los candidatos guardados y la carga siguiente empezó casi de cero sin que nada lo dijera."""
    r = escribir([sal("n")], items=[it("n"), it("Perdido")], previos={"n": sal("n")}, fusionar=True, antes={"rastro": {"candidatos": 5}})
    assert r.estado["rastro"] == {"candidatos": 1, "faltaban_al_empezar": 4, "total": 1, "ejemplos": ["Ruby Hollow – Perdido (leído en lis)"]} and "!! sin rastro" in capsys.readouterr().out


def test_una_carga_entera_no_arrastra_lo_anterior_salvo_lo_que_escriben_otras_fases(escribir):
    escribir([], descartados=[{"motivo": "viejo"}])
    r = escribir([sal("n")], previos={"viejo": sal("viejo")}, antes={"fecha": "2026-12-20", "fuentes": {"a": {}}, "busqueda_inversa": {"x": 1}, "otra": 1})
    assert [d["id"] for d in r.discos] == ["n"] and r.descartados == [] and r.estado["fecha"] == "2026-12-23" and r.estado["fuentes"] == {}
    assert r.estado["busqueda_inversa"] == {"x": 1} and "otra" not in r.estado and "fecha_lectura_parcial" not in r.estado
    assert escribir([], antes="{roto").estado["fuentes"] == {}                       # un estado anterior dañado no impide guardar el nuevo


def test_la_aportacion_se_apunta_y_avisa_solo_en_las_fuentes_leidas_de_verdad(escribir):
    lectura = lambda i, detalle="", estado="ok": ({"id": i}, ResultadoFuente(i, estado, detalle))
    f = lambda **k: {"historial_aporta": [0, 0], **k}
    r = escribir([sal("n", fuentes=[{"id": "a"}])], estado={"fuentes": {"a": f(), "b": f(), "guardada": f(), "caida": f()}}, men_fuente={"a": {"emparejadas": 2}},
                 lecturas=[lectura("a"), lectura("b"), lectura("guardada", "10 (lectura guardada)"), lectura("caida", estado="caida"), lectura("desconocida")]).estado["fuentes"]
    assert r["a"] == {"historial_aporta": [0, 0, 3], "aviso_aportacion": None, "aporta": {"discos": 1, "unicos": 1, "resenas": 0, "menciones": 2}}
    assert r["b"]["historial_aporta"] == [0, 0, 0] and r["b"]["aviso_aportacion"].startswith("3 cargas seguidas") and r["b"]["aporta"] == {"discos": 0, "unicos": 0, "resenas": 0, "menciones": 0}
    assert r["guardada"]["historial_aporta"] == r["caida"]["historial_aporta"] == [0, 0] and "aviso_aportacion" not in r["caida"] and "desconocida" not in r


def test_una_semana_que_se_queda_corta_deja_su_aviso(escribir, capsys):
    """N9.679: el aviso va con el de «da menos que otras veces», que es el que lee la validación; una lectura guardada no se compara."""
    antes = {f"d{i}": sal(f"d{i}", fuentes=[{"id": x, "salida": "2026-08-21"} for x in ("a", "guardada")]) for i in range(12)}
    r = escribir([], previos=antes, estado={"fuentes": {"a": {"aviso_caida": "pocos"}, "guardada": {}}},
                 lecturas=[({"id": "a"}, ResultadoFuente("a")), ({"id": "guardada"}, ResultadoFuente("guardada", "ok", "(lectura guardada)"))]).estado["fuentes"]
    assert r["a"]["aviso_caida"] == "pocos · semanas con muchos menos discos que antes: 2026-08-17 (0 de 12)" and "aviso_caida" not in r["guardada"]
    assert "!! a: semanas con muchos menos" in capsys.readouterr().out


def test_si_muchas_fuentes_no_responden_la_carga_acaba_bien_y_deja_el_aviso(escribir):
    caidas = lambda n: [({"id": f"f{9 - i}"}, ResultadoFuente(f"f{9 - i}", "caida")) for i in range(n)] + [({"id": "bien"}, ResultadoFuente("bien"))]
    assert "aviso_fuentes_caidas" not in escribir([], lecturas=caidas(2)).estado
    assert escribir([], lecturas=caidas(3)).estado["aviso_fuentes_caidas"] == ["f7", "f8", "f9"]


# ------------------------------------------------------------------ enriquecer: emparejar con MusicBrainz y Bandcamp
class MBFalso:
    """MusicBrainz de mentira: `fichas` por título o por identificador, `artistas` por id. Apunta cada llamada."""
    fichas, artistas, creado, bloqueado = {}, {}, None, None
    consultas = desde_cache = desde_local = 0
    llamadas_reales, seg_en_get = 2, 3.0

    def __init__(self, *a):
        type(self).creado, self.args, self.llamadas, self.guardados = self, a, [], 0

    def por_gid(self, gid, completar):
        self.llamadas.append(("gid", gid, completar))
        return self.fichas.get(gid)

    def buscar(self, artista, titulo, inter, completar):
        self.llamadas.append(("buscar", artista, titulo, inter, completar))
        return self.fichas.get(titulo)

    def artista(self, a):
        self.llamadas.append(("artista", a))
        return self.artistas.get(a, {})

    def completar(self, m):
        self.llamadas.append(("completar", m["rg"]))

    def guardar(self):
        self.guardados += 1


class BCFalso:
    creado, bloqueado, abiertas, maximo = None, None, 0, 10

    def __init__(self, *a):
        type(self).creado, self.args, self.pedidas, self.guardados = self, a, [], 0

    def disco(self, *a):
        self.pedidas.append(a)

    def guardar(self):
        self.guardados += 1


@pytest.fixture
def enriquecer(monkeypatch, tmp_path):
    from scraper import punto_control
    (tmp_path / "mapeo.csv").write_text("etiqueta,subgenero,origen,nota,veces,ejemplo\nscreamo tejano,honky-tonk,llm,,1,\nrara,pendiente,llm,,1,\nfea,ninguno,llm,,1,\n", encoding="utf-8")
    monkeypatch.setattr(recoger, "ruta", lambda r: str(tmp_path / r))
    monkeypatch.setattr(recoger, "MusicBrainz", MBFalso)
    monkeypatch.setattr(recoger, "Bandcamp", BCFalso)
    monkeypatch.setattr(recoger, "cargar_yaml", lambda r: {"familias": {"country": {"nombre": "Country", "genericas": ["country"], "grupos": {
        "g": {"honky-tonk": {"nombre": "Honky Tonk", "alias": ["honky tonk"]}, "red-dirt": {"nombre": "Red Dirt", "alias": ["texas red dirt sound", "r and b"]}}}}}})
    vaciadores = []
    monkeypatch.setattr(punto_control, "registrar", vaciadores.append)
    monkeypatch.setattr(MBFalso, "creado", None)
    monkeypatch.setattr(BCFalso, "creado", None)

    def f(*discos, fichas=None, artistas=None, args=(), rec=None, reg=None, enr=None, fuentes=None):
        monkeypatch.setattr(MBFalso, "fichas", fichas or {})
        monkeypatch.setattr(MBFalso, "artistas", artistas or {})
        c = contexto(discos=list(discos), args=list(args), nav="nav", rec=rec, fuentes=fuentes, reglas={"descripcion_ajena": r"(?i)techno|rap", "alias_ambiguos": ["r&b"], "etiquetas_no_genero": ["Seen Live"], "mbid_sin_artista": ["va"], **(reg or {})})
        c.config = {"rutas": {"cache_musicbrainz": "mb.json", "cache_bandcamp": "bc.json", "taxonomia": "t", "mapeo_etiquetas": "mapeo.csv"}, "peticiones": {}, "reglas": c.reglas,
                    "enriquecimiento": {"musicbrainz": True, **(enr or {})}}
        recoger.fase_enriquecer(c)
        c.vaciadores = vaciadores
        return c
    return f


def cand(titulo="Long Gone", fuente="lis", **k):
    return {"clave": f"a|{titulo}", "items": [it(titulo, fuente=fuente, **k)]}


def test_emparejar_por_nombre_y_por_identificador(enriquecer):
    uno, dos, tres = cand("Uno"), cand("Dos", mbid="g2"), cand("Tres", mbid="g3")
    c = enriquecer(uno, dos, tres, fichas={"Uno": {"rg": "g1", "artistas_id": ["a1", "va", "a2", "a3"]}, "g2": {"rg": "g2"}}, artistas={"a1": {"n": 1}, "a2": {"n": 2}})
    assert uno["mb"]["rg"] == "g1" and uno["mb_artistas"] == [{"n": 1}, {"n": 2}]                  # los dos primeros; «Various Artists» no dice nada del disco
    assert dos["mb"] == {"rg": "g2"} and dos["mb_artistas"] == [] and tres["mb"] is None and tres["mb_artistas"] == []
    assert c.mb.llamadas[:3] == [("gid", "g2", True), ("gid", "g3", True), ("buscar", "Ruby Hollow", "Tres", False, True)]          # si el identificador falla, por nombre
    assert ("buscar", "Ruby Hollow", "Dos", False, True) not in c.mb.llamadas and c.mb.creditos_pendientes == 300 and c.mb.guardados == 1
    assert c.vaciadores == [c.mb.guardar] and (c.bc, c.hilos) == (None, 1) and 0 <= c.seg_mb < 5
    solo = enriquecer(uno, fichas={"Uno": {"artistas_id": ["a1", "a2"]}}, rec={"artistas_mb_por_disco": 1, "creditos_por_ejecucion": 7})
    assert solo.mb.creditos_pendientes == 7 and [x for x in solo.mb.llamadas if x[0] == "artista"] == [("artista", "a1")]


def test_con_que_ajustes_se_abren_musicbrainz_y_bandcamp(enriquecer, tmp_path):
    enriquecer(enr={"bandcamp": {"activo": True}})
    assert MBFalso.creado.args == ("nav", str(tmp_path / "mb.json"), 0.86, 10, 0, 1, None, 0, True, None, None) and BCFalso.creado.args == ("nav", str(tmp_path / "bc.json"), 500, 0.86, 30)
    rec = {"dias_reintento_musicbrainz": 1, "dispersion_reintento_musicbrainz": 2, "factor_reintento_musicbrainz_max": 3, "max_llamadas_musicbrainz": 4, "escalonar_no_encontrado_tras_volcado": False}
    c = enriquecer(enr={"bandcamp": {"activo": True, "max_paginas_por_ejecucion": 5, "reintento_error_dias": 6}}, rec=rec, reg={"similitud_minima": 0.9})
    assert MBFalso.creado.args[2:] == (0.9, 1, 2, 3, None, 4, False, None, None) and BCFalso.creado.args[2:] == (5, 0.9, 6) and c.vaciadores[-2:] == [c.mb.guardar, c.bc.guardar]
    apagado = enriquecer(cand(), enr={"musicbrainz": False, "bandcamp": {"activo": False}})
    assert (apagado.mb, apagado.bc) == (None, None) and apagado.discos[0]["mb"] is None and apagado.discos[0]["mb_artistas"] == []
    sin = enriquecer(cand(), args=["--sin-mb", "--sin-bandcamp"], enr={"bandcamp": {"activo": True}})
    assert (sin.mb, sin.bc) == (None, None)


def test_un_disco_de_una_fuente_mixta_tiene_que_ser_de_nuestros_generos(enriquecer):
    f = lambda extra=None, genero=None, fuente="mix", **k: (lambda d: (enriquecer(d, **k), d.get("ajeno"))[1])(cand("Uno", fuente, extra=extra, genero=genero))
    ajeno = "según la descripción de la fuente"
    assert f("Big techno beats") == ajeno and f(genero="Techno") == ajeno and f("Big beats") is None and f("Big techno beats", fuente="lis") is None
    assert f("Big techno beats", reg={"descripcion_ajena": None}) is None
    # si además nombra uno de los nuestros, se queda: alias, genérica, palabra suelta, varias palabras dentro del texto o etiqueta ya mapeada
    assert [f("Techno rap", genero=g) for g in ("Honky Tonk", "Country", "modern country thing", "real texas red dirt sound here", "Screamo tejano")] == [None] * 5
    assert [f("Techno rap", genero=g) for g in ("rara", "fea", "R&B", "polka")] == [ajeno] * 4


def test_musicbrainz_descarta_otros_generos_solo_si_hay_etiquetas_de_genero(enriquecer):
    def f(*etiquetas, generos=()):
        d = cand("Uno", "mix")
        c = enriquecer(d, fichas={"Uno": {"rg": "g1", "artistas_id": ["a1"]}}, artistas={"a1": {"generos": list(generos), "etiquetas": list(etiquetas)}})
        assert c.mb.llamadas[0] == ("buscar", "Ruby Hollow", "Uno", False, False)                    # aún no se piden todos sus datos…
        return d.get("ajeno"), ("completar", "g1") in c.mb.llamadas
    assert f("house", "trance", "ebm", generos=["techno"]) == ("según MusicBrainz: techno, house, trance", False)
    assert f("house", "honky tonk") == (None, True) and f("seen live") == (None, True) and f() == (None, True)          # …hasta saber que se queda


def test_bandcamp_se_lee_por_adelantado_mientras_haya_tope(enriquecer, monkeypatch):
    fichas = {"Uno": {"rg": "g", "enlaces": {"bandcamp": "https://r.bandcamp.com/album/uno"}}, "Dos": {"rg": "h"}}
    pedidas = lambda **k: enriquecer(cand("Uno"), cand("Dos"), cand("Tres"), fichas=fichas, enr={"bandcamp": {"activo": True, **k}}).bc.pedidas
    assert pedidas() == [("Uno", "https://r.bandcamp.com/album/uno", None)] and pedidas(en_paralelo=False) == []
    monkeypatch.setattr(BCFalso, "abiertas", 10)
    assert pedidas() == []
    monkeypatch.setattr(BCFalso, "abiertas", 9)
    assert len(pedidas()) == 1
    monkeypatch.setattr(BCFalso, "bloqueado", "429")
    assert pedidas() == []


def test_cuantos_hilos_y_por_donde_va_el_emparejado(enriquecer, monkeypatch):
    from scraper import punto_control
    hilos, avance, real = [], [], recoger.ThreadPoolExecutor
    monkeypatch.setattr(recoger, "ThreadPoolExecutor", lambda max_workers: hilos.append(max_workers) or real(1))
    monkeypatch.setattr(punto_control, "volcar_unidades", lambda *a, **k: avance.append((*a, k["forzar"])))
    enriquecer(cand("Uno"), cand("Dos"), enr={"bandcamp": {"activo": True}})
    assert sorted(hilos) == [1, 1] and avance == [(1, 2, "discos_mb", False), (2, 2, "discos_mb", True)]


def test_unos_pocos_discos_raros_no_paran_la_carga_pero_muchos_si(enriquecer, monkeypatch, capsys):
    monkeypatch.setattr(MBFalso, "buscar", lambda self, artista, titulo, *a, **k: (_ for _ in ()).throw(KeyError(titulo)) if titulo.startswith("mal") else {"rg": titulo})
    malos, buenos = [cand(f"mal{i}") for i in range(21)], [cand(f"b{i}") for i in range(79)]
    c = enriquecer(*malos[:20], *buenos)
    assert malos[0]["mb"] is None and malos[0]["mb_artistas"] == [] and buenos[-1]["mb"] == {"rg": "b78"} and c.mb.guardados == 1
    assert "::warning title=Discos sin emparejar por un error::20 de 99: a|mal0: KeyError: 'mal0' · a|mal1: KeyError: 'mal1' · " in capsys.readouterr().out
    with pytest.raises(KeyError):                                          # 21 de 100: es un error nuestro
        enriquecer(*malos, *buenos)
    enriquecer(*malos, *buenos, rec={"max_discos_con_fallo": 0.21})       # el 21 % aún vale si así se configura


def test_intercambiable_y_limite_de_la_prueba_rapida(enriquecer):
    ds = [cand("0"), cand("1", "ic"), cand("2")]
    c = enriquecer(*ds, rec={"max_discos_musicbrainz": 2}, fuentes=[{"id": "ic", "nombre": "IC", "rol": "listado", "familia": "country", "intercambiable": True}])
    assert [x[2:4] for x in c.mb.llamadas] == [("0", False), ("1", True)]          # con artista y título intercambiables se prueba también del revés
    assert ds[2]["mb"] is None and ds[2]["mb_artistas"] == []                       # el resto sigue sin MusicBrainz, no se descarta


def test_guardar_y_avisar_mientras_empareja(enriquecer, capsys, monkeypatch):
    monkeypatch.setattr(recoger, "alarma_repetidas", lambda mb, **k: f"aviso {k}")
    c = enriquecer(*[cand(str(i)) for i in range(5)], rec={"log_cada_discos": 2, "guardar_mb_cada_seg": 0, "alarma_repetidas": {"pct": 5}})
    salida = capsys.readouterr().out
    assert "MusicBrainz 2/5 · consultas 0 (red 2, caché 0, volcado 0, copia completa 0, ya guardados 0) · 1.5 s por llamada, contando la cola de 1 hilos · Bandcamp 0 páginas" in salida and "MusicBrainz 4/5" in salida
    assert salida.count("::warning title=Carga pidiendo lo que ya tiene::aviso {'pct': 5}") == 1 and "MusicBrainz 3/5" not in salida
    assert c.mb.guardados == 3                                          # al 2, al 4 y al acabar
    assert enriquecer(*[cand(str(i)) for i in range(5)], rec={"log_cada_discos": 2}).mb.guardados == 1          # cada 2 minutos, no cada vez
    enriquecer(*[cand(str(i)) for i in range(2)], args=["--sin-mb"], rec={"log_cada_discos": 2})
    assert "MusicBrainz 2/2 · consultas 0\n" in capsys.readouterr().out


# ------------------------------------------------------------------ preparar, índice local y arranque
@pytest.fixture
def preparar(monkeypatch):
    class Hoy(dt.date):
        @classmethod
        def today(cls):
            return HOY
    monkeypatch.setattr(recoger.dt, "date", Hoy)
    monkeypatch.setattr(datos_io, "preparar", lambda c, fase: None)
    monkeypatch.setattr(recoger, "Navegador", lambda c, r: ("nav", r))
    monkeypatch.setattr(recoger, "cargar_fuentes", lambda c: [{"id": "a"}, {"id": "b"}, {"id": "c"}])

    def f(*args, hay=True, ventana=None, rec=None, reg=None):
        monkeypatch.setattr(sys, "argv", ["recoger", *args])
        monkeypatch.setattr(datos_io, "existe", lambda c, t: hay and t == "candidato")
        monkeypatch.setattr(recoger, "cargar_config", lambda: {"ventana": {"meses_atras": 5, "meses_adelante": 6, **(ventana or {})}, "recogida": rec, "reglas": {
            "ep": "ep", "reedicion": "reed", "titulo_homonimo": "homo", "pistas_en_texto": "pistas", **(reg or {})}})
        c = SimpleNamespace()
        recoger.fase_preparar(c)
        return c
    return f


def test_la_ventana_sale_de_los_meses_y_de_los_anos_completos(preparar):
    c = preparar()
    assert (c.desde, c.hasta, c.ventana_desde, c.lectura_desde, c.margen.days, c.hoy) == (D(2026, 7, 23), D(2027, 6, 23), D(2026, 7, 23), D(2026, 7, 9), 14, HOY)
    assert (c.incremental, c.fusionar, c.solo, [f["id"] for f in c.fuentes], set(c.por_id)) == (False, False, None, ["a", "b", "c"], {"a", "b", "c"})
    assert preparar(ventana={"anios_completos": [2026, "2025"]}).desde == D(2025, 1, 1) and preparar(ventana={"anios_completos": [2027]}).desde == D(2026, 7, 23)
    assert preparar(reg={"margen_dias": 3}).lectura_desde == D(2026, 7, 20)


def test_los_argumentos_cambian_que_se_lee_y_no_que_se_conserva(preparar, capsys):
    c = preparar("--incremental", rec={"dias_relectura_incremental": 10})
    assert (c.incremental, c.fusionar, c.lectura_desde, c.desde) == (True, True, D(2026, 12, 13), D(2026, 7, 23)) and c.huella_ventana == ["incremental", 10]
    assert "Modo de lectura: incremental (pedido: incremental; candidatos previos: sí); se lee desde 2026-12-13" in capsys.readouterr().out
    assert preparar("--incremental").lectura_desde == D(2026, 12, 2)                              # 21 días si no se dice otra cosa
    c = preparar("--incremental", hay=False, rec={"incremental_exige_candidatos": False})
    assert (c.incremental, c.fusionar) == (False, False) and "completa (pedido: incremental; candidatos previos: no)" in capsys.readouterr().out
    assert preparar("--fusionar").fusionar and not preparar("--fusionar", hay=False).fusionar and not preparar("--fusionar").incremental
    c = preparar("--solo=a,c", "--fechas=2026-11-01:2026-11-30")
    assert [f["id"] for f in c.fuentes] == c.solo == ["a", "c"] and set(c.por_id) == {"a", "c"}
    assert (c.desde, c.hasta, c.lectura_desde, c.ventana_desde) == (D(2026, 11, 1), D(2027, 6, 23), D(2026, 10, 18), D(2026, 7, 23))
    assert preparar("--fechas=2024-02-01:2028-01-01").ventana_desde == D(2024, 2, 1) and preparar("--fechas=2024-02-01:2028-01-01").hasta == D(2028, 1, 1)


def test_las_reglas_opcionales_tienen_su_valor_por_defecto(preparar):
    c = preparar()
    assert [getattr(c, "rx_" + n).pattern for n in ("ep", "ep_desc", "reed", "reed_desc", "homo", "pistas")] == ["ep", "ep", "reed", "reed", "homo", "pistas"]
    assert (c.rx_no_disco, c.rx_generico, c.rx_resto, c.corta, c.nav) == (None, None, None, 30, ("nav", recoger.RAIZ))
    c = preparar(reg={"ep_en_descripcion": "e2", "reedicion_en_descripcion": "r2", "no_es_disco": "n", "artista_generico": "g", "artista_resto_titular": "t", "largo_nota_corta": "9"})
    assert [getattr(c, "rx_" + n).pattern for n in ("ep_desc", "reed_desc", "no_disco", "generico", "resto")] == ["e2", "r2", "n", "g", "t"] and c.corta == 9


def test_sin_el_indice_de_musicbrainz_se_avisa_y_se_sigue_por_la_api(monkeypatch, tmp_path, capsys):
    from scraper import volcado_mb
    monkeypatch.setattr(recoger, "ruta", lambda r: str(tmp_path / r))
    cfg = {"enriquecimiento": {"musicbrainz_indice": "ind.json"}}
    assert recoger._indice_local({}) is None and capsys.readouterr().out == ""
    assert recoger._indice_local(cfg) is None and "::warning title=Falta el índice de MusicBrainz::No está ind.json" in capsys.readouterr().out
    (tmp_path / "ind.json").write_text("roto", encoding="utf-8")
    monkeypatch.setattr(volcado_mb.Indice, "cargar", lambda p: ["x", "y"] if p == str(tmp_path / "ind.json") else None)
    assert recoger._indice_local(cfg) == ["x", "y"] and "2 release-groups" in capsys.readouterr().out
    monkeypatch.setattr(volcado_mb.Indice, "cargar", lambda p: int("mal"))
    assert recoger._indice_local(cfg) is None and "(índice local no usable: ValueError" in capsys.readouterr().out


def test_lo_guardado_antes_se_carga_por_identificador(monkeypatch):
    monkeypatch.setattr(datos_io, "existe", lambda c, t: t == "disco")
    monkeypatch.setattr(datos_io, "leer", lambda c, t: [{"id": "a", "t": t}, {"id": "b"}])
    assert recoger._cargar_previos({}, "disco") == {"a": {"id": "a", "t": "disco"}, "b": {"id": "b"}} and recoger._cargar_previos({}, "candidato") == {}


def test_robots_de_una_fuente():
    nav = SimpleNamespace(robots_info={"a.example": {"estado": 200}, "wwwb.example": {"estado": 404}})
    assert recoger.robots_de(nav, "https://www.a.example/x") == {"estado": 200} == recoger.robots_de(nav, "https://a.example") and recoger.robots_de(nav, "https://wwwb.example") == {"estado": 404}
    assert recoger.robots_de(nav, None) is None and recoger.robots_de(nav, "https://otra.example") is None and recoger.robots_de(object(), "https://a.example") is None
    assert recoger.robots_de(nav, "https://a.example") is not nav.robots_info["a.example"]


def test_las_fases_van_en_orden_y_el_codigo_es_el_de_la_ultima(monkeypatch):
    orden, nombres = [], ("preparar", "leer", "agrupar", "enriquecer", "reglas", "menciones", "escribir")
    for n in nombres:
        monkeypatch.setattr(recoger, "fase_" + n, lambda c, n=n: orden.append((n, id(c))) or 7)
    assert recoger.main() == 7 and [n for n, _ in orden] == list(nombres) and len({i for _, i in orden}) == 1


def test_un_disco_que_ya_esta_se_juzga_con_todo_lo_que_se_sabe(monkeypatch):
    """N9.654: el 24-dic, 106 discos publicados salían a la vez como rechazados porque la carga corta solo miraba lo leído ese día."""
    revista, radar = [{"id": "klof"}], [{"id": "radar_listenbrainz"}]
    guardado = lambda t, **k: {"id": reglas_disco._slug(f"ruby hollow|{t.lower()}"), "artista": "Ruby Hollow", "titulo": t, "fecha": "2026-10-02", "fecha_exacta": True,
                               "fecha_origen": "musicbrainz", "fuentes": revista, "resenas": [], **k}
    previos = {g["id"]: g for g in (guardado("Con Fecha"), guardado("De Revista"), guardado("Recopila", fuentes=radar), guardado("Recopila Bien"),
                                    guardado("Corto"), guardado("Largo", pistas=11), guardado("Otro Genero"))}
    d = lambda t, **k: disco(titulo=t, artista="ruby hollow", **k) | {"clave": f"ruby hollow|{t.lower()}"}
    comp = {"primera_fecha": "2026-10-02", "tipo": "Album", "tipos_secundarios": ["Compilation"]}
    lote = lambda: [d("Con Fecha", fuente=None), d("Otro Genero", ajeno="según MusicBrainz: jazz"), d("Recopila", mb=dict(comp)), d("Recopila Bien", mb=dict(comp)),
                    d("Corto", pistas=4), d("Largo", mb={"tipo": "EP"}, pistas=11), d("Nuevo", fuente=None)]
    c = reglas(lote(), {"pistas_max_ep": 6}, monkeypatch, {"candidato": previos}, fusionar=True)
    assert {s["titulo"]: s["fecha"] for s in c.salida} == {"Con Fecha": "2026-10-02", "Otro Genero": "2026-11-06"}      # sin fecha hoy: la que ya se sabía
    assert sorted(x["titulo"] for x in c.descartados) == ["Corto", "Nuevo", "Recopila"]             # los que se quedan no salen como rechazados
    assert c.fuera == {reglas_disco._slug("ruby hollow|corto"), reglas_disco._slug("ruby hollow|recopila")}
    ids = {x["id"] for x in reglas_disco._fusionar(c.salida, previos, D(2026, 1, 1), HOY, fuera=c.fuera)}
    assert ids == set(previos) - c.fuera
    c = reglas(lote(), {"pistas_max_ep": 6}, monkeypatch, {"candidato": previos})                     # una carga desde cero sí decide sola
    assert len(c.descartados) == 7 and not c.fuera and not c.salida


@pytest.mark.parametrize("motivo, previo, sale", [
    ("EP según MusicBrainz", {"tipo_verificado": True, "pistas": 5}, True), ("EP según MusicBrainz", {"resenas": [1, 2], "pistas": 5}, False),
    ("EP (según la fuente)", {"tipo_verificado": True, "pistas": 5}, False), ("EP (según la fuente)", {}, True), ("probable EP (5 pistas)", {"pistas": 12}, False),
    ("idioma fra", {}, False), ("no es nuevo: MusicBrainz lo fecha el 2001", {}, False)])
def test_que_hace_salir_a_un_disco_que_ya_estaba(motivo, previo, sale):
    assert reglas_disco.sale_del_catalogo(motivo, previo) is sale


def test_un_disco_de_una_lista_de_lo_mejor_entra_en_otro_idioma_y_si_es_una_mixtape(monkeypatch):
    """N9.665 (mensaje 631); el resto del catálogo sigue solo en inglés y sin mixtapes."""
    rec = {"listas_de_cualquier_idioma": True, "listas_tipos_admitidos": ["Demo"]}
    def motivo(mb=None, rec=rec, previos=None, **k):
        d = disco({"primera_fecha": "2026-10-02", "tipo": "Album", **(mb or {})}, **k)
        c = reglas([d], {"max_no_latino": 0.3}, monkeypatch, previos, rec=rec, fusionar=bool(previos))
        return c.descartados[0]["motivo"] if c.descartados else None
    fra, demo, ruso = {"idioma": "fra"}, {"tipos_secundarios": ["Demo"]}, {"artista": "Кино", "titulo": "Звезда"}
    assert motivo(fra) == "idioma fra" and motivo(demo) == "tipo excluido: Demo" and motivo(**ruso).startswith("alfabeto no latino")
    assert motivo(fra, elegido=True, anio_lista=2026) is motivo(demo, elegido=True, anio_lista=2026) is motivo(elegido=True, anio_lista=2026, **ruso) is None
    assert motivo({"tipos_secundarios": ["Compilation", "Demo"]}, elegido=True, anio_lista=2026) == "tipo excluido: Compilation"
    assert motivo({"tipo": "EP"}, elegido=True, anio_lista=2026) == "EP según MusicBrainz" and motivo(fra, rec={}, elegido=True, anio_lista=2026) == "idioma fra"
    ya = {"candidato": {"ruby-hollow-long-gone": {"id": "ruby-hollow-long-gone", "artista": "Ruby Hollow", "titulo": "Long Gone", "fecha": "2026-10-02", "fuentes": [{"id": "l", "rol": "lista_anual"}]}}}
    assert motivo(fra, previos=ya) is None                                             # hoy solo lo trae un radar, pero ya había entrado por la lista
