"""N9.626: los pasos por los que pasa cada disco en `enriquecer`: a quién se pregunta, en qué orden, qué se guarda y qué no se pisa. Sin red."""
import json
from collections import Counter
from types import SimpleNamespace

import pytest

from scraper import enriquecer as E

DZ = {"id": 5, "url": "https://deezer.example/5", "portada": "dz.jpg", "pistas": 11}


class ExtrasFalso:
    """Los servicios de fuera, de mentira: `dice` es lo que contesta cada uno; `llamadas`, lo que se le pregunta."""
    def __init__(self, nav, cfg, ruta):
        self.args, self.dice, self.llamadas, self.cache, self.consultas, self.consultas_omitidas, self.guardados, self.bloqueos = (nav, cfg, ruta), {}, [], {"c": 1}, Counter(), Counter(), 0, {"h": "403"}

    def _di(self, quien, *a, defecto=None):
        self.llamadas.append((quien, *a))
        return self.dice.get(quien, defecto)

    def deezer_exacto(self, *a): return self._di("deezer_exacto", *a)
    def deezer(self, *a): return self._di("deezer", *a)
    def deezer_fuera(self, *a): return self.dice.get("deezer_fuera")
    def con_su_foto(self, ficha): return {**ficha, **self.dice.get("foto", {})}
    def deezer_disco(self, *a): return self._di("deezer_disco", *a, defecto={})
    def wikidata(self, *a): return self._di("wikidata", *a, defecto=[])
    def discogs(self, *a): return self._di("discogs", *a, defecto=[])
    def theaudiodb(self, *a): return self._di("theaudiodb", *a, defecto=[])
    def tidal_vivo(self, *a): return self._di("tidal", *a, defecto=True)
    def precargar_wikidata(self, lista): self.llamadas.append(("precargar", list(lista)))
    def tadb_fecha(self, artista): return self.dice.get("fechas", {}).get(artista, "")
    def avisos(self): return ["a1"]
    def guardar(self): self.guardados += 1
    def guardar_a_ratos(self): self.llamadas.append(("a_ratos",))


class BandcampFalso:
    def __init__(self, *a, **k):
        self.args, self.guardados = (*a, k), 0

    def guardar(self):
        self.guardados += 1


MB = {"rg:a|uno": {"rg": "g1", "artista": "Ruby Hollow", "artistas_id": ["a1"]}, "rg:otro": {"rg": "g2", "artista": "The Twins", "artistas_id": ["a2"]}, "rg:nada": {}, "art:a1": {
    "enlaces": {"wikidata": "Q1", "discogs": "dg-artista"}}, "art:a9": {"enlaces": {"wikidata": "Q9"}}, "art:a0": None}


@pytest.fixture
def crear(monkeypatch):
    """Un Enriquecedor con servicios de mentira. Un disco tiene género si lleva la etiqueta «honky-tonk»."""
    monkeypatch.setattr(E, "ruta", lambda r: "/r/" + r)
    monkeypatch.setattr(E, "cargar_yaml", lambda r: {"taxo.yaml": {"familias": {"country": {"grupos": {"g": {"honky-tonk": {}}}}}},
                                                     "fuentes.yaml": {"fuentes": [{"id": "rev", "rol": "resena"}, {"id": "x"}, {"rol": "sin id"}]}}[r])
    monkeypatch.setattr(E, "cargar_mapeo", lambda p: {"mapeo": p})
    monkeypatch.setattr(E, "Navegador", lambda c, r: ("nav", r))
    monkeypatch.setattr(E, "Extras", ExtrasFalso)
    monkeypatch.setattr(E, "Bandcamp", BandcampFalso)
    monkeypatch.setattr(E.cache_almacen, "musicbrainz", lambda c: MB)
    monkeypatch.setattr(E, "aplicar_intervalo_con_clave", lambda nav, cfg: None)
    vaciadores = []
    monkeypatch.setattr(E, "registrar", vaciadores.append)
    monkeypatch.setattr(E, "clasificar_disco", lambda d, tax, mapeo: {"subgeneros": [s for s in [*d.get("etiquetas_originales", []), *(x["etiqueta"] for x in d.get("etiquetas_extra") or [])] if s in tax.sub]})

    def f(bandcamp=None, agregadores=None, dice=None, **cfg):
        en = E.Enriquecedor({"rutas": {"taxonomia": "taxo.yaml", "mapeo_etiquetas": "m.csv", "cache_etiquetas_extra": "e.json", "fuentes": "fuentes.yaml", "cache_bandcamp": "bc.json"},
                             "enriquecimiento": {"etiquetas_extra": cfg, "resenas_agregadores": agregadores, "bandcamp": bandcamp}, "peticiones": {}})
        en.ex.dice = dice or {}
        en.vaciadores = vaciadores
        return en
    return f


