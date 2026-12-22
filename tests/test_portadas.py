"""portadas: una revista que responde 403/429/503 deja de recibir peticiones y no se apunta como «sin»."""
import datetime as dt
import json
import urllib.error

from scraper import portadas


def _http(code):
    return urllib.error.HTTPError("http://x", code, "x", {}, None)


def test_bloqueo_detiene_el_sitio(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    (tmp_path / "site_img_ext").mkdir()
    llamadas = []

    def falso(req, timeout=0):
        llamadas.append(req.full_url)
        raise _http(403)
    monkeypatch.setattr(portadas.urllib.request, "urlopen", falso)
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    discos = [{"portada": f"https://revista.example/{i}.jpg"} for i in range(5)] + \
             [{"portada": "https://otra.example/a.jpg"}]
    portadas.copiar_ext(discos, {"portadas": {"intervalo": 0}}, dt.date(2026, 12, 12))
    assert sum("revista.example" in u and not u.endswith("robots.txt") for u in llamadas) == 1      # una sola petición al sitio bloqueado
    assert any("otra.example" in u for u in llamadas)              # los demás siguen
    sin = json.load(open(tmp_path / "data_portadas_ext_sin.json"))
    assert sin == {}                                               # el bloqueo no se apunta


def test_fallo_de_red_no_apunta(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    (tmp_path / "site_img_ext").mkdir()

    def falso(req, timeout=0):
        raise urllib.error.URLError("sin red")
    monkeypatch.setattr(portadas.urllib.request, "urlopen", falso)
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    portadas.copiar_ext([{"portada": "https://r.example/1.jpg"}], {"portadas": {"intervalo": 0}}, dt.date(2026, 12, 12))
    assert json.load(open(tmp_path / "data_portadas_ext_sin.json")) == {}


def test_revista_con_robots_o_imagen_ilegible(tmp_path, monkeypatch):
    """N9.502: robots.txt también vale para las portadas de revistas, y una imagen que no se abre se apunta (antes se tomaba por fallo de red y se repetía siempre)."""
    import io
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    (tmp_path / "site_img_ext").mkdir()
    pedidas = []

    def falso(req, timeout=0):
        u = req.full_url
        if u.endswith("robots.txt"):
            return io.BytesIO(b"User-agent: *\nDisallow: /" if "vetada" in u else b"")
        pedidas.append(u)
        return io.BytesIO(b"esto no es una imagen")
    monkeypatch.setattr(portadas.urllib.request, "urlopen", falso)
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    mala = "https://abierta.example/1.jpg"
    portadas.copiar_ext([{"portada": "https://vetada.example/1.jpg"}, {"portada": mala}], {"portadas": {"intervalo": 0}}, dt.date(2026, 12, 22))
    assert pedidas == [mala]
    assert json.load(open(tmp_path / "data_portadas_ext_sin.json")) == {portadas.nombre_ext(mala): "2026-12-22"}


def test_guardar_atomico(tmp_path):
    d = str(tmp_path / "a.jpg")
    portadas.guardar_atomico(d, b"abc")
    assert open(d, "rb").read() == b"abc" and not (tmp_path / "a.jpg.tmp").exists()


def test_la_carga_no_pide_nada_a_cover_art_archive(tmp_path, monkeypatch):
    """N9.503: esas portadas las copia el repositorio de su año, a su ritmo; la carga solo baja las listas."""
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    pedidas = []
    monkeypatch.setattr(portadas.urllib.request, "urlopen", lambda req, timeout=0: pedidas.append(req.full_url))
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    cfg = {"portadas": {"intervalo": 0, "propias_fuera_ventana": True}, "rutas": {"discos": "d.json"}}
    (tmp_path / "d.json").write_text(json.dumps([{"fecha": dt.date.today().isoformat(), "resenas": [{}],
                                                  "portada": "https://coverartarchive.org/release-group/" + "0" * 8 + "-0000-0000-0000-" + "0" * 12 + "/front-250"}]))
    monkeypatch.setattr(portadas, "cargar_config", lambda: cfg)
    assert portadas.main() == 0 and pedidas == []
