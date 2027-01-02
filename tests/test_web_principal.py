"""N9.626: la generación de la web entera (scraper/web/principal.py → main) con unos pocos discos inventados y sin red: qué discos van en cada fichero y con qué datos."""
import datetime as dt
import json
import os
import shutil

import pytest
import yaml

from scraper.web import comun, principal

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAX = {"reglas": {"peso_media_global": 2}, "familias": {
    "country": {"nombre": "Country y americana", "nombre_corto": "Country", "nombre_en": "Country & Americana", "grupos": {"Clásico": {"honky-tonk": {"nombre": "Honky Tonk", "alias": ["honky"]}}}},
    "rock": {"nombre": "Rock", "grupos_en": {"Duro": "Hard"}, "grupos": {"Duro": {"aor": {"nombre": "AOR"}, "sin-nombre": {}}}}}}
CONFIG = {
    "rutas": {"taxonomia": "data/taxonomia.yaml", "discos": "data/discos.json", "estado_fuentes": "data/estado.json", "fuentes": "data/fuentes.yaml", "mapeo_etiquetas": "data/mapeo.csv",
              "listas_anuales": "data/listas.json", "artistas": "data/art.json", "popularidad": "data/pop.json", "fama_artistas": "data/fama.json", "parecidos_artistas": "data/par.json", "artistas_discos": "data/ad.json"},
    "ventana": {"meses_atras": 5}, "web": {"idiomas": ["es", "en"], "destacado": {"nota_ponderada": 8, "listas": 2}}}


def d(id, fecha, artista="Ruby Hollow", fam=("country",), sub=("honky-tonk",), notas=(), **k):
    return {"id": id, "artista": artista, "titulo": f"T {id}", "fecha": fecha, "familias": list(fam), "subgeneros": list(sub), "fuentes": [{"id": "rev", "nombre": "Revista", "url": "http://r/" + id, "fecha": fecha, "rol": "listado"}],
            "resenas": [{"fuente": f"m{i}", "nombre": f"Medio {i}", "url": f"http://m{i}/{id}", "nota": n, "fecha": fecha} for i, n in enumerate(notas)], **k}


@pytest.fixture
def web(raiz_temporal, monkeypatch, capsys):
    """web(discos, …) genera la web en una carpeta vacía y devuelve una función que lee cualquiera de sus ficheros JSON."""
    (raiz_temporal / "data").mkdir()
    (raiz_temporal / "site").mkdir()
    from scraper import imagenes
    monkeypatch.setitem(imagenes._origenes()["bandcamp"], "hosts", ["ok.test"])
    monkeypatch.setitem(imagenes._origenes()["deezer"], "hosts", ["dz.test"])
    for f in ("clasificacion", "sellos", "listas_fin_de_anio"):
        shutil.copy(os.path.join(AQUI, f"data/{f}.yaml"), raiz_temporal / "data")
    shutil.copy(os.path.join(AQUI, "site/index.html"), raiz_temporal / "site")
    monkeypatch.setattr("sys.argv", ["web"])

    def f(discos, cfg=None, estado={"fecha": "2026-12-23"}, raiz=None, **datos):
        c = {**CONFIG, **(raiz or {}), "web": {**CONFIG["web"], **(cfg or {})}}
        for nombre, x in (("config", c), ("taxonomia", TAX), ("fuentes", {"fuentes": [{"id": "rev", "nombre": "Revista – listado"}]})):
            (raiz_temporal / f"data/{nombre}.yaml").write_text(yaml.safe_dump(x, allow_unicode=True, sort_keys=False), encoding="utf-8")
        for nombre, x in {"discos": discos, "estado": estado, "art": {}, "pop": {}, "fama": {}, **datos}.items():
            fichero = raiz_temporal / f"data/{nombre}.json"
            fichero.unlink(missing_ok=True)          # None: ese fichero no existe (y no vale el de la llamada anterior)
            if x is not None:
                fichero.write_text(json.dumps(x), encoding="utf-8")
        principal.main()
        leer = lambda r: json.loads((raiz_temporal / "site/data" / f"{r}.json").read_text(encoding="utf-8"))
        leer.salida, leer.raiz, leer.ids = capsys.readouterr().out, raiz_temporal, lambda r: [x["id"] for x in leer(r)["discos"]]
        return leer
    return f


