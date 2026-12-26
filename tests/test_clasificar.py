"""Clasificación: alias, genéricas, mapeo, ignoradas y familias."""
from collections import Counter

from scraper.clasificar import Taxonomia, clasificar_disco

TAX = {
    "reglas": {"max_subgeneros": 3, "alias_en_texto_min_palabras": 2},
    "ignorar": ["vinyl"],
    "familias": {
        "country": {"genericas": ["country"], "grupos": {"g": {
            "outlaw-country": {"nombre": "Outlaw", "alias": ["outlaw"]},
            "americana": {"nombre": "Americana", "alias": ["roots"]},
            "southern-rock": {"nombre": "Southern rock"},
        }}},
        "hardrock": {"genericas": ["hard rock"], "grupos": {"g": {
            "aor": {"nombre": "AOR", "alias": ["melodic rock"]},
        }}},
    },
}


def disco(**k):
    base = {"artista": "A", "titulo": "T", "etiquetas_originales": [], "etiquetas_musicbrainz_bandcamp": [],
            "etiquetas_extra": [], "descripciones": []}
    base.update(k)
    return base


def clasificar(d, mapeo=None):
    tax, desconocidas, ej = Taxonomia(TAX), Counter(), {}
    r = clasificar_disco(d, tax, mapeo or {}, desconocidas, ej)
    return r, desconocidas


def test_alias_y_peso_por_origen():
    r, _ = clasificar(disco(etiquetas_originales=["Outlaw"], etiquetas_musicbrainz_bandcamp=["americana", "roots"]))
    assert r["subgeneros"][:2] == ["americana", "outlaw-country"] or set(r["subgeneros"]) >= {"americana", "outlaw-country"}


def test_etiquetas_compuestas_se_trocean():
    r, _ = clasificar(disco(etiquetas_originales=["Outlaw / Americana"]))
    assert set(r["subgeneros"]) == {"outlaw-country", "americana"}


def test_generica_da_familia_sin_subgenero():
    r, _ = clasificar(disco(etiquetas_originales=["Country"]))
    assert r["subgeneros"] == [] and r["familias_genericas"] == ["country"]


def test_mapeo_del_llm_o_wikidata():
    mapeo = {"yacht rock": {"subgenero": "aor"}, "cosas": {"subgenero": "ninguno"}, "x": {"subgenero": "pendiente"}}
    r, desconocidas = clasificar(disco(etiquetas_originales=["Yacht Rock", "cosas", "x"]), mapeo)
    assert r["subgeneros"] == ["aor"]
    assert "x" in desconocidas and "cosas" not in desconocidas


def test_ignoradas_y_regex_no_cuentan_como_pendientes():
    r, desconocidas = clasificar(disco(etiquetas_originales=["Vinyl", "Album Reviews", "News 2026"]))
    assert r["subgeneros"] == [] and not desconocidas


def test_alias_en_descripcion_solo_si_tiene_varias_palabras():
    r, _ = clasificar(disco(descripciones=["A big slice of melodic rock with roots in the 80s"]))
    assert "aor" in r["subgeneros"]            # "melodic rock" (2 palabras) sí
    assert "americana" not in r["subgeneros"]   # "roots" (1 palabra) no, demasiado ambiguo en texto libre


def test_maximo_de_subgeneros():
    r, _ = clasificar(disco(etiquetas_originales=["outlaw", "americana", "melodic rock", "southern rock"]))
    assert len(r["subgeneros"]) == 3


def test_disco_sin_nada():
    r, desconocidas = clasificar(disco())
    assert r == {"subgeneros": [], "familias_genericas": [], "familias_suman": [], "puntos": {}, "evidencia": [],
                 "motivo_sin_subgenero": "sin_etiquetas"} and not desconocidas


