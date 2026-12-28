"""N9.103-6.8: vectores compartidos entre Python (scraper/) y el JS de site/js/. `tests/vectores_web.json` lo genera ESTE fichero con la
implementación de Python (`python tests/test_vectores_web.py --generar`); pytest comprueba que el fichero está al día y `tests/vectores_web.test.cjs`
(node) comprueba que el JS calcula lo mismo, sin excepciones (N9.125). La nota de cada reseña no está aquí: solo la convierte Python y la web la recibe hecha."""
import datetime as dt
import json
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
FICHERO = RAIZ / "tests" / "vectores_web.json"

NOMBRES = ["Sigur Rós", "Beyoncé", "The Black Keys", "AC/DC", "Mötley Crüe", "  Hello   World ", "Ñandú", "@", "!!!", "Sunn O)))",
           "Weyes Blood", "Bon Iver", "名前", "Кино", "Björk & Sigur Rós", "Guns N' Roses", "𝄞 clave", "ÅNGSTRÖM", "A$AP Rocky", "Mr. Bungle"]
ETIQUETAS = ["Country Rock", "Alt-Country", "R&B", "Rock & Roll", "The Band", "A Perfect Circle", "Folk + Americana", "Rock’n’Roll", "Black Metal",
             "Neo-Soul", "  Indie   Folk ", "Pop/Rock", "Post-Rock", "Ñu"]
NORMA = ["Cro‐Mags", "Cro-Mags", "Bong‑Ra", "Macross 82–99", "Don’t Look Back", "Sigur Rós", "A—B", "Røry", "Æther Realm", "Hataałii", "Straße"]      # N9.534: guiones y apóstrofos tipográficos
SELLOS = ["Nuclear Blast Records", "New West Records, LLC", "Frontiers Music s.r.l.", "Records", "[PIAS] Recordings", "Oráculo Record", "Mom+Pop Music", "Arts & Crafts Productions Inc.", "ホテル", "!!!", "A_B Co."]
FECHAS = ["2026-01-01", "2026-12-20", "2026-12-21", "2026-12-27", "2025-12-29", "2024-02-29", "2026-03-01", "2027-01-03", "2026-06-15"]
PONDERADA = [([8.0], 7.0, 2), ([10.0], 7.0, 2), ([7.0, 8.0, 8.0], 7.0, 2), ([6.5, 7.5, 9.0, 8.0], 7.3, 2), ([9.0] * 12, 7.0, 2), ([5.0, 5.0], 7.2, 3)]
# Fotos (mensaje 695): una de cada servicio y tamaño, y las que no son de ninguno
_CAA, _DZ = "0a1b2c3d-1111-2222-3333-444455556666", "0123456789abcdef0123456789abcdef"
FOTOS = [f"https://estebancobo-dot.github.io/portadas-2026/p/0a/{_CAA}-400.avif", f"https://coverartarchive.org/release-group/{_CAA}/front-250", f"https://coverartarchive.org/release-group/{_CAA}/front-500",
         f"https://cdn-images.dzcdn.net/images/cover/{_DZ}/250x250-000000-80-0-0.jpg", f"https://cdn-images.dzcdn.net/images/cover/{_DZ}/1000x1000-000000-80-0-0.jpg", f"https://cdn-images.dzcdn.net/images/artist/{_DZ}/500x500-000000-80-0-0.jpg",
         "https://f4.bcbits.com/img/a123_2.jpg", "https://f4.bcbits.com/img/a123_10.png", "https://americana-uk.com/a-800x800.png", "img/sellos/x.webp", "https://f4.bcbits.com.malo.net/img/a1_2.jpg", None]
NOTAS = [0.0, 0.1, 5.0, 7.1, 7.3, 7.4, 7.5, 8.7, 9.9, 10.0]      # las notas llegan a la web ya redondeadas a un decimal


def _lunes(f):
    from scraper.artistas_ficha import semana_de
    return semana_de(dt.date.fromisoformat(f))


