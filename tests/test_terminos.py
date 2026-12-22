"""N9.322: registro de términos de uso por servicio (data/terminos.yaml) y que lo que Deezer prohíbe copiar no llegue a la web."""
import datetime as dt

import yaml

from scraper import validar
from scraper.config import cargar_yaml

HOY = dt.date(2026, 12, 21)
T = {"revision_max_dias": 400, "por_defecto": {"uso": "x", "revisado": "2026-12-01"},
     "dominios": {"deezer.com": {"uso": "x", "revisado": "2026-12-01", "no_publicar": ["radar_deezer.json"]}}}


def test_cada_fuente_activa_del_repo_tiene_terminos_revisados():
    fuentes = {f["id"]: f for f in cargar_yaml("data/fuentes.yaml")["fuentes"]}
    assert validar.terminos_pendientes(fuentes, cargar_yaml("data/terminos.yaml"), HOY) == []
    dom, t = validar.terminos_de(fuentes["radar_deezer"], cargar_yaml("data/terminos.yaml"))
    assert dom == "deezer.com" and "radar_deezer.json" in t["no_publicar"]


def test_cada_servicio_de_enriquecido_tiene_sus_terminos():
    """N9.416: TheAudioDB, Discogs, Wikidata… no están en fuentes.yaml y nadie veía que faltaban sus condiciones."""
    from scraper.config import cargar_config
    apis, ter = cargar_config()["peticiones"]["apis_documentadas"], cargar_yaml("data/terminos.yaml")
    assert len(apis) > 8 and validar.terminos_pendientes({}, ter, HOY, None, apis) == []
    ter["dominios"].pop("theaudiodb.com")
    assert validar.terminos_pendientes({}, ter, HOY, None, apis) == ["https://www.theaudiodb.com/api/v1/json/: sin términos en data/terminos.yaml"]


def test_falta_fecha_o_esta_caducada():
    f = {"a": {"id": "a", "web": "https://www.deezer.com"}, "b": {"id": "b", "web": "https://revista.com"}}
    assert validar.terminos_pendientes(f, T, HOY) == []
    malo = yaml.safe_load(yaml.safe_dump(T))
    malo["dominios"]["deezer.com"]["revisado"] = "2024-01-01"
    malo["por_defecto"].pop("revisado")
    m = validar.terminos_pendientes(f, malo, HOY)
    assert any("deezer.com" in x and "revisados hace" in x for x in m) and any("falta la fecha" in x for x in m)
    assert validar.terminos_pendientes(f, {"dominios": {}}, HOY) == ["a: sin términos en data/terminos.yaml", "b: sin términos en data/terminos.yaml"]


def test_el_fichero_de_deezer_en_site_falla(tmp_path):
    f = {"a": {"id": "a", "web": "https://www.deezer.com"}}
    (tmp_path / "data").mkdir()
    assert validar.terminos_pendientes(f, T, HOY, str(tmp_path)) == []
    (tmp_path / "data" / "radar_deezer.json").write_text("{}")
    assert len(validar.terminos_pendientes(f, T, HOY, str(tmp_path))) == 1


def test_la_publicacion_no_trae_la_cache_de_deezer():
    wf = open(".github/workflows/publicar.yml", encoding="utf-8").read()
    assert "--excluir=data/cache/radar_deezer.json" in wf
    assert "--excluir=data/cache/http/" in wf          # N9.81-D-D.7.3-2: 127.000 páginas guardadas que publicar no usa
