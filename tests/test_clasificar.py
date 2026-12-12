"""Clasificación: alias, genéricas, mapeo, ignoradas, frontera, varias familias."""
from collections import Counter

from scraper.clasificar import Taxonomia, clasificar_disco

TAX = {
    "reglas": {"max_subgeneros": 3, "alias_en_texto_min_palabras": 2},
    "ignorar": ["vinyl"],
    "ignorar_regex": r"(?i)\b(album reviews?|news)\b",
    "familias": {
        "country": {"genericas": ["country"], "grupos": {"g": {
            "outlaw-country": {"nombre": "Outlaw", "alias": ["outlaw"]},
            "americana": {"nombre": "Americana", "alias": ["roots"]},
            "southern-rock": {"nombre": "Southern rock", "frontera": True, "tambien_en": ["hardrock"]},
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


def test_subgenero_en_varias_familias():
    tax = Taxonomia(TAX)
    assert tax.sub["southern-rock"]["familias"] == ["country", "hardrock"]
    assert tax.sub["southern-rock"]["frontera"]


def test_disco_sin_nada():
    r, desconocidas = clasificar(disco())
    assert r == {"subgeneros": [], "familias_genericas": [], "familias_suman": [], "puntos": {}} and not desconocidas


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
    datos["reglas"]["apoyo_minimo_relativo"] = 0          # sin la regla, sí entraría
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
    d = {"deezer": {"tipo": "single"}, "resenas": [{"fuente": "getreadytorock"}]}
    assert descarta_tipo_deezer(d)
    d["resenas"].append({"fuente": "louder"})
    assert not descarta_tipo_deezer(d)                 # dos revistas lo reseñan como álbum
    assert not descarta_tipo_deezer({"deezer": {"tipo": "album"}, "resenas": []})


def test_no_quedan_solo_subgeneros_frontera_si_hay_otro():
    from collections import Counter
    from scraper.clasificar import Taxonomia, clasificar_disco
    from scraper.config import cargar_yaml
    # con la lista para discos (5-dic) el power metal es «Heavy y power metal», de la familia Metal: ya no es frontera
    tax = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
    d = {"artista": "Temperance", "titulo": "Arcani", "etiquetas_originales": ["Power Metal", "Melodic Metal"],
         "etiquetas_musicbrainz_bandcamp": ["power metal", "symphonic metal", "heavy metal"]}
    subs = clasificar_disco(d, tax, {}, Counter(), {})["subgeneros"]
    assert subs[0] == "heavy-metal" and tax.sub["heavy-metal"]["familias"] == ["metal"]
    assert not any(sd["frontera"] for sd in tax.sub.values())
    # la regla sigue funcionando si un día vuelve a haber subgéneros frontera
    tax2 = Taxonomia({"familias": {"m": {"grupos": {"g": {"power-metal": {"frontera": True}, "heavy-metal": {}}}}}})
    d2 = {"artista": "A", "titulo": "B", "etiquetas_originales": ["Power Metal", "Power Metal"],
          "etiquetas_musicbrainz_bandcamp": ["heavy metal"]}
    subs2 = clasificar_disco(d2, tax2, {}, Counter(), {})["subgeneros"]
    assert "power-metal" in subs2 and "heavy-metal" in subs2


def test_familia_de_la_fuente_solo_sin_subgeneros_claros_de_otra():
    """29-nov (decidido por el usuario): una revista de country no mete en Country un disco de AOR."""
    from scraper.clasificar import familias_de
    tax = Taxonomia(TAX)
    assert familias_de(["aor"], {"country"}, tax) == {"hardrock"}
    assert familias_de(["aor"], {"country"}, tax, "siempre") == {"hardrock", "country"}
    assert "country" in familias_de(["southern-rock"], {"country"}, tax)       # solo frontera: cuenta la fuente
    assert familias_de([], {"country"}, tax) == {"country"}                      # sin subgéneros: la de la fuente
    assert familias_de(["americana"], {"country"}, tax) == {"country"}


def test_disco_danado_no_para_la_fase(tmp_path, monkeypatch):
    """T-C1: un registro roto se aparta con su motivo y los demás siguen."""
    import json
    import shutil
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