DISCOS = lambda: [
    d("a", "2026-12-20", notas=("8/10", "9/10", None), portada="http://ok.test/a.jpg", deezer={"id": 7, "portada": "https://dz.test/a2.jpg"}, mbid="mb1", mbid_artistas=["ar1", "ar2"], sello="Sello", pistas=9, tipo="Album", idioma="eng",
      listas_anuales=["NME", "Uncut"], enlaces={"web": "u", "nada": None}, wikipedia="Uno (Ana album)", canciones=[{"t": "Uno"}], creditos=["c"], fecha_exacta=False),
    d("b", "2026-10-02", "Bravo", ["rock"], ["aor"], portada="http://mal.test/b.jpg", deezer={"portada": "https://dz.test/d.jpg"}),
    d("c", "2027-01-15", "Zeta", ["rock"], []),
    d("e", "2024-01-15", "Zeta", ["rock"], [], notas=("4/10",))]
LISTAS = {"2023": {"k": {"artista": "X", "titulo": "Y", "listas": ["NME"]}, "z": {"artista": "a", "titulo": "Z", "listas": ["NME"]}, "l": {"artista": "Z", "titulo": "Dos listas", "listas": ["NME", "Uncut"]}}, "2022": {}}
FICHA_A = {"id": "a", "artista": "Ruby Hollow", "titulo": "T a", "fecha": "2026-12-20", "fecha_exacta": False, "sello": "Sello", "familias": ["country"], "subgeneros": ["honky-tonk"], "portada": "https://dz.test/a2.jpg",
           "tipo": "Album", "pais": "US", "nota": 8.5, "n_notas": 2, "destacado": True, "listas": [0, 1], "listas_anio": {"0": "2023", "1": "2023"}, "n_resenas": 3,
           "puntos": 12.85}      # (8 + 9 + 2 de peso × 7 de media de todas las notas) / 4 = 7,75 · 2 listas × 1,5 · 3 reseñas × 0,3 · 1 fuente × 0,2 · destacado 1


def test_cada_disco_lleva_sus_datos_y_solo_portadas_de_sitios_permitidos(web):
    w = web(DISCOS(), listas=LISTAS, pop={"mb1": {"oyentes": 55}}, art={"ar1": {"nombre": "Ruby Hollow", "origen": {"pais": "US"}}, "ar2": {"origen": {"pais": "GB"}}})
    e, b, a, c = w("discos")["discos"]                 # siempre por fecha, venga el fichero en el orden que venga
    fama_a = a.pop("fama")
    assert {k: v for k, v in a.items() if k != "idioma"} == FICHA_A and fama_a > e["fama"] > b["fama"] == c["fama"] == 0
    f = w("d/a")["f"]
    assert f["resenas"] == [{"nombre": f"Medio {i}", "url": f"http://m{i}/a", "nota": n, "fecha": "2026-12-20", **x} for i, (n, x) in enumerate((("8/10", {"n": 8.0}), ("9/10", {"n": 9.0}), (None, {})))]
    assert f["fuentes"] == [{"nombre": "Revista", "url": "http://r/a", "fecha": "2026-12-20", "rol": "listado", "coincide": True}] and (f["confianza"], f["confianza_n"]) == ("media", 1)
    assert (f["pistas"], f["deezer_id"], f["oyentes"], f["canciones"], f["creditos"], f["enlaces"], f["puesto_anio"]) == (9, 7, 55, [{"t": "Uno"}], ["c"], {"web": "u", "wikipedia": "https://en.wikipedia.org/wiki/Uno_%28Ana_album%29"}, 1)
    assert (f["portada_grande"], f["portada_alt"]) == ("https://dz.test/a2.jpg", "http://ok.test/a.jpg")              # aún sin copia nuestra: la que antes llega; la otra, de respaldo
    assert (b["portada"], w("d/b")["f"]["portada_grande"]) == ("https://dz.test/d.jpg",) * 2 and "portada_alt" not in w("d/b")["f"]          # la de un sitio no permitido no sale: pasa la de Deezer
    assert "nota" not in b and b["puntos"] == 0.2 and (e["nota"], e["puntos"]) == (4.0, 4.5) and c["portada"] is None                              # una sola nota baja: la media general no la sube
    assert [x["id"] for x in w("d/c")["m"]] == ["e"] and json.loads((w.raiz / "data/confianza_fuentes.json").read_text())["rev"]["con_fecha"] == 4
    assert w.salida == "site/data/discos.json: 4 discos · 4 páginas de disco · RSS y calendarios generados\n"
    assert sorted(x.name for x in (w.raiz / "site/d").iterdir()) == ["a.html", "b.html", "c.html", "e.html"] and not (w.raiz / "site/.nuevo").exists()
    assert w("generado") == {"modo": "completa", "paginas_disco": 4} and w("manifiesto")["cuentas"]["discos"] == 4 and w("canciones/uno") == [["Uno", "a", "Ruby Hollow"]]