def disco(**k):
    return {"artista": "Ruby Hollow", "titulo": "Long Gone", "fecha": "2026-11-06", **k}


def test_con_que_se_prepara(crear):
    en = crear(wikidata={"activo": True}, bandcamp={"activo": True, "max_paginas_por_ejecucion": "9", "reintento_error_dias": "4"}, agregadores=[{"id": "agr", "url": "agr[.]example"}])
    assert en.ex.args == (("nav", E.RAIZ), {"wikidata": {"activo": True}}, "/r/e.json") and en.mapeo == {"mapeo": "/r/m.csv"}
    assert en.bc.args == (("nav", E.RAIZ), "/r/bc.json", 9, {"reintento_error_dias": 4}) and en.vaciadores == [en.ex.guardar, en.bc.guardar]
    assert en.artistas_de == {"g1": ["a1"], "g2": ["a2"]} and en.por_nombre == {"ruby hollow": ["a1"], "twins": ["a2"]} and en.roles == {"rev": "resena", "x": None}
    assert [(a["id"], rx.pattern) for a, rx in en.agregadores] == [("agr", "agr[.]example")] and not en.usar_deezer
    en.guardar()
    assert (en.ex.guardados, en.bc.guardados) == (1, 1)
    sin = crear(deezer={"activo": True})
    assert sin.bc is None and sin.usar_deezer and sin.agregadores == [] and crear(bandcamp={"activo": True}).bc.args[2:] == (500, {"reintento_error_dias": 30})
    sin.guardar()
    assert sin.ex.guardados == 1


def test_el_artista_se_reconoce_por_otros_discos_suyos(crear):
    d, con, otro = disco(artista="ruby hollow"), disco(mbid_artistas=["propio"]), disco(artista="Nadie")
    for x in (d, con, otro):
        crear().procesar(x)
    assert d["mbid_artistas"] == ["a1"] and con["mbid_artistas"] == ["propio"] and "mbid_artistas" not in otro
    d["mbid_artistas"].append("x")
    assert crear().por_nombre["ruby hollow"] == ["a1"]                                   # es una copia: no ensucia lo guardado


def test_se_quita_el_enlace_de_bandcamp_de_una_pagina_que_ya_no_existe(crear, monkeypatch):
    monkeypatch.setattr(E, "portada_de_bandcamp", lambda *a: None)
    en, preguntadas = crear(bandcamp={"activo": True}), []
    en.bc.vive = lambda titulo, url: preguntadas.append((titulo, url)) or "viva" in url
    muerta, viva, artista = (disco(enlaces={"bandcamp": u, "tidal": "t"}) for u in ("https://r.bandcamp.com/album/m", "https://r.bandcamp.com/album/viva", "https://r.bandcamp.com"))
    for d in (muerta, viva, artista, disco()):
        en.procesar(d)
    assert [list(d["enlaces"]) for d in (muerta, viva, artista)] == [["tidal"], ["bandcamp", "tidal"], ["bandcamp", "tidal"]]
    assert preguntadas == [("Long Gone", "https://r.bandcamp.com/album/m"), ("Long Gone", "https://r.bandcamp.com/album/viva")]          # la página del artista no es la de un disco


def test_solo_se_piden_etiquetas_a_los_discos_sin_genero(crear):
    w = dict(wikidata={"activo": True}, dice={"wikidata": ["honky-tonk"]})
    con = disco(etiquetas_originales=["honky-tonk"])
    en = crear(**w)
    assert en.procesar(con) == (0, 0) and en.ex.llamadas == [] and "etiquetas_extra" not in con
    d = disco()
    assert crear(**w).procesar(d) == (1, 1) and d["etiquetas_extra"] == [{"etiqueta": "honky-tonk", "origen": "wikidata"}]
    assert crear(wikidata={"activo": True}, dice={"wikidata": ["polka"]}).procesar(disco()) == (1, 0) and crear().procesar(disco()) == (1, 0)
    assert crear(todos=True, **w).procesar(disco(etiquetas_originales=["honky-tonk"])) == (1, 1)


