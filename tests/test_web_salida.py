"""N9.103-6.1/6.5/6.7/6.10/6.11: salida de la web (og:image, RSS, índice, manifiesto, presupuesto). Sin red, con datos sintéticos."""
import json
import re

import pytest

from scraper import web
from scraper.web import manifiesto


def _disco(i, subs, fam="rock", portada="img/p/0123456789abcdef.webp"):
    return {"id": f"a{i}-t", "artista": "A", "titulo": "T", "fecha": "2026-12-01", "sello": None, "portada": portada, "portada_grande": "img/caa/x.jpg",
            "familias": [fam], "subgeneros": subs, "enlaces": {}, "nota": None, "n_notas": 0}


def test_rss_reducido_con_atom_self_e_imagenes_absolutas(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "URL_WEB", "https://x.test/")
    discos = [_disco(i, ["grande"]) for i in range(5)] + [_disco(9, ["pequeno"])]
    (tmp_path / "rss").mkdir()
    (tmp_path / "rss/viejo.xml").write_text("x")
    web._rss(str(tmp_path), discos, {"rock": {"nombre": "Rock"}}, {"grande": "Grande", "pequeno": "Pequeño"}, "2026-12-13", 40, 3)
    assert sorted(p.name for p in (tmp_path / "rss").iterdir()) == ["grande.xml", "rock.xml", "todo.xml"]          # el pequeño y el viejo no
    x = (tmp_path / "rss/grande.xml").read_text(encoding="utf-8")
    assert 'xmlns:atom="http://www.w3.org/2005/Atom"' in x and '<atom:link href="https://x.test/rss/grande.xml" rel="self"' in x
    assert not re.search(r'<img src="(?!https?://)', x)


def test_rss_respeta_el_maximo_de_ficheros(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "URL_WEB", "")
    subs = {f"s{i}": f"S{i}" for i in range(10)}
    discos = [_disco(i, [f"s{i}"]) for i in range(10)] + [_disco(99, ["s3"])]
    web._rss(str(tmp_path), discos, {"rock": {"nombre": "Rock"}}, subs, "2026-12-13", 5, 0)
    nombres = sorted(p.stem for p in (tmp_path / "rss").iterdir())
    assert len(nombres) == 5 and "s3" in nombres                        # todo + rock + los 3 mayores (s3 el primero)
    assert "atom:link" not in (tmp_path / "rss/todo.xml").read_text(encoding="utf-8")        # sin URL_WEB no hay dirección propia


def test_la_ficha_de_disco_tiene_canonical_h1_y_sitemap(tmp_path, monkeypatch):
    monkeypatch.setattr(web.comun, "URL_WEB", "https://x.test/")
    d = _disco(1, [])
    web._paginas_disco(str(tmp_path), [d], "es")
    h = (tmp_path / "d/a1-t.html").read_text(encoding="utf-8")
    assert '<link rel="canonical" href="https://x.test/d/a1-t.html">' in h and "<h1>" in h
    assert "https://x.test/d/a1-t.html" in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")


def test_el_indice_no_lleva_portada_alt_ni_grande():
    assert "portada_alt" in web.CAMPOS_FICHA and "portada_grande" in web.CAMPOS_FICHA        # van a la ficha, no al índice


def test_con_esquema_pone_el_campo_el_primero():
    assert list(manifiesto.con_esquema({"discos": [], "esquema": 0}))[0] == "esquema"
    assert manifiesto.con_esquema({"a": 1})["esquema"] == manifiesto.ESQUEMA


