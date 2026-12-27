"""Mensaje 530: los cuatro estilos (contraste y colores de la barra), la hora de publicación y los sellos con portadas."""
import json
import re

import pytest

from scraper.web import buscar, comun, portadas, previa

CSS = open(comun.ruta("site/styles.css"), encoding="utf-8").read()
HTML = open(comun.ruta("site/index.html"), encoding="utf-8").read()
ESTILOS = dict(re.findall(r'(\w+):\[("#\w+","#\w+","\w+")\]', HTML))


def colores(estilo: str, modo: str) -> dict[str, str]:
    i = CSS.index(f'[data-estilo="{estilo}"] {{')
    return dict(re.findall(rf"--{modo}-([\w-]+): (#\w{{6}})", CSS[i:CSS.index("}", i)]))


def contraste(a: str, b: str) -> float:
    def luz(c: str) -> float:
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = sorted((luz(a), luz(b)), reverse=True)
    return (x + .05) / (y + .05)


@pytest.mark.parametrize("modo", "co")
@pytest.mark.parametrize("estilo", ["revista", "vinilo", "escenario", "fanzine"])
def test_cada_estilo_se_lee(estilo, modo):
    """WCAG AA: 4,5 en los textos y 3 en el borde de los campos, sobre los cuatro fondos (cabecera, página, tarjeta y lo que se abre encima)."""
    c = colores(estilo, modo)
    for texto, minimo in (("tinta", 7), ("tinta-media", 6), ("tinta-suave", 4.5), ("acento", 4.5), ("segundo", 4.5), ("country", 4.5), ("hardrock", 4.5), ("borde-campo", 3)):
        for fondo in ("cab", "fondo", "superficie", "hoja"):
            assert contraste(c[texto], c[fondo]) >= minimo, (texto, fondo)
    assert contraste(c["acento-tinta"], c["acento"]) >= 4.5


@pytest.mark.parametrize("modo", "co")
@pytest.mark.parametrize("estilo", ["revista", "vinilo", "escenario", "fanzine"])
def test_ningun_fondo_es_blanco_ni_negro_plano(estilo, modo):
    """Mensaje 553: la página nunca es blanco o negro puros ni un gris sin color, y sus cuatro fondos se distinguen."""
    c = colores(estilo, modo)
    assert len({c[x] for x in ("cab", "fondo", "superficie", "hoja")}) == 4
    canales = [int(c["fondo"][i:i + 2], 16) for i in (1, 3, 5)]
    assert max(canales) - min(canales) >= 3 and c["fondo"] not in ("#ffffff", "#000000")
    assert len({c[x] for x in ("tinta", "tinta-media", "tinta-suave")}) == 3


@pytest.mark.parametrize("modo,foto", [("c", 0), ("o", 255)])
@pytest.mark.parametrize("estilo", ["revista", "vinilo", "escenario", "fanzine"])
def test_la_cabecera_tenida_se_lee_con_la_peor_foto(estilo, modo, foto):
    """La foto desenfocada va sobre el color del estilo: con una toda negra (claro) o toda blanca (oscuro), el texto sigue por encima de 4,5."""
    linea = next(x for x in CSS.splitlines() if x.startswith(":root { --letra" if modo == "c" else ':root[data-theme="dark"] { color-scheme'))
    pct, op = float(re.search(r"--tono-pct: (\d+)%", linea)[1]) / 100, float(re.search(r"--amb-op: ([\d.]+)", linea)[1])
    con, bri = (float((re.search(rf"{n}\(([\d.]+)\)", linea) or [0, 1])[1]) for n in ("contrast", "brightness"))
    pintada = min(255, ((foto - 127.5) * con + 127.5) * bri)
    c = colores(estilo, modo)
    fondo = "#" + "".join(f"{round((int(c['cab'][i:i + 2], 16) * (1 - pct) + foto * pct) * (1 - op) + pintada * op):02x}" for i in (1, 3, 5))
    assert contraste(c["tinta"], fondo) >= 4.5, fondo


def test_los_tamanos_de_letra_son_los_de_la_escala():
    """Mensaje 553: había 37 tamaños de letra. Uno nuevo se cambia por el de la escala que toque (docs/web.md, «Letra y color de cada dato»)."""
    assert set(re.findall(r"font-size:\s*([\d.]+(?:px|rem))", CSS)) <= {f"{x}px" for x in (9, 12, 13, 14, 15, 16, 17, 20, 24, 30, 36, 40, 68, 120)}


