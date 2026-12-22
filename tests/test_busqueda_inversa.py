"""Búsqueda inversa de reseñas (N0.30): solo vale un titular que nombra artista y disco enteros."""
import datetime as dt

import pytest

from scraper.busqueda_inversa import SinBuscador, _poner, buscar, coincide, elegir_discos, pendiente, vale


def test_coincide_exige_artista_y_titulo_enteros():
    assert coincide("Neon Macaw “Letters to Nora”", "Neon Macaw", "Letters to Nora")
    assert not coincide("Neon Macaw announces tour", "Neon Macaw", "Letters to Nora")
    assert not coincide("Letters to Nora review", "Neon Macaw", "Letters to Nora")
    assert not coincide("Sharon Van Etten: Eight Ball", "Shinedown", "Eight")


def test_elegir_solo_sin_resena_de_familia_y_ventana():
    hoy = dt.date(2026, 12, 11)
    d = [{"id": "a", "fecha": "2026-11-01", "familias": ["country"], "fuentes": [1, 2]},
         {"id": "b", "fecha": "2026-11-01", "familias": ["country"], "resenas": [{"url": "x"}]},
         {"id": "c", "fecha": "2026-11-01", "familias": ["metal"]},
         {"id": "d", "fecha": "2025-01-01", "familias": ["country"]},
         {"id": "e", "fecha": "2026-12-20", "familias": ["country"]}]
    assert [x["id"] for x in elegir_discos(d, hoy, 150, 0, 10, {"country"})] == ["a"]


def test_poner_no_duplica():
    d = {"id": "a"}
    f = {"id": "klof", "nombre": "KLOF"}
    assert _poner(d, f, "https://x/1", "2026-12-01") == 1
    assert _poner(d, f, "https://x/1", "2026-12-01") == 0
    assert d["resenas"][0]["via"] == "busqueda_inversa" and d["resenas"][0]["nota"] is None


HOY = dt.date(2026, 12, 11)
BLUES = {"id": "bb", "familia": "todas", "nombre": "Blues Blast", "web": "https://x"}
COUNTRY = {"id": "klof", "familia": "country", "nombre": "KLOF", "web": "https://y"}


def test_i1_familia_todas_vale_para_cualquier_disco():
    d = {"id": "a", "fecha": "2026-11-01", "familias": ["blues"], "fuentes": [1]}
    assert vale(BLUES, d) and not vale(COUNTRY, d)
    assert [x["id"] for x in elegir_discos([d], HOY, 150, 0, 10, [BLUES, COUNTRY])] == ["a"]
    assert elegir_discos([d], HOY, 150, 0, 10, [COUNTRY]) == []


def test_i2_lo_ya_preguntado_no_ocupa_plaza():
    discos = [{"id": str(i), "fecha": "2026-11-01", "familias": ["country"], "fuentes": [1] * (10 - i)} for i in range(6)]
    cache = {}
    primera = elegir_discos(discos, HOY, 150, 0, 3, [COUNTRY], cache)
    assert [d["id"] for d in primera] == ["0", "1", "2"]
    for d in primera:                                   # se preguntan y no se encuentra
        cache[f"{d['id']}|klof"] = {"fecha": HOY.isoformat(), "url": None}
    segunda = elegir_discos(discos, HOY, 150, 0, 3, [COUNTRY], cache)
    assert [d["id"] for d in segunda] == ["3", "4", "5"]
    # pasados 30 días vuelven a ser pendientes
    assert [d["id"] for d in elegir_discos(discos, HOY + dt.timedelta(days=31), 150, 0, 3, [COUNTRY], cache)] == ["0", "1", "2"]


def test_i2_lo_hallado_no_es_pendiente():
    d = {"id": "a"}
    assert not pendiente({"a|klof": {"fecha": "2026-01-01", "url": "https://x/1"}}, d, COUNTRY, HOY, 30)


