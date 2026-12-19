"""N0.5 (sin estados de ánimo en la web) y N0.9 (lo descartado a mano no se publica)."""
import csv, glob, json, re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_descartes_revisados_no_estan_publicados():
    discos = json.load(open(RAIZ / "site/data/discos.json", encoding="utf-8"))
    discos = discos["discos"] if isinstance(discos, dict) else discos
    publicados = {(d["artista"].strip().lower(), d["titulo"].strip().lower()) for d in discos}
    with open(RAIZ / "data/revision_descartes.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["veredicto"].startswith("descarte correcto"):
                clave = (r["artista"].strip().lower(), r["titulo"].strip().lower())
                assert clave not in publicados, f"{r['artista']} - {r['titulo']} está publicado"


def test_la_web_no_muestra_estados_de_animo():
    patron = re.compile(r"mood|estados? de [áa]nimo|animos", re.I)
    from scraper.config import codigo_web
    assert not patron.search(codigo_web()), "site/js/*.js"
    for ruta in ["site/index.html", "site/i18n/es.json", "site/i18n/en.json"]:
        assert not patron.search((RAIZ / ruta).read_text(encoding="utf-8")), ruta
    for ruta in glob.glob(str(RAIZ / "site/data/fichas/*.json"))[:5]:
        assert not re.search(r'"(moods?|animos?)"', Path(ruta).read_text(encoding="utf-8")), ruta
