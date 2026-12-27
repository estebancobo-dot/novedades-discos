"""De dónde sale cada portada (scraper/portadas.py) y que la carga no copia ninguna: eso es de scraper/portadas_anio.py. Sin red."""
import json
import os
import re

from scraper import portadas, portadas_anio


def test_la_carga_solo_baja_las_listas(tmp_path, monkeypatch):
    """N9.503 y N9.681: las copia el repositorio de su año, a su ritmo."""
    pedidas = []

    class Nav:
        def get(self, url, **kw):
            pedidas.append(url)
            return type("R", (), {"texto": json.dumps({"a" * 16: 800} if "indice" in url else {"a" * 16: "aabbcc"} if "tonos" in url else {})})()
    monkeypatch.setattr(portadas_anio, "navegador", lambda cfg: Nav())
    monkeypatch.setattr(portadas_anio, "ruta", lambda r: str(tmp_path / "l.json"))
    assert portadas.main() == 0 and pedidas and all(re.search(r"/portadas-\d{4}/(indice|tonos|ediciones)\.json$", u) for u in pedidas)
    assert json.loads((tmp_path / "l.json").read_text())["2026"] == {"a" * 16: "aabbcc"}


def test_nombres_y_fuentes():
    dz = "https://cdn-images.dzcdn.net/images/cover/" + "a" * 32 + "/250x250-000000-80-0-0.jpg"
    assert portadas.fuente_pequena("https://r.example/a.jpg", {"portada": dz}) == "https://r.example/a.jpg"       # mensaje 686: Deezer, la última
    assert portadas.fuente_pequena(dz, {"portada": dz}) == portadas.fuente_pequena(None, {"portada": dz}) == portadas.fuente_pequena(dz, None) == dz
    assert portadas.fuente_pequena("https://f4.bcbits.com/img/a123_10.jpg", None) == "https://f4.bcbits.com/img/a123_2.jpg"
    assert portadas.fuente_pequena("img/caa/x.jpg", None) is None and portadas.fuente_pequena(None, None) is None
    assert re.fullmatch(r"[0-9a-f]{16}", portadas.nombre_propia(dz))
    assert portadas.url_de_descarga("https://r.example/a-250x250.jpg") == "https://r.example/a.jpg"          # N9.596


def test_ninguna_portada_se_pide_fuera_de_la_capa_de_red():
    """N9.81-A8: ritmo, robots.txt y bloqueos los decide scraper/http.py para todos."""
    from scraper.config import RAIZ
    for f in ("portadas.py", "portadas_anio.py", "portadas_diarias.py"):
        t = open(os.path.join(RAIZ, "scraper", f), encoding="utf-8").read()
        assert "urllib.request" not in t and "requests" not in t, f