def test_la_cabecera_de_la_web(web):
    w = web(DISCOS(), listas=LISTAS)
    x = w("discos")
    sub = lambda i, n, fam, *alias: {"id": i, "nombre": n, "descripcion": "", "familia": fam, "alias": list(alias)}
    ht = sub("honky-tonk", "Honky Tonk", "country", "honky")
    assert x["familias"] == {
        "country": {"nombre": "Country y americana", "corto": "Country", "i18n": {"en": {"nombre": "Country & Americana"}}, "grupos": [{"nombre": "Clásico", "subs": [ht]}]},
        "rock": {"nombre": "Rock", "corto": "Rock", "grupos": [{"nombre": "Duro", "i18n": {"en": {"nombre": "Hard"}}, "subs": [sub("aor", "AOR", "rock"), sub("sin-nombre", "sin-nombre", "rock")]}]}}
    assert x["mejores"] == {"2023": {"tipo": "listas", "n_listas": 2}} and x["cifras"] == {"fuentes": 1, "listas": 2} and x["ponderacion"] == {"media": 7.0, "peso": 2.0} and x["actualizado"] == "2026-12-23"
    assert {y["m"] for y in w("listas/2023")["l"]} == {"NME", "Uncut"} and not (w.raiz / "site/data/listas/2022.json").exists()
    assert (x["imprescindible"], x["under_radar"], x["ranking_max"]) == ({"nota": 8.0, "resenas": 3}, {"resenas": 2, "fama_max": 31, "max": 8}, {"anio": 100, "mes": 50, "semana": 20})
    assert (x["mi_musica_artistas"], x["resenas_visibles"], x["puesto_en_detalle"], x["top_por_anio"]) == (60, 6, True, True) and "medios" not in x
    assert x["caras"] == {"honky-tonk": "https://dz.test/a2.jpg", "aor": "https://dz.test/d.jpg"} and x["buscar"]["canciones"] == 1 and x["cuentas"]["f-rock"] == {"2024": 1, "2026": 1, "2027": 1}
    assert '<html lang="es" data-idiomas="es en" data-defecto="es">' in (w.raiz / "site/index.html").read_text(encoding="utf-8")
    y = web(DISCOS(), {"mi_musica_artistas": 5, "resenas_visibles": 2, "imprescindible": {"nota": 1}, "under_radar": {"resenas": 9}, "ranking_max": {"anio": 1}, "filtro_medios": {"minimo_discos": 1}, "idioma_por_defecto": "en", "idiomas": ["es"]})("discos")
    assert (y["mi_musica_artistas"], y["resenas_visibles"], y["imprescindible"], y["under_radar"], y["ranking_max"]) == (5, 2, {"nota": 1}, {"resenas": 9}, {"anio": 1}) and y["medios"]
    assert "i18n" not in y["familias"]["country"] and 'data-idiomas="es" data-defecto="en"' in (w.raiz / "site/index.html").read_text(encoding="utf-8")