def test_categoria_amplia_de_discogs_no_se_trocea_y_genericas_que_suman():
    from collections import Counter
    from scraper.clasificar import Taxonomia, clasificar_disco
    from scraper.config import cargar_yaml
    from tests.conftest import RAIZ
    tax = Taxonomia(cargar_yaml(f"{RAIZ}/data/taxonomia.yaml"))
    d = {"artista": "Morgan Myles", "titulo": "Laced", "etiquetas_extra": [{"etiqueta": "Folk, World, & Country", "origen": "discogs"}]}
    r = clasificar_disco(d, tax, {}, Counter(), {})
    assert r["subgeneros"] == [] and r["familias_genericas"] == []       # ni "contemporary folk" ni country: no dice el género
    d = {"artista": "A", "titulo": "B", "etiquetas_originales": ["soul blues", "Blues"]}
    assert "blues" in clasificar_disco(d, tax, {}, Counter(), {})["familias_suman"]
    d = {"artista": "A", "titulo": "B", "etiquetas_musicbrainz_bandcamp": ["x", "y", "z", "blues"]}   # peso débil
    assert clasificar_disco(d, tax, {}, Counter(), {})["familias_suman"] == []


def test_familia_por_defecto_de_fuente_mixta_solo_sin_genero_ajeno():
    from scraper.clasificar import Taxonomia, _sin_genero_ajeno
    from scraper.config import cargar_yaml
    from tests.conftest import RAIZ
    tax = Taxonomia(cargar_yaml(f"{RAIZ}/data/taxonomia.yaml"))
    r = {"familias_genericas": []}
    assert _sin_genero_ajeno({"etiquetas_originales": ["Album Reviews", "Bobby Murray"]}, tax, r)      # solo músicos
    assert not _sin_genero_ajeno({"etiquetas_musicbrainz_bandcamp": ["soul", "funk"]}, tax, r)        # soul: no
    assert _sin_genero_ajeno({"etiquetas_musicbrainz_bandcamp": ["soul", "blues"]}, tax, {"familias_genericas": ["blues"]})


def test_subgenero_secundario_necesita_apoyo():
    """Una etiqueta suelta de MusicBrainz no añade un subgénero a un disco con otro muy apoyado."""
    from collections import Counter
    from scraper.clasificar import Taxonomia, clasificar_disco
    from scraper.config import cargar_yaml
    datos = cargar_yaml("data/taxonomia.yaml")
    tax = Taxonomia(datos)
    d = {"artista": "X", "titulo": "Y", "etiquetas_originales": ["Black Metal", "Heavy Metal"],
         "etiquetas_musicbrainz_bandcamp": ["black metal", "heavy metal", "metal", "classic rock"]}
    subs = clasificar_disco(d, tax, {}, Counter(), {})["subgeneros"]
    assert "black-metal" in subs and "classic-rock" not in subs
    datos["reglas"].update(apoyo_minimo_relativo=0, familia_minimo_relativo=0)          # sin las reglas, sí entraría
    assert "classic-rock" in clasificar_disco(d, Taxonomia(datos), {}, Counter(), {})["subgeneros"]


def test_pesos_por_origen_configurables():
    from scraper.clasificar import Taxonomia
    from scraper.config import cargar_yaml
    datos = cargar_yaml("data/taxonomia.yaml")
    datos["reglas"]["pesos_origen"] = {"discogs": 7}
    t = Taxonomia(datos)
    assert t.pesos["discogs"] == 7 and t.pesos["fuente"] == 3


def test_resenas_como_album_pesan_mas_que_el_tipo_de_deezer():
    from scraper.clasificar import descarta_tipo_deezer
    d = {"deezer": {"tipo": "ep"}, "resenas": [{"fuente": "getreadytorock"}]}
    assert descarta_tipo_deezer(d)
    d["resenas"].append({"fuente": "louder"})
    assert not descarta_tipo_deezer(d)                 # dos revistas lo reseñan como álbum
    assert not descarta_tipo_deezer({"deezer": {"tipo": "album"}, "resenas": []})