def test_a_quien_se_piden_las_etiquetas_y_en_que_orden(crear):
    d = disco(enlaces={"discogs": "dg-disco", "tidal": "t1"}, deezer={"id": 5}, etiquetas_extra=[{"etiqueta": "Vieja", "origen": "wikidata"}, {"etiqueta": "folk", "origen": "discogs"}])
    en = crear(wikidata={"activo": True}, discogs={"activo": True}, theaudiodb={"activo": True},
               dice={"wikidata": ["w1"], "discogs": ["Folk", "d1"], "tidal": False, "deezer_disco": {"generos": ["z1"]}, "theaudiodb": ["t1"]})
    d["mbid_artistas"] = ["a1", "a9"]
    par = lambda lista: [(e["etiqueta"], e["origen"]) for e in lista]
    assert par(en.etiquetas(d)) == [("Vieja", "wikidata"), ("folk", "discogs"), ("w1", "wikidata"), ("d1", "discogs"), ("z1", "deezer"), ("t1", "theaudiodb")]
    assert en.ex.llamadas == [("wikidata", "Q1"), ("discogs", "dg-disco", "dg-artista", "Long Gone"), ("tidal", "t1"), ("deezer_disco", 5), ("theaudiodb", "Ruby Hollow", "a1")]
    assert d["enlaces"] == {"discogs": "dg-disco"}                                       # Tidal ya no lo tiene: se quita su enlace
    nada = crear(acumular_etiquetas=False, tidal={"comprobar": False}, deezer={"generos": False})
    d = disco(enlaces={"tidal": "t1"}, deezer={"id": 5}, etiquetas_extra=[{"etiqueta": "Vieja", "origen": "w"}])
    assert nada.etiquetas(d) == [] and nada.ex.llamadas == [] and d["enlaces"] == {"tidal": "t1"}
    vivo = crear()
    assert vivo.etiquetas(d) == [{"etiqueta": "Vieja", "origen": "w"}] and vivo.ex.llamadas == [("tidal", "t1"), ("deezer_disco", 5)] and d["enlaces"] == {"tidal": "t1"}


def test_el_artista_para_las_etiquetas_sale_del_disco_o_de_su_ficha_de_musicbrainz(crear):
    def f(**k):
        en = crear(wikidata={"activo": True}, discogs={"activo": True})
        en.etiquetas(disco(**k))
        return en.ex.llamadas
    assert f(mbid="g1") == [("wikidata", "Q1"), ("discogs", None, "dg-artista", "Long Gone")] and f(mbid="g1", mbid_artistas=["a9"])[0] == ("wikidata", "Q9")
    assert f() == f(mbid_artistas=["a0"]) == f(mbid_artistas=["desconocido"]) == [("discogs", None, None, "Long Gone")]


def test_theaudiodb_solo_si_lo_demas_no_resolvio(crear):
    def f(dice, cfg=None, **k):
        en, d = crear(wikidata={"activo": True}, theaudiodb={"activo": True, **(cfg or {})}, dice=dice), disco(mbid="g1", **k)
        en.etiquetas(d)
        return any(x[0] == "theaudiodb" for x in en.ex.llamadas), en.ex.consultas_omitidas["theaudiodb"]
    assert f({"wikidata": ["honky-tonk"]}) == (False, 1) and f({"wikidata": ["polka"]}) == (True, 0) and f({}) == (True, 0)
    assert f({"wikidata": ["honky-tonk"]}, {"solo_si_sin_resolver": False}) == (True, 0)
    assert f({}, etiquetas_originales=["honky-tonk"]) == (True, 0)                       # sin ninguna etiqueta extra se pregunta (modo «todos»)


def test_las_etiquetas_extra_se_acumulan_sin_repetir():
    a, b, c = {"etiqueta": "Folk", "origen": "w"}, {"etiqueta": "folk", "origen": "w"}, {"etiqueta": "folk", "origen": "d"}
    assert E.fusionar_etiquetas_extra([a], [b, c]) == [a, c] == E.fusionar_etiquetas_extra([a, c], [a, b, c]) and E.fusionar_etiquetas_extra(None, None) == []


