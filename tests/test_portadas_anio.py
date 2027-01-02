"""N9.503 y N9.681: portadas de cada año en su repositorio, enteras, nunca de Deezer, reanudable y sin insistir cuando un sitio pide parar."""
import datetime as dt
import io
import json
import os

from PIL import Image, ImageCms

from scraper import fotos, imagenes, portadas_anio
from scraper.config import cargar_config
from scraper.http import Bloqueado, EstadoHTTP, Prohibido
from scraper.portadas import nombre_propia
from scraper.portadas_anio import cola_del_anio, copiar, copias, navegador, webs_apagadas

A, B, C = ("a" * 8 + "-0000-0000-0000-" + x * 12 for x in "123")
HOY = dt.date(2026, 12, 22)
caa = lambda i: f"https://coverartarchive.org/release-group/{i}/front-250"
DISCOS = [{"fecha": "2025-01-01", "portada": caa(A), "resenas": []}, {"fecha": "2025-02-01", "portada": caa(B), "resenas": [1, 2]},
          {"fecha": "2026-02-01", "portada": caa(C), "resenas": [1]}, {"fecha": "2025-03-01", "portada": "https://cdn-images.dzcdn.net/images/cover/x/250x250.jpg"}]
PC = cargar_config()["portadas_anio"]


def _foto(ancho, alto=None):
    b = io.BytesIO()
    Image.new("RGB", (ancho, alto or ancho), "red").save(b, "jpeg")
    return b.getvalue()


def test_la_cola_es_del_anio_sin_deezer_y_los_mas_resenados_primero():
    cola = lambda hechas, sin: list(cola_del_anio(DISCOS, ["2025"], hechas, sin, HOY, PC))
    assert cola({}, {}) == [B, A] and cola({B: 800}, {A: "2026-12-01"}) == [] and cola({B: 800}, {A: "2026-01-01"}) == [A]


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
    monkeypatch.setattr(portadas_anio, "ruta", lambda r: str(tmp_path / ("listas.json" if "anio" in r else "fallos.json")))
    (tmp_path / "fallos.json").write_text(json.dumps({"2026": {B: "2026-12-01"}}))
    (tmp_path / "listas.json").write_text(json.dumps({"2026": {C: "aabbcc"}}))

    class N:
        def get(self, url, **kw):
            if "2026" in url or "tonos" in url or "ediciones" in url:
                raise ConnectionError("caido")
            return type("R", (), {"texto": json.dumps({A: 800} if "indice" in url else {B: "2026-12-20"})})()
    assert portadas_anio.bajar_listas(cargar_config(), N()) == 2
    assert json.loads((tmp_path / "listas.json").read_text()) == {"2025": {A: "||800"}, "2026": {C: "aabbcc"}}
    assert json.loads((tmp_path / "fallos.json").read_text()) == {"2025": {B: "2026-12-20"}, "2026": {B: "2026-12-01"}}



def test_la_lista_dice_el_lado_de_cada_una_y_cuales_son_pequenas(tmp_path, monkeypatch):
    chica, buena = "c" * 16, "b" * 16

    class N:
        def get(self, url, **kw):
            if "ediciones" in url:
                raise ConnectionError("caido")
            return type("R", (), {"texto": json.dumps({A: 300, chica: 399, buena: 400} if "indice" in url else {chica: "aabbcc"})})()
    monkeypatch.setattr(portadas_anio, "ruta", lambda r: str(tmp_path / ("listas.json" if "anio" in r else "fallos.json")))
    portadas_anio.bajar_listas(cargar_config(), N())
    lista = json.loads((tmp_path / "listas.json").read_text())
    assert lista["2025"] == {A: "||300", chica: "aabbcc||399", buena: "||400"}
    c = fotos.Copias({**lista, "2026": {B: "aabbcc||299", C: "aabbcc", "d" * 16: ""}}, pc=PC)
    assert {i for i in c.ids if c.pequena(i)} == {chica, B}, "de Cover Art Archive, desde 300; las de una lista anterior al 2-ene, que no decía el lado, son de las grandes"