def test_el_sencillo_que_se_llama_como_el_album_no_lo_descarta():
    """N9.603: 87 álbumes («California Cowgirl», de Annie Bosko) se quitaban porque Deezer solo tenía su sencillo; y 146 publicados enseñaban una sola canción."""
    from scraper.clasificar import descarta_tipo_deezer, quitar_adelanto, sencillo_de_adelanto
    dz = {"id": 1, "tipo": "single", "pistas": 1, "portada": "https://x/s.jpg", "url": "https://www.deezer.com/album/1"}
    d = {"titulo": "California Cowgirl", "fuentes": [{"id": "scm_radar"}], "deezer": dz, "pistas": 1, "canciones": [{"t": "California Cowgirl"}],
         "portada": "https://x/s.jpg", "enlaces": {"deezer": dz["url"], "web": "https://y"}}
    assert sencillo_de_adelanto(d) and not descarta_tipo_deezer(d)
    quitar_adelanto(d)
    assert (d["pistas"], d["canciones"], d["portada"], d["enlaces"], d["deezer"]) == (None, [], None, {"web": "https://y"}, {})
    e = {**d, "deezer": dz, "tipo_verificado": True, "pistas": 12, "canciones": [{"t": str(i)} for i in range(12)], "portada": "https://coverartarchive.org/x"}
    quitar_adelanto(e)
    assert e["pistas"] == 12 and len(e["canciones"]) == 12 and e["portada"]             # lo que no venía del sencillo se queda
    assert descarta_tipo_deezer({"titulo": "Solo", "fuentes": [{"id": "radar_deezer"}], "deezer": dz})          # lo trae el propio Deezer: es un sencillo
    assert descarta_tipo_deezer({"titulo": "Nothing But a Child / On The Road to Bethlehem", "fuentes": [{"id": "newwest"}], "deezer": {**dz, "pistas": 2}})


def test_power_metal_es_de_la_familia_metal():
    from scraper.config import cargar_yaml
    tax = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
    d = {"artista": "Temperance", "titulo": "Arcani", "etiquetas_originales": ["Power Metal", "Melodic Metal"],
         "etiquetas_musicbrainz_bandcamp": ["power metal", "symphonic metal", "heavy metal"]}
    subs = clasificar_disco(d, tax, {}, Counter(), {})["subgeneros"]
    assert subs[0] == "heavy-metal" and tax.sub["heavy-metal"]["familia"] == "metal"


def test_familia_de_la_fuente_solo_sin_subgeneros_claros_de_otra():
    """29-nov (decidido por el usuario): una revista de country no mete en Country un disco de AOR."""
    from scraper.clasificar import familias_de
    tax = Taxonomia(TAX)
    assert familias_de(["aor"], {"country"}, tax) == {"hardrock"}
    assert familias_de(["aor"], {"country"}, tax, "siempre") == {"hardrock", "country"}
    assert familias_de([], {"country"}, tax) == {"country"}                      # sin subgéneros: la de la fuente
    assert familias_de(["americana"], {"country"}, tax) == {"country"}


# ---- N9.81-C: T-C4 (huella de reglas), T-C5 (parámetros fuera del código), T-D1/T-D2 (segunda pasada) ----------------------

def _tax_min(**reglas):
    from scraper.clasificar import Taxonomia
    return Taxonomia({"reglas": reglas, "familias": {"rock": {"genericas": ["rock"], "grupos": {"g": {
        "a-sub": {"alias": ["alpha"]}, "b-sub": {"alias": ["beta"]}}}}}})


def test_version_reglas_cambia_con_un_alias_o_una_fila_del_mapeo_y_no_con_veces():
    from scraper.clasificar import version_reglas
    base = {"familias": {"x": {"grupos": {"g": {"s": {"alias": ["uno"]}}}}}}
    otro = {"familias": {"x": {"grupos": {"g": {"s": {"alias": ["uno", "dos"]}}}}}}
    m = {"foo": {"subgenero": "s", "veces": 1}, "bar": {"subgenero": "pendiente", "veces": 3}}
    v = version_reglas(base, m)
    assert version_reglas(otro, m) != v
    assert version_reglas(base, {**m, "baz": {"subgenero": "s"}}) != v
    assert version_reglas(base, {"foo": {"subgenero": "s", "veces": 99}, "bar": {"subgenero": "pendiente"}}) == v     # veces y pendientes no cuentan


