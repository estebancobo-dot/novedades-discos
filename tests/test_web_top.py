"""N9.482: «Lo mejor» de un año sale de un fichero con solo los discos que enseña."""
import json

from scraper.web.principal import caras_genero, ficheros_por_fecha, ficheros_top


def test_top_por_anio_y_familia_en_el_orden_del_ranking(tmp_path, monkeypatch):
    d = lambda i, f, p, fam: {"id": i, "fecha": f, "puntos": p, "familias": fam}
    indice = [d("a", "2026-01-01", 5, ["rock"]), d("b", "2026-02-01", 9, ["folk"]), d("c", "2026-03-01", 5, ["rock"]), d("x", "2025-03-01", 10, ["rock"])]
    assert ficheros_top(str(tmp_path), indice, ["rock", "folk"], ["2026"], 2) == 3
    ids = lambda n: [x["id"] for x in json.loads(next(tmp_path.rglob(n)).read_text(encoding="utf-8"))]
    assert ids("2026-todas.json") == ["b", "c"]          # más puntos primero; a igualdad, el más reciente; tope de 2
    assert ids("2026-rock.json") == ["c", "a"] and ids("2026-folk.json") == ["b"]


def test_cada_mes_en_su_fichero_y_el_anio_es_la_suma(tmp_path):
    """N9.115: un año por fechas se baja mes a mes; juntos, los meses tienen los mismos discos que el año."""
    subs = {"a": (["punk"], ["rock"]), "b": (["punk"], ["metal", "rock"]), "c": ([], ["rock"]), "x": (["punk"], ["rock"])}
    indice = [{"id": i, "fecha": f, "subgeneros": subs[i][0], "familias": subs[i][1]} for i, f in (("a", "2025-12-05"), ("b", "2025-12-31"), ("c", "2025-01-01"), ("x", "2026-01-01"))]
    anios, meses = ficheros_por_fecha(str(tmp_path), indice, {"rock": {"grupos": [{"subs": [{"id": "punk"}]}]}, "metal": {"grupos": []}})
    leer = lambda r: [x["id"] for x in json.loads((tmp_path / "data" / r).read_text(encoding="utf-8"))["discos"]]
    assert leer("mes/2025-12.json") == ["a", "b"] and leer("mes/2025-01.json") == ["c"] and leer("anio/2025.json") == ["a", "b", "c"]
    for r in ("mes/2025-12.json", "anio/2025.json"):       # el género grande solo se escribe si no es justo el de sus subgéneros (2025 iba al 88 % de su tope)
        con = {x["id"]: x.get("familias") for x in json.loads((tmp_path / "data" / r).read_text(encoding="utf-8"))["discos"]}
        assert con["a"] is None and con["b"] == ["metal", "rock"] and con.get("c", ["rock"]) == ["rock"]
    assert sorted(meses) == ["2025-01", "2025-12", "2026-01"] and sorted(anios) == ["2025", "2026"]


def test_los_datos_cortos_no_llevan_lo_que_la_web_calcula(tmp_path):
    """N9.668: ni el identificador ni el año de la portada, si salen del propio disco; lo demás, igual. Que la web los reponga bien lo mira tests/vectores_web.json."""
    d = {"id": "band-night", "artista": "The Band", "titulo": "A Night", "fecha": "2025-03-04", "subgeneros": [], "familias": ["rock"], "portada": "pa:2025/abc"}
    indice = [d, {**d, "id": "band-night-2", "portada": "pa:2026/abc"}]
    leer = lambda: json.loads((tmp_path / "data/anio/2025.json").read_text(encoding="utf-8"))["discos"]
    ficheros_por_fecha(str(tmp_path), indice, {})
    assert leer() == indice          # antes de `web.datos_cortos_desde`, enteros
    ficheros_por_fecha(str(tmp_path), indice, {}, corto=True)
    assert leer() == [{**{k: v for k, v in d.items() if k != "id"}, "portada": "/abc"}, indice[1]]


def test_cada_genero_tiene_una_portada_distinta():
    """N9.556: la del disco con más puntos; sin repetir la de otro género ni usar discos sin foto."""
    d = lambda i, p, subs, foto: {"id": i, "puntos": p, "subgeneros": subs, "portada": foto}
    assert caras_genero([d("a", 9, ["punk"], None), d("b", 8, ["punk", "metal"], "dz:1"), d("c", 5, ["metal"], "dz:2")]) == {"punk": "dz:1", "metal": "dz:2"}


def test_un_anio_recien_empezado_es_corto_hasta_llenar_su_lista():
    """N9.579: solo cuentan los discos ya salidos y con reseña."""
    from scraper.web.principal import anio_corto
    d = lambda f, n: {"fecha": f, "resenas": [{}] * n}
    ds = [d("2027-01-01", 1), d("2027-01-02", 0), d("2027-03-05", 1), d("2026-05-01", 1)]
    assert anio_corto(ds, "2027", "2027-01-15", 2) and not anio_corto(ds, "2027", "2027-03-05", 2) and not anio_corto(ds, "2026", "2027-01-15", 1)
