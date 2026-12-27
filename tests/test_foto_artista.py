"""N9.531: la dirección de la foto del artista se guarda en la recogida y la web la pide sin pasar por la API de Deezer."""
import datetime as dt
import json
import threading
from types import SimpleNamespace

from scraper.artistas_fama import _fama_dz, foto_deezer

H = "63ee5c28add70150aaff4f33371ab5a5"
GRANDE = "https://cdn-images.dzcdn.net/images/artist/{}/500x500-000000-80-0-0.jpg"


def test_identificador_de_la_foto():
    assert foto_deezer({"picture_big": GRANDE.format(H)}) == H
    assert foto_deezer({"picture_big": GRANDE.format("")}) == "" and foto_deezer({}) == ""      # Deezer pone una silueta gris: es que no tiene


def test_se_guarda_aunque_los_seguidores_sean_recientes(tmp_path):
    hoy = dt.date.today().isoformat()
    fama = {"dz_disco": {"1": 7, "2": 8}, "dz": {"7": {"fans": 5, "fecha": hoy}, "8": {"fans": 6, "foto": "", "fecha": hoy}}}
    pedidas = []

    def get(url, **k):
        pedidas.append(url)
        return SimpleNamespace(estado=200, texto=json.dumps({"nb_fan": 9, "picture_big": GRANDE.format(H)}))
    _fama_dz({"enlazar_wikidata": False}, [{"artista": "A", "mbid_artistas": ["a"], "deezer": {"id": 1}}, {"artista": "B", "mbid_artistas": ["b"], "deezer": {"id": 2}}], SimpleNamespace(get=get), fama, threading.Lock(), str(tmp_path / "f.json"))
    assert pedidas == ["https://api.deezer.com/artist/7"] and fama["dz"]["7"] == {"fans": 9, "foto": H, "n": "", "fecha": hoy}


def test_la_web_lleva_la_foto_del_artista_y_la_de_sus_parecidos(tmp_path):
    from scraper.web.artistas import _paginas_artista
    discos = [{"id": n, "artista": n.upper(), "titulo": "T", "mbid_artistas": [f"m-{n}"], "deezer": {"id": i}} for i, n in enumerate("abc", 1)]
    fama = {"dz_disco": {"1": 7, "2": 8, "3": 9}, "dz": {"7": {"fans": 5, "foto": H}, "8": {"fans": 5, "foto": H}, "9": {"fans": 5, "foto": ""}}}
    _paginas_artista(str(tmp_path), discos, discos, {f"m-{n}": {} for n in "abc"}, {"m-a": {"p": [{"m": "m-b"}, {"m": "m-c"}]}}, fama)
    a = json.loads(next(tmp_path.rglob("a.json")).read_text())
    assert a["artistas"][0]["dz"] == {"id": 7, "fans": 5, "foto": H}
    assert [(x["n"], x.get("foto")) for x in a["parecidos"]] == [("B", H), ("C", None)] and "dz" not in a["parecidos"][1]      # sin foto: solo el nombre