def test_la_web_usa_la_copia_del_anio_y_si_no_esta_sigue_como_antes(tmp_path, monkeypatch):
    from scraper import web
    from scraper.web import comun, portadas as wp
    monkeypatch.setattr(comun, "ruta", lambda r: str(tmp_path / r))
    (tmp_path / "data").mkdir()
    (tmp_path / "data/portadas_anio.json").write_text(json.dumps({"2025": {A: "aabbcc"}}))
    dz = {"portada": "https://cdn-images.dzcdn.net/images/cover/x/250x250-000000-80-0-0.jpg"}
    base = f"{imagenes.repositorio('2025')}/p/{A[:2]}/{A}"
    ver = lambda u, dz: tuple(wp.portadas({"portada": u, "deezer": dz})[k] for k in ("portada", "portada_grande"))
    assert ver(caa(A), dz) == (f"{base}-400.avif", f"{base}-800.avif")
    assert ver(caa(B), dz)[0] == caa(B)                       # sin copia aún: la de Cover Art Archive; Deezer, la última (mensaje 737)
    corta = web.compactar_portada(f"{base}-400.avif")
    assert corta == f"pa:2025/{A}" and web.expandir_portada(corta) == f"{base}-400.avif"
    assert web.srcset_portada(f"{base}-400.avif") == f"{base}-400.avif 400w, {base}-800.avif 800w"
    assert web.tono(corta) == web.tono(f"{base}-400.avif") == "aabbcc" and wp.es_nuestra(f"{base}-400.avif")
    assert web.portada_permitida(f"{base}-400.avif")
    # N9.681: igual con una de revista; una foto de Deezer se enseña desde Deezer aunque hubiera una copia vieja
    i, dz_id = nombre_propia(RV), nombre_propia(dz["portada"])
    (tmp_path / "data/portadas_anio.json").write_text(json.dumps({"2025": {A: "aabbcc"}, "2026": {i: "112233", dz_id: ""}}))
    os.utime(tmp_path / "data/portadas_anio.json", (1, 1))
    propia = f"{imagenes.repositorio('2026')}/p/{i[:2]}/{i}"
    assert ver(RV, None) == (f"{propia}-400.avif", f"{propia}-800.avif") == ver(RV, dz) and ver(None, dz)[0] == dz["portada"]
    # mensajes 686 y 693: nuestra copia, siempre antes que Deezer; la pequeña de una revista, solo si no hay otra
    (tmp_path / "data/portadas_anio.json").write_text(json.dumps({"2026": {i: "112233||350"}}))
    os.utime(tmp_path / "data/portadas_anio.json", (2, 2))
    assert ver(RV, dz)[0] == dz["portada"] and ver(RV, None)[0] == f"{propia}-400.avif" and web.tono(f"{propia}-400.avif") == "112233"
    corta = web.compactar_portada(f"{propia}-400.avif")
    assert corta == f"pa:2026/{i}" and web.expandir_portada(corta) == f"{propia}-400.avif" and web.tono(corta) == "112233"
    assert comun._absoluta(f"{propia}-800.avif") == f"{propia}-500.jpg"
    assert comun._absoluta(f"{base}-800.avif") == f"https://coverartarchive.org/release-group/{A}/front-500"      # WhatsApp y RSS no abren AVIF


def test_las_copias_de_antes_apuntan_tambien_su_lado_corto(tmp_path):
    """N9.691: una foto del grupo de 900×618 constaba como de 800 y se enseñaba en lugar de la portada."""
    i = nombre_propia(RV)
    (tmp_path / "p" / i[:2]).mkdir(parents=True)
    Image.new("RGB", (800, 549), "red").save(tmp_path / "p" / i[:2] / f"{i}-800.avif")
    (tmp_path / "indice.json").write_text(json.dumps({i: 800, A: 800}))
    copiar(str(tmp_path), [], ["2025"], PC, Nav(lambda u: EstadoHTTP("caa", 404)), HOY)
    assert json.loads((tmp_path / "indice.json").read_text()) == {i: 549, A: 800}


