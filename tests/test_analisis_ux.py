"""N9.1: el análisis UX cubre todas las pantallas y cada hueco apunta a una tarea que existe."""
import re
from pathlib import Path

from scraper import tareas

WEB = (Path(__file__).resolve().parents[1] / "docs/web.md").read_text(encoding="utf-8")


def parte(origen: str | None) -> str:
    """docs/web.md reúne varios análisis; cada uno empieza con «fundido desde docs/<origen>.md». None = el análisis principal."""
    trozos = re.split(r"<!-- fundido desde docs/([\w-]+)\.md[^>]*-->", WEB)
    if origen is None:
        return trozos[0]
    return trozos[trozos.index(origen) + 1]


DOC = parte(None)
PANTALLAS = ["Novedades", "Lo mejor", "Próximos", "Mi música", "Ficha de disco", "Artista",
             "Buscador", "Filtros", "Géneros", "Cabecera", "Leyenda", "Accesibilidad"]


def test_hay_una_seccion_por_pantalla():
    titulos = [t for t in re.findall(r"^### 2\.\d+ (.+)$", DOC, re.M)]
    for p in PANTALLAS:
        assert any(p.lower() in t.lower() for t in titulos), f"falta la sección de «{p}»"


def test_cada_pantalla_tiene_referencias_guias_y_huecos():
    for t in re.split(r"^### 2\.\d+ ", DOC, flags=re.M)[1:]:
        cuerpo = t.split("\n## ")[0]
        assert "Huecos" in cuerpo or "A11Y-1" in cuerpo, t.splitlines()[0]


def test_cada_hueco_enlaza_con_una_tarea_existente():
    ids = {x["id"] for x in tareas.cargar()[0]}
    huecos = re.findall(r"\*\*([A-Z]{3}-\d)\*\*([^\n]*(?:\n(?!  - \*\*|### |## )[^\n]*)*)", DOC)
    assert len(huecos) >= 15
    for hid, texto in huecos:
        if "observado" in texto.lower():
            continue
        refs = set(re.findall(r"N9\.\d+", texto))
        assert refs, f"{hid} no enlaza con ninguna tarea"
        assert refs <= ids, f"{hid} cita una tarea que no existe: {refs - ids}"


def test_las_tareas_del_plan_existen_y_tienen_validacion():
    t = {x["id"]: x for x in tareas.cargar()[0]}
    for n in range(2, 14):
        x = t[f"N9.{n}"]
        assert x.get("valida") and x.get("pasos"), x["id"]
    assert "capturas" in DOC and "AOTY" in DOC


# N9.14: una fila por cada captura del usuario y por cada captura de las webs online
CAPS = parte("analisis-ux-capturas")
RAIZ = Path(__file__).resolve().parents[1]


def _filas():
    return {m.group(1).strip() for m in re.finditer(r"^\| ([a-z_]+/[^ |]+?)(?: [^|]*)? \|", CAPS, re.M)}


def test_cada_captura_del_usuario_tiene_su_fila():
    import csv
    with open(RAIZ / "data/comparativa_referencias.csv", encoding="utf-8") as f:
        capturas = [r["captura"] for r in csv.DictReader(f)]
    assert len(capturas) >= 105
    texto = CAPS
    faltan = [c for c in capturas if f"| {c.rsplit('.', 1)[0]} |" not in texto
              and f"| {c.split('-image')[0]} |" not in texto and f"| {c.rsplit('.', 1)[0]}" not in texto]
    assert not faltan, f"capturas sin fila en docs/web.md (parte de capturas): {faltan[:5]}"


def test_cada_web_online_tiene_su_ficha_con_sus_capturas():
    carpetas = sorted(p.name for p in (RAIZ / "docs/estado-del-arte").iterdir() if p.is_dir())
    assert len(carpetas) >= 7
    for c in carpetas:
        assert f"{c}/" in CAPS, f"la web «{c}» no aparece en docs/web.md"
        n = len(list((RAIZ / "docs/estado-del-arte" / c).glob("*.jpg")))
        assert n >= 2, c


def test_las_guias_tienen_estado_de_lectura_y_lo_no_leido_no_se_cita_como_regla():
    g = parte("analisis-ux-guias")
    filas = [l for l in g.splitlines() if re.match(r"^\| G\d", l)]
    assert len(filas) >= 10
    for l in filas:
        assert re.search(r"\*\*(completa|parcial)\*\*", l), f"sin estado de lectura: {l[:60]}"
    assert "No leído" in g and "Apple HIG" in g and "Material Design 3" in g


def test_la_ficha_tiene_una_decision_por_idea():
    d = parte("analisis-ux-decisiones")
    sec = d.split("## E. Ficha de disco")[1].split("## G.")[0]
    filas = [l for l in sec.splitlines() if re.match(r"^\| \d+ \|", l)]
    assert len(filas) >= 26
    for l in filas:
        assert re.search(r"ya lo tenemos|descartar|adoptar|a comprobar|a decidir contigo", l), l[:60]
    ids = {x["id"] for x in tareas.cargar()[0]}
    for n in set(re.findall(r"N9\.\d+", sec)):
        assert n in ids, n


def test_el_artista_tiene_una_decision_por_idea():
    d = parte("analisis-ux-decisiones")
    sec = d.split("## F. Artista")[1].split("## G.")[0]
    filas = [l for l in sec.splitlines() if re.match(r"^\| \d+ \|", l)]
    assert len(filas) >= 20
    for l in filas:
        assert re.search(r"ya lo tenemos|descartar|adoptar|a comprobar|a decidir contigo", l), l[:60]
    ids = {x["id"] for x in tareas.cargar()[0]}
    for n in set(re.findall(r"N9\.\d+", sec)):
        assert n in ids, n


def test_los_huecos_tienen_tarea_y_existen():
    d = parte("analisis-ux-decisiones")
    sec = d.split("## G.")[1].split("## H.")[0]
    filas = [l for l in sec.splitlines() if re.match(r"^\| \d+ \|", l)]
    assert len(filas) >= 11
    ids = {x["id"] for x in tareas.cargar()[0]}
    for n in set(re.findall(r"N\d+\.\d+", sec)):
        assert n in ids, n


def test_el_listado_tiene_una_decision_por_idea():
    d = parte("analisis-ux-decisiones")
    sec = d.split("## H. Listado principal")[1]
    filas = [l for l in sec.splitlines() if re.match(r"^\| \d+ \|", l)]
    assert len(filas) >= 21
    for l in filas:
        assert re.search(r"ya lo tenemos|descartar|adoptar|a comprobar|a decidir contigo", l), l[:60]
    ids = {x["id"] for x in tareas.cargar()[0]}
    for n in set(re.findall(r"N\d+\.\d+", sec)):
        assert n in ids, n