def test_manifiesto_mide_por_tipo_y_no_se_publica_si_se_pasa(tmp_path, capsys):
    (tmp_path / "data/anio").mkdir(parents=True)
    (tmp_path / "data/anio/2026.json").write_text("x" * 100)
    (tmp_path / "data/anio/2025.json").write_text("x" * 40)
    (tmp_path / "data/inicio.json").write_text("{}")
    m = manifiesto.escribir_manifiesto(str(tmp_path), "2026-12-13", {"anio": 1000})
    j = json.loads((tmp_path / "data/manifiesto.json").read_text())
    assert j["esquema"] == manifiesto.ESQUEMA and j["tipos"]["anio"] == {"ficheros": 2, "bytes": 140, "mayor": 100, "presupuesto": 1000} and "inicio" in m
    manifiesto.escribir_manifiesto(str(tmp_path), "2026-12-13", {"anio": 99})          # N9.436: avisa y sigue; no deja una carga sin web
    assert "anio" in capsys.readouterr().out
    assert manifiesto.ocupacion(str(tmp_path), {"anio": 125})[0] == (80.0, "anio", 100, 125)
    assert manifiesto.comparar_con_publicada(str(tmp_path), "file:///no/existe", 10, {"anio": 99}) == 1      # y no se publica
    assert "demasiado grandes" in capsys.readouterr().out


def test_no_se_publica_una_web_que_ha_perdido_discos(tmp_path, monkeypatch, capsys):
    """N9.106-B4: publicar.yml compara con la web puesta: un 30 % menos (o un año entero, aunque el total apenas baje) no se publica."""
    import io
    import urllib.request
    discos = lambda n25, n26: [{"fecha": "2025-03-01", "resenas": [1]}] * n25 + [{"fecha": "2026-03-01", "resenas": []}] * n26
    viva = manifiesto.cuentas(discos(1000, 9000))
    assert viva == {"discos": 10000, "resenas": 1000, "discos 2025": 1000, "resenas 2025": 1000, "discos 2026": 9000, "resenas 2026": 0}
    (tmp_path / "data").mkdir()

    def publica(n25, n26, contesta=True):
        manifiesto.escribir_manifiesto(str(tmp_path), "2026-12-22", {}, discos(n25, n26))

        def abrir(url, timeout=0):
            if not contesta:
                raise OSError("sin red")
            return io.BytesIO(json.dumps({"cuentas": viva}).encode())
        monkeypatch.setattr(urllib.request, "urlopen", abrir)
        return manifiesto.comparar_con_publicada(str(tmp_path), "https://x.test/", 10) == 0
    assert publica(1000, 9000) and publica(950, 8800) and publica(1100, 9500)
    assert not publica(1000, 6000) and not publica(300, 9600) and "discos 2025: 1000 → 300" in capsys.readouterr().out
    assert publica(1000, 6000, contesta=False) and not publica(0, 0, contesta=False)


def test_un_ano_futuro_que_baja_avisa_y_no_impide_publicar(tmp_path, monkeypatch, capsys):
    """Mensaje 505: 2027 bajó de 288 a 241 (rumores con fecha inventada) y paró la web entera. Al llegar ese año ya cuenta como los demás."""
    import datetime as dt
    import io
    import urllib.request
    discos = lambda n26, n27: [{"fecha": "2026-03-01"}] * n26 + [{"fecha": "2027-03-01"}] * n27
    monkeypatch.setattr(urllib.request, "urlopen", lambda url, timeout=0: io.BytesIO(json.dumps({"cuentas": manifiesto.cuentas(discos(8500, 288))}).encode()))
    (tmp_path / "data").mkdir()

    def publica(n26, n27, hoy):
        manifiesto.escribir_manifiesto(str(tmp_path), "2026-12-23", {}, discos(n26, n27))
        return manifiesto.comparar_con_publicada(str(tmp_path), "https://x.test/", 10, hoy=hoy) == 0
    assert publica(8450, 241, dt.date(2026, 12, 23)) and "::warning" in capsys.readouterr().out
    assert not publica(8450, 241, dt.date(2027, 1, 1)) and not publica(5000, 288, dt.date(2026, 12, 23))