def test_cada_fallo_dice_de_que_es(tmp_path, capsys):
    nav = Nav(lambda u: EstadoHTTP("caa", 500) if B in u else b"esto no es una foto")
    r = copiar(str(tmp_path), DISCOS, ["2025"], {**PC, "a_la_vez": 1}, nav, HOY)
    assert r["fallos"] == 2 and r["motivos"] == {"HTTP 500": 1, "UnidentifiedImageError": 1}
    assert f"{B}: HTTP 500" in capsys.readouterr().out


BC, RV = "https://f4.bcbits.com/img/a123_2.jpg", "https://revista.example/wp/portada-300x300.jpg"
OTRAS = [{"fecha": "2025-01-01", "portada": BC}, {"fecha": "2025-01-02", "portada": RV}]


def test_las_de_bandcamp_y_las_de_la_resena_se_copian_por_la_misma_via(tmp_path):
    """N9.681: antes iban aparte, a 600 px y con un tope de peso que dejaba las de mucho detalle en 433."""
    nav = Nav(lambda u: EstadoHTTP("revista", 404) if u.endswith("portada.jpg") else _foto(1200))
    r = copiar(str(tmp_path), OTRAS, ["2025"], {**PC, "a_la_vez": 1}, nav, HOY)
    assert r["hechas"] == 2 and nav.pedidas == ["https://revista.example/wp/portada.jpg", RV, "https://f4.bcbits.com/img/a123_10.jpg"]      # la mayor; si no está, la que enlaza la revista
    i = nombre_propia(BC)
    assert {p.name for p in (tmp_path / "p" / i[:2]).iterdir()} == {f"{i}-400.avif", f"{i}-800.avif", f"{i}-500.jpg"}
    assert Image.open(tmp_path / "p" / i[:2] / f"{i}-500.jpg").size == (500, 500)
    assert copiar(str(tmp_path), OTRAS, ["2025"], PC, nav, HOY)["quedan"] == 0 and len(nav.pedidas) == 3


def test_la_tira_que_recorta_la_revista_se_cambia_por_la_portada_entera():
    f = "https://klofmag.com/wp-content/uploads/2025/01/cropped-onilu.jpg"
    assert fotos.de_disco({"portada": f})[0]["bajar"] == [f.replace("cropped-", ""), f]


def test_si_la_revista_no_deja_se_usa_la_copia_que_ya_habia_y_las_demas_siguen(tmp_path):
    i, j = nombre_propia(RV), nombre_propia(RV.replace("portada", "otra"))
    mas = [*OTRAS, {"fecha": "2025-01-03", "portada": RV.replace("portada", "otra")}]
    for error in (Bloqueado("revista: HTTP 403"), Prohibido("robots.txt"), EstadoHTTP("revista", 404)):
        carpeta = tmp_path / type(error).__name__
        nav = Nav(lambda u, e=error: _foto(600) if u == f"{PC['copias_antiguas']}{i}.webp" else EstadoHTTP("nuestra", 404) if u == f"{PC['copias_antiguas']}{j}.webp"
                  else e if "revista" in u else _foto(1200))
        carpeta.mkdir()
        r = copiar(str(carpeta), mas, ["2025"], {**PC, "a_la_vez": 1}, nav, HOY)
        assert r["hechas"] == 2 and r["parado"] is None and json.loads((carpeta / "indice.json").read_text()) == {i: 600, nombre_propia(BC): 800}
        assert len([u for u in nav.pedidas if "revista" in u]) == {"Bloqueado": 1, "Prohibido": 2, "EstadoHTTP": 4}[type(error).__name__]      # a la que bloquea no se le insiste
    nav = Nav(lambda u: _foto(600))
    (tmp_path / "x").mkdir()
    copiar(str(tmp_path / "x"), OTRAS, ["2025"], PC, nav, HOY, apagadas={"revista.example"})
    assert not any("revista" in u for u in nav.pedidas)
    assert "metalplanetmusic.com" in webs_apagadas() and "americana-uk.com" not in webs_apagadas()