def test_i3_error_pasajero_se_reintenta_a_un_dia_y_no_a_treinta():
    d = {"id": "a"}
    err = {"a|klof": {"fecha": HOY.isoformat(), "url": None, "error": True}}
    assert not pendiente(err, d, COUNTRY, HOY, 30)
    assert pendiente(err, d, COUNTRY, HOY + dt.timedelta(days=1), 30)
    no_hay = {"a|klof": {"fecha": HOY.isoformat(), "url": None}}
    assert not pendiente(no_hay, d, COUNTRY, HOY + dt.timedelta(days=1), 30)


def test_i3_web_sin_buscador_se_deja_90_dias():
    cache = {"_sin_buscador|klof": {"fecha": HOY.isoformat()}}
    assert not pendiente(cache, {"id": "a"}, COUNTRY, HOY + dt.timedelta(days=89), 30)
    assert pendiente(cache, {"id": "a"}, COUNTRY, HOY + dt.timedelta(days=91), 30)


class _R:
    def __init__(self, estado, texto=""):
        self.estado, self.texto = estado, texto


class _Nav:
    def __init__(self, r):
        self.r = r

    def get(self, url):
        return self.r


def test_i3_buscar_distingue_5xx_de_web_sin_buscador():
    with pytest.raises(ConnectionError):
        buscar(_Nav(_R(503)), "https://x", "a", "b")
    with pytest.raises(SinBuscador):
        buscar(_Nav(_R(404)), "https://x", "a", "b")
    with pytest.raises(SinBuscador):
        buscar(_Nav(_R(200, "<html>")), "https://x", "a", "b")
    assert buscar(_Nav(_R(200, '[{"link": "https://x/1", "title": {"rendered": "A &amp; B"}, "date": "2026-01-02T00:00"}]')),
                  "https://x", "a", "b") == [{"url": "https://x/1", "titular": "A & B", "fecha": "2026-01-02", "categorias": []}]


def test_i5_titulo_corto_y_fecha_lejana_no_valen():
    assert coincide("Neon Macaw: Up", "Neon Macaw", "Up", titulo_min=1)
    assert not coincide("Neon Macaw: Up", "Neon Macaw", "Up", titulo_min=3)             # título de 2 letras
    assert coincide("Neon Macaw “Letters”", "Neon Macaw", "Letters", 3, "2026-05-01", "2026-05-20", 120)
    assert not coincide("Neon Macaw “Letters”", "Neon Macaw", "Letters", 3, "2026-05-01", "2019-03-02", 120)   # reseña de otro año
    assert coincide("Neon Macaw “Letters”", "Neon Macaw", "Letters", 3, "2026-05-01", None, 120)              # sin fecha de reseña: se acepta


def test_i4_i6_una_revista_por_hilo_y_resumen_en_estado_fuentes(tmp_path, monkeypatch):
    import json
    from scraper import candidatos_io, busqueda_inversa as B
    hoy = dt.date.today()
    cfg = B.cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], candidatos=str(tmp_path / "c.json"), estado_fuentes=str(tmp_path / "e.json"),
                    busqueda_inversa_resumen=str(tmp_path / "bi.json"))      # N9.305: antes escribía en data/busqueda_inversa.json real
    cfg["busqueda_inversa"] = dict(cfg["busqueda_inversa"], fuentes=["r1", "r2"], cache=str(tmp_path / "cache.json"), guardar_cada=1,
                                indice={"modo": "buscador"})      # N9.321: este caso prueba el modo antiguo (una pregunta por disco)
    fuentes = [{"id": i, "nombre": i.upper(), "web": f"https://{i}.example", "familia": "blues"} for i in ("r1", "r2")]
    disco = {"id": "d1", "artista": "Neon Macaw", "titulo": "Letters to Nora", "fecha": hoy.isoformat(), "familias": ["blues"], "fuentes": [{"id": "x"}]}
    (tmp_path / "c.json").write_text(json.dumps([disco]), encoding="utf-8")
    (tmp_path / "e.json").write_text('{"ventana": []}', encoding="utf-8")
    monkeypatch.setattr(B, "cargar_config", lambda: cfg)
    monkeypatch.setattr(B, "cargar_yaml", lambda r: {"fuentes": fuentes})
    monkeypatch.setattr(B, "ruta", lambda r: r)
    hilos = set()

    def falso_buscar(nav, host, artista, titulo):
        import threading
        hilos.add(threading.get_ident())
        if "r1" in host:
            return [{"url": "https://r1.example/review/p", "titular": "Neon Macaw “Letters to Nora”", "fecha": hoy.isoformat()}]
        return [{"url": "https://r2.example/p", "titular": "Otra cosa", "fecha": hoy.isoformat()}]
    monkeypatch.setattr(B, "buscar", falso_buscar)
    monkeypatch.setattr(B, "Navegador", lambda c, r: object())
    assert B.main() == 0
    res = json.loads((tmp_path / "e.json").read_text(encoding="utf-8"))["busqueda_inversa"]
    assert res["consultas"] == 2 and res["resenas_nuevas"] == 1 and res["por_revista"]["r1"]["aciertos"] == 1 and res["por_revista"]["r2"]["aciertos"] == 0
    assert json.loads((tmp_path / "e.json").read_text(encoding="utf-8"))["ventana"] == []             # lo demás del estado se conserva
    assert candidatos_io.leer(str(tmp_path / "c.json"))[0]["resenas"][0]["fuente"] == "r1"
    assert json.loads((tmp_path / "cache.json").read_text(encoding="utf-8"))["d1|r2"]["url"] is None


