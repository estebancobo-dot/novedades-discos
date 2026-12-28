"""N9.643: cada lista de fin de año con su medio, su clase y su fichero, sin repetir la misma leída por dos sitios (scraper/web/listas.py)."""
import json
from collections import Counter

from scraper.config import cargar_yaml
from scraper.web.listas import DeLaWeb, apuntar_en_discos, ficheros_listas, genero, listas_de_otro_anio, partes, quitar_repetidas, repetidas, titulos_propios

CFG = cargar_yaml("data/listas_fin_de_anio.yaml")


def test_de_quien_es_cada_lista_y_como_se_llama():
    p = lambda n: partes(n, CFG)
    assert p("Under the Radar: Top 100 Albums of 2025") == {"m": "Under the Radar", "t": "Top 100 Albums of 2025"}
    assert p("Carl Wilson: Slate: The Best Music of 2025") == {"c": "Carl Wilson", "m": "Slate", "t": "The Best Music of 2025"}
    assert "c" not in p("Billboard: Staff: Best Albums") and p("Robert Christgau: Dean's List 2024")["c"] == "Robert Christgau"
    assert p("Roots Music Report – Top Folk Album Chart del año") == {"m": "Roots Music Report", "t": "Top Folk Album Chart"}


def test_de_que_genero_es_una_lista():
    g = lambda m, t, fams=None, n=0: genero({"m": m, "t": t}, Counter(fams or {}), n, CFG)
    assert g("Decibel", "Top 40 Albums") == "metal" and g("Rolling Stone", "Best Country Albums of 2025") == "country" and g("Rolling Stone", "Best Albums") == ""
    assert g("Quien sea", "Lo mejor", {"blues": 9}, 10) == "blues" and g("Quien sea", "Lo mejor", {"blues": 7}, 10) == "" and g("Quien sea", "Lo mejor", {"blues": 3}, 3) == ""
    assert g("Quien sea", "Lo mejor", {"indiepop": 10}, 10) == ""          # casi todas las generales son de indie: no dice nada


def _entradas(**listas):
    e = {}
    for n, ds in listas.items():
        for x in ds:
            e.setdefault(x, {"artista": f"Artista {x}", "titulo": f"Disco {x}", "listas": []})["listas"].append(n.replace("_", " "))
    return e


def test_la_misma_lista_leida_por_dos_sitios_cuenta_una_vez():
    e = {"a": {"artista": "A", "titulo": "X", "listas": ["Paste: Best Albums", "Paste – Los mejores", "NME: Best"]}, "b": {"artista": "B", "titulo": "Y", "listas": ["Paste: Best Albums", "Paste – Los mejores"]},
         "c": {"artista": "C", "titulo": "Z", "listas": ["Paste: Best Albums"]}, "d": {"artista": "D", "titulo": "W", "listas": ["Paste: Best Country Albums"]}}
    assert repetidas(e, CFG) == {"Paste – Los mejores": "Paste: Best Albums"}          # la de country es otra: no comparte discos
    discos = [{"fecha": "2025-03-01", "listas_anuales": ["Paste – Los mejores", "Paste: Best Albums", "NME: Best"]}, {"fecha": "2024-03-01", "listas_anuales": ["Paste – Los mejores"]}]
    assert quitar_repetidas({"2025": e}, discos, CFG) == 1 and e["a"]["listas"] == ["Paste: Best Albums", "NME: Best"]
    assert discos[0]["listas_anuales"] == ["Paste: Best Albums", "NME: Best"] and discos[1]["listas_anuales"] == ["Paste – Los mejores"]


def test_self_titled_es_el_disco_que_se_llama_como_su_artista():
    e = {"1": {"artista": "Mason Via", "titulo": "Self-Titled", "listas": ["A"], "puestos": {"A": 3}}, "2": {"artista": "Mason Via", "titulo": "Mason Via", "listas": ["B", "A"]}, "3": {"artista": "Otro", "titulo": "S/T", "listas": ["A"]}}
    d = [{"artista": "Mason Via", "titulo": "Mason Via", "fecha": "2025-04-18", "listas_anuales": ["B"]}, {"artista": "Otro", "titulo": "Otro", "fecha": "2019-01-01"}]
    assert titulos_propios({"2025": e}, d, CFG) == 2 and sorted(e) == ["2", "3"] and e["2"]["listas"] == ["B", "A"] and e["2"]["puestos"] == {"A": 3} and e["3"]["titulo"] == "Otro"
    assert d[0]["listas_anuales"] == ["B", "A"] and "listas_anuales" not in d[1]          # el de otro año no es ese disco