def test_que_discos_van_en_la_primera_pantalla(web):
    """Hoy es 23-dic: la primera pantalla empieza el lunes 2-nov (45 días) y la ventana de inicio, el 24-jun."""
    fechas = {"v": "2026-06-23", "w": "2026-06-24", "x": "2026-11-01", "y": "2026-11-02", "hoy": "2026-12-23", "z": "2026-12-24"}
    w = web([d(i, f, f"Artista {i}", notas=() if i == "x" else (5, 5)) for i, f in fechas.items()], {"aviso_datos_dias": 4, "under_radar": {"resenas": 0, "fama_max": 101, "max": 9}})
    i, base = w("inicio"), w("base")
    assert (i["desde_inicio"], i["desde_primera"], i["total"], i["aviso_datos_dias"], i["por_meses"]) == ("2026-06-24", "2026-11-02", 6, 4, True)
    assert w.ids("inicio") == ["y", "hoy", "z"] and w.ids("inicio_resto") == ["w", "x"] and [x["id"] for x in i["radar_discos"]] == ["w", "x"]          # los de la primera pantalla no se repiten
    assert i["anios"] == {"2026": 6} and i["meses"] == {"2026-06": 2, "2026-11": 2, "2026-12": 2} and w.ids("mes/2026-12") == ["hoy", "z"] and len(w.ids("anio/2026")) == 6
    futuros = base.pop("futuros")          # mensaje 694: con la fecha, para restarlos de los recuentos hasta el día en que salen; hoy no cuenta
    assert list(futuros) == ["2026-12-24"] and futuros["2026-12-24"][""] == 1 and set(futuros["2026-12-24"]) - {""} <= set(base["cuentas"]) and len(futuros["2026-12-24"]) > 1
    assert base == {k: v for k, v in i.items() if k not in ("discos", "radar_discos")} and "gmbh" in i["sellos_finales"]
    w = web([d(i, f, f"Artista {i}", notas=() if i == "x" else (5, 5)) for i, f in fechas.items()], {"inicio_meses": 2, "inicio_primera_dias": 90, "under_radar": {"resenas": 2, "fama_max": 101, "max": 1}})
    assert (w("inicio")["desde_inicio"], w("inicio")["desde_primera"]) == ("2026-09-24", "2026-09-24") and w.ids("inicio") == ["x", "y", "hoy", "z"] and w.ids("inicio_resto") == [] == w("inicio")["radar_discos"]
    w = web([d(i, f, f"Artista {i}", notas=() if i == "x" else (5, 5)) for i, f in fechas.items()], {"under_radar": {"resenas": 2, "fama_max": 0}})
    assert w("inicio")["radar_discos"] == []                                        # todos son más conocidos que el tope
    n9 = ("9/10",) * 3
    nov = {"p": ("2026-11-01", n9), "q": ("2026-11-01", n9[:2]), "r": ("2026-10-30", n9), "s": ("2026-11-06", n9)}
    w = web([d(i, f, f"Artista {i}", notas=n) for i, (f, n) in nov.items()], {"under_radar": {"resenas": 2, "fama_max": 0}})
    assert [x["id"] for x in w("inicio")["radar_discos"]] == ["p"]                   # «Imprescindible» del mes anterior que no cabe en la primera pantalla


def test_lo_mejor_del_ano_sale_de_nuestros_discos_si_hay_veinte(web):
    muchos = lambda n, **k: [d(f"{n}-{i}", "2025-05-01", f"Artista {i}", notas=(6,), **k) for i in range(n)]
    listas = {"2025": {str(i): {"artista": f"A{i:03}", "titulo": "T", "listas": ["NME"]} for i in range(160)}}
    w = web(muchos(19), listas=listas)
    assert w("discos")["mejores"] == {"2025": {"tipo": "listas", "n_listas": 1}} and (len(w("listas/2025-nme")["d"]), w("listas/2025")["l"][0]["n"]) == (160, 160) and not list((w.raiz / "site/data/top").iterdir())
    w = web(muchos(20), {"ranking_max": {"anio": 20}}, listas=listas)
    assert w("discos")["mejores"] == {"2025": {"tipo": "discos", "n_listas": 1}} and len(w("top/2025-todas")) == 20 and w("top/2025-rock") == []
    w = web(muchos(20), {"ranking_max": {"anio": 21}})
    assert w("discos")["mejores"]["2025"] == {"tipo": "discos", "corto": True, "n_listas": 1}