def test_la_barra_del_navegador_lleva_el_color_de_su_estilo():
    assert set(ESTILOS) == {"revista", "vinilo", "escenario", "fanzine"}
    for e, v in ESTILOS.items():
        claro, oscuro, letra = json.loads(f"[{v}]")
        assert (claro, oscuro) == (colores(e, "c")["cab"], colores(e, "o")["cab"])
        assert f"letras/{letra}.woff2" in CSS and open(comun.ruta(f"site/letras/{letra}.woff2"), "rb").read(4) == b"wOF2"


def test_la_hora_de_publicacion_va_en_la_pagina_y_en_version_json(tmp_path):
    (tmp_path / "index.html").write_text('<meta name="publicada" content=""><p>x</p>', encoding="utf-8")
    previa.marcar_publicada(str(tmp_path), "2026-12-24T09:30:00Z")
    previa.marcar_publicada(str(tmp_path), "2026-12-25T09:30:00Z")
    assert (tmp_path / "index.html").read_text(encoding="utf-8") == '<meta name="publicada" content="2026-12-25T09:30:00Z"><p>x</p>'
    assert json.loads((tmp_path / "version.json").read_text()) == {"publicada": "2026-12-25T09:30:00Z"}
    assert '<meta name="publicada" content="">' in HTML                # en el código va vacía: la pone la publicación
    pasos = open(comun.ruta(".github/workflows/publicar.yml"), encoding="utf-8").read()
    assert pasos.index("python -m scraper.web --publicada") < pasos.index("upload-pages-artifact")


def test_sellos_con_sus_portadas_mas_conocidas(tmp_path):
    (tmp_path / "data").mkdir()
    ds = [{"id": f"a{i}", "sello": "Grande Records", "portada": f"dz:{i}", "fama": i} for i in range(6)]
    ds += [{"id": "lenta", "sello": "Grande Records", "portada": "caa:1", "fama": 98}, {"id": "b", "sello": "GRANDE RECORDS", "portada": None, "fama": 99}, {"id": "c", "sello": "Chico", "portada": None}, {"id": "d", "sello": None, "portada": "dz:9"}]
    buscar.fichero_sellos(str(tmp_path), ds)
    assert json.loads((tmp_path / "data/sellos.json").read_text()) == {"f": {"Grande Records": ["dz:5", "dz:4", "dz:3", "dz:2"]}, "l": {}}


def test_el_protagonista_de_la_previa_es_el_primero_de_cada_dia(tmp_path):
    (tmp_path / "index.html").write_text("<!-- previa:inicio --><!-- previa:fin -->", encoding="utf-8")
    ds = [{"id": f"d{i}", "titulo": f"T{i}", "artista": f"A{i}", "fecha": "2026-12-21", "fama": 90 - i, "portada": f"https://cdn-images.dzcdn.net/images/cover/{i:032x}/250x250-000000-80-0-0.jpg",
           "tono": "102030", "subgeneros": [], "familias": []} for i in range(5)]
    previa._previa_portada(str(tmp_path), ds, "2026-12-22", 5)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    grande, fila = html.split('<div class="rejilla carril">')
    assert re.findall(r'data-id="(\w+)"', grande) == ["d0"] and "con-ambiente" in grande and "/56x56-" in grande and "800w" in grande and portadas.TAMANOS_HEROE in grande
    assert re.findall(r'data-id="(\w+)"', fila) == ["d1", "d2", "d3"] and "con-ambiente" not in fila and html.count('fetchpriority="high"') == 1
    assert portadas.TAMANOS_HEROE in open(comun.ruta("site/js/03-listado.js"), encoding="utf-8").read()


def test_ninguna_regla_repasa_toda_la_lista():
    """Mensaje 710: en «X + Y» o «X ~ Y», si X es una etiqueta suelta o «*» (o Y es «*»), Chromium vuelve a mirar todos los discos escritos cada vez que se añade uno: bajando deprisa no llegaba a dibujar."""
    css = re.sub(r"/\*.*?\*/", "", open("site/styles.css", encoding="utf-8").read(), flags=re.S)
    con_nombre, malas = re.compile(r"[.#\[]"), []
    for selectores in re.findall(r"([^{};@]+)\{", css):
        plano = re.sub(r":(?:not|has|nth-[\w-]+)\([^()]*(?:\([^()]*\)[^()]*)*\)", "", selectores)
        for sel in re.split(r",(?![^(]*\))", plano):
            for x, y in re.findall(r"([^\s>+~]+)\s*[+~]\s*([^\s>+~]+)", re.sub(r"\([^()]*\)", lambda m: m.group(0).replace(" ", ""), sel)):
                if not con_nombre.search(x) or (y.startswith("*") and not x.startswith("#")):
                    malas.append(sel.strip())
    assert not malas, malas