def test_ninguna_portada_se_recorta_y_las_recortadas_de_antes_se_rehacen(tmp_path):
    """N9.681: a «Eons» de Mighty Old Redwood (804 × 1200) el recorte le quitaba el nombre del grupo."""
    peq, gra, lado = copias(_foto(804, 1200), (400, 800), 50)
    assert Image.open(io.BytesIO(peq)).size == (268, 400) and Image.open(io.BytesIO(gra)).size == (536, 800) and lado == 536      # lo que mide es su lado corto (N9.691)
    nav = Nav(lambda u: (_foto(168, 250) if A in u else _foto(250, 245)) if u.endswith("-250") else _foto(804, 1200))
    copiar(str(tmp_path), DISCOS, ["2025"], PC, Nav(lambda u: _foto(1200)), HOY)
    (tmp_path / "enteras.json").unlink()                      # como las 16.800 de antes: no se sabe si están enteras
    r = copiar(str(tmp_path), DISCOS, ["2025"], {**PC, "a_la_vez": 1}, nav, HOY)
    assert (r["hechas"], r["miradas"], r["quedan"], r["por_mirar"]) == (1, 1, 0, 0) and nav.pedidas == [caa(A), caa(A).replace("-250", "-1200"), caa(B)]
    assert Image.open(tmp_path / "p" / A[:2] / f"{A}-800.avif").size == (536, 800) and Image.open(tmp_path / "p" / B[:2] / f"{B}-800.avif").size == (800, 800)
    copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY)
    assert len(nav.pedidas) == 3


def test_la_de_la_edicion_digital_sustituye_a_la_foto_del_cd_y_no_se_repite(tmp_path):
    """A ya estaba copiada de la foto del CD y B es nueva; la edición digital de B no contesta con una foto: se queda la del disco."""
    nav = Nav(lambda u: EstadoHTTP("coverartarchive.org", 404) if "release/dig-b" in u else _foto(900 if "release/" in u else 600))
    copiar(str(tmp_path), DISCOS[:1], ["2025"], PC, nav, HOY)
    ver = lambda n: json.loads((tmp_path / n).read_text())
    assert ver("ediciones.json") == {} and ver("indice.json") == {A: 600}
    nav.pedidas.clear()
    r = copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY, digitales={A: "dig-a", B: "dig-b", C: "dig-c"})
    assert sorted(nav.pedidas) == sorted(["https://coverartarchive.org/release/dig-b/front-1200", caa(B).replace("250", "1200"), "https://coverartarchive.org/release/dig-a/front-1200"])
    assert ver("ediciones.json") == {A: "dig-a", B: ""} and ver("indice.json") == {A: 800, B: 600} and r["quedan"] == 0 and set(ver("tonos.json")) == {A, B}
    nav.pedidas.clear()
    copiar(str(tmp_path), DISCOS, ["2025"], PC, nav, HOY, digitales={A: "dig-a", B: "dig-b"})
    assert nav.pedidas == []