def test_largo_maximo_y_separadores_son_configurables():
    from scraper.clasificar import _trocear
    t = _tax_min(etiqueta_largo_max=5, separadores_etiqueta=r"\s*\|\s*")
    assert t.largo_max == 5 and _trocear("a | b", t.rx_troceo) == ["a | b", "a", "b"]
    assert _trocear("a, b", _tax_min().rx_troceo) == ["a, b", "a", "b"]                       # por defecto, como antes
    assert _tax_min().largo_max == 40


def test_con_los_mismos_puntos_van_por_orden_alfabetico():
    d = {"artista": "X", "titulo": "Y", "etiquetas_originales": ["beta", "alpha"]}
    assert clasificar_disco(d, _tax_min(max_subgeneros=1), {}, Counter(), {})["subgeneros"] == ["a-sub"]


def test_cambiar_un_peso_cambia_el_resultado():
    from scraper.clasificar import clasificar_disco
    from collections import Counter
    d = {"artista": "X", "titulo": "Y", "etiquetas_originales": ["alpha"], "etiquetas_extra": [{"etiqueta": "beta", "origen": "lastfm"}]}
    assert clasificar_disco(d, _tax_min(max_subgeneros=1, apoyo_minimo_relativo=0.9), {}, Counter(), {})["subgeneros"] == ["a-sub"]       # fuente 3 > lastfm 2
    t = _tax_min(max_subgeneros=1, apoyo_minimo_relativo=0.9, pesos_origen={"fuente": 1, "lastfm": 5})
    assert clasificar_disco(d, t, {}, Counter(), {})["subgeneros"] == ["b-sub"]


def _entorno(tmp_path, monkeypatch, cand):
    """La fase entera en una carpeta: dos subgéneros, una fuente y los candidatos que se le den."""
    import json
    from scraper import clasificar as C
    cfg = C.cargar_config()
    R = dict(cfg["rutas"])
    for k in ("candidatos", "descartados", "discos", "estado_fuentes", "mapeo_etiquetas"):
        R[k] = str(tmp_path / (k + (".csv" if k == "mapeo_etiquetas" else ".json")))
    cfg["rutas"] = R
    tax = tmp_path / "tax.yaml"
    tax.write_text("familias:\n  rock:\n    genericas: [rock]\n    grupos:\n      g:\n        a-sub: {alias: [alpha]}\n        b-sub: {alias: [beta]}\n", encoding="utf-8")
    R["taxonomia"] = str(tax)
    (tmp_path / "candidatos.json").write_text(json.dumps(cand), encoding="utf-8")
    R["candidatos"] = str(tmp_path / "candidatos.json")
    (tmp_path / "descartados.json").write_text("[]", encoding="utf-8")
    (tmp_path / "estado_fuentes.json").write_text(json.dumps({"ventana": ["2026-01-01", "2026-12-31"]}), encoding="utf-8")
    fuentes = tmp_path / "fuentes.yaml"
    fuentes.write_text("fuentes:\n- {id: f, familia: rock}\n", encoding="utf-8")
    R["fuentes"] = str(fuentes)
    monkeypatch.setattr(C, "cargar_config", lambda: cfg)
    monkeypatch.setattr(C, "ruta", lambda r: r if r.startswith("/") else str(tmp_path / "x" / r))
    monkeypatch.setattr(C, "cargar_yaml", lambda r: __import__("yaml").safe_load(open(r, encoding="utf-8")))
    monkeypatch.setattr(C.sys, "argv", ["clasificar"])
    return C


