"""N9.103-5.2/5.3/5.5/5.6/5.7/5.10/5.11/5.14 y N9.92: una sola ficha, caducidad repartida, identidad, repaginar, búsqueda con umbral,
popularidad con estado y la comprobación de calidad de validar. Sin red."""
import datetime as dt
import json
from types import SimpleNamespace

from scraper import artistas as A
from scraper import artistas_ficha, artistas_nombres
from scraper import musicbrainz as MB
from scraper import popularidad as P

HOY = dt.date(2026, 12, 20)


def test_ficha_misma_url_en_recoger_y_artistas():            # 5.3
    assert "artist-rels" in MB.url_ficha("X")
    assert A.url_ficha("X") == MB.url_ficha("X") and A.url_ficha("X").startswith(MB.API + "artist/X?inc=")


def test_reparto_8000_fichas_sin_fecha_ninguna_semana_sobre_15():   # 5.5
    fechas = {f"m{i}": artistas_ficha.fecha_repartida(f"m{i}", 180, HOY) for i in range(8000)}
    assert artistas_ficha.max_pct_semana(fechas, 180, 0, HOY) <= 15
    # misma fecha para todos (el caso de hoy: caducan juntos) con reparto pequeño → concentrado; con 60 días → repartido
    igual = {f"m{i}": "2026-12-06" for i in range(8000)}
    assert artistas_ficha.max_pct_semana(igual, 60, 14, HOY) > 15
    assert artistas_ficha.max_pct_semana(igual, 60, 60, HOY) <= 15
    # 22-dic: repartir la fecha de partida y también la caducidad no puede anularse (caían en dos fechas)
    assert artistas_ficha.max_pct_semana(fechas, 180, 90, HOY) <= 15
    treinta = {m: artistas_ficha.fecha_repartida(m, 30, HOY) for m in fechas}      # popularidad: mismo número de días en los dos repartos
    assert len(artistas_ficha.caducidades_por_semana(treinta, 30, 30, HOY)[0]) >= 8


def test_todos_los_artistas_y_colaboraciones():              # 5.6
    discos = [{"id": "1", "mbid": "rg", "mbid_artistas": ["A", "B", "A"]}, {"id": "2", "mbid_artistas": ["B"], "artista": "Bee"}]
    assert artistas_ficha.todos(discos[0]) == ["A", "B"]
    r = artistas_ficha.discos_por_artista(discos)
    assert [x["d"] for x in r["A"]] == ["1"] and [x["d"] for x in r["B"]] == ["1", "2"]     # el disco une a cada integrante
    assert r["B"][0]["colab"] and "colab" not in r["B"][1]
    assert r["A"][0]["metodo"] == "disco_mb" and r["B"][1]["metodo"] == "nombre_unico"
    homonimos = [{"id": "1", "mbid_artistas": ["X1"]}, {"id": "2", "mbid_artistas": ["X2"]}]
    assert set(artistas_ficha.discos_por_artista(homonimos)) == {"X1", "X2"}             # MBID distinto = nunca mezclados


def test_repaginar_los_cortados_a_100():                     # 5.7
    cortado = {"fecha_discografia": "2026-12-01", "discografia": [{}] * 100}
    assert artistas_ficha.necesita_repaginar(cortado)
    assert not artistas_ficha.necesita_repaginar({"fecha_discografia": "2026-12-01", "discografia": [{}] * 99})
    assert not artistas_ficha.necesita_repaginar({**cortado, "rg_total": 100, "rg_leidos": 100})
    assert artistas_ficha.necesita_repaginar({**cortado, "rg_total": 450, "rg_leidos": 100, "truncada": True})
    assert not artistas_ficha.necesita_repaginar({**cortado, "rg_total": 900, "rg_leidos": 500, "truncada": True})


