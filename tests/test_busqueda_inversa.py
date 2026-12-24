"""Reseñas por revista (N0.30): solo vale un titular que nombra artista y disco enteros."""
import datetime as dt
import json

from scraper.busqueda_inversa import _poner, coincide, es_resena


def test_coincide_exige_artista_y_titulo_enteros():
    assert coincide("Neon Macaw “Letters to Nora”", "Neon Macaw", "Letters to Nora")
    assert not coincide("Neon Macaw announces tour", "Neon Macaw", "Letters to Nora")
    assert not coincide("Letters to Nora review", "Neon Macaw", "Letters to Nora")
    assert not coincide("Sharon Van Etten: Eight Ball", "Shinedown", "Eight")


def test_un_homonimo_tiene_que_nombrarse_dos_veces():
    """22-dic, casos reales: «The Rose – ROSE» se llevaba la crítica de «Rose of Nevada», de otro artista."""
    assert not coincide("Mark Jenkin – Rose of Nevada", "The Rose", "ROSE")
    assert coincide("Jana Horn – Jana Horn", "Jana Horn", "Jana Horn") and coincide("Bleed: Bleed review", "Bleed", "Bleed")


def test_poner_no_duplica():
    d = {"id": "a"}
    f = {"id": "klof", "nombre": "KLOF"}
    assert _poner(d, f, "https://x/1", "2026-12-01") == 1
    assert _poner(d, f, "https://x/1", "2026-12-01") == 0
    assert d["resenas"][0]["via"] == "busqueda_inversa" and d["resenas"][0]["nota"] is None


def test_i5_titulo_corto_y_fecha_lejana_no_valen():
    assert coincide("Neon Macaw: Up", "Neon Macaw", "Up", titulo_min=1)
    assert not coincide("Neon Macaw: Up", "Neon Macaw", "Up", titulo_min=3)             # título de 2 letras
    assert coincide("Neon Macaw “Letters”", "Neon Macaw", "Letters", 3, "2026-05-01", "2026-05-20", 120)
    assert not coincide("Neon Macaw “Letters”", "Neon Macaw", "Letters", 3, "2026-05-01", "2019-03-02", 120)   # reseña de otro año
    assert coincide("Neon Macaw “Letters”", "Neon Macaw", "Letters", 3, "2026-05-01", None, 120)              # sin fecha de reseña: se acepta


def test_resumen_deja_rastro_propio_con_la_identidad_de_la_carga(tmp_path, monkeypatch):
    """N9.102-1a: el resumen queda en su fichero (rama datos) y en estado_fuentes; dos ejecuciones se acumulan."""
    from scraper import busqueda_inversa as bi
    monkeypatch.setenv("GITHUB_RUN_ID", "1")
    cfg = {"rutas": {"estado_fuentes": str(tmp_path / "ef.json"), "busqueda_inversa_resumen": str(tmp_path / "bi.json")}}
    bi._resumen(cfg, {"fecha": "2026-12-13", "consultas": 3})
    monkeypatch.setenv("GITHUB_RUN_ID", "2")
    bi._resumen(cfg, {"fecha": "2026-12-14", "consultas": 5})
    r = json.load(open(tmp_path / "bi.json"))
    assert r["ultima"]["consultas"] == 5 and [h["ejecucion"]["id"] for h in r["ejecuciones"]] == ["1-1", "2-1"]
    assert json.load(open(tmp_path / "ef.json"))["busqueda_inversa"]["ejecucion"]["id"] == "2-1"


def test_el_resumen_y_la_cache_van_a_la_rama_datos():
    from scraper.config import cargar_config
    from scraper.ramas import es_generado
    pat = cargar_config()["publicacion"]["datos_de_la_rama"]
    assert "data/cache/busqueda_inversa.json" in pat and "data/busqueda_inversa.json" in pat
    assert es_generado("data/busqueda_inversa.json", pat) and es_generado("data/cache/busqueda_inversa.json", pat)


