"""N9.503: portadas de cada año en su repositorio, solo de Cover Art Archive, reanudable y sin insistir cuando el sitio pide parar."""
import datetime as dt
import io
import json

from PIL import Image, ImageCms

from scraper import portadas_anio
from scraper.config import cargar_config, codigo_web
from scraper.http import Bloqueado, EstadoHTTP
from scraper.portadas_anio import cola_del_anio, copiar, copias, navegador

A, B, C = ("a" * 8 + "-0000-0000-0000-" + x * 12 for x in "123")
HOY = dt.date(2026, 12, 22)
caa = lambda i: f"https://coverartarchive.org/release-group/{i}/front-250"
DISCOS = [{"fecha": "2025-01-01", "portada": caa(A), "resenas": []}, {"fecha": "2025-02-01", "portada": caa(B), "resenas": [1, 2]},
          {"fecha": "2026-02-01", "portada": caa(C), "resenas": [1]}, {"fecha": "2025-03-01", "portada": "https://cdn-images.dzcdn.net/images/cover/x/250x250.jpg"}]
PC = cargar_config()["portadas_anio"]


def _foto(lado):
    b = io.BytesIO()
    Image.new("RGB", (lado, lado), "red").save(b, "jpeg")
    return b.getvalue()


def test_la_cola_es_del_anio_sin_deezer_y_los_mas_resenados_primero():
    assert cola_del_anio(DISCOS, ["2025"], {}, {}, HOY, 60) == [B, A]
    assert cola_del_anio(DISCOS, ["2025"], {B: 800}, {A: "2026-12-01"}, HOY, 60) == []
    assert cola_del_anio(DISCOS, ["2025"], {B: 800}, {A: "2026-01-01"}, HOY, 60) == [A]


class Nav:
    def __init__(self, contesta):
        self.contesta, self.pedidas = contesta, []

    def flujo(self, url):
        self.pedidas.append(url)
        x = self.contesta(url)
        if isinstance(x, Exception):
            raise x
        return type("R", (), {"content": x, "close": lambda s: None})()


def test_copia_dos_tamanos_no_agranda_y_no_repite(tmp_path):
    nav = Nav(lambda u: _foto(1200 if B in u else 600))
    r = copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY)
    assert r["hechas"] == 2 and r["quedan"] == 0 and json.loads((tmp_path / "indice.json").read_text()) == {A: 600, B: 800}
    lado = lambda i, n: Image.open(tmp_path / "p" / i[:2] / f"{i}-{n}.avif").size
    assert lado(B, 400) == (400, 400) and lado(B, 800) == (800, 800) and lado(A, 800) == (600, 600)
    copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY)
    assert len(nav.pedidas) == 2


def test_el_perfil_de_color_se_aplica_y_no_viaja_y_las_ya_copiadas_con_el_se_rehacen(tmp_path):
    p3 = io.BytesIO()
    perfil = ImageCms.ImageCmsProfile(ImageCms.createProfile("LAB")).tobytes()      # un perfil que no es del tipo de la foto (lo que pasaba con los de imprenta)
    Image.new("RGB", (900, 900), "red").save(p3, "jpeg", icc_profile=perfil)
    cmyk = io.BytesIO()
    Image.new("CMYK", (900, 900), (0, 255, 255, 0)).save(cmyk, "jpeg", icc_profile=b"x" * 300_000)
    for datos in (p3.getvalue(), cmyk.getvalue()):
        pequena, grande, lado = copias(datos, (400, 800), 50)
        assert lado == 800 and len(pequena) < 5000 and not Image.open(io.BytesIO(grande)).info.get("icc_profile")
        r, g, b = Image.open(io.BytesIO(pequena)).convert("RGB").getpixel((200, 200))
        assert r > 200 and g < 60 and b < 60
    nav = Nav(lambda u: _foto(1200))
    copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY)
    mala = tmp_path / "p" / A[:2] / f"{A}-400.avif"
    mala.write_bytes(mala.read_bytes() + b"0" * 500_000)
    r = copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY)
    assert r["hechas"] == 1 and A in nav.pedidas[-1] and mala.stat().st_size < PC["pequena_max_bytes"]
    mala.write_bytes(mala.read_bytes() + b"0" * 500_000)          # 24-dic: quedó una en portadas-2026 porque su disco ya no está en la lista
    assert copiar(str(tmp_path), [], ["2025"], PC, nav, HOY)["hechas"] == 1 and mala.stat().st_size < PC["pequena_max_bytes"]