def test_segunda_pasada_sin_cambios_se_salta_y_cuenta_los_que_cambian(tmp_path, monkeypatch):
    """T-D2: con las mismas reglas y entradas no se repite; T-D1: si cambia el mapeo, cuenta cuántos discos cambian de subgénero."""
    import json
    cand = [{"artista": "Ana", "titulo": "Uno", "fecha": "2026-01-02", "fuentes": [{"id": "f"}], "etiquetas_originales": ["alpha", "mysterycore"]}]
    C = _entorno(tmp_path, monkeypatch, cand)
    C.main()
    est = json.loads((tmp_path / "estado_fuentes.json").read_text(encoding="utf-8"))["clasificacion"]
    from scraper import candidatos_io as por_mes
    p_discos = str(tmp_path / "discos.json")
    d1 = por_mes.leer(p_discos)
    assert d1[0]["version_reglas"] == est["version_reglas"] and est["cambian_subgenero_segunda_pasada"] is None
    por_mes.escribir(p_discos, [{**d1[0], "marca": 1}])         # si se repitiera, volvería a escribirlo
    C.main()
    assert por_mes.leer(p_discos)[0].get("marca") == 1           # se saltó
    de_verdad = C._bytes
    monkeypatch.setattr(C, "_bytes", lambda p: de_verdad(p) + (b"# otro" if p.endswith("consolidar.py") else b""))
    C.main()
    assert "marca" not in por_mes.leer(p_discos)[0]              # con el programa cambiado se repite, aunque los datos sean los mismos
    # mapear resuelve «mysterycore» → beta: reglas nuevas, misma lista de candidatos → se repite y cuenta cuántos cambian
    por_mes.escribir(p_discos, d1)
    m = tmp_path / "mapeo_etiquetas.csv"
    m.write_text(m.read_text(encoding="utf-8").replace("pendiente", "b-sub"), encoding="utf-8")
    C.main()
    est2 = json.loads((tmp_path / "estado_fuentes.json").read_text(encoding="utf-8"))["clasificacion"]
    assert est2["version_reglas"] != est["version_reglas"] and est2["cambian_subgenero_segunda_pasada"] == 1
    # «veces» = en cuántos discos sale hoy la etiqueta, también si ya está resuelta: se quedaba con el número del primer día
    cand.append({**cand[0], "artista": "Eva", "titulo": "Dos", "etiquetas_originales": ["Mysterycore", "mysterycore"]})
    (tmp_path / "candidatos.json").write_text(json.dumps(cand), encoding="utf-8")
    C.main()
    assert int(C.cargar_mapeo(str(m))["mysterycore"]["veces"]) == 2

def test_disco_danado_no_para_la_fase(tmp_path, monkeypatch):
    """T-C1: un registro roto se aparta con su motivo y los demás siguen."""
    import json
    from scraper import clasificar as c
    cfg = c.cargar_config()
    for k in ("candidatos", "descartados", "discos", "mapeo_etiquetas", "estado_fuentes"):
        cfg["rutas"][k] = str(tmp_path / (k + ".json" if k != "mapeo_etiquetas" else "mapeo.yaml"))
    monkeypatch.setattr(c, "cargar_config", lambda: cfg)
    monkeypatch.setattr(c, "ruta", lambda r: r if str(r).startswith("/") else __import__("os").path.join(str(__import__("scraper.config", fromlist=["RAIZ"]).RAIZ), r))
    base = {"artista": "A", "titulo": "T", "fecha": "2026-01-01", "fuentes": [{"id": "x"}]}
    malo = dict(base, artista="B", deezer=5)
    (tmp_path / "candidatos.json").write_text(json.dumps([base, malo]))
    (tmp_path / "descartados.json").write_text("[]")
    c.main()
    desc = json.load(open(tmp_path / "descartados.json"))
    assert any(x["motivo"] == "clasificación: registro dañado" for x in desc)


def test_rnb_y_rhythm_and_blues_dan_soul_blues():
    """13-dic: por decisión del usuario «R&B» sigue siendo alias de soul-blues (el subgénero aprobado se llama «Soul-blues y R&B»); a revisar con N9.105."""
    from scraper.config import cargar_yaml
    tax = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
    assert "soul-blues" in tax.alias.get("r and b", set())
    assert "soul-blues" in tax.alias.get("rhythm and blues", set())