def test_si_la_foto_es_pequena_se_miran_todas_sus_ediciones_una_vez_y_se_queda_la_mayor(tmp_path):
    """N9.596: la de A salió de 250 px (borrosa); de sus tres ediciones, una no contesta con foto y la tercera es la más grande."""
    lados = {"ed-1": 200, "ed-3": 700}
    nav = Nav(lambda u: EstadoHTTP("coverartarchive.org", 404) if "ed-2" in u else _foto(next((x for e, x in lados.items() if e in u), 250)))
    copiar(str(tmp_path), DISCOS[:1], ["2025"], PC, nav, HOY, digitales={A: "ed-1"})
    ver = lambda n: json.loads((tmp_path / n).read_text())
    assert ver("indice.json") == {A: 200}
    nav.pedidas.clear()
    r = copiar(str(tmp_path), DISCOS[:1], ["2025"], PC, nav, HOY, digitales={A: "ed-1 ed-2 ed-3"})
    assert ver("indice.json") == {A: 700} and ver("ediciones.json") == {A: "ed-3"} and ver("comparadas.json") == [A] and r["quedan"] == 0 and len(nav.pedidas) == 3
    nav.pedidas.clear()
    copiar(str(tmp_path), DISCOS[:1], ["2025"], PC, nav, HOY, digitales={A: "ed-1 ed-2 ed-3"})
    assert nav.pedidas == []


def test_solo_se_miran_todas_las_ediciones_de_las_que_salieron_pequenas(tmp_path, monkeypatch):
    """La lista dice el lado de las borrosas; lo elegido así no vuelve a la edición digital cuando la copia ya es grande."""
    from scraper import detalles_mb
    class Copia:
        def portadas_digitales(self): return {A: "dig-a", B: "dig-b", C: "dig-c"}
        def portadas_varias(self): return {A: "dig-a cd-a", B: "dig-b cd-b"}
    monkeypatch.setattr(detalles_mb.Detalles, "abrir", classmethod(lambda cls, p: Copia()))
    monkeypatch.setattr(portadas_anio, "ruta", lambda p: str(tmp_path / p))
    (tmp_path / "data").mkdir()
    lista, salida = tmp_path / "data/portadas_anio.json", tmp_path / "data/discos_portada_digital.json"
    lista.write_text(json.dumps({"2025": {A: "aabbcc|dig-a|250", B: "aabbcc|dig-b"}}))
    for esperada in ("aabbcc|dig-a|250", "aabbcc|cd-a"):
        lista.write_text(json.dumps({"2025": {A: esperada, B: "aabbcc|dig-b"}}))
        assert portadas_anio.apuntar_digitales(cargar_config()) == 3
        assert json.loads(salida.read_text()) == {A: "dig-a cd-a", B: "dig-b", C: "dig-c"}


def test_la_web_pide_la_nitida_a_la_misma_edicion_que_se_copio(tmp_path, monkeypatch):
    from scraper.web import portadas as wp
    bc = "https://f4.bcbits.com/img/a123_16.jpg"
    huella = fotos.de_disco({"portada": bc})[0]["id"]
    (tmp_path / "data").mkdir()
    (tmp_path / "data/portadas_anio.json").write_text(json.dumps({"portadas-2025": {A: "aabbcc|dig-a", B: "aabbcc", huella: "112233"}}))
    monkeypatch.setattr(wp.comun, "ruta", lambda p: str(tmp_path / p))
    assert [wp.portadas({"portada": u})["portada_nitida"] for u in (caa(A), caa(B), caa(C), bc, None)] == ["https://coverartarchive.org/release/dig-a/front-1200", None, None, "https://f4.bcbits.com/img/a123_10.jpg", None]


def test_la_web_se_monta_siempre_con_las_listas_al_dia(monkeypatch, capsys):
    """N9.681: sin esto, una portada de revista ya copiada salía sin foto hasta la siguiente carga."""
    import pathlib
    import re
    monkeypatch.setattr(portadas_anio, "bajar_listas", lambda cfg, nav: 7)
    monkeypatch.setattr("sys.argv", ["portadas_anio", "--listas"])
    assert portadas_anio.main() == 0 and capsys.readouterr().out.strip().endswith(": 7")
    for f in ("pruebas", "publicar-rama", "publicar"):
        texto = pathlib.Path(f".github/workflows/{f}.yml").read_text(encoding="utf-8")
        montar = [m.start() for m in re.finditer(r"python -m scraper\.web(?: +#.*)?\n", texto)]
        assert montar and all("scraper.portadas_anio --listas" in texto[:i].rstrip().split("\n")[-1] for i in montar), f
