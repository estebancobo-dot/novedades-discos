"""N9.684: qué artista de Deezer es cada uno. Sin red: Deezer contesta lo que diga la prueba."""
import datetime as dt
import json
import threading
from types import SimpleNamespace

import pytest

from scraper import artistas_fama as A
from scraper import cache_almacen
from scraper.artistas_deezer import ajenos, quitar_siluetas, Enlaces, elegir, identificar, numeros_de_musicbrainz
from scraper.artistas_nombres import aplicar_resueltos, conciliar_nombres
from scraper.http import Bloqueado
from scraper.radar import titulo_base
from scraper.web.artistas import _paginas_artista

F = {i: f"{i:032x}" for i in range(1, 10)}
CFG = {"identificar": {"activo": True}}
HOY = lambda: dt.date.today().isoformat()


def _disco(artista, titulo="T", mb=(), dz=None):
    return {"id": f"{artista}-{titulo}", "artista": artista, "titulo": titulo, "fecha": "2025-01-01", "mbid_artistas": list(mb), **({"deezer": {"id": dz}} if dz else {})}


def _dz(foto=None, n=None, fans=5):
    return {"fans": fans, "foto": F.get(foto, ""), "fecha": HOY(), **({"n": n} if n else {})}


def _pagina(tmp_path, publicados, discos, fama, nombres):
    _paginas_artista(str(tmp_path), discos, publicados, {m: {"nombre": n} for m, n in nombres.items()}, fama_art=fama, indice=publicados)
    return {p.stem: json.loads(p.read_text()) for p in tmp_path.rglob("artistas/*.json") if p.stem != "indice"}


# ------------------------------------------------------------------------------------------------ lo que ya se sabe
def test_thin_lizzy_toma_la_foto_de_otro_disco_suyo_que_no_esta_publicado(tmp_path):
    vivo, viejo = _disco("Thin Lizzy", "Live in Cleveland 1976", ["tl"]), _disco("Thin Lizzy", "Night Life", ["tl"], 253410)
    p = _pagina(tmp_path, [vivo], [vivo, viejo], {"dz_disco": {"253410": 1}, "dz": {"1": _dz(1)}}, {"tl": "Thin Lizzy"})
    assert p["thin-lizzy"]["artistas"][0]["dz"]["foto"] == F[1]


def test_un_disco_con_otra_firma_solo_vale_si_deezer_dice_que_es_el():
    d = [_disco("Ozzy Osbourne", mb=["oz"]), _disco("Ozzy Osbourne & Black Sabbath", mb=["oz", "bs"], dz=10)]
    fama = {"dz_disco": {"10": 1}, "dz": {"1": _dz(1)}}
    e = Enlaces(d, fama, {"oz": "Ozzy Osbourne", "bs": "Black Sabbath"})
    assert e.de("oz", "Ozzy Osbourne") is None and e.por_confirmar() == [1]           # aún no se sabe de quién es
    fama["dz"]["1"]["n"] = "OZZY OSBOURNE"
    assert e.de("oz", "Ozzy Osbourne") == 1 and e.por_confirmar() == []
    fama["dz"]["1"]["n"] = "Black Sabbath"
    assert e.de("oz", "Ozzy Osbourne") is None and e.de("oz", "Ozzy Osbourne & Black Sabbath") is None      # la foto del invitado, nunca


def test_de_dos_paginas_del_mismo_artista_manda_la_que_mas_siguen():
    """27-dic: Deezer repite páginas de artista. Contado: en 329 de 7.656 el disco lleva a una y MusicBrainz enlaza otra."""
    d = [_disco("Danheim", mb=["da"], dz=10)]
    fama = {"dz_disco": {"10": 1}, "dz_enlace": {"da": {"id": 2}}, "dz": {"1": _dz(1, "Danheim", 128)}}
    e = Enlaces(d, fama, {"da": "Danheim"})
    assert e.por_confirmar() == [2] and e.de("da", "Danheim") == 1                  # aún no se sabe cuántos la siguen
    fama["dz"]["2"] = _dz(2, "Danheim", 38330)
    assert e.de("da", "Danheim") == 2 and e.por_confirmar() == []
    fama["dz"]["2"] = _dz(2, "Danheim", 3)
    assert e.de("da", "Danheim") == 1