def test_resumen_deja_rastro_propio_con_la_identidad_de_la_carga(tmp_path, monkeypatch):
    """N9.102-1a: el resumen queda en su fichero (rama datos) y en estado_fuentes; dos ejecuciones se acumulan."""
    import json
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
    import json
    from scraper import busqueda_inversa as bi, pipeline
    cfg = {"busqueda_inversa": {"activo": False}, "rutas": {"busqueda_inversa_resumen": str(tmp_path / "bi.json"),
                                                            "estado_fuentes": str(tmp_path / "ef.json")}}
    monkeypatch.setattr(bi, "cargar_config", lambda: cfg)
    monkeypatch.setattr(bi, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline, "identidad_ejecucion", lambda *a, **k: {"id": "x", "rama": "r"})
    assert bi.main() == 0
    d = json.load(open(tmp_path / "bi.json", encoding="utf-8"))
    assert d["ultima"]["consultas"] == 0 and "desactivada" in d["ultima"]["motivo"]


def test_n9103_37_deficit_menos_de_tres_resenas_y_solo_resenas():
    """N9.103-3.7: con min_resenas=3 entran los discos con 1-2 reseñas (los de menos primero); un medio que ya reseñó no se repite;
    entrevistas y noticias no se aceptan como reseña."""
    from scraper.busqueda_inversa import es_resena
    d = [{"id": "a", "fecha": "2026-11-01", "familias": ["country"], "resenas": [{"url": "1"}, {"url": "2"}]},
         {"id": "b", "fecha": "2026-11-01", "familias": ["country"], "resenas": [{"url": "1"}]},
         {"id": "c", "fecha": "2026-11-01", "familias": ["country"], "resenas": [{"url": "1"}, {"url": "2"}, {"url": "3"}]},
         {"id": "d", "fecha": "2026-11-01", "familias": ["country"]}]
    assert [x["id"] for x in elegir_discos(d, HOY, 150, 0, 10, [COUNTRY], min_resenas=3)] == ["d", "b", "a"]
    assert [x["id"] for x in elegir_discos(d, HOY, 150, 0, 10, [COUNTRY])] == ["d"]            # por defecto, el comportamiento antiguo
    x = {"id": "a", "resenas": [{"nombre": "KLOF – reseñas", "url": "https://y/1"}]}
    assert _poner(x, COUNTRY, "https://y/2", None) == 0                                          # mismo medio, otra URL: no se duplica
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
        filas = list(csv.DictReader(f))
    mal = [(r["url"], r["veredicto"]) for r in filas if (r["veredicto"] == "reseña") != es_resena(
        r["titular"], r["url"], cfg["no_es_resena"], blancas[r["url"].split("/")[2].removeprefix("www.")], r["categorias"].split(), cfg["secciones"])]
    assert len(filas) == 51 and not mal, mal
    # y las que ya estaban guardadas ni se publican ni se vuelven a poner
    mala, buena = next(iter(no_son_resenas())), next(r["url"] for r in filas if r["veredicto"] == "reseña")
    d = {"resenas": [{"fuente": "x", "url": mala}, {"fuente": "y", "url": buena}]}
    completar_resenas(d, {})
    assert [r["url"] for r in d["resenas"]] == [buena] and _poner({"resenas": []}, {"id": "x", "nombre": "X"}, mala, None) == 0


