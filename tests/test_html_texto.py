"""El texto que ven las reglas de data/fuentes.yaml (scraper/html_texto.py) y la orden para probar una fuente sin guardar nada (scraper/probar.py)."""
import datetime as dt

from scraper import probar
from scraper.html_texto import html_a_texto

HTML = """<html><head><style>p{}</style></head><body><nav>menú</nav><div class="c"><p>Out&nbsp;now — <i>Darling Blue</i><br>segunda</p><script>x()</script>
<table><tr><td>Marcus King</td><td><a href="/r/1">Leer</a></td></tr></table><img data-src="/a.jpg"><p>fin</p><p>pie</p></div></body></html>"""


def test_el_texto_sale_por_lineas_con_sus_marcas():
    t = html_a_texto(HTML, "https://x.com/lista", selector=".c", marcas={"i": "«»"}, enlaces=True, imagenes=True, hasta="pie")
    assert t.split("\n") == ["Out now – «Darling Blue»", "segunda", "Marcus King | ⟦https://x.com/r/1⟧Leer", "⟪https://x.com/a.jpg⟫", "fin", ""]


def test_sin_selector_que_encaje_se_lee_la_pagina_entera_y_se_puede_quitar_y_recortar():
    assert "menú" in html_a_texto(HTML, selector=".no-existe") and "menú" not in html_a_texto(HTML, quitar="nav") and "x()" not in html_a_texto(HTML)
    assert html_a_texto(HTML, desde="segunda").strip().startswith("Marcus King") and html_a_texto("<p>a\n  b</p>", colapsar_espacios=True) == "a b"


def test_probar_una_fuente_enseña_lo_leido_y_no_guarda_nada(monkeypatch, capsys):
    from scraper.lectores import Item, ResultadoFuente
    pedidas = []

    def leer(nav, cfg, hoy):
        pedidas.append(cfg)
        r = ResultadoFuente(cfg["id"])
        r.estado, r.items = "ok", [Item(cfg["id"], "Marcus King", "Darling Blue", dt.date(2025, 9, 26))]
        return r
    monkeypatch.setattr(probar, "leer_fuente", leer)
    monkeypatch.setattr("sys.argv", ["probar", "glide", "--paginas=1"])
    probar.main()
    assert [c["id"] for c in pedidas] == ["glide"] and pedidas[0]["paginacion"]["hasta"] == 1
    assert "2025-09-26 | Marcus King – Darling Blue" in capsys.readouterr().out
