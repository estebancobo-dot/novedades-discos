"""N9.644: la ficha de un sello sale del sello que MusicBrainz dice de nuestros propios discos, nunca de otro con el mismo nombre."""
import json
import types

from scraper import sellos as S
from scraper.web.sellos import clave_sello

FIN = ["records", "inc"]
A, B, C = "a" * 8 + "-0000-0000-0000-" + "0" * 12, "b" * 8 + "-0000-0000-0000-" + "0" * 12, "c" * 8 + "-0000-0000-0000-" + "0" * 12


def _resp(texto, estado=200):
    return types.SimpleNamespace(estado=estado, texto=json.dumps(texto), desde_cache=False)


class Nav:
    """Contesta según el servidor; apunta lo pedido."""
    def __init__(self, sellos_por_disco, wikidata=(), commons=(), wiki=()):
        self.s, self.wd, self.co, self.wi, self.pedidas = sellos_por_disco, wikidata, commons, wiki, []

    def get(self, url, **kw):
        self.pedidas.append(url)
        if "musicbrainz.org" in url:
            return _resp({"releases": [{"release-group": {"id": rg}, "label-info": [{"label": {"id": i, "name": n}} for i, n in l]} for rg, l in self.s.items() if rg in url]})
        if "commons" in url:
            return _resp({"query": {"pages": list(self.co)}})
        return _resp({"query": {"pages": list(self.wi)}})

    def flujo(self, url):
        return types.SimpleNamespace(raw=types.SimpleNamespace(read=lambda *a, **k: b"png"), close=lambda: None)

    def post_json(self, url, cuerpo, **kw):
        return _resp({"results": {"bindings": list(self.wd)}})


def _fila(i, nombre, rel=(), **mas):
    return {"id": i, "name": nombre, "relations": list(rel), **mas}


def _rel(tipo, sentido, i, nombre, **mas):
    return {"type": tipo, "direction": sentido, "target-type": "label", "label": {"id": i, "name": nombre}, **mas}


def test_el_sello_lo_dice_el_disco_y_no_el_nombre():
    suyos = {"Atlas Records": [{"mbid": "rg1"}, {"mbid": "rg2"}], "Otro": [{"mbid": "rg3"}]}
    formas = {"Atlas Records": {"atlas"}, "Otro": {"otro"}}
    nav = Nav({"rg1": [(C, "Distribuidora")], "rg2": [(A, "Atlas"), (C, "Distribuidora")], "rg3": [(B, "Otro nombre")]})
    assert S.quien_es(nav, ["Atlas Records", "Otro"], suyos, formas, {}, FIN) == {"Atlas Records": A, "Otro": None}      # rg1 no lo dice: se pregunta por el siguiente disco
    assert len(nav.pedidas) == 2


def test_dueno_es_otra_empresa_y_no_su_propia_sociedad():
    filas = [_fila(A, "Atlas Records", [_rel("imprint", "backward", B, "Atlas Records, Inc."), _rel("label ownership", "backward", C, "Vieja casa", ended=True)]),
             _fila(B, "Atlas Records, Inc.", [_rel("label ownership", "backward", C, "Grupo Mundo")])]
    f = S.del_volcado(filas, {A})[A]
    assert S.dueno(f, FIN) == "Grupo Mundo"
    assert S.dueno(S.del_volcado(filas[:1], {A})[A], FIN) is None


def test_pais_de_la_region_y_nunca_europa_ni_el_mundo():
    assert S._pais({"country": None, "area": {"iso-3166-2-codes": ["US-PA"]}}) == "US"
    assert S._pais({"country": "XW"}) is None and S._pais({"area": {"name": "Berlin"}}) is None