def test_una_colaboracion_lleva_la_del_primero_que_firma():
    d = [_disco("Neil Young", mb=["ny"], dz=10), _disco("Neil Young & Promise of the Real", mb=["ny", "pr"])]
    e = Enlaces(d, {"dz_disco": {"10": 1}, "dz": {"1": _dz(1)}}, {"ny": "Neil Young"})
    assert e.de("ny", "Neil Young & Promise of the Real") == 1


def test_se_prefiere_el_disco_que_firma_con_su_nombre_y_el_que_tiene_foto():
    d = [_disco("A", mb=["a"], dz=10), _disco("A & B", mb=["a", "b"], dz=20)]
    fama = {"dz_disco": {"10": 1, "20": 2}, "dz": {"1": _dz(1), "2": _dz(2, "A", fans=900)}}
    e = Enlaces(d, fama, {"a": "A", "b": "B"})
    assert e.opciones("a", "A") == [1, 2] and e.de("a", "A") == 1 and e.de("a", "A & B") == 2
    fama["dz"]["1"]["foto"] = ""
    assert e.de("a", "A") == 2 and e.sin_foto() == []
    fama["dz_mb"] = {"a": {"id": 3}}
    assert e.de_fuera() == []                                                        # ya tiene foto por sus discos: no se pide otra ficha
    fama["dz"]["2"]["foto"] = ""
    assert e.sin_foto() == ["a"] and e.de("a", "A") == 1 and e.de_fuera() == [3]


def test_la_silueta_gris_de_deezer_es_no_tener_foto(tmp_path):
    """Slash y Fishbone, 27-dic: 120 números de Deezer con el mismo identificador. Lo guardado se corrige sin volver a pedirlo y la web no lo enseña aunque aún esté."""
    gris = "d41d8cd98f00b204e9800998ecf8427e"
    assert A.foto_deezer({"picture_big": f"https://x/artist/{gris}/5.jpg"}) == ""
    d, sucia = [_disco("Slash", mb=["s"], dz=10)], lambda: {"dz_disco": {"10": 1}, "dz": {"1": {**_dz(n="Slash"), "foto": gris}}, "dz_mb": {"s": {"img": "Slash.jpg", "f": HOY()}}}
    a = _pagina(tmp_path, d, d, sucia(), {"s": "Slash"})["slash"]["artistas"][0]
    assert a["dz"]["foto"] == "" and a["commons"] == "Slash.jpg"
    nav, fama = Deezer({}), sucia()
    _carga(tmp_path, nav, d, {"s": _ficha("Slash")}, fama)
    assert fama["dz"]["1"]["foto"] == "" and nav.pedidas == []


def test_una_foto_que_llevan_tres_artistas_no_es_de_nadie():
    """Gaerea y Owls, 27-dic: siluetas con otro identificador y una imagen en blanco. Dos números con la misma foto son un artista con dos fichas."""
    fama = {"dz": {str(i): {"foto": f} for i, f in enumerate(["a"] * 3 + ["b"] * 2 + ["c", ""])}}
    assert quitar_siluetas(fama, 3) == 3 and [e["foto"] for e in fama["dz"].values()] == ["", "", "", "b", "b", "c", ""]


def test_el_enlace_de_musicbrainz_con_deezer_vale_sin_buscar(tmp_path, monkeypatch):
    enlace = lambda u: {"enlaces": {"deezer": u}}
    monkeypatch.setattr(cache_almacen, "musicbrainz", lambda c: {"art:e": enlace("https://www.deezer.com/fr/artist/4"), "art:x": enlace("https://www.deezer.com/artist/9"), "art:o": {"enlaces": {}}})
    d = [_disco("Ella", mb=["e"]), _disco("Otro", mb=["o"])]
    numeros = numeros_de_musicbrainz({"rutas": {"cache_musicbrainz": "x"}}, d)
    assert numeros == {"e": {"id": 4}}
    nav = Deezer({4: ("Ella", [])})
    _, fama = _carga(tmp_path, nav, d[:1], {"e": _ficha("Ella")}, {"dz": {}, "dz_disco": {}, "dz_enlace": numeros})
    assert nav.pedidas == ["artist/4"] and _pagina(tmp_path, d, d, fama, {"e": "Ella"})["ella"]["artistas"][0]["dz"]["foto"] == F[4]


