"""N9.103-1.2: prueba de equivalencia de `recoger` con 15 fuentes de muestra y salida congelada (sin red).
Antes de partir `main()` (N9.103-1.3) esta prueba fija qué sale: candidatos (fecha como días desde hoy, artista, título, fuentes, reseñas),
descartados (motivo) y estado de cada fuente. Si la refactorización cambia una sola línea de ese resultado, falla.
Para actualizar la salida congelada a propósito: `CONGELAR=1 python -m pytest -q tests/test_recoger_equivalencia.py`."""
import datetime as dt
import json
import os

import yaml

from tests.test_extremo_a_extremo import RAIZ, _ejecutar, _montar, _rss_fecha, fuera_de_ventana
from tests.red_falsa import sembrar
from scraper import datos_io  # noqa: F401  (comprueba que el contrato existe)
from scraper import candidatos_io

CONGELADA = os.path.join(RAIZ, "tests/fixtures/recoger_equivalencia.json")
PAT_TEXTO = r"^(?P<fecha>\d{4}-\d{2}-\d{2}) \| (?P<artista>[^|\n]+?) \| (?P<titulo>[^|\n]+?) \| (?P<tipo>[^|\n]+?)$"
PAT_RSS = r"^(?P<artista>.+?)\s+–\s+(?P<titulo>.+?) review$"
N_LISTAS, N_RESENAS = 8, 6          # + 1 fuente rota = 15


def _montar_15(tmp):
    _montar(tmp)
    hoy = dt.date.today()
    with open(os.path.join(RAIZ, "data/fuentes.yaml"), encoding="utf-8") as f:
        macros = yaml.safe_load(f)["macros"]
    fuentes = []
    for i in range(N_LISTAS):
        url = f"https://e2e.example/lista{i}"
        fuentes.append({"id": f"lista{i}", "nombre": f"Lista {i}", "familia": "country", "rol": "listado", "lector": "texto",
                        "fecha_es": "lanzamiento", "urls": [url], "patrones": [PAT_TEXTO]})
        f1 = hoy - dt.timedelta(days=5 + i)
        lineas = [f"{f1} | Artista Uno {i} | Disco Común | Album",            # el mismo disco en varias listas (se une)
                  f"{f1} | Artista Solo {i} | Disco Propio {i} | Album",
                  f"{f1} | Artista Solo {i} | Mini {i} | EP",                  # EP: descartado
                  f"{f1} | Vieja Banda {i} | Clásicos {i} (Remastered) | Album",   # reedición
                  f"{fuera_de_ventana(3, 1 + i)} | Pasado {i} | Ayer {i} | Album"]    # fuera de ventana
        lineas = [l.replace("Artista Uno " + str(i), "Artista Uno") for l in lineas]
        sembrar(tmp, url, "<html><body>" + "".join(f"<p>{x}</p>" for x in lineas) + "</body></html>")
    for j in range(N_RESENAS):
        url = f"https://e2e.example/feed{j}"
        fuentes.append({"id": f"rev{j}", "nombre": f"Revista {j}", "familia": "todas", "mixta": True, "rol": "resena", "lector": "rss",
                        "urls": [url], "nota": r"(?P<nota>\d+/10)", "patrones": [PAT_RSS]})
        f1 = hoy - dt.timedelta(days=5 + j)
        items = f"""<item><title>Artista Uno – Disco Común review</title><link>https://e2e.example/r{j}a</link><pubDate>{_rss_fecha(f1)}</pubDate>
<category>Americana</category><description>Bien. {5 + j}/10</description></item>
<item><title>Artista Solo {j} – Disco Propio {j} review</title><link>https://e2e.example/r{j}b</link><pubDate>{_rss_fecha(f1)}</pubDate>
<category>Country</category><description>Notable. 7/10</description></item>
<item><title>DJ Pulse {j} – Noche {j} review</title><link>https://e2e.example/r{j}c</link><pubDate>{_rss_fecha(f1)}</pubDate>
<category>Techno</category><description>Ritmo. 6/10</description></item>"""
        sembrar(tmp, url, f'<?xml version="1.0"?><rss><channel>{items}</channel></rss>')
    fuentes.append({"id": "rota", "nombre": "Rota", "familia": "country", "rol": "listado", "lector": "texto",
                    "urls": ["https://e2e.example/lista0"], "patrones": ["(?P<artista>"]})
    assert len(fuentes) == 15
    with open(os.path.join(tmp, "data/fuentes.yaml"), "w", encoding="utf-8") as f:
        yaml.safe_dump({"macros": macros, "fuentes": fuentes}, f, allow_unicode=True)