def test_ficha_completa_y_lo_que_no_se_sabe_no_se_escribe(tmp_path, monkeypatch):
    p = tmp_path / "sellos_info.json"
    monkeypatch.setattr(S, "cargar_yaml", lambda _: {"finales": FIN, "fichas": {"minimo_nuevos": 1, "carpeta_logos": str(tmp_path / "logos")}})
    nav = Nav({"rg1": [(A, "Atlas Records")]},
              wikidata=[{"m": {"value": A}, "logo": {"value": "http://commons.wikimedia.org/wiki/Special:FilePath/Atlas%20logo.svg"}, "titulo": {"value": "Atlas Records"}}],
              commons=[{"title": "File:Atlas logo.svg", "imageinfo": [{"thumburl": "https://upload.wikimedia.org/x/330px-Atlas_logo.svg.png?u=1", "thumbwidth": 330, "thumbheight": 90}]}],
              wiki=[{"title": "Atlas Records", "extract": "Atlas Records is a label."}])
    filas = [_fila(A, "Atlas Records", [{"type": "official site", "target-type": "url", "url": {"resource": "https://atlas.example/"}},
                                        {"type": "label founder", "direction": "backward", "artist": {"name": "Ana"}}], **{"life-span": {"begin": "1990-08"}, "country": "US"})]
    discos = [{"id": 1, "sello": "Atlas Records", "mbid": "rg1", "fecha": "2026-01-01"}, {"id": 2, "sello": "Sin datos", "mbid": "rg9", "fecha": "2026-01-01"}]
    assert S.fichas({"rutas": {"sellos_info": str(p)}}, discos, nav, filas) == 0
    j = json.loads(p.read_text())
    a = j[clave_sello("Atlas", FIN)]
    assert (a["pais"], a["desde"], a["web"], a["fundadores"], a["texto"]) == ("US", "1990", "https://atlas.example/", ["Ana"], "Atlas Records is a label.")
    assert a["logo"] == {"u": f"img/sellos/{A}.png", "c": "Atlas logo.svg"} and "dueno" not in a and (tmp_path / "logos" / f"{A}.png").read_bytes() == b"png"
    assert set(j[clave_sello("Sin datos", FIN)]) == {"f"}
    antes = len(nav.pedidas)
    assert S.fichas({"rutas": {"sellos_info": str(p)}}, discos, nav, filas) == 0 and len(nav.pedidas) == antes      # lo ya mirado no se vuelve a pedir


def test_si_una_web_se_niega_se_guarda_lo_de_las_demas(tmp_path, monkeypatch):
    p = tmp_path / "sellos_info.json"
    monkeypatch.setattr(S, "cargar_yaml", lambda _: {"finales": FIN, "fichas": {"minimo_nuevos": 1}})
    monkeypatch.setattr(S, "de_wikidata", lambda *a: {A: {"titulo": "Atlas"}})

    def no(*a, **k):
        raise S.Bloqueado("HTTP 429")
    monkeypatch.setattr(S, "textos_wikipedia", no)
    assert S.fichas({"rutas": {"sellos_info": str(p)}}, [{"id": 1, "sello": "Atlas", "mbid": "rg1", "fecha": "2026-01-01"}], Nav({"rg1": [(A, "Atlas")]}), [_fila(A, "Atlas", country="US")]) == 1
    x = json.loads(p.read_text())["atlas"]
    assert x["pais"] == "US" and x["a_medias"] and "texto" not in x


def test_el_ano_es_el_de_su_primer_nombre():
    filas = [_fila(B, "Atlas", [_rel("label rename", "forward", A, "Atlas Records")], **{"life-span": {"begin": "1987"}}),
             _fila(A, "Atlas Records", [_rel("label rename", "backward", B, "Atlas")], **{"life-span": {"begin": "2022-07"}})]
    assert S.del_volcado(filas, {A})[A]["desde"] == "1987"


def test_la_foto_de_bandcamp_solo_si_no_hay_logotipo_y_una_vez():
    pedidas = []
    nav = types.SimpleNamespace(get=lambda u, **k: pedidas.append(u) or types.SimpleNamespace(estado=200, texto='<img src="https://f4.bcbits.com/img/001_21.jpg" class="band-photo" alt="x">'))
    red = {"redes": {"bandcamp": "https://a.bandcamp.com/"}}
    info = {"a": {"id": A, **red}, "b": {"id": B, "logo": {"u": "x"}, **red}, "c": {"id": C}}
    for _ in range(2):
        S.fotos_bandcamp(nav, info, ["a", "b", "c"], {}, S.dt.date(2026, 12, 24))
    assert pedidas == ["https://a.bandcamp.com/"] and info["a"]["logo"]["p"] == "https://f4.bcbits.com/img/001_23.jpg" and info["b"]["logo"] == {"u": "x"}