def test_n9103_31_desactivada_deja_resumen(monkeypatch, tmp_path):
    """N9.103-3.1: aunque no busque nada, data/busqueda_inversa.json existe con el motivo (antes no había rastro)."""
    from scraper import busqueda_inversa as bi, pipeline
    cfg = {"busqueda_inversa": {"activo": False}, "rutas": {"busqueda_inversa_resumen": str(tmp_path / "bi.json"),
                                                            "estado_fuentes": str(tmp_path / "ef.json")}}
    monkeypatch.setattr(bi, "cargar_config", lambda: cfg)
    monkeypatch.setattr(bi, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline, "identidad_ejecucion", lambda *a, **k: {"id": "x", "rama": "r"})
    assert bi.main() == 0
    d = json.load(open(tmp_path / "bi.json", encoding="utf-8"))
    assert d["ultima"]["peticiones"] == 0 and "desactivada" in d["ultima"]["motivo"]


def test_un_medio_una_resena_y_solo_resenas():
    """N9.103-3.7: un medio que ya reseñó no se repite; entrevistas y noticias no se aceptan como reseña."""
    x = {"id": "a", "resenas": [{"nombre": "KLOF – reseñas", "url": "https://y/1"}]}
    assert _poner(x, {"id": "klof", "nombre": "KLOF"}, "https://y/2", None) == 0
    nor = ["\\binterview\\b", "/(news|interviews?)/"]
    assert not es_resena("Neon Macaw interview about Letters to Nora", "https://y/a", nor)
    assert not es_resena("Neon Macaw – Letters to Nora", "https://y/news/a", nor)
    assert es_resena("Neon Macaw – Letters to Nora review", "https://y/reviews/a", nor) and es_resena("x", None, None)


def test_las_51_direcciones_revisadas_se_clasifican_bien():
    """N9.550: 28 de las 51 «reseñas» halladas eran noticias, vídeos, conciertos o entrevistas: 0 malas aceptadas y ninguna buena perdida."""
    import csv
    from scraper.busqueda_inversa import _poner, es_resena
    from scraper.config import RAIZ, cargar_config, cargar_yaml
    from scraper.resenas import completar_resenas, no_son_resenas
    cfg = cargar_config()["busqueda_inversa"]
    blancas = {f["web"].split("//")[-1].removeprefix("www."): (f.get("busqueda_inversa") or {}).get("es_resena_blanca", cfg["es_resena_blanca"])
               for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f.get("web") and f["id"] in cfg["fuentes"]}
    with open(f"{RAIZ}/data/revision_resenas.csv", encoding="utf-8", newline="") as f:
        filas = [r for r in csv.DictReader(f) if r["veredicto"] != "otro disco"]
    mal = [(r["url"], r["veredicto"]) for r in filas if (r["veredicto"] == "reseña") != es_resena(
        r["titular"], r["url"], cfg["no_es_resena"], blancas.get(r["url"].split("/")[2].removeprefix("www."), cfg["es_resena_blanca"]), r["categorias"].split(), cfg["secciones"])]
    assert len(filas) == 53 and not mal, mal
    # y las que ya estaban guardadas ni se publican ni se vuelven a poner
    mala, buena = next(iter(no_son_resenas())), next(r["url"] for r in filas if r["veredicto"] == "reseña")
    d = {"resenas": [{"fuente": "x", "url": mala}, {"fuente": "y", "url": buena}]}
    completar_resenas(d, {})
    assert [r["url"] for r in d["resenas"]] == [buena] and _poner({"resenas": []}, {"id": "x", "nombre": "X"}, mala, None) == 0