def test_quien_no_esta_en_musicbrainz_lleva_la_foto_de_sus_discos(tmp_path):
    d = [_disco("Marty Falle", dz=10), _disco("Burntwood", dz=20), _disco("Denzel Curry and Kenneth Blume", dz=30)]
    fama = {"dz_disco": {"10": 1, "20": 2, "30": 3}, "dz": {"1": _dz(1), "2": _dz(2, "Brantwood"), "3": _dz(3, "Denzel Curry")}}
    p = _pagina(tmp_path, d, d, fama, {})
    assert p["marty-falle"]["dz"] == {"id": 1, "fans": 5, "foto": F[1]} and p["marty-falle"]["artistas"] == []
    assert "dz" not in p["burntwood"] and p["denzel-curry-and-kenneth-blume"]["dz"]["id"] == 3


def test_la_foto_libre_de_wikimedia_solo_si_deezer_no_tiene(tmp_path):
    d = [_disco("A", mb=["a"]), _disco("B", mb=["b"], dz=10), _disco("C", mb=["c"], dz=20)]
    fama = {"dz_disco": {"10": 1, "20": 2}, "dz": {"1": _dz(), "2": _dz(2)}, "dz_mb": {m: {"img": f"{m}.jpg", "f": HOY()} for m in "abc"}}
    p = _pagina(tmp_path, d, d, fama, {m: m.upper() for m in "abc"})
    assert [p[m]["artistas"][0].get("commons") for m in "abc"] == ["a.jpg", "b.jpg", None]


# ------------------------------------------------------------------------------------------- reconocerlos por sus discos
VECES = {"live": 216, "greatest hits": 242, "home": 52}


@pytest.mark.parametrize("candidatos,suyos,sale", [
    ({1: {"alma mater"}}, {"alma mater", "live"}, 1),
    ({1: {"help"}}, {"otro"}, None),                                                  # homónimo: se llama igual y nada más
    ({1: {"live"}}, {"live"}, None),                                                  # un título que tienen todos no prueba nada…
    ({1: {"live", "greatest hits"}}, {"live", "greatest hits"}, 1),                   # …dos, sí,
    ({1: {"live", "home"}, 2: {"x"}}, {"live", "home"}, None),                        # pero no si hay otro que se llama igual
    ({1: {"los nuestros"}}, {"los nuestros"}, None),                                  # el disco que se llama como el grupo lo tiene cualquiera de los dos
    ({1: {"x"}, 2: {"alma mater"}}, {"alma mater"}, 2),
    ({1: {"alma mater"}, 2: {"night fall"}}, {"alma mater", "night fall"}, None),     # empate
    ({1: {"alma mater"}, 2: {"night fall", "red sea"}}, {"alma mater", "night fall", "red sea"}, 2),
    ({}, {"alma mater"}, None),
])
def test_que_se_llame_igual_no_basta(candidatos, suyos, sale):
    from collections import Counter
    e = elegir(candidatos, suyos, Counter({t: 1 for t in suyos} | VECES), "Los Nuestros", 3, 2)
    assert (e and e[0]) == sale


class Deezer:
    """`artistas`: {número: (nombre, títulos)}. `roto`: trozo de dirección que no contesta."""
    def __init__(self, artistas, roto=None):
        self.artistas, self.roto, self.pedidas = artistas, roto, []

    def get(self, url, **k):
        u = url.split(".com/")[-1]
        self.pedidas.append(u)
        if self.roto and self.roto[0] in u:
            raise self.roto[1]
        if u.startswith("search"):
            r = {"data": [{"id": i, "name": n} for i, (n, _) in self.artistas.items()]}
        elif "/albums" in u:
            r = {"data": [{"title": t} for t in self.artistas[int(u.split("/")[1])][1]]}
        else:
            i = int(u.split("/")[1])
            r = {"id": i, "name": self.artistas[i][0], "nb_fan": 7, "picture_big": f"https://x/artist/{F[i]}/5.jpg"}
        return SimpleNamespace(estado=200, texto=json.dumps(r))

    def post_json(self, *a, **k):
        return SimpleNamespace(estado=200, texto=json.dumps({"results": {"bindings": []}}))