def test_un_disco_que_falla_se_aparta_con_su_motivo():
    errores = []
    f = E.procesar_seguro(lambda d: (_ for _ in ()).throw(ValueError("x" * 300)) if d.get("mal") else (1, 1), errores)
    assert f({}) == (1, 1) and errores == [] and f({"mal": 1, "artista": "A", "titulo": "T"}) == (0, 0)
    assert errores == [{"disco": "A – T", "motivo": "ValueError: " + "x" * 188}]


# ------------------------------------------------------------------ agregadores, Deezer y portada
def test_el_agregador_se_lee_si_alguna_resena_o_fuente_enlaza_con_el(crear, monkeypatch):
    leidas, fundidas = [], []
    monkeypatch.setattr(E, "leer_agregador", lambda nav, url, ag: leidas.append((nav, url, ag["id"])) or ([{"medio": "Mojo"}] if "vale" in url else []))
    monkeypatch.setattr(E, "fusionar_resenas", lambda d, lista, ag: fundidas.append((lista, ag)))
    en = crear(agregadores=[{"id": "agr", "url": "agr[.]example"}, {"id": "no", "url": "otra[.]example"}])
    en.poner_agregadores(disco(resenas=[{"url": None}, {"url": "https://rev.example/1"}, {"url": "https://agr.example/vale"}], fuentes=[{"url": "https://agr.example/2"}]))
    en.poner_agregadores(disco(fuentes=[{}, {"url": "https://agr.example/vacia"}]))
    en.poner_agregadores(disco())
    assert leidas == [(en.nav, "https://agr.example/vale", "agr"), (en.nav, "https://agr.example/vacia", "agr")] and fundidas == [([{"medio": "Mojo"}], "agr")]


def test_deezer_completa_lo_que_falta_y_no_pisa_lo_que_hay(crear, monkeypatch):
    completados = []
    monkeypatch.setattr(E, "completar_con_deezer", lambda d, ex, cfg: completados.append(cfg))
    cfg = {"activo": True, "x": 1}
    en, d = crear(deezer=cfg, dice={"deezer_exacto": DZ}), disco(enlaces={"deezer": "exacto"})
    en.poner_de_deezer(d)
    assert en.ex.llamadas == [("deezer_exacto", "exacto", "Ruby Hollow", "Long Gone", None)] and completados == [cfg]
    assert (d["deezer"], d["portada"], d["pistas"], d["enlaces"]) == (DZ, "dz.jpg", 11, {"deezer": "exacto"}) and "canciones" not in d      # N9.672: las canciones no se guardan
    en, d = crear(deezer=cfg, dice={"deezer": DZ}), disco(portada="p.jpg", pistas=9, canciones=[{"t": "Una", "s": 60}])
    en.poner_de_deezer(d)
    assert en.ex.llamadas == [("deezer_exacto", None, "Ruby Hollow", "Long Gone", 9), ("deezer", "Ruby Hollow", "Long Gone", "2026-11-06", False, 9)]          # ya con portada y canciones enteras
    assert (d["portada"], d["pistas"], d["canciones"], d["enlaces"]) == ("p.jpg", 9, [{"t": "Una", "s": 60}], {"deezer": DZ["url"]})
    en = crear(deezer=cfg, dice={"deezer": {**DZ, "portada": None, "pistas": None}})
    en.poner_de_deezer(d := disco())
    assert "canciones" not in d and "portada" not in d and "pistas" not in d
    en.ex.dice["foto"] = {"portada": "nueva.jpg"}                                        # ya tiene la foto que le faltaba al disco anunciado
    en.poner_de_deezer(d)
    assert d["portada"] == "nueva.jpg"
    n = len(completados)
    crear(deezer=cfg).poner_de_deezer(d := disco())
    assert d == disco() and len(completados) == n                                        # Deezer no lo tiene: el disco se queda igual


def test_deezer_se_mira_en_todos_los_discos_si_esta_activo(crear):
    for activo in (True, False):
        en = crear(deezer={"activo": activo})
        en.procesar(disco(etiquetas_originales=["honky-tonk"]))
        assert bool(en.ex.llamadas) is activo