def test_con_cero_discos_la_web_y_las_fotos_no_se_tocan(tmp_path, monkeypatch):
    from scraper import portadas
    from scraper.web import comun, principal
    (tmp_path / "discos.json").write_text("[]")
    cfg = {"rutas": {"discos": "discos.json", "taxonomia": "data/taxonomia.yaml"}, "web": {}}
    monkeypatch.setattr(comun, "ruta", lambda p: str(tmp_path / p))
    monkeypatch.setattr(principal, "cargar_config", lambda: cfg)
    monkeypatch.setattr("sys.argv", ["web"])
    with pytest.raises(SystemExit, match="ningún disco"):
        principal.main()
    monkeypatch.setattr(portadas, "ruta", lambda p: str(tmp_path / p))
    monkeypatch.setattr(portadas, "cargar_config", lambda: cfg)
    with pytest.raises(SystemExit, match="ningún disco"):
        portadas.main()


def test_el_tamano_de_la_web_avisa_al_70_y_cierra_la_puerta_al_90():
    """N9.436: antes no se sabía nada hasta pasarse, y entonces la carga se quedaba sin web."""
    from scraper.validar import estado_presupuesto
    u = {"aviso_pct": 70, "fallo_pct": 90}
    assert [estado_presupuesto([(p, "anio", 1, 2)], u)[0] for p in (60, 85, 91)] == ["ok", "aviso", "fallo"]


def test_lo_que_ya_no_se_genera_se_borra_al_publicar(tmp_path):
    """N9.506: data/fichas repetía data/d (30 MB); la rama de datos aún la trae y no debe volver a publicarse."""
    from scraper.web.comun import _intercambiar_carpetas
    (tmp_path / "data/fichas").mkdir(parents=True); (tmp_path / "data/d").mkdir()
    _intercambiar_carpetas(str(tmp_path))
    assert not (tmp_path / "data/fichas").exists() and (tmp_path / "data/d").exists()


def test_sin_los_datos_de_artistas_o_popularidad_la_web_no_se_genera(tmp_path, capsys):
    """N9.81-D-D.3.6: antes salía sin oyentes ni fama y se publicaba igual."""
    import pytest
    from scraper.web.comun import exigir_entradas
    hay = tmp_path / "artistas.json"; hay.write_text("{}")
    exigir_entradas([str(hay)], False)
    with pytest.raises(SystemExit, match="popularidad.json"):
        exigir_entradas([str(hay), str(tmp_path / "popularidad.json")], False)
    exigir_entradas([str(tmp_path / "popularidad.json")], True)
    assert "AVISO" in capsys.readouterr().err


def test_la_web_no_muestra_estados_de_animo():
    """N0.5: el usuario pidió quitarlos."""
    import re
    from pathlib import Path
    from scraper.config import codigo_web
    raiz = Path(__file__).resolve().parents[1]
    textos = [codigo_web()] + [(raiz / r).read_text(encoding="utf-8") for r in ("site/index.html", "site/i18n/es.json", "site/i18n/en.json")]
    assert not any(re.search(r"\bmoods?\b|estados? de [áa]nimo", t, re.I) for t in textos)


def test_ventana_del_inicio():
    import datetime as dt
    from scraper.web.principal import ventana_desde
    assert ventana_desde(dt.date(2026, 12, 13), 5) == "2026-06-24" and ventana_desde(dt.date(2026, 3, 1), 5) == "2025-09-24"


def test_la_primera_pantalla_no_arrastra_una_semana_de_mas():
    """El 1 de noviembre de 2026 es domingo: con su semana entera, inicio.json llevaba 197 discos de octubre y pasaba de 150 KB."""
    import datetime as dt
    from scraper.web.principal import primera_pantalla_desde as desde
    assert desde(dt.date(2026, 12, 22), 45) == "2026-11-02" and desde(dt.date(2026, 12, 1), 45) == "2026-10-12"
    for n in range(366):
        hoy = dt.date(2026, 1, 1) + dt.timedelta(days=n)
        d, mes = dt.date.fromisoformat(desde(hoy, 45)), (hoy.replace(day=1) - dt.timedelta(days=1)).replace(day=1)
        assert d.weekday() == 0 and d <= hoy - dt.timedelta(days=45) and (d <= mes or mes.weekday() >= 5 and (d - mes).days <= 2)
