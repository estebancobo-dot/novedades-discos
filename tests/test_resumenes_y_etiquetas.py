"""Textos que se ven en la web: resúmenes, nombres públicos, etiquetas, traducciones y confianza de la fecha."""


def test_resumen_sin_citas_ni_tienda():
    from scraper.config import cargar_config
    from scraper.web import resumen
    cfg = cargar_config()["web"]
    r = resumen(['"The rock legends return" (9/10- Rolling Stone). "Humdrum" (4/10 - The Arts desk)',
                 "their 16th studio album; producer: Jacknife Lee; See here; Vinyl; Deluxe Vinyl Box Set; Merch"], cfg)
    assert r == ["Their 16th studio album; producer: Jacknife Lee"]
    assert resumen(["corto"], cfg) == []


def test_nombre_publico_sin_descripcion_interna():
    from scraper.web import nombre_publico
    assert nombre_publico("Angry Metal Guy – reseñas") == "Angry Metal Guy"
    assert nombre_publico("Dying Scene (punk)") == "Dying Scene"
    assert nombre_publico("Louder (Classic Rock / Prog) – reseñas") == "Louder"
    assert nombre_publico("Radar de artistas (MusicBrainz)", {"nombre_web": "MusicBrainz"}) == "MusicBrainz"
    assert nombre_publico("Pitchfork") == "Pitchfork"


def test_traducciones_de_la_taxonomia():
    from scraper.web import _sub, _traducciones, _en_idiomas
    sd = {"nombre": "Cantautor", "nombre_en": "Singer-songwriter", "descripcion": "Canciones", "descripcion_en": "Songs"}
    s = _sub("cantautor", sd, "cantautores", ["es", "en"])
    assert s["nombre"] == "Cantautor" and s["i18n"] == {"en": {"nombre": "Singer-songwriter", "descripcion": "Songs"}}
    # sin traducción: no se exporta nada (la web usa el nombre principal)
    assert "i18n" not in _sub("aor", {"nombre": "AOR"}, "hardrock", ["es", "en"])
    assert _traducciones(["es"], nombre=_en_idiomas({"nombre": "x"}, "nombre", ["es"])) == {}


# ---- N9.81-D-D.3.7: casos esquina de scraper.web (sin datos reales ni red)
def test_cita_esquinas():
    from scraper.web.resenas import cita
    assert cita({"resenas": []}) is None and cita({"resenas": [{"nombre": "M", "nota": "8/10"}]}) is None      # sin frase
    sin_nota = cita({"resenas": [{"nombre": "M", "frase": "Muy bueno"}]})
    assert sin_nota == {"f": "Muy bueno", "m": "M"}                                                              # sin nota: no hay «n»
    larga = cita({"resenas": [{"nombre": "M", "frase": "palabra " * 80, "nota": "8/10"}]}, maximo=20)
    assert larga["f"].endswith("…") and len(larga["f"]) <= 21 and larga["n"] == 8.0


def test_etiquetas_visibles_esquinas():
    from types import SimpleNamespace
    from scraper.web.resenas import etiquetas_visibles
    tax = SimpleNamespace(alias={"outlaw country"}, genericas={"rock"})
    d = {"etiquetas_originales": ["Outlaw Country", "outlaw country", "ROCK", "Texas", "", "x" * 40, "Folk"],
         "etiquetas_musicbrainz_bandcamp": []}
    mapeo = {"folk": {"subgenero": "folk"}, "texas": {"subgenero": "ninguno"}}
    assert etiquetas_visibles(d, tax, mapeo) == ["Outlaw Country", "rock", "Folk"]       # sin repetidas, sin ruido, MAYÚSCULAS en minúsculas
    assert etiquetas_visibles(d, tax, mapeo, maximo=1) == ["Outlaw Country"]


