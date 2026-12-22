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


def test_preparar_caa_reduce_las_pesadas():
    from io import BytesIO
    import os
    from PIL import Image
    im = Image.frombytes("RGB", (600, 600), os.urandom(600 * 600 * 3))
    b = BytesIO(); im.save(b, "JPEG", quality=95)
    grande = b.getvalue()
    assert len(grande) > 100_000
    assert len(portadas.preparar_caa(grande)) < len(grande)
    import pytest
    with pytest.raises(Exception):
        portadas.preparar_caa(b"x" * 600)


def test_retina_guarda_250_y_500():
    from io import BytesIO
    import os
    from PIL import Image
    im = Image.frombytes("RGB", (500, 500), os.urandom(500 * 500 * 3))
    b = BytesIO(); im.save(b, "JPEG", quality=95)
    normal, grande = portadas.preparar_retina(b.getvalue(), 100_000)
    assert Image.open(BytesIO(normal)).size == (250, 250)
    assert Image.open(BytesIO(grande)).size[0] == 500


def test_imagen_corrupta_se_apunta_en_sin(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    (tmp_path / "site_img_caa").mkdir()
    (tmp_path / "site_img_ext").mkdir()
    (tmp_path / "data").mkdir()
    mbid = "0" * 8 + "-0000-0000-0000-" + "0" * 12

    class R:
        headers = type("H", (), {"get_content_type": lambda s: "image/jpeg"})()
        def read(self): return b"x" * 2000                    # llega entera pero no es una imagen
    monkeypatch.setattr(portadas.urllib.request, "urlopen", lambda req, timeout=0: R())
    monkeypatch.setattr(portadas.time, "sleep", lambda s: None)
    cfg = {"portadas": {"intervalo": 0, "retina": True}, "rutas": {"discos": "d.json"}}
    (tmp_path / "d.json").write_text(json.dumps([{"portada": f"https://coverartarchive.org/release-group/{mbid}/front-250"}]))
    monkeypatch.setattr(portadas, "cargar_config", lambda: cfg)
    monkeypatch.setattr(portadas, "copiar_ext", lambda *a: 0)
    portadas.main()
    assert mbid in json.load(open(tmp_path / "data_portadas_sin.json"))


def test_reducir_existentes_baja_las_pesadas(tmp_path):
    from io import BytesIO
    import os
    from PIL import Image
    b = BytesIO(); Image.frombytes("RGB", (900, 900), os.urandom(900 * 900 * 3)).save(b, "JPEG", quality=95)
    (tmp_path / "a.jpg").write_bytes(b.getvalue())
    antes, despues, n = portadas.reducir_existentes(str(tmp_path), 100_000)
    assert n == 1 and despues < antes and (tmp_path / "a.jpg").stat().st_size < antes