def _carga(tmp_path, nav, discos, fichas, fama=None, **cfg):
    fama = fama if fama is not None else {"dz": {}, "dz_disco": {}}
    fichas = fichas | {f"x{i}": _ficha(f"Otro {i}", "Live", "Greatest Hits") for i in range(3)}      # son comunes porque los tienen muchos, no por una lista
    return A._fama_dz({**CFG, **cfg}, discos, nav, fama, threading.Lock(), str(tmp_path / "f.json"), None, fichas), fama


def _ficha(nombre, *titulos):
    return {"nombre": nombre, "discografia": [{"t": t} for t in titulos]}


def test_se_reconoce_por_la_discografia_de_musicbrainz_y_no_se_repite(tmp_path):
    nav = Deezer({1: ("Buck Owens", ["Christmas"]), 2: ("Buck Owens", ["Sweet Rosie Jones (Remastered)", "Live"]), 3: ("Buck Owens Band", ["Sweet Rosie Jones"])})
    discos, fichas = [_disco("Buck Owens", "Inédito", ["bo"])], {"bo": _ficha("Buck Owens", "Sweet Rosie Jones", "Live")}
    motivo, fama = _carga(tmp_path, nav, discos, fichas)
    assert motivo is None and fama["dz_titulos"] == {"bo": {"f": HOY(), "id": 2, "t": "sweet rosie jones"}} and fama["dz"]["2"]["foto"] == F[2]
    assert nav.pedidas == ["search/artist?limit=5&q=Buck%20Owens", "artist/1/albums?limit=50", "artist/2/albums?limit=50", "artist/2"]
    nav.pedidas.clear()
    _carga(tmp_path, nav, discos, fichas, fama)
    assert nav.pedidas == []


def test_un_homonimo_famoso_no_se_acepta_y_queda_apuntado(tmp_path):
    nav = Deezer({1: ("The Beatles", ["Help!", "Greatest Hits"])})
    discos, fichas = [_disco("The Beatles", "Garage Tape 1983", ["otros"])], {"otros": _ficha("The Beatles", "Garage Tape 1983", "Greatest Hits")}
    _, fama = _carga(tmp_path, nav, discos, fichas)
    assert fama["dz_titulos"] == {"otros": {"f": HOY()}} and fama["dz"] == {}
    nav.pedidas.clear()
    _carga(tmp_path, nav, discos, fichas, fama)
    assert nav.pedidas == []                                                         # el «no está» también se recuerda…
    fama["dz_titulos"]["otros"]["f"] = (dt.date.today() - dt.timedelta(days=200)).isoformat()
    _carga(tmp_path, nav, discos, fichas, fama)
    assert len(nav.pedidas) == 2                                                     # …hasta que caduca


@pytest.mark.parametrize("roto", ["search", "albums"])
def test_si_deezer_no_contesta_no_se_apunta_como_que_no_esta(tmp_path, roto):
    nav = Deezer({1: ("Ella", ["Alma Mater"])}, (roto, ConnectionError("x")))
    motivo, fama = _carga(tmp_path, nav, [_disco("Ella", "Alma Mater", ["e"])], {"e": _ficha("Ella")})
    assert motivo is None and fama["dz_titulos"] == {}


def test_si_deezer_bloquea_se_para_a_la_primera(tmp_path):
    nav = Deezer({1: ("Ella", ["Alma Mater"])}, ("search", Bloqueado("captcha")))
    motivo, fama = _carga(tmp_path, nav, [_disco("Ella", "Alma Mater", ["e"]), _disco("Otro")], {"e": _ficha("Ella")})
    assert motivo == "captcha" and len(nav.pedidas) == 1 and fama["dz_titulos"] == {}