def test_la_portada_se_busca_en_la_resena_y_luego_en_bandcamp(crear, monkeypatch):
    pedidas, dice = [], {}
    monkeypatch.setattr(E, "portada_de_resena", lambda *a: pedidas.append(("resena", *a[1:])) or dice.get("resena"))
    monkeypatch.setattr(E, "portada_de_bandcamp", lambda *a: pedidas.append(("bandcamp", *a[1:])) or dice.get("bandcamp"))

    def f(cfg=None, bandcamp={"activo": True}, **k):
        pedidas.clear()
        en = crear(bandcamp=bandcamp, **(cfg or {}))
        en.buscar_portada(d := disco(**k))
        assert all(p in (("resena", en.nav, en.roles, en.ex.cache, (cfg or {}).get("portada_resena_dias", 180)), ("bandcamp", en.bc, en.candado_bc)) for p in pedidas)
        return d.get("portada"), next((x.get("pagina") for x in d.get("imagenes") or [] if x["u"] == d["portada"]), None), [p[0] for p in pedidas]
    assert f() == (None, None, ["resena", "bandcamp"]) and f(bandcamp=None) == (None, None, ["resena"]) and f({"portada_resena_dias": 7})[2] == ["resena", "bandcamp"]
    b, r, p = "https://f4.bcbits.com/img/a1_2.jpg", "https://r.example/r.jpg", "https://r.example/p.jpg"
    dice["bandcamp"], en_bc = b, {"enlaces": {"bandcamp": "https://a.bandcamp.com/album/b"}}
    assert f(**en_bc) == (b, en_bc["enlaces"]["bandcamp"], ["resena", "bandcamp"]) and f({"portada_de_resena": False}, **en_bc)[::2] == (b, ["bandcamp"])
    dice["resena"] = (r, "https://r.example/1")
    assert f() == (r, "https://r.example/1", ["resena"]) and f(portada=p) == (p, None, []) and f(deezer={})[0] == r
    dz = "https://cdn-images.dzcdn.net/images/cover/a/250x250-000000-80-0-0.jpg"          # mensaje 686: Deezer, la última: aunque la tenga, se busca otra que se pueda copiar
    assert f(portada=dz, deezer={"portada": dz}) == (r, "https://r.example/1", ["resena"])
    dice.clear()
    assert f(portada=dz, deezer={"portada": dz}) == (dz, None, ["resena", "bandcamp"])


def test_wikidata_se_precarga_para_los_que_no_tienen_subgenero(crear):
    ds = [disco(mbid_artistas=["a1"]), disco(mbid_artistas=["a9", "a1"], subgeneros=[]), disco(mbid_artistas=["a1"], subgeneros=["x"]), disco(), disco(mbid_artistas=["a0"])]
    en = crear(wikidata={"activo": True})
    en.precargar_wikidata(ds)
    assert en.ex.llamadas == [("precargar", ["Q1", "Q9", None])]
    apagado = crear()
    apagado.precargar_wikidata(ds)
    assert apagado.ex.llamadas == []


# ------------------------------------------------------------------ el recorrido y su estado
def test_el_recorrido_cuenta_guarda_por_bloques_y_empieza_por_los_que_mas_esperan(crear, monkeypatch, capsys):
    unidades, escritos = [], []
    monkeypatch.setattr(E, "volcar_unidades", lambda n, total, forzar: unidades.append((n, total, forzar)))
    monkeypatch.setattr(E.datos_io, "escribir", lambda c, t, filas: escritos.append((t, [d["artista"] for d in filas])))
    en, vistos = crear(theaudiodb={"activo": True}, guardar_candidatos_cada=2, dice={"fechas": {"A": "2026-12-01", "B": "2026-01-01", "D": "2025-01-01"}}), []

    def procesar(d):
        vistos.append(d["artista"])
        if d["artista"] == "C":
            raise ValueError("roto")
        return 1, int(d["artista"] == "A")
    en.procesar = procesar
    ds = [disco(artista=x) for x in "ABCDE"]
    pend, res, errores = E.recorrer(en, ds, {"peticiones": {}})
    assert vistos == ["C", "E", "D", "B", "A"] and (pend, res) == (4, 1) and errores == [{"disco": "C – Long Gone", "motivo": "ValueError: roto"}]
    assert escritos == [("candidato", list("ABCDE"))] * 2 and en.ex.guardados == 2       # tras el 2.º y el 4.º; el final lo guarda main; el orden de la lista no cambia
    assert unidades == [(i, 5, i == 5) for i in range(1, 6)]
    en, vistos[:] = crear(), []
    en.procesar = procesar
    E.recorrer(en, [disco(artista="B")] * 100 + [disco(artista="A")] * 50, {"peticiones": {"hilos_enriquecer": 1}})
    assert vistos == ["B"] * 100 + ["A"] * 50 and en.ex.llamadas == [("a_ratos",)] and "  100/150 · consultas {}" in capsys.readouterr().out and len(escritos) == 2