def test_la_frase_y_el_nivel_solo_en_lo_reciente(web):
    frase = "A record that sounds like a long drive home through the rain with the radio on."
    ds = [d(i, f, f"Artista {i}", notas=("9/10",)) for i, f in (("a", "2026-10-24"), ("b", "2026-10-23"))]
    for x in ds:
        x["resenas"][0].update(frase=frase, autor="Ana")
    w = web(ds)
    citas = [x.get("cita") or w(f"d/{x['id']}")["f"].get("cita") for x in reversed(w("discos")["discos"])]
    assert citas[0] and frase[:20] in json.dumps(citas[0]) and citas[1] is None                    # 60 días antes del 23-dic: el 24-oct entra y el 23 no
    r = w("d/b")["f"]["resenas"][0]
    assert (r["frase"], r["autor"]) == (frase, "Ana")
    assert [bool(x.get("cita") or w(f"d/{x['id']}")["f"].get("cita")) for x in web(ds, {"citas_dias": 61})("discos")["discos"]] == [True, True]


def test_lo_que_no_es_un_disco_no_sale_y_lo_dice(web):
    w = web([d("a", "2026-12-20"), d("a", "2026-12-20", "Otro"), d("n", "2026-12-20", "Podcast"), d("b", "2026-12-20", "Bis")], raiz={"reglas": {"no_es_disco": "^Podcast"}})
    assert w.ids("discos") == ["a", "b"] and w.salida.startswith("Web: 2 se quedan fuera (no son discos o repiten identificador): ") and w.salida.split("\n")[0].endswith(": Podcast – T n · Otro – T a")


def test_sin_los_datos_de_artistas_no_se_genera_salvo_que_se_pida(web, monkeypatch):
    with pytest.raises(SystemExit, match="data/pop.json"):
        web([d("a", "2026-12-20")], pop=None)
    monkeypatch.setattr("sys.argv", ["web", "--permitir-ausentes"])
    w = web([d("a", "2026-12-20")], estado=None, pop=None)
    assert w("discos")["actualizado"] == dt.date.today().isoformat() and "oyentes" not in w("d/a")["f"]


def test_marcar_la_hora_y_rehacer_la_previa_no_generan_la_web(monkeypatch, capsys):
    monkeypatch.setattr(principal, "marcar_publicada", lambda: "AHORA")
    monkeypatch.setattr(principal, "regenerar_previa", lambda: "PREVIA")
    monkeypatch.setattr("sys.argv", ["web", "--publicada"])
    assert principal.main() is None and capsys.readouterr().out == "web publicada: AHORA\n"
    monkeypatch.setattr("sys.argv", ["web", "--previa"])
    assert principal.main() == "PREVIA"


def test_la_portada_de_cada_genero_sin_puntos_o_empatadas():
    x = lambda i, p, foto, *subs: {"id": i, "puntos": p, "portada": foto, "subgeneros": subs or None}
    assert principal.caras_genero([x("b", None, "f2", "punk", "ska"), x("a", 0, "f1", "ska"), x("z", 9, "f0"), x("c", 5, "f1", "aor")]) == {"aor": "f1", "punk": "f2"}


def test_la_copia_propia_de_la_portada_no_lleva_respaldo_y_da_su_color(web):
    from scraper.portadas import nombre_propia
    url = "http://ok.test/p.jpg"
    n = nombre_propia(url)
    os.makedirs(comun.ruta("data"), exist_ok=True)
    with open(comun.ruta("data/portadas_anio.json"), "w") as f:
        json.dump({"2026": {n: "ff0000"}}, f)
    w = web([d("p", "2026-12-20", "Artista p", portada=url)])
    p = w("inicio")["discos"][0]
    assert p["portada"] == f"pa:2026/{n}" and p["tono"] == "ff0000" and "portada_alt" not in w("d/p")["f"] and "tono" not in w("discos")["discos"][0]