def test_un_bloqueo_para_y_un_404_se_apunta(tmp_path):
    nav = Nav(lambda u: EstadoHTTP("caa", 404) if B in u else Bloqueado("caa: HTTP 429"))
    muchos = DISCOS + [{"fecha": "2025-01-01", "portada": caa(f"{n:08d}-0000-0000-0000-000000000000")} for n in range(20)]
    r = copiar(str(tmp_path), muchos, ["2025"], {**PC, "a_la_vez": 1}, nav, HOY)
    assert "429" in r["parado"] and r["sin"] == 1 and r["hechas"] == 0 and len(nav.pedidas) <= 3
    assert list(json.loads((tmp_path / "sin.json").read_text())) == [B]


def test_ritmo_y_429_los_cumple_el_modulo_comun():
    nav = navegador(cargar_config())
    assert nav._intervalo("coverartarchive.org") >= 3 and nav.p["reintentos_429"] == 0 and nav.robots


def test_guarda_el_color_medio_de_cada_portada(tmp_path):
    copiar(str(tmp_path), DISCOS, ["2025"], PC, Nav(lambda u: _foto(900)), HOY)
    tonos = json.loads((tmp_path / "tonos.json").read_text())
    assert set(tonos) == {A, B} and all(t.startswith("f") and len(t) == 6 for t in tonos.values())


def test_bajar_listas_conserva_la_anterior_si_un_repositorio_no_contesta(tmp_path, monkeypatch):
    monkeypatch.setattr(portadas_anio, "ruta", lambda r: str(tmp_path / "listas.json"))
    (tmp_path / "listas.json").write_text(json.dumps({"2026": {C: "aabbcc"}}))

    class N:
        def get(self, url, **kw):
            if "2026" in url or "tonos" in url:
                raise ConnectionError("caido")
            return type("R", (), {"texto": json.dumps({A: 800})})()
    assert portadas_anio.bajar_listas(cargar_config(), N()) == 2
    assert json.loads((tmp_path / "listas.json").read_text()) == {"2025": {A: ""}, "2026": {C: "aabbcc"}}



def test_la_web_usa_la_copia_del_anio_y_si_no_esta_sigue_como_antes(tmp_path, monkeypatch):
    from scraper import web
    from scraper.web import comun, portadas as wp
    monkeypatch.setattr(comun, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()
    (tmp_path / "data/portadas_anio.json").write_text(json.dumps({"2025": {A: "aabbcc"}}))
    dz = {"portada": "https://cdn-images.dzcdn.net/images/cover/x/250x250-000000-80-0-0.jpg"}
    base = f"{PC['base']}2025/p/{A[:2]}/{A}"
    assert web._portadas(caa(A), dz) == (f"{base}-400.avif", f"{base}-800.avif")
    assert "dzcdn" in web._portadas(caa(B), dz)[0]
    corta = web.compactar_portada(f"{base}-400.avif")
    assert corta == f"pa:2025/{A}" and web.expandir_portada(corta) == f"{base}-400.avif"
    assert web.srcset_portada(f"{base}-400.avif") == f"{base}-400.avif 400w, {base}-800.avif 800w"
    assert web.tono(corta) == web.tono(f"{base}-400.avif") == "aabbcc" and wp.es_nuestra(f"{base}-400.avif")
    assert web.portada_permitida(f"{base}-400.avif", web.hosts_imagen())
    assert comun._absoluta(f"{base}-800.avif") == f"https://coverartarchive.org/release-group/{A}/front-500"      # WhatsApp y RSS no abren AVIF


def test_la_direccion_es_la_misma_en_la_web():
    assert f'PORTADAS_ANIO = "{PC["base"]}"' in codigo_web()


def test_la_direccion_de_muchas_portadas_lee_la_configuracion_una_vez(monkeypatch):
    """22-dic: con 9.342 portadas propias se leía `config.yaml` una vez por portada y rehacer la portada de la web tardaba minutos."""
    from scraper.web import portadas
    veces, leer = [], portadas.cargar_yaml
    monkeypatch.setattr(portadas, "cargar_yaml", lambda r: veces.append(r) or leer(r))
    monkeypatch.setattr(portadas, "_LISTAS", {})
    urls = {portadas.expandir_portada(f"pa:2026/{A[:-3]}{n:03d}") for n in range(50)}
    assert len(urls) == 50 and all(u.startswith("https://") for u in urls) and len(veces) == 1


def test_cada_fallo_dice_de_que_es(tmp_path, capsys):
    nav = Nav(lambda u: EstadoHTTP("caa", 500) if B in u else b"esto no es una foto")
    r = copiar(str(tmp_path), DISCOS, ["2025"], {**PC, "a_la_vez": 1}, nav, HOY)
    assert r["fallos"] == 2 and r["motivos"] == {"HTTP 500": 1, "UnidentifiedImageError": 1}
    assert f"{B}: HTTP 500" in capsys.readouterr().out