def test_el_sello_de_antes_apuntado_a_mano_completa_la_ficha():
    filas = [_fila(B, "Atlas", [{"type": "label founder", "direction": "backward", "artist": {"name": "Ana"}}], **{"life-span": {"begin": "1987"}}), _fila(A, "Atlas Records", country="DE")]
    f = S.del_volcado(filas, {A}, {A: B, C: B})
    assert set(f) == {A} and (f[A]["desde"], f[A]["fundadores"], f[A]["pais"], f[A]["nombre"]) == ("1987", ["Ana"], "DE", "Atlas Records")


def test_si_cortan_a_mitad_los_logotipos_copiados_valen_y_lo_que_ya_se_sabia_se_queda(tmp_path, monkeypatch):
    p = tmp_path / "sellos_info.json"
    p.write_text(json.dumps({"beta": {"f": "2020-01-01", "id": B, "a_medias": True, "logo": {"u": f"img/sellos/{B}.png", "c": "B.png"}, "texto": "Beta."}}))
    monkeypatch.setattr(S, "cargar_yaml", lambda _: {"finales": FIN, "fichas": {"minimo_nuevos": 1, "carpeta_logos": str(tmp_path / "logos")}})
    monkeypatch.setattr(S, "de_wikidata", lambda *a: {A: {"logo": "x/A.png"}, B: {"logo": "x/B.png"}})
    monkeypatch.setattr(S, "logos", lambda *a: {"A.png": "https://thumb.example/A.png", "B.png": "https://thumb.example/B.png"})
    nav = Nav({"rg1": [(A, "Atlas")], "rg2": [(B, "Beta")]})
    bien = nav.flujo

    def flujo(url):
        if url.endswith("B.png"):
            raise S.Bloqueado("HTTP 429")
        return bien(url)
    nav.flujo = flujo
    discos = [{"id": 1, "sello": "Atlas", "mbid": "rg1", "fecha": "2026-01-01"}, {"id": 2, "sello": "Beta", "mbid": "rg2", "fecha": "2026-01-01"}]
    assert S.fichas({"rutas": {"sellos_info": str(p)}}, discos, nav, [_fila(A, "Atlas"), _fila(B, "Beta")]) == 1
    j = json.loads(p.read_text())
    assert j["atlas"]["logo"]["u"] == f"img/sellos/{A}.png" and j["beta"]["logo"]["u"] == f"img/sellos/{B}.png" and j["beta"]["texto"] == "Beta."


def test_la_web_reparte_las_fichas_y_solo_las_de_nuestros_sellos(tmp_path):
    from scraper.web.sellos import TROZOS, ficheros_sellos, trozo_sello
    info = {"atlas": {"id": A, "f": "x", "pais": "US", "dueno": "Beta Records", "suyos": ["Mini", "Atlas Records"], "logo": {"u": f"img/sellos/{A}.png", "c": "A.png"}},
            "beta": {"id": B, "logo": {"u": "https://otra.example/x.png"}}, "gamma": {"f": "x"}, "ajeno": {"id": C, "pais": "FR"}}
    logos = ficheros_sellos(str(tmp_path), info, {"Atlas Records": "Atlas", "Beta": "Beta", "Gamma": "Gamma"}, FIN)
    assert logos == {"Atlas": f"img/sellos/{A}.png"}      # el de una dirección que la web no enseña, no
    carpeta = tmp_path / "data/sello"
    assert len(list(carpeta.iterdir())) == TROZOS
    todas = {k: v for p in carpeta.iterdir() for k, v in json.loads(p.read_text()).items()}
    assert set(todas) == {"atlas", "beta"} and todas["atlas"] == {"p": "US", "D": "Beta", "s": ["Mini"], "l": f"img/sellos/{A}.png", "c": "A.png", "id": A} and todas["beta"] == {"id": B}
    assert json.loads((carpeta / f"{trozo_sello('atlas')}.json").read_text())["atlas"]["p"] == "US"
