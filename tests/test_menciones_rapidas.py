"""R1/R2 (N9.85): emparejar menciones con textos normalizados una vez, y escritura atómica de las salidas de recoger."""
import json
import random
import time

import pytest

from scraper import recoger
from scraper.recoger import emparejar_mencion, indexar_discos


def _discos(n):
    rnd = random.Random(1)
    pal = "night river stone velvet ghost iron gold wolf ember pine dust hollow rain echo fox mesa".split()
    out = []
    for i in range(n):
        out.append({"id": str(i), "artista": " ".join(rnd.sample(pal, 2)).title() + f" {i}",
                    "titulo": " ".join(rnd.sample(pal, 2)).title() + f" {i}"})
    return out


def test_empareja_por_nombres_enteros_y_no_por_trozos():
    indice = indexar_discos([{"id": "1", "artista": "Sigur Rós", "titulo": "Átta"}, {"id": "2", "artista": "Ghost", "titulo": "Meliora"},
                             {"id": "3", "artista": "Ghost Wolf", "titulo": "Iron Gold"}, {"id": "4", "artista": "U2", "titulo": "Songs"}])
    halla = lambda t: (emparejar_mencion(t, indice) or {}).get("id")
    assert halla("Album review: SIGUR ROS – “atta”") == "1"                   # sin acentos, mayúsculas ni comillas
    assert halla("Ghost Wolf’s Iron Gold, track by track") == "3"      # posesivo
    assert halla("Ghosts of Meliora") is None and halla("Ghost announce tour") is None      # trozo de palabra; falta el título
    assert halla("Ghost: Iron Gold") is None and halla("U2 – Songs") is None   # disco de otro; nombre demasiado corto para fiarse


def test_si_encajan_varios_gana_el_nombre_mas_largo():
    discos = [{"id": "a", "artista": "Neon Macaw", "titulo": "Nora"},
              {"id": "b", "artista": "Neon Macaw", "titulo": "Letters to Nora"}]
    assert emparejar_mencion("Neon Macaw: Letters to Nora", indexar_discos(discos))["id"] == "b"


def test_un_disco_que_se_llama_como_su_grupo_pide_mas_que_el_nombre_suelto():
    """N9.594, visto en la web el 23-dic: «TEN», «Nite», «The Rose» o «Rún» llevaban la crítica de otro disco."""
    d = lambda n, f: {"id": n, "artista": n, "titulo": n, "fecha": f}
    indice = indexar_discos([d("TEN", "2026-08-26"), d("The Rose", "2026-08-30"), d("Rún", "2025-08-22"), d("Lucius", "2025-05-02"), d("Megadeth", "2026-01-23"),
                             d("AVTT/PTTN", "2025-11-14"), d("Idlewild", "2025-10-03")])
    halla = lambda t, f=None: (emparejar_mencion(t, indice, f) or {}).get("id")
    assert not halla("Bright Dog Red Celebrates Ten Years With Poetic ‘Never Would We’ (ALBUM REVIEW)", "2025-10-14")
    assert not halla("Baby Rose: YEARNALISM wears her heart on her sleeve") and not halla("Kim Gordon’s Fearless Late Career Run Continues", "2026-03-10")
    assert not halla("Tomoko Omura – Run, Run, Run", "2025-11-01")                       # sale repetido, pero meses después
    assert halla("Lucius Balance Indie-Pop Sing-Alongs on Self-Titled LP (ALBUM REVIEW)", "2025-05-01") == "Lucius"
    assert halla("Megadeth Sign Off With Final Last Blast on Eponymous Album", "2026-01-21") == "Megadeth"
    assert halla("The Avett Brothers & Mike Patton Serve Up Twists on ‘AVTT/PTTN’ (ALBUM REVIEW)", "2025-11-13") == "AVTT/PTTN"
    assert halla("Idlewild: Idlewild – march of time can’t diminish") == "Idlewild"


def test_rapido_con_muchos_discos():
    discos = _discos(18000)
    indice = indexar_discos(discos)
    textos = [f"{d['artista']} {d['titulo']} review" for d in discos[:5000]]
    t0 = time.time()
    hallados = sum(1 for t in textos if emparejar_mencion(t, indice))
    seg = time.time() - t0
    assert hallados == 5000
    assert seg < 60, f"5.000 menciones sobre 18.000 discos tardaron {seg:.1f} s (antes ≈ 10 min; local 3 s, en GitHub con carga 12 s)"


def test_escribir_es_atomico(tmp_path, monkeypatch):
    p = str(tmp_path / "candidatos.json")
    recoger._escribir(p, {"discos": [1]})

    class Roto:
        def __iter__(self):
            raise OSError("corte a mitad")

    with pytest.raises(Exception):
        recoger._escribir(p, {"discos": Roto()})
    assert json.load(open(p)) == {"discos": [1]}
    assert [f.name for f in tmp_path.iterdir()] == ["candidatos.json"]