def test_respeta_el_cupo_y_espera_a_quien_no_tiene_leida_su_ficha(tmp_path):
    nav = Deezer({1: ("Ella", ["Alma Mater"])})
    discos = [_disco("Ella", "Alma Mater", ["e"]), _disco("Ella", "Sin MusicBrainz")]
    _, fama = _carga(tmp_path, nav, discos, {})                                       # su discografía llega en esta carga: se busca en la siguiente. La página es suya, no del otro
    assert nav.pedidas == [] and fama["dz_titulos"] == {}
    _, fama = _carga(tmp_path, nav, discos, {"e": _ficha("Ella")}, max_consultas_deezer=1)
    assert len(nav.pedidas) == 1 and fama["dz_titulos"] == {}


def test_los_mas_escuchados_primero():
    discos, fichas = [_disco(n, "Uno", [n.lower()]) for n in "ABC"], {n.lower(): _ficha(n) for n in "ABC"}
    fama, vistos = {"lb": {"c": 900, "a": 3}}, []
    identificar({}, discos, fichas, Enlaces(discos, fama, {m: e["nombre"] for m, e in fichas.items()}), lambda u: vistos.append(u[-1]) or {"data": []}, threading.Lock())
    assert vistos == ["C", "A", "B"] and titulo_base("Uno") == "uno"


# ------------------------------------------------------------------------------------------------ N9.690: se llama igual y es otro
HOMONIMOS = {"homonimos": {"activo": True, "titulos_min": 3}}


def _isis(titulos_en_deezer, *mb):
    nav = Deezer({7: ("Isis", titulos_en_deezer)})
    return nav, [_disco("Isis", "Stardust Remains", ["metal"], 70)], {"metal": _ficha("Isis", *(mb or ("Oceanic", "Panopticon", "Celestial")))}, {"dz": {}, "dz_disco": {"70": 7}}


def test_un_grupo_que_se_llama_igual_no_lleva_la_ficha_del_otro(tmp_path):
    nav, discos, fichas, fama = _isis(["Stardust Remains", "Moon", "Sea"])
    _carga(tmp_path, nav, discos, fichas, fama, **HOMONIMOS)
    assert fama["dz_mismo"] == {"metal:7": {"f": HOY(), "si": False}} and ajenos(fama) == {"70": {"metal"}}
    assert aplicar_resueltos(discos, {"isis": {"m": "metal"}}, {}, ajenos(fama)) == 0
    assert discos[0]["mbid_artistas"] == [] and discos[0]["no_es_artista"] == ["metal"]
    assert conciliar_nombres(discos, {"metal": {"nombre": "Isis"}}) == {}                      # ni entra en su página por llamarse igual
    nav.pedidas.clear()
    _carga(tmp_path, nav, discos, fichas, fama, **HOMONIMOS)
    assert not [u for u in nav.pedidas if u.startswith("artist/7/albums")]                     # ya comparado: no se repite
    assert aplicar_resueltos(discos, {"isis": {"m": "metal"}}, {}, {}) == 1 and "no_es_artista" not in discos[0]      # si resulta que sí era, vuelve


@pytest.mark.parametrize("en_deezer, mb", [(["Oceanic (Remastered)", "Moon", "Sea"], ()), (["Moon", "Sea"], ()), (["Moon", "Sea", "Sun"], ("Oceanic", "Panopticon"))])
def test_con_un_disco_en_comun_o_con_pocos_discos_no_se_separa(tmp_path, en_deezer, mb):
    nav, discos, fichas, fama = _isis(en_deezer, *mb)
    _carga(tmp_path, nav, discos, fichas, fama, **HOMONIMOS)
    assert ajenos(fama) == {}


def test_un_disco_que_esta_en_musicbrainz_no_se_toca(tmp_path):
    nav, discos, fichas, fama = _isis(["Moon", "Sea", "Sun"])
    discos[0]["mbid"] = "rg"
    _carga(tmp_path, nav, discos, fichas, fama, **HOMONIMOS)
    assert fama["dz_mismo"] == {} and aplicar_resueltos(discos, {}, {}, {"70": {"metal"}}) == 0 and discos[0]["mbid_artistas"] == ["metal"]