def test_descarte_sin_datos_distinto_de_no_es_nuestro_y_se_reintenta():
    """N9.103-4.10: mismo disco de fuente mixta: sin etiquetas → «sin datos»; con etiquetas ajenas → «no es nuestro»; al llegar
    etiquetas de la taxonomía ya no se descarta (el motivo sale del resultado de clasificar_disco, que se rehace cada pasada)."""
    from collections import Counter
    from scraper.clasificar import MOTIVO_NO_NUESTRO, MOTIVO_SIN_DATOS, Taxonomia, clasificar_disco, motivo_fuente_mixta_sin_subgenero
    from scraper.config import cargar_yaml
    from tests.conftest import RAIZ
    tax = Taxonomia(cargar_yaml(f"{RAIZ}/data/taxonomia.yaml"))
    def r(**kw):
        return clasificar_disco({"artista": "A", "titulo": "B", **kw}, tax, {}, Counter(), {})
    assert motivo_fuente_mixta_sin_subgenero(r()) == MOTIVO_SIN_DATOS
    assert motivo_fuente_mixta_sin_subgenero(r(etiquetas_originales=["k-pop", "hip hop"])) == MOTIVO_NO_NUESTRO
    assert r(etiquetas_originales=["death metal"])["subgeneros"]


def test_historial_de_pasadas_se_acumula_sin_duplicar_y_con_tope():
    """N9.103-4.9: bloque clasificacion del estado con historial por pasada."""
    from scraper.clasificar import historial_pasadas
    p1 = {"fecha": "2026-12-01", "version_reglas": "v1", "huella": "a", "discos": 10, "cambian_subgenero_segunda_pasada": None, "etiquetas_pendientes": 3}
    p2 = {"fecha": "2026-12-02", "version_reglas": "v2", "huella": "b", "discos": 11, "cambian_subgenero_segunda_pasada": 2, "etiquetas_pendientes": 1}
    h = historial_pasadas(None, p1)
    assert h == []
    h = historial_pasadas({**p1, "historial": h}, p2)
    assert [x["version_reglas"] for x in h] == ["v1"]
    h = historial_pasadas({**p1, "historial": h}, p1)                       # misma pasada repetida: no se duplica ni se cuenta a sí misma
    assert h == []
    h = historial_pasadas({**p2, "historial": [{**p1}]}, {**p2, "fecha": "2026-12-03"})
    assert [x["version_reglas"] for x in h] == ["v1", "v2"]
    largo = [{"fecha": f"2026-01-{i:02d}", "version_reglas": "v", "huella": str(i)} for i in range(1, 29)]
    assert len(historial_pasadas({**p2, "historial": largo}, {"fecha": "x"}, maximo=5)) == 5


def test_acierto_de_la_pasada_contra_la_muestra_y_en_el_historial(en_validar, capsys):
    """N9.103-4.9: la pasada guarda su acierto por conjunto y el historial lo conserva."""
    from scraper import clasificar as C
    filas = [{"id": "a", "artista": "A", "titulo": "T", "revision": "correcto", "subgeneros": "death-metal", "familias": "metal", "conjunto": "prueba"},
             {"id": "b", "artista": "B", "titulo": "U", "revision": "correcto", "subgeneros": "punk", "familias": "punk", "conjunto": "prueba"},
             {"id": "c", "artista": "C", "titulo": "V", "revision": "", "conjunto": "prueba"}]
    en_validar("leer_muestra", lambda: filas)
    discos = [{"id": "a", "artista": "A", "titulo": "T", "subgeneros": ["death-metal"], "familias": ["metal"]},
              {"id": "b", "artista": "B", "titulo": "U", "subgeneros": [], "familias": ["punk"]}]
    assert C.acierto_muestra(discos) == {"prueba": 50.0}                    # la fila sin revisar no cuenta
    en_validar("leer_muestra", lambda: [])
    assert C.acierto_muestra(discos) is None
    en_validar("leer_muestra", lambda: 1 / 0)
    assert C.acierto_muestra(discos) is None and "Acierto de los géneros" in capsys.readouterr().out      # no para, pero se ve
    h = C.historial_pasadas({"fecha": "1", "version_reglas": "v", "huella": "h", "acierto": {"prueba": 50.0}}, {"fecha": "2"})
    assert h[0]["acierto"] == {"prueba": 50.0}