def test_busqueda_con_umbral():                              # 5.10
    res = [{"id": "a", "name": "The Pretenders", "score": 100}, {"id": "b", "name": "Pretenders Tribute", "score": 60}]
    assert artistas_nombres.elegir_por_busqueda(res, "Pretenders")["m"] == "a"
    assert artistas_nombres.elegir_por_busqueda([{"id": "x", "name": "Otra Banda", "score": 100}], "Pretenders") is None     # nombre distinto
    assert artistas_nombres.elegir_por_busqueda([{"id": "a", "name": "Nirvana", "score": 80}], "Nirvana") is None            # puntuación baja
    homonimos = [{"id": "a", "name": "Nirvana", "score": 100}, {"id": "b", "name": "Nirvana", "score": 100}]
    assert artistas_nombres.elegir_por_busqueda(homonimos, "Nirvana") is None                                                  # ambiguo: no se adivina


def test_resolver_nombres_y_aplicar(tmp_path, monkeypatch):  # 5.10
    monkeypatch.setattr(artistas_nombres, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    cfg = {"rutas": {}, "artistas": {"resolver_nombres": {"maximo": 5}}}
    urls = []

    class R_:
        estado, desde_cache = 200, False
        texto = json.dumps({"artists": [{"id": "M1", "name": "Pretenders", "score": 100}]})

    class Nav:
        def get(s, url, **k):
            urls.append(url)
            return R_()
    discos = [{"artista": "Pretenders", "id": "1"}, {"artista": "Pretenders", "id": "2"}, {"artista": "Con", "id": "3", "mbid_artistas": ["Z"]}]
    res, bloq = artistas_nombres.resolver_nombres(cfg, discos, Nav())
    assert len(urls) == 1 and bloq is None and list(res.values())[0]["m"] == "M1"      # una búsqueda por nombre, no por disco
    assert artistas_nombres.aplicar_resueltos(discos, res) == 2 and discos[0]["mbid_artistas"] == ["M1"]
    assert artistas_ficha.metodo_identidad(discos[0], res)[0] == "busqueda"
    artistas_nombres.resolver_nombres(cfg, [{"artista": "Pretenders", "id": "1"}], Nav())
    assert len(urls) == 1                                                                # segunda pasada: sin peticiones


def test_unir_por_nombre_no_adivina_y_se_rehace():
    """N9.620: 1.172 discos tenían su artista encontrado y no se usaba. Ni homónimos del catálogo ni muertos antes del disco de los que no se sabe nada."""
    busq = {k: {"m": m} for k, m in {"black swan": "OTRO", "john jenkins": "JJ", "jimmy reed": "JR", "parkway drive": "PD", "nuevo": "N2"}.items()}
    fichas = {"JJ": {"origen": {"fin": "1678"}}, "JR": {"origen": {"fin": "1976-08-29", "genero": ["electric-blues"]}}, "PD": {"origen": {}}}
    D = lambda a, **k: {"artista": a, "fecha": "2025-07-04", **k}
    ds = [D("Black Swan", mbid="r1", mbid_artistas=["BS"]), D("Black Swan"), D("John Jenkins"), D("Jimmy Reed"), D("Parkway Drive"),
          D("Nuevo", mbid="r2", mbid_artistas=["N1"], artista_por_nombre=True)]
    assert artistas_nombres.aplicar_resueltos(ds, busq, fichas) == 2
    assert [d.get("mbid_artistas") for d in ds] == [["BS"], None, None, ["JR"], ["PD"], ["N1"]]
    assert [d.get("artista_por_nombre") for d in ds] == [None, None, None, True, True, None]
    busq["parkway drive"]["m"] = "PD2"                                                   # MusicBrainz cambia: se rehace, no se queda lo de antes
    assert artistas_nombres.aplicar_resueltos(ds, busq, fichas) == 2 and ds[4]["mbid_artistas"] == ["PD2"]
    del busq["parkway drive"]
    assert artistas_nombres.aplicar_resueltos(ds, busq, fichas) == 1 and ds[4]["mbid_artistas"] == [] and "artista_por_nombre" not in ds[4]


def test_los_nombres_se_resuelven_con_el_indice_sin_preguntar(tmp_path, monkeypatch):
    """N9.103-5.10: un solo artista con ese nombre en todo MusicBrainz → ese; ninguno → no está; homónimos → se pregunta."""
    monkeypatch.setattr(artistas_nombres, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    nombres = {"The Unico": ["M1"], "Memoriam": ["M2", "M3"]}
    ind = SimpleNamespace(por_nombre=lambda n: nombres.get(n, []))
    urls = []

    class Nav:
        def get(s, url, **k):
            urls.append(url)
            return type("R", (), {"estado": 200, "texto": json.dumps({"artists": []})})()
    discos = [{"artista": n, "id": n} for n in ("The Unico", "Memoriam", "Nadie")]
    cfg = {"rutas": {}, "artistas": {"resolver_nombres": {"maximo": 5}}}
    res, _ = artistas_nombres.resolver_nombres(cfg, discos, Nav(), ind=ind)
    assert {k: v["m"] for k, v in res.items()} == {"unico": "M1"} and len(urls) == 1 and "Memoriam" in urls[0]
    nombres["Nadie"] = ["M4"]                                                   # el volcado siguiente ya lo trae: no se espera a que caduque el «no está»
    assert artistas_nombres.resolver_nombres(cfg, discos, Nav(), ind=ind)[0]["nadie"]["m"] == "M4" and len(urls) == 1


def test_popularidad_sin_dato_y_no_preguntado():             # 5.11
    pop, est = {}, {}
    assert "a" not in est and P.toca_preguntar(est, "a", HOY)
    P.registrar_lote(pop, est, ["a", "b"], [{"release_group_mbid": "a", "total_user_count": 5, "total_listen_count": 9}], HOY)
    assert pop == {"a": {"oyentes": 5, "escuchas": 9}} and (est["a"]["r"], est["b"]["r"]) == (P.DATO, P.SIN_DATO)
    assert not P.toca_preguntar(est, "a", HOY) and not P.toca_preguntar(est, "b", HOY)          # segunda pasada: 0 llamadas
    assert P.toca_preguntar(est, "b", HOY + dt.timedelta(days=400), reparto=0)


def test_escuchas_de_cada_cancion(tmp_path, monkeypatch):             # N9.672
    from scraper import artistas_fama as F, detalles_mb
    from scraper.web.fama import con_escuchas
    suyas, preguntas = {"a": ["r1", None, "r3"], "b": ["r4"], "sin": []}, []
    monkeypatch.setattr(detalles_mb.Detalles, "abrir", classmethod(lambda cls, p: type("C", (), {"grabaciones": staticmethod(lambda m: suyas[m])})))
    monkeypatch.setattr(F, "_json_lb", lambda nav, url, cuerpo: preguntas.append(cuerpo["recording_mbids"]) or [{"recording_mbid": x, "total_listen_count": n} for x, n in (("r1", 4), ("r3", 30), ("r4", None))])
    pop, est = ({m: {"oyentes": 5} for m in "ab"}, {m: {"f": "2026-12-01", "r": P.DATO} for m in "ab"})
    pop["sin"], est["sin"], est["nadie"] = {"oyentes": 1}, {"f": "2026-12-01"}, {"f": "2026-12-01", "r": P.SIN_DATO}
    paso = lambda: F._escuchas_de_canciones({"lote_canciones": 3}, {"indice_detalles_mb": "x"}, ["a", "b", "sin", "nadie", "otro"], None, pop, est, None)
    assert paso() is None and preguntas == [["r1", "r3"], ["r4"]] and pop["a"]["c"] == [4, 0, 30] and "c" not in pop["b"]
    paso()
    assert len(preguntas) == 2                                                           # ya preguntadas: nada hasta que se renueve el disco
    P.registrar_lote(pop, est, ["a"], [{"release_group_mbid": "a", "total_user_count": 6}], HOY)
    assert pop["a"]["c"] == [4, 0, 30] and next(P.lotes_de_canciones(pop, est, ["a"], suyas.get, 9)) == {"a": suyas["a"]}      # se conservan hasta tener las nuevas
    cs = [{"t": "x"}, {"t": "y"}, {"t": "z"}]
    assert con_escuchas(cs, pop["a"], 20) == [{"t": "x", "r": 4}, {"t": "y"}, {"t": "z", "r": 30}]
    assert con_escuchas(cs, pop["a"], 50) == con_escuchas(cs, None, 0) == con_escuchas(cs, {"c": [1]}, 0) == cs and con_escuchas([], pop["a"], 0) is None


def test_calidad_validar(tmp_path, en_validar):             # 5.14 / 5.2 / N9.92
    from scraper import validar as V
    hoy = dt.date.today()
    viejo = (hoy - dt.timedelta(days=400)).isoformat()
    ficheros = {"cache": tmp_path / "c.json", "par": tmp_path / "p.json", "idx": tmp_path / "i.json", "bio": tmp_path / "b.json"}
    cache = {f"m{i}": {"origen": {}, "fecha_ficha": viejo if i < 3 else hoy.isoformat(), "fecha_discografia": hoy.isoformat(),
                       "discografia": [{}] * (100 if i == 9 else 3)} for i in range(10)}
    ficheros["cache"].write_text(json.dumps(cache))
    ficheros["par"].write_text("{}")
    rutas = {"cache_artistas": str(ficheros["cache"]), "parecidos_artistas": str(ficheros["par"]),
             "indice_artistas": str(ficheros["idx"]), "cache_bio_artistas": str(ficheros["bio"])}
    en_validar("ruta", lambda r: r)
    c = type("C", (), {"rutas": rutas, "config": {"artistas": {}}, "umb": {}, "hoy": hoy, "discos": [{"mbid_artistas": ["m1"]}, {}]})()
    r = V.calidad_artistas(c)
    txt = " ".join(r["ejemplos"])
    assert r["estado"] == "fallo" and "falta" in txt and "ficha: 30.0 % caducado" in txt and "100 filas" in txt
    assert r["valor"]["discos_sin_artista_pct"] == 50.0
    ficheros["idx"].write_text("{}"), ficheros["bio"].write_text("{}")
    cache = {k: {**v, "fecha_ficha": hoy.isoformat(), "discografia": [{}]} for k, v in cache.items()}
    ficheros["cache"].write_text(json.dumps(cache))
    assert V.calidad_artistas(c)["estado"] == "aviso"          # solo queda el 50 % de discos sin artista
    c.rutas = {"cache_artistas": str(ficheros["cache"]) + ".no_existe"}      # sin la caché de artistas (aunque haya una real en data/cache)
    assert V.calidad_artistas(c)["estado"] == "sin_datos"


def test_una_discografia_a_cero_con_un_disco_en_musicbrainz_es_un_fallo(tmp_path):
    """N9.690: Kesha tenía cero discos y uno suyo en la web."""
    from scraper.validar.artistas import discografias_vacias
    p = tmp_path / "artistas.json"
    p.write_text(json.dumps({"A": {"nombre": "Kesha", "fecha_discografia": "2026-12-22", "rg_total": 0}, "B": {"nombre": "Wilco", "fecha_discografia": "2026-12-22", "rg_total": 9}}))
    c = SimpleNamespace(rutas={"artistas": str(p)}, umb={}, hoy=HOY, discos=[{"fecha": "2026-12-01", "mbid": "r", "mbid_artistas": ["A"]}, {"fecha": "2026-12-01", "mbid": "s", "mbid_artistas": ["B"]}])
    r = discografias_vacias(c)
    assert (r["estado"], r["ejemplos"]) == ("fallo", ["Kesha"])
    c.discos.pop(0)
    assert discografias_vacias(c)["estado"] == "ok"