def test_el_estado_guarda_consultas_errores_y_lo_de_las_demas_fases(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "ruta", lambda r: str(tmp_path / r))
    ex = ExtrasFalso(None, None, None)
    ex.consultas, ex.consultas_omitidas, ex.reales, ex.de_cache = Counter(w=2), Counter(t=1), Counter(w=1), Counter(w=1)
    cfg = {"rutas": {"estado_fuentes": "estado.json"}}
    (tmp_path / "estado.json").write_text('{"fecha": "2026-12-23", "etiquetas_extra": "vieja"}')
    E.anotar_estado(cfg, ex, 9, 4, [{"disco": str(i)} for i in range(60)])
    assert json.loads((tmp_path / "estado.json").read_text()) == {"fecha": "2026-12-23", "etiquetas_extra": {
        "discos_sin_subgenero": 9, "con_subgenero_tras_extra": 4, "consultas": {"w": 2}, "omitidas": {"t": 1}, "llamadas_reales": {"w": 1}, "desde_cache": {"w": 1}, "bloqueos": {"h": "403"},
        "avisos": ["a1"], "discos_con_error": 60, "errores_disco": [{"disco": str(i)} for i in range(50)]}}
    (tmp_path / "estado.json").unlink()
    E.anotar_estado(cfg, SimpleNamespace(consultas={}, consultas_omitidas={}, bloqueos=None, avisos=list), 0, 0, [])
    e = json.loads((tmp_path / "estado.json").read_text())
    assert list(e) == ["etiquetas_extra"] and e["etiquetas_extra"]["llamadas_reales"] == e["etiquetas_extra"]["desde_cache"] == {} and e["etiquetas_extra"]["discos_con_error"] == 0


def test_main_une_artistas_precarga_recorre_y_guarda_en_ese_orden(crear, monkeypatch, capsys):
    pasos, ds = [], [{**disco(), "sello": "S", "sello_origen": None, "deezer": {"id": 7}}]
    monkeypatch.setattr(E, "cargar_config", lambda: {"rutas": {}})
    ex = SimpleNamespace(cache={"dza:7": {"sello": "S"}}, avisos=lambda: ["Discogs vacío"], consultas={"w": 1})
    en = SimpleNamespace(ex=ex, precargar_wikidata=lambda c: pasos.append(("precargar", c)), guardar=lambda: pasos.append("guardar"))
    monkeypatch.setattr(E, "Enriquecedor", lambda config: en)
    for n in ("preparar", "terminar"):
        monkeypatch.setattr(E.datos_io, n, lambda c, fase, n=n: pasos.append((n, fase)))
    monkeypatch.setattr(E.datos_io, "leer", lambda c, t: pasos.append(("leer", t)) or ds)
    monkeypatch.setattr(E.datos_io, "escribir", lambda c, t, filas: pasos.append(("escribir", t, filas)))
    monkeypatch.setattr(E, "nombres_resueltos", lambda c: ("n1", "n2", "n3"))
    monkeypatch.setattr(E, "aplicar_resueltos", lambda c, a, b, x: pasos.append(("unir", c, a, b)) or 3)
    monkeypatch.setattr(E, "recorrer", lambda e, c, config: pasos.append(("recorrer", e is en, c)) or (5, 2, [{"disco": "X"}]))
    monkeypatch.setattr(E, "anotar_estado", lambda config, e, *a: pasos.append(("estado", e is ex, *a)))
    E.main()
    assert pasos == [("preparar", "enriquecer"), ("leer", "candidato"), ("unir", ds, "n1", "n2"), ("precargar", ds), ("recorrer", True, ds), "guardar", ("escribir", "candidato", ds),
                     ("terminar", "enriquecer"), ("estado", True, 5, 2, [{"disco": "X"}])]
    salida = capsys.readouterr().out
    assert ds[0]["sello_origen"] == "deezer" and "ser los de Deezer: 1" in salida
    assert "artistas unidos por su nombre: 3" in salida and "servicio caído): Discogs vacío" in salida and "1 discos apartados por error" in salida
    assert "Sin subgénero: 5 · resueltos con etiquetas extra: 2 · consultas {'w': 1}" in salida