def test_carga_completa_con_una_revista_que_corta_y_otra_que_falla(tmp_path, monkeypatch):
    """Una da titulares, otra pide verificación (se recuerda y no se vuelve a pedir) y otra falla por red. Lo hallado se conserva aunque la web cierre."""
    from scraper import busqueda_inversa as B, candidatos_io
    hoy = dt.date.today().isoformat()
    cfg = B.cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], candidatos=str(tmp_path / "c.json"), estado_fuentes=str(tmp_path / "e.json"), busqueda_inversa_resumen=str(tmp_path / "bi.json"))
    cfg["busqueda_inversa"] = dict(cfg["busqueda_inversa"], fuentes=["r1", "apagada"], cache=str(tmp_path / "cache.json"), carpeta=str(tmp_path / "ind"),
                                por_mapa=[], solo_titulares=[{"id": "corta", "nombre": "Corta", "web": "https://corta.example"}, {"id": "falla", "nombre": "Falla", "web": "https://falla.example"},
                                                {"id": "quieta", "nombre": "Quieta", "web": "https://quieta.example", "sin_pedir": True}])
    fuentes = [{"id": "r1", "nombre": "R1", "web": "https://r1.example/criticas", "busqueda_inversa": {"secciones": {"aceptan": ["^albums$"]}}},
               {"id": "apagada", "nombre": "A", "web": "https://a.example", "activa": False}]
    discos = [{"id": f"d{n}", "artista": f"Neon Macaw {n}", "titulo": f"Letters to Nora {n}", "fecha": hoy, "familias": ["metal"], "fuentes": [{"id": "x"}]} for n in range(3)]
    (tmp_path / "c.json").write_text(json.dumps(discos), encoding="utf-8")
    (tmp_path / "e.json").write_text('{"ventana": []}', encoding="utf-8")
    (tmp_path / "cache.json").write_text(json.dumps({"d1|corta": {"url": "https://corta.example/d1", "fecha_resena": hoy}, "d2|r1": {"url": None, "fecha": hoy},
                                                     "d2|r1x": {"url": None, "error": True}}), encoding="utf-8")
    pedidas = []

    class Nav:
        def get(self, url):
            pedidas.append(url)
            if "corta" in url:
                raise B.Bloqueado("corta.example: página de verificación")
            if "falla" in url:
                raise ConnectionError("sin red")
            posts = [] if "page=2" in url or len([u for u in pedidas if "r1" in u]) > 1 else [
                {"link": "https://r1.example/p", "date": hoy + "T10:00:00", "title": {"rendered": "Neon Macaw 0 &#8211; Letters to Nora 0"}, "class_list": ["category-albums"]}]
            return type("R", (), {"estado": 200, "texto": json.dumps(posts)})()

    monkeypatch.setattr(B, "cargar_config", lambda: cfg)
    monkeypatch.setattr(B, "cargar_yaml", lambda r: {"fuentes": fuentes})
    monkeypatch.setattr(B, "ruta", lambda r: r)
    monkeypatch.setattr(B, "Navegador", lambda c, r: Nav())
    for vez in (1, 2):
        (tmp_path / "c.json").write_text(json.dumps(discos), encoding="utf-8")       # recoger rehace los candidatos en cada carga
        assert B.main() == 0
        c = {d["id"]: [r["url"] for r in d.get("resenas") or []] for d in candidatos_io.leer(str(tmp_path / "c.json"))}
        assert c == {"d0": ["https://r1.example/p"], "d1": ["https://corta.example/d1"], "d2": []}
        e = json.loads((tmp_path / "e.json").read_text(encoding="utf-8"))
        assert e["ventana"] == [] and e["busqueda_inversa"]["errores"] == 1 and (vez > 1 or e["busqueda_inversa"]["resenas_nuevas"] == 2)
    assert not any("quieta" in u for u in pedidas)          # `sin_pedir`: ni una petición
    assert sum("corta" in u for u in pedidas) == 1 and sum("falla" in u for u in pedidas) == 2 and not any("//a.example" in u for u in pedidas)
    assert set(json.loads((tmp_path / "cache.json").read_text(encoding="utf-8"))) == {"_vetada|corta", "d0|r1", "d1|corta"}