def generar() -> dict:
    from scraper import imagenes
    from scraper.util import normalizar
    from scraper.web.portadas import es_ligera, id_calculado, portada_permitida, sin_lo_que_se_calcula
    from scraper.web.buscar import norma
    from scraper.web.comun import clave_archivo, clave_respaldo
    from scraper.web.sellos import clave_sello, finales_de, trozo_sello
    finales = finales_de(yaml.safe_load((RAIZ / "data/sellos.yaml").read_text(encoding="utf-8")))
    ponder = []
    for notas, media, peso in PONDERADA:
        n = len(notas)
        ponder.append({"notas": notas, "media": media, "peso": peso, "n": n,
                       "nota_redondeada": round(sum(notas) / n, 1),            # lo que escribe principal.py en d.nota
                       "esperado": (sum(notas) + media * peso) / (n + peso)})   # scraper.web.resenas.es_destacado / puntuacion
    discos = [{"artista": a, "titulo": t, "fecha": "2026-03-06", "portada": p} for (a, t), p in zip([("Ye Vagabonds", "All Tied Together"), ("The Band", "A Night & a Day"), ("Björk", "Rock’n’Roll + Más"),
              ("Røry", "Título"), ("名前", "7"), ("Кино", "B/W (Live)"), ("Uno", "The")], (f"pa:2026/{_CAA}", f"pa:2025/{_CAA}", f"caa:{_CAA}", None, f"dz:{_DZ}", None, f"pa:2026/{_CAA}"), strict=True)]
    enteros = [{**d, "id": i} for d in discos for i in (id_calculado(d["artista"], d["titulo"]), "otro-id")]
    return {
        "_": "Generado por tests/test_vectores_web.py (--generar) con la implementación de Python. No editar a mano.",
        "clave_archivo": [{"entrada": s, "esperado": clave_archivo(s)} for s in NOMBRES],
        "clave_respaldo": [{"entrada": s, "esperado": clave_respaldo(s)} for s in NOMBRES + ["x", "日本語 ", "😀"]],
        "clave_etiqueta": [{"entrada": s, "esperado": normalizar(s)} for s in ETIQUETAS],
        "disco_corto": [{"entrada": sin_lo_que_se_calcula(d), "esperado": json.dumps(d, ensure_ascii=False, sort_keys=True)} for d in enteros],
        "norma": [{"entrada": s, "esperado": norma(s)} for s in NORMA],
        "trozo_sello": [{"entrada": (k := clave_sello(s, finales)), "esperado": trozo_sello(k)} for s in SELLOS],
        "clave_sello": [{"entrada": s, "esperado": clave_sello(s, finales), "finales": finales} for s in SELLOS],
        "semana_lunes": [{"entrada": f, "esperado": _lunes(f)} for f in FECHAS],
        "ponderada": ponder,
        "foto_corta": [{"entrada": c, "esperado": imagenes.expandir(c)} for c in [f"pa:2026/{_CAA}", f"caa:{_CAA}", f"dz:{_DZ}", *FOTOS]],
        "foto_tamanos": [{"entrada": u, "esperado": imagenes.juego(u)} for u in FOTOS],
        "foto_a_todo_el_ancho": [{"entrada": u, "esperado": imagenes.juego(u, True)} for u in FOTOS],
        "foto_grande": [{"entrada": u, "esperado": imagenes.con_lado(u, "grande")} for u in FOTOS],
        "foto_permitida": [{"entrada": u, "esperado": portada_permitida(u)} for u in FOTOS],
        "foto_ligera": [{"entrada": u, "esperado": es_ligera(u)} for u in FOTOS],
        "nota_en_pantalla": [{"entrada": x, "esperado": x} for x in NOTAS],
    }


def test_vectores_al_dia():
    esperado = json.loads(FICHERO.read_text(encoding="utf-8"))
    assert esperado == json.loads(json.dumps(generar())), "tests/vectores_web.json desactualizado: python tests/test_vectores_web.py --generar"


def test_el_js_calcula_lo_mismo():
    import shutil
    import subprocess
    import pytest
    if not shutil.which("node"):
        pytest.skip("sin node")
    r = subprocess.run(["node", str(RAIZ / "tests" / "vectores_web.test.cjs")], capture_output=True, text=True, cwd=RAIZ)
    assert r.returncode == 0, r.stdout + r.stderr


def test_cubre_las_logicas_duplicadas():
    v = json.loads(FICHERO.read_text(encoding="utf-8"))
    for k in ("clave_archivo", "clave_respaldo", "clave_etiqueta", "semana_lunes", "ponderada", "nota_en_pantalla"):
        assert len(v[k]) >= 5, k


if __name__ == "__main__":
    if "--generar" in sys.argv:
        FICHERO.write_text(json.dumps(generar(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("escrito", FICHERO)