def test_la_tienda_de_spotify_no_es_un_enlace_para_escuchar_el_disco():
    from scraper.musicbrainz import enlaces_buenos, servicio_de
    tienda, disco = "https://shop.spotify.com/en/artist/4QM5/product/worst-man", "https://open.spotify.com/album/1"
    assert servicio_de(tienda) == "shop.spotify.com" and servicio_de("https://artists.apple.com/a") != "apple"      # no le quita el sitio al enlace bueno
    assert servicio_de(disco) == "spotify" and servicio_de("https://music.apple.com/us/album/1") == "apple" and servicio_de("https://shop.bandcamp.com/album/x") == "bandcamp"
    assert enlaces_buenos({"spotify": tienda, "apple": None, "tidal": "https://tidal.com/album/1"}) == {"tidal": "https://tidal.com/album/1"}
    assert enlaces_buenos(None) == {}


def test_los_generos_grandes_solo_se_escriben_si_no_se_saben_por_los_subgeneros():
    from scraper.web.principal import sin_familias
    fam = {"rock": {"grupos": [{"subs": [{"id": "surf"}, {"id": "rock-sureno"}]}]}, "country": {"grupos": [{"subs": [{"id": "rock-sureno"}]}]}}
    ds = [{"id": 1, "subgeneros": ["surf"], "familias": ["rock"]}, {"id": 2, "subgeneros": ["rock-sureno"], "familias": ["country", "rock"]},
          {"id": 3, "subgeneros": ["rock-sureno"], "familias": ["country"]}, {"id": 4, "subgeneros": [], "familias": ["rock"]}]
    assert [d.get("familias") for d in sin_familias(ds, fam)] == [None, None, ["country"], ["rock"]] and ds[0]["familias"] == ["rock"]


@pytest.mark.parametrize("cambio, sale", [
    ({}, "2027-12-31"),                                                    # solo se sabe el año y no ha acabado: no se da por salido el 1 de enero
    ({"fecha": "2025-01-01"}, "2025-01-01"),                               # ya acabó
    ({"fecha_exacta": True}, "2027-01-01"),                                # salió de verdad ese día
    ({"fecha_origen": "lista"}, "2027-01-01"), ({"listas_anuales": ["x"]}, "2027-01-01"), ({"resenas": [{}]}, "2027-01-01"),      # alguien lo ha escuchado ya
    ({"fecha": "2027-03-01"}, "2027-03-01"),                               # se sabe el mes
])
def test_un_disco_del_que_solo_se_sabe_el_anio_no_sale_el_1_de_enero(cambio, sale):
    d = {"fecha": "2027-01-01", "fecha_exacta": False, "fecha_origen": "musicbrainz", "resenas": [], **cambio}
    assert principal.no_se_da_por_salido(d, "2027-01-01")["fecha"] == sale
    assert principal.no_se_da_por_salido(d, "2026-12-28")["fecha"] == sale and principal.no_se_da_por_salido(d, "2027-10-31")["fecha"] == sale
    assert principal.no_se_da_por_salido(d, "2027-11-01") == d, "el 31 de diciembre no puede entrar en «Esta semana»"


def test_los_ajustes_de_la_web_llegan_a_su_sitio(web):
    """Cada ajuste de data/config.yaml → web cambia lo publicado; sin él vale el de siempre."""
    a = d("a", "2026-12-20", notas=("8/10",), listas_anuales=["NME"])
    b = d("b", "2026-12-20", "Bravo", canciones=[{"t": "Uno"}, {"t": "Dos"}])
    f = lambda **cfg: web([a, b], cfg)
    w = f(destacado={"nota_ponderada": 9, "listas": 1})
    assert w("discos")["discos"][0]["destacado"] and "destacado" not in f(destacado={"nota_ponderada": 9, "listas": 2})("discos")["discos"][0]
    assert f(destacado={"nota_ponderada": 8})("discos")["discos"][0]["destacado"] and "destacado" not in f(destacado={"nota_ponderada": 8.1})("discos")["discos"][0]
    assert w("d/a")["f"]["puesto_anio"] == 1 and "puesto_anio" not in f(ranking_max={"anio": 1})("d/b")["f"]
    assert len(list((w.raiz / "site/rss").iterdir())) > 1 and len(list((f(rss={"max_ficheros": 1}).raiz / "site/rss").iterdir())) < 5