def test_un_grupo_que_se_llama_como_un_genero_no_borra_ese_genero():
    """N9.585: «Outlaw Country» y «Dreamwave» son grupos; por ellos esas etiquetas dejaban de contar en 155 discos (Cody Jinks se quedaba fuera)."""
    from scraper.clasificar import nombres_propios
    tax = Taxonomia(TAX)
    discos = [disco(artista="Outlaw Country", sello="Third Man"), disco(artista="Country", sello="Roots / Sub Pop"), disco(artista=None, sello=None)]
    assert nombres_propios(discos, tax) == {"third man", "sub pop"}
    tax.ignorar |= nombres_propios(discos, tax)
    r = clasificar_disco(disco(artista="Cody Jinks", etiquetas_musicbrainz_bandcamp=["outlaw country"]), tax, {}, Counter(), {})
    assert r["subgeneros"] == ["outlaw-country"]


def test_un_disco_de_una_lista_de_lo_mejor_entra_sin_ser_de_nuestros_generos():
    """N9.665 (mensaje 597): sin familia y sin motivo de descarte; lo demás (EP según Deezer) sigue igual."""
    from scraper.clasificar import aplicar
    r = {"subgeneros": [], "familias_genericas": [], "familias_suman": [], "ignoradas": [], "evidencia": []}
    f = lambda rol="lista_anual", bastan=True, **k: aplicar({"fuentes": [{"id": "x", "rol": rol}], "requiere_subgenero": True, "etiquetas_originales": ["hip hop"], **k}, r, {}, TAX, "si_no_hay_subgeneros_claros", 2, bastan)
    assert f() == (set(), None)
    assert f(bastan=False)[1] and f("listado")[1] and "EP" in f(deezer={"tipo": "ep"})[1]


def test_lo_que_no_entra_se_guarda_con_su_motivo_y_sus_etiquetas(tmp_path, monkeypatch):
    base = {"titulo": "T", "fuentes": [{"id": "f"}], "fecha": "2026-01-02"}
    C = _entorno(tmp_path, monkeypatch, [
        {**base, "artista": "Dentro", "etiquetas_originales": ["alpha"]}, {**base, "artista": "Antiguo", "fecha": "2024-05-05", "etiquetas_originales": ["alpha"]},
        {**base, "artista": "Mixto", "requiere_subgenero": True, "etiquetas_originales": ["Raro"], "etiquetas_musicbrainz_bandcamp": ["polka"]}])
    C.main()
    import json
    from scraper import candidatos_io as por_mes
    fuera = {d["artista"]: d for d in json.loads((tmp_path / "descartados.json").read_text(encoding="utf-8"))}
    assert [d["artista"] for d in por_mes.leer(str(tmp_path / "discos.json"))] == ["Dentro"] and set(fuera) == {"Antiguo", "Mixto"}
    assert fuera["Antiguo"]["motivo"] == "clasificación: fuera de la ventana 2026-01-01 – 2026-12-31 (2024-05-05)"
    assert fuera["Mixto"]["motivo"] == C.MOTIVO_NO_NUESTRO and fuera["Mixto"]["etiquetas"] == ["Raro", "polka"]


def test_un_disco_con_tanto_ajeno_como_el_limite_ya_no_es_nuestro():
    """1,5 veces lo nuestro justas (32 discos reales están en el límite) y a partir de 4 puntos."""
    d = lambda n: {"artista": "X", "titulo": "Y", "etiquetas_originales": [], "etiquetas_extra": [{"etiqueta": "alpha", "origen": "deezer"}, *({"etiqueta": "hip hop", "origen": "theaudiodb"} for _ in range(n))]}
    ve = lambda n, minimo: clasificar_disco(d(n), _tax_min(generos_ajenos=["hip hop"], ajenos_min=minimo), {}, Counter(), {})["motivo_sin_subgenero"]
    assert (ve(2, 1), ve(3, 1), ve(3, 4), ve(4, 4)) == (None, "ajenos", None, "ajenos")