def test_confianza_fecha_y_exactitud_con_fuentes_sin_lanzamiento(monkeypatch):
    from scraper.web import confianza
    monkeypatch.setattr(confianza, "_SIN_LANZAMIENTO", {"alta_f"})
    rol = sorted(confianza.ROLES_CON_FECHA_DE_LANZAMIENTO)[0]
    d = {"fecha": "2026-01-01", "fuentes": [{"id": "a", "rol": rol, "fecha": "2026-01-01"},
                                           {"id": "b", "rol": rol, "fecha": "2026-01-01"},
                                           {"id": "alta_f", "rol": rol, "fecha": "2026-01-01"},      # fecha de alta, no de salida: no cuenta
                                           {"id": "c", "rol": rol, "fecha": "2025-12-01"}]}
    assert confianza.confianza_fecha(d) == ("alta", 2)
    assert confianza.confianza_fecha({"fecha": "2026-01-01"}) == ("baja", 0)
    assert confianza.confianza_fecha({"fecha": "2026-01-01", "fecha_origen": "musicbrainz"}) == ("media", 1)
    assert confianza.confianza_fecha({"fecha": "2026-01-01", "fecha_origen": "musicbrainz", "fecha_exacta": False}) == ("baja", 0)
    assert confianza.exactitud_fuentes([d, {"fecha": "x", "fuentes": []}]) == {
        "a": {"con_fecha": 1, "coinciden": 1, "exactitud": 100.0}, "b": {"con_fecha": 1, "coinciden": 1, "exactitud": 100.0},
        "c": {"con_fecha": 1, "coinciden": 0, "exactitud": 0.0}}


def test_ids_sin_lanzamiento_lee_el_yaml_y_tolera_que_falte(monkeypatch):
    from scraper.web import confianza
    monkeypatch.setattr(confianza, "_SIN_LANZAMIENTO", None)
    monkeypatch.setattr(confianza, "cargar_yaml", lambda p: {"fuentes": [{"id": "x", "fecha_es": "alta"}, {"id": "y", "fecha_es": "lanzamiento"}]})
    assert confianza._ids_sin_lanzamiento() == {"x"}
    monkeypatch.setattr(confianza, "_SIN_LANZAMIENTO", None)
    monkeypatch.setattr(confianza, "cargar_yaml", lambda p: (_ for _ in ()).throw(OSError("no hay")))
    assert confianza._ids_sin_lanzamiento() == set()


def test_idiomas_en_html_esquinas(tmp_path):
    from scraper.web.idiomas import _idiomas_en_html
    _idiomas_en_html(str(tmp_path), ["es", "en"], "es")                      # sin index.html: no hace nada ni falla
    assert not (tmp_path / "index.html").exists()
    (tmp_path / "index.html").write_text('<html lang="x"><body></body></html>', encoding="utf-8")
    _idiomas_en_html(str(tmp_path), ["es", "en"], "es")
    t = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'lang="es" data-idiomas="es en" data-defecto="es"' in t
    _idiomas_en_html(str(tmp_path), ["es", "en"], "es")                      # repetir no cambia nada
    assert (tmp_path / "index.html").read_text(encoding="utf-8") == t


def test_textos_de_la_web_completos_y_sin_sobrantes():
    """22-dic: un texto que ya no se usaba paró la publicación en la puerta con las pruebas en verde. Aquí se ve al subir."""
    import yaml
    from scraper import validar as V
    from scraper.config import ruta
    with open(ruta("data/config.yaml"), encoding="utf-8") as f:
        c = type("C", (), {"config": yaml.safe_load(f), "web": {}})()
    r = V.idiomas_completos(c)
    assert r["estado"] == "ok", (r["detalle"], r["ejemplos"])


def test_el_nombre_de_una_lista_no_es_un_resumen():
    """N9.569: «Consequence: The 50 Best Albums of 2026» ya sale en «En listas de fin de año»; el resumen es lo que alguien cuenta del disco."""
    from scraper.web.resenas import resumen
    lista, texto = "Consequence: The 50 Best Albums of 2026", "Nashville-based folk trio’s fourth album; producer: Micah Tawlks"
    assert resumen([lista, texto], {}, {lista}) == [texto] and resumen([lista], {}, {lista}) == []