def test_un_fichero_por_lista_y_la_suma_de_todas(tmp_path):
    x = lambda i, fam, fama: {"id": i, "artista": f"Artista {i}", "titulo": f"Disco {i}", "familias": [fam], "portada": f"dz:{i}", "fama": fama}
    indice = [x("a", "metal", 1), x("b", "metal", 9), x("c", "rock", 5)]
    listas = {"2025": _entradas(Decibel=["a", "b", "z"], NME=["b", "c", "z"], The_Mercury_Prize=["c"]), "2030": {}}
    assert ficheros_listas(str(tmp_path), listas, indice, {**CFG, "suma_minimo": 1}) == {"2025": 3}
    leer = lambda n: json.loads((tmp_path / f"{n}.json").read_text(encoding="utf-8"))
    i = leer("2025")
    assert {l["k"]: (l.get("g"), l.get("p"), l["n"], l["h"]) for l in i["l"]} == {"decibel": ("metal", None, 3, 2), "nme": (None, None, 3, 2), "the-mercury-prize": (None, 1, 1, 1)} and i["s"] == ["todas", "metal", "rock"]
    caras = [l["f"] for l in i["l"]]
    assert caras[0] == ["dz:b", "dz:a"] and caras[1] == ["dz:c", "dz:b"]          # primero las que no han salido en la lista de antes
    d = leer("2025-decibel")
    assert d["d"] == [["Artista a", "Disco a", "a"], ["Artista b", "Disco b", "b"], ["Artista z", "Disco z"]] and [y["id"] for y in d["x"]] == ["a", "b"] and "o" not in d
    s = leer("2025-suma")
    assert s["d"] == [["Artista b", "Disco b", "b", 2], ["Artista c", "Disco c", "c", 2], ["Artista z", "Disco z", "", 2]] and (s["n"], s["h"]) == (3, 2)
    assert leer("2025-suma-metal")["d"] == [["Artista b", "Disco b", "b", 2]] and not (tmp_path / "2030.json").exists()


def test_un_disco_se_reconoce_aunque_la_lista_lo_escriba_de_otra_manera():
    x = lambda a, t, f="2025-09-26": {"artista": a, "titulo": t, "fecha": f}
    w = DeLaWeb([x("Robert Plant, Saving Grace with Suzi Dian", "Saving Grace"), x("Shinedown", "Ei8ht"), x("Karate", "Unsolved 2"), x("Kiss Band", "Alive", "2019-01-01"), x("Bob Mould", "Shine")])
    si = lambda a, t: (w(a, t, "2025") or {}).get("titulo")
    assert (si("Robert Plant with Suzi Dian", "Saving Grace"), si("Shinedown", "Eight")) == ("Saving Grace", "Ei8ht")
    assert [si(*p) for p in (("Karate", "Unsolved 3"), ("Kiss", "Alive"), ("Bob Dylan", "Shine"), ("Shinedown", "Planet Zero"))] == [None] * 4      # otro número, otro año, otro artista, otro título


def test_el_disco_lleva_tambien_las_listas_que_lo_escriben_de_otra_manera():
    d = [{"id": "s", "artista": "Shinedown", "titulo": "Ei8ht", "fecha": "2026-05-29", "listas_anuales": ["A"]}, {"id": "o", "artista": "Otro", "titulo": "Más", "fecha": "2026-01-01"}]
    e = {"2026": {"x": {"artista": "Shinedown", "titulo": "Eight", "listas": ["A", "B"]}}, "2019": {"y": {"artista": "Otro", "titulo": "Más", "listas": ["C"]}}}
    assert apuntar_en_discos(e, d) == 1 and d[0]["listas_anuales"] == ["A", "B"] and "listas_anuales" not in d[1]


def test_las_letras_que_no_se_separan_de_su_signo_no_impiden_reconocer_el_disco():
    """«Yıldırım» se quedaba en «y ld r m» y su disco figuraba como que faltaba (listas de 2025)."""
    w = DeLaWeb([{"artista": "Derya Yıldırım & Grup Şimşek", "titulo": "Yarın Yoksa", "fecha": "2025-03-14"}, {"artista": "Hataalii", "titulo": "I'LL BE AROUND", "fecha": "2025-04-04"}])
    assert w("Derya Yildirim & Grup Simsek", "Yarın Yoksa", "2025") and w("Hataałii", "I'll Be Around", "2025") and not w("Hataałii", "Otro", "2025")


def test_un_disco_de_2025_en_una_lista_de_2026_lleva_a_la_de_2026():
    listas = {"2025": {"x": {"listas": ["A", "Premio"]}}, "2026": {"y": {"listas": ["B", "Premio"]}}, "2024": {"z": {"listas": ["C"]}}}
    d = lambda i, *l, f="2025-12-12": {"id": i, "fecha": f, "listas": list(l)}
    assert listas_de_otro_anio(listas, [d("uno", "A", "B", "Premio"), d("dos", "A"), d("tres", "C", "Sin año", f="2026-01-02")]) == {"uno": {"1": "2026"}, "tres": {"0": "2024"}}
