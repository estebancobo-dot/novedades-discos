"""N9.103-6.8: vectores compartidos entre Python (scraper/) y el JS de site/js/. `tests/vectores_web.json` lo genera ESTE fichero con la
implementación de Python (`python tests/test_vectores_web.py --generar`); pytest comprueba que el fichero está al día y `tests/vectores_web.test.cjs`
(node) comprueba que el JS calcula lo mismo. Un caso con `js_difiere` es una diferencia REAL conocida (no arreglada): el JS devuelve ese valor."""
import datetime as dt
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
FICHERO = RAIZ / "tests" / "vectores_web.json"

NOMBRES = ["Sigur Rós", "Beyoncé", "The Black Keys", "AC/DC", "Mötley Crüe", "  Hello   World ", "Ñandú", "@", "!!!", "Sunn O)))",
           "Weyes Blood", "Bon Iver", "名前", "Кино", "Björk & Sigur Rós", "Guns N' Roses", "𝄞 clave", "ÅNGSTRÖM", "A$AP Rocky", "Mr. Bungle"]
ETIQUETAS = ["Country Rock", "Alt-Country", "R&B", "Rock & Roll", "The Band", "A Perfect Circle", "Folk + Americana", "Rock’n’Roll", "Black Metal",
             "Neo-Soul", "  Indie   Folk ", "Pop/Rock", "Post-Rock", "Ñu"]
ETIQUETAS_CALIFICADAS = ["Abbey Road (Deluxe Edition)", "Rumours [Remastered]"]
NORMA = ["Cro‐Mags", "Cro-Mags", "Bong‑Ra", "Macross 82–99", "Don’t Look Back", "Sigur Rós", "A—B"]      # N9.534: guiones y apóstrofos tipográficos
FECHAS = ["2026-01-01", "2026-12-20", "2026-12-21", "2026-12-27", "2025-12-29", "2024-02-29", "2026-03-01", "2027-01-03", "2026-06-15"]
PONDERADA = [([8.0], 7.0, 2), ([10.0], 7.0, 2), ([7.0, 8.0, 8.0], 7.0, 2), ([6.5, 7.5, 9.0, 8.0], 7.3, 2), ([9.0] * 12, 7.0, 2), ([5.0, 5.0], 7.2, 3)]
REDONDEO = [7.0, 7.04, 7.05, 7.15, 7.25, 7.35, 7.45, 7.5, 6.95, 8.65, 9.99, 0.05]
NOTAS_TEXTO = ["7.5/10", "8,5/10", "4/5", "3.5 / 5", "85/100", "9/10", "1.5/5 4.0/5", "85%", "B+", "9/9", "11/10", "Positive", "", "8"]


def _lunes(f):
    from scraper.artistas import semana_de
    return semana_de(dt.date.fromisoformat(f))


def generar() -> dict:
    from scraper.resenas import nota_10
    from scraper.util import normalizar
    from scraper.web.buscar import norma
    from scraper.web.comun import clave_archivo, clave_respaldo
    # Diferencias reales ya conocidas (JS → valor que devuelve hoy); el resto debe coincidir.
    dif_nota = {"85%": None, "B+": None, "9/9": 10.0, "11/10": 11.0, "1.5/5 4.0/5": 3.0}
    ponder = []
    for notas, media, peso in PONDERADA:
        n = len(notas)
        ponder.append({"notas": notas, "media": media, "peso": peso, "n": n,
                       "nota_redondeada": round(sum(notas) / n, 1),            # lo que escribe principal.py en d.nota
                       "esperado": (sum(notas) + media * peso) / (n + peso)})   # scraper.web.resenas.es_destacado / puntuacion
    return {
        "_": "Generado por tests/test_vectores_web.py (--generar) con la implementación de Python. No editar a mano.",
        "clave_archivo": [{"entrada": s, "esperado": clave_archivo(s)} for s in NOMBRES],
        "clave_respaldo": [{"entrada": s, "esperado": clave_respaldo(s)} for s in NOMBRES + ["x", "日本語 ", "😀"]],
        "clave_etiqueta": [{"entrada": s, "esperado": normalizar(s)} for s in ETIQUETAS]
        + [{"entrada": s, "esperado": normalizar(s), "js_difiere": _sin_calificador(s)} for s in ETIQUETAS_CALIFICADAS],
        "norma": [{"entrada": s, "esperado": norma(s)} for s in NORMA],
        "semana_lunes": [{"entrada": f, "esperado": _lunes(f)} for f in FECHAS],
        "ponderada": ponder,
        "redondeo_nota": [{"entrada": x, "esperado": round(x, 1), **({"js_difiere": _js_round(x)} if _js_round(x) != round(x, 1) else {})} for x in REDONDEO],
        "nota_texto": [{"entrada": s, "esperado": nota_10(s), **({"js_difiere": dif_nota[s]} if s in dif_nota else {})} for s in NOTAS_TEXTO],
    }


def _sin_calificador(s):
    """Lo que devuelve claveEtiqueta (JS), que NO quita «(Deluxe Edition)» como `normalizar`: se calcula a mano para fijar la diferencia."""
    import re
    import unicodedata
    t = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()
    t = re.sub(r"['’`]", "", t.replace("&", " and ").replace("+", " and "))
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return re.sub(r"^(the|a|an) ", "", t)


def _js_round(x):
    import math
    return math.floor(x * 10 + 0.5) / 10          # Math.round de JS: la mitad sube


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
    for k in ("clave_archivo", "clave_respaldo", "clave_etiqueta", "semana_lunes", "ponderada", "redondeo_nota", "nota_texto"):
        assert len(v[k]) >= 5, k


if __name__ == "__main__":
    if "--generar" in sys.argv:
        FICHERO.write_text(json.dumps(generar(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("escrito", FICHERO)