def test_la_fase_titulares_lee_antes_de_recoger_y_no_se_pide_dos_veces(tmp_path, monkeypatch):
    """N9.657e: `--leer` baja los titulares sin tocar los discos; `busqueda_inversa` los aprovecha en la misma carga y solo repite la revista que falló."""
    from scraper import busqueda_inversa as B, pipeline
    assert [f[0] for f in pipeline.FASES][:2] == ["titulares", "recoger"] and "titulares" in pipeline.fases_no_criticas(B.cargar_config())
    hoy = dt.date.today().isoformat()
    cfg = B.cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], candidatos=str(tmp_path / "c.json"), estado_fuentes=str(tmp_path / "e.json"), busqueda_inversa_resumen=str(tmp_path / "bi.json"))
    revista = lambda i: {"id": i, "nombre": i, "web": f"https://{i}.example"}
    cfg["busqueda_inversa"] = dict(cfg["busqueda_inversa"], fuentes=[], por_mapa=[], solo_titulares=[revista("bien"), revista("falla"), revista("corta")], cache=str(tmp_path / "cache.json"),
                                   carpeta=str(tmp_path / "ind"))
    pedidas, caida = [], [True]

    class Nav:
        def get(self, url):
            pedidas.append(url)
            if "corta" in url:
                raise B.Bloqueado("corta.example: página de verificación")
            if "falla" in url and caida[0]:
                raise ConnectionError("sin red")
            posts = [{"link": url.split("/wp-json")[0] + "/review/p", "date": hoy + "T10:00:00", "title": {"rendered": "Neon Macaw &#8211; Letters to Nora"}, "excerpt": {"rendered": "Bien."}}]
            return type("R", (), {"estado": 200, "texto": json.dumps(posts)})()

    monkeypatch.setattr(B, "cargar_config", lambda: cfg)
    monkeypatch.setattr(B, "ruta", lambda r: r)
    monkeypatch.setattr(B, "Navegador", lambda c, r: Nav())
    listas = lambda i: sum(f"//{i}.example" in u and "excerpt" not in u for u in pedidas)
    assert B.main(["--leer"]) == 0 and [listas(i) for i in ("bien", "falla", "corta")] == [1, 1, 1]           # sin discos guardados todavía: lee igual
    assert not (tmp_path / "c.json").exists() and not (tmp_path / "bi.json").exists()
    assert [p["titular"] for p in json.loads((tmp_path / "ind" / "bien.json").read_text())["posts"]] == ["Neon Macaw – Letters to Nora"]
    (tmp_path / "c.json").write_text(json.dumps([{"id": "d", "artista": "Neon Macaw", "titulo": "Letters to Nora", "fecha": hoy, "familias": ["metal"], "fuentes": [{"id": "x"}]}]))
    caida[0] = False
    assert B.main([]) == 0 and [listas(i) for i in ("bien", "falla", "corta")] == [1, 2, 1]
    r = json.loads((tmp_path / "bi.json").read_text())["ultima"]
    assert r["resenas_nuevas"] == 2 and r["errores"] == 0 and r["por_revista"]["bien"]["peticiones"] == 2 and "verificación" in r["por_revista"]["corta"]["motivo"]
    cfg["busqueda_inversa"]["horas_validez"] = 0                    # otra carga, días después: se lee de nuevo
    assert B.main(["--leer"]) == 0 and listas("bien") == 2


def test_una_revista_que_descansa_y_la_carga_de_prueba():
    """24-dic: seis cargas cortas en un día a las 63 revistas y cuatro pidieron verificación."""
    from scraper import busqueda_inversa as B, humo
    f = {"sin_pedir_hasta": dt.date(2027, 1, 23)}
    assert B._sin_pedir(f, dt.date(2027, 1, 22)) and not B._sin_pedir(f, dt.date(2027, 1, 23)) and B._sin_pedir({"sin_pedir": True}, dt.date.today()) and not B._sin_pedir({}, dt.date.today())
    c = B.cargar_config()
    todas, prueba = B.revistas(c["busqueda_inversa"]), B.revistas(humo.mezclar(c, c["humo"]["config"])["busqueda_inversa"])
    assert len(prueba) == len(c["humo"]["config"]["busqueda_inversa"]["solo"]) < 6 < len(todas) and any(x.get("mapa") for x in prueba) and any(x.get("lista") for x in prueba)