def _resumen(tmp):
    hoy = dt.date.today()
    dias = lambda f: (dt.date.fromisoformat(str(f)[:10]) - hoy).days
    cand = candidatos_io.leer(os.path.join(tmp, "data/candidatos.json"))
    desc = json.load(open(os.path.join(tmp, "data/descartados.json"), encoding="utf-8"))
    est = json.load(open(os.path.join(tmp, "data/estado_fuentes.json"), encoding="utf-8"))
    return {
        "candidatos": sorted([dias(d["fecha"]), d["artista"], d["titulo"], sorted(f["id"] for f in d["fuentes"]),
                              sorted((r.get("fuente"), r.get("nota")) for r in d.get("resenas") or [])] for d in cand),
        "descartados": sorted([d["artista"], d["titulo"], d["motivo"]] for d in desc),
        "fuentes": {k: [v["estado"], v["items"]] for k, v in sorted(est["fuentes"].items())},
    }


def test_recoger_con_15_fuentes_da_la_salida_congelada(tmp_path):
    tmp = str(tmp_path)
    _montar_15(tmp)
    _ejecutar(tmp, "scraper.recoger", "--sin-mb", "--sin-bandcamp")
    actual = _resumen(tmp)
    if os.environ.get("CONGELAR"):
        os.makedirs(os.path.dirname(CONGELADA), exist_ok=True)
        json.dump(actual, open(CONGELADA, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    esperado = json.load(open(CONGELADA, encoding="utf-8"))
    assert json.loads(json.dumps(actual, sort_keys=True)) == esperado
    rastro = json.load(open(os.path.join(tmp, "data/estado_fuentes.json"), encoding="utf-8"))["rastro"]
    assert rastro == {"candidatos": len(actual["candidatos"]), "faltaban_al_empezar": 0, "total": 0, "ejemplos": []}      # N9.679: todo lo leído queda en algún sitio


def test_n9103_13_main_es_corto_y_esta_partido_en_fases():
    """N9.103-1.3: main() < 60 líneas y las 7 fases son funciones sueltas; _codigo_parcial ya no existe."""
    import ast
    from scraper import recoger
    arbol = ast.parse(open(os.path.join(RAIZ, "scraper/recoger.py"), encoding="utf-8").read())
    fs = {n.name: n.end_lineno - n.lineno + 1 for n in arbol.body if isinstance(n, ast.FunctionDef)}
    assert fs["main"] < 60
    assert all(f"fase_{x}" in fs for x in ("preparar", "leer", "agrupar", "enriquecer", "reglas", "menciones", "escribir"))
    assert not hasattr(recoger, "_codigo_parcial")


def test_releer_un_tramo_de_fechas_conserva_lo_anterior(tmp_path):
    """23-dic: `solo=pauseandplay fechas=2026-11-06:…` habría borrado del almacén todos los discos anteriores al 6 de noviembre."""
    tmp, hoy = str(tmp_path), dt.date.today()
    _montar_15(tmp)
    _ejecutar(tmp, "scraper.recoger", "--sin-mb", "--sin-bandcamp")
    ids = lambda: {d["id"] for d in candidatos_io.leer(os.path.join(tmp, "data/candidatos.json"))}
    antes, tramo = ids(), f"--fechas={hoy - dt.timedelta(days=6)}:{hoy}"
    _ejecutar(tmp, "scraper.recoger", "--sin-mb", "--sin-bandcamp", "--refrescar", "--fusionar", "--solo=lista0", tramo)
    assert antes and ids() >= antes
    est = json.load(open(os.path.join(tmp, "data/estado_fuentes.json"), encoding="utf-8"))
    assert est["rastro"]["total"] == est["rastro"]["faltaban_al_empezar"] == 0
    assert est["ventana"][0] < tramo[9:19]          # `clasificar` descarta lo que cae fuera de esta ventana