def test_una_revista_que_nunca_acierta_se_deja_y_lo_repuesto_no_cuenta_como_nuevo(tmp_path, monkeypatch):
    """N9.551: Blues Blast se llevaba un tercio de las preguntas de cada carga (339) sin una sola reseña hallada."""
    import json
    from scraper import busqueda_inversa as B
    hoy = dt.date.today()
    cfg = B.cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], candidatos=str(tmp_path / "c.json"), estado_fuentes=str(tmp_path / "e.json"), busqueda_inversa_resumen=str(tmp_path / "bi.json"))
    cfg["busqueda_inversa"] = dict(cfg["busqueda_inversa"], fuentes=["nada", "algo"], cache=str(tmp_path / "cache.json"), sin_aciertos_tope=3, sin_aciertos_dias=90)
    fuentes = [{"id": i, "nombre": i.upper(), "web": f"https://{i}.example", "familia": "blues"} for i in ("nada", "algo")]
    discos = [{"id": f"d{n}", "artista": f"Artista {n}", "titulo": f"Disco Largo {n}", "fecha": hoy.isoformat(), "familias": ["blues"], "fuentes": [{"id": "x"}]}
              for n in range(6)]
    (tmp_path / "c.json").write_text(json.dumps(discos), encoding="utf-8")
    monkeypatch.setattr(B, "cargar_config", lambda: cfg)
    monkeypatch.setattr(B, "cargar_yaml", lambda r: {"fuentes": fuentes})
    monkeypatch.setattr(B, "ruta", lambda r: r)
    monkeypatch.setattr(B, "Navegador", lambda c, r: object())
    pedidas = []

    def falso_buscar(nav, host, artista, titulo):
        pedidas.append(host)
        return [{"url": f"{host}/review/{titulo[-1]}", "titular": f"{artista} “{titulo}”", "fecha": hoy.isoformat()}] if "algo" in host and titulo.endswith("5") else []
    monkeypatch.setattr(B, "buscar", falso_buscar)
    leer = lambda: json.loads((tmp_path / "bi.json").read_text(encoding="utf-8"))["ultima"]
    B.main()
    assert pedidas.count("https://nada.example") == 3 and pedidas.count("https://algo.example") == 3      # las 3 primeras de cada una fallan
    pedidas.clear()
    B.main()
    assert "https://nada.example" not in pedidas
    # lo hallado en otra carga se repone sin preguntar y sin contarlo como nuevo
    (tmp_path / "c.json").write_text(json.dumps(discos), encoding="utf-8")
    (tmp_path / "cache.json").write_text(json.dumps({"d5|algo": {"fecha": hoy.isoformat(), "url": "https://algo.example/review/5", "fecha_resena": hoy.isoformat()},
                                                     **{f"d{n}|nada": {"fecha": hoy.isoformat(), "url": None} for n in range(6)}}), encoding="utf-8")
    B.main()
    assert leer()["resenas_repuestas"] == 1 and leer()["resenas_nuevas"] == 0 and leer()["por_revista"]["nada"]["consultas"] == 0
    # pasado el plazo se le vuelve a preguntar
    vieja = (hoy - dt.timedelta(days=91)).isoformat()
    cache = {**{f"d{n}|nada": {"fecha": vieja, "url": None} for n in range(6)}, "_sin_aciertos|nada": {"fecha": vieja}}
    assert not B.no_acierta_nunca(cache, fuentes[0], hoy, 3, 90) and B.pendiente(cache, discos[0], fuentes[0], hoy, 30)
