"""Lo que ya se leía y no llegaba a la ficha: reseñas de The Quietus, notas de Angry Metal Guy y de Americana UK, y lo leído antes de un corte."""
import datetime as dt
from types import SimpleNamespace

import pytest

from scraper import lectores, recoger
from scraper.config import cargar_config, cargar_yaml
from scraper.http import Bloqueado
from scraper.resenas import completar_resenas, es_resena_por_url

FUENTES = {f["id"]: f for f in cargar_yaml("data/fuentes.yaml")["fuentes"]}


def test_the_quietus_y_angry_metal_guy_llegan_a_la_ficha():
    q = "https://thequietus.com/quietus-reviews/mogwai-the-bad-fire-review/"
    d = {"fuentes": [{"id": "quietus", "nombre": "The Quietus", "url": q, "fecha": "2025-01-20"}],
         "resenas": [{"fuente": "angrymetalguy", "nombre": "Angry Metal Guy – reseñas", "url": "https://x/a-review/", "nota": None}],
         "etiquetas_originales": ["3.5", "2025", "Death Metal"]}
    for _ in range(2):                              # aplicarlo dos veces da lo mismo
        completar_resenas(d, FUENTES)
        assert [(r["fuente"], r["nota"]) for r in d["resenas"]] == [("angrymetalguy", "3.5/5"), ("quietus", None)] and d["resenas"][1]["url"] == q
    noticia = {"fuentes": [{"id": "quietus", "nombre": "The Quietus", "url": "https://thequietus.com/news/bjork-reveals-new-album/"}], "resenas": []}
    completar_resenas(noticia, FUENTES)
    assert not noticia["resenas"]
    for mala in ("live-reviews/x/", "book-reviews/x/", "film-reviews/x/"):
        assert not es_resena_por_url(FUENTES["quietus"], "https://thequietus.com/quietus-reviews/" + mala)
    dos = {"resenas": [{"fuente": "angrymetalguy", "nota": None}], "etiquetas_originales": ["3.5", "2.0"]}
    completar_resenas(dos, FUENTES)
    assert dos["resenas"][0]["nota"] is None        # dos notas: no se sabe cuál es la de este disco


class _Nav:
    """Una web que da dos páginas de feed y en la tercera bloquea."""
    def __init__(self, bloquea_en):
        self.pedidas, self.bloquea_en = [], bloquea_en

    def get(self, url, **k):
        self.pedidas.append(url)
        n = len(self.pedidas)
        if n >= self.bloquea_en:
            raise Bloqueado("x.example: HTTP 403")
        return SimpleNamespace(estado=200, url=url, texto=f"<rss><channel><item><title>Grupo {n} – Disco {n} Review</title><link>https://x.example/{n}</link>"
                               "<pubDate>Mon, 01 Dec 2025 10:00:00 GMT</pubDate></item></channel></rss>")


CFG = {"id": "x", "nombre": "X", "rol": "resena", "lector": "rss", "urls": ["https://x.example/feed/"],
       "paginacion": {"plantilla": "https://x.example/feed/?paged={n}", "desde": 2, "hasta": 9}, "patrones": [r"^(?P<artista>.+?) – (?P<titulo>.+?) Review$"]}


def test_un_bloqueo_a_mitad_conserva_lo_leido_y_no_insiste():
    nav = _Nav(3)
    res = lectores.leer_fuente(nav, CFG, dt.date(2025, 12, 5), dt.date(2025, 1, 1))
    assert [i.titulo for i in res.items] == ["Disco 1", "Disco 2"] and res.estado == "aviso" and res.fin == "cortada" and "403" in res.detalle
    assert len(nav.pedidas) == 3                    # tras el bloqueo no se pide nada más
    assert lectores.leer_fuente(_Nav(1), CFG, dt.date(2025, 12, 5), dt.date(2025, 1, 1)).estado == "bloqueada"


def test_las_resenas_con_nota_guardada_no_gastan_paginas(monkeypatch):
    abiertas = []
    monkeypatch.setattr(lectores, "_detalle", lambda nav, it, cfg, hoy: abiertas.append(it.url) or [it])
    res = lectores.ResultadoFuente("a", items=[lectores.Item(fuente="a", artista="A", titulo=str(n), url=f"u{n}") for n in range(5)])
    lectores._seguir_detalles(None, {"detalle": {"max": 2, "campos": {}}, "con_nota": {"u0", "u1"}}, res, dt.date(2025, 12, 5))
    assert abiertas == ["u2", "u3"] and len(res.items) == 5


@pytest.mark.parametrize("veces", [1, 2])
def test_una_lectura_reutilizada_tras_un_corte_cuenta_una_vez(tmp_path, veces):
    """N9.535: Get Ready to ROCK! bajó de 541 a 145 y nadie avisó, porque al reanudar la lectura guardada no contaba."""
    res = lectores.ResultadoFuente("grr", items=[lectores.Item(fuente="grr", artista="A", titulo=str(n)) for n in range(145)])
    recoger.guardar_lectura(str(tmp_path), res, "h")
    hist, contada, avisos = [["completa", 541]], None, []
    for _ in range(veces):
        r = recoger.cargar_lectura(str(tmp_path), "grr", "h", 30)
        if recoger.cuenta_en_historial(r, contada):
            hist, a = recoger.evaluar_caida(hist, "completa", len(r.items), cargar_config()["recogida"]["caida_fuente"])
            avisos.append(a)
        contada = r.leida or contada
    assert hist == [["completa", 541], ["completa", 145]] and len(avisos) == 1 and "145" in avisos[0]


def test_un_tropiezo_del_servidor_en_una_pagina_no_corta_la_lectura():
    """N9.499: Get Ready to ROCK! pasó de 541 a 145 reseñas por un error en la página 47, y la fuente salía «ok»."""
    class Nav(_Nav):
        def __init__(self, malas):
            super().__init__(99)
            self.malas = malas

        def get(self, url, **k):
            r = super().get(url, **k)
            return SimpleNamespace(estado=500, url=url, texto="") if len(self.pedidas) in self.malas else r
    leer = lambda malas: lectores.leer_fuente(Nav(malas), CFG, dt.date(2025, 12, 5), dt.date(2025, 1, 1))
    assert len(leer({3}).items) == 8 and leer({3}).estado == "ok"
    r = leer({3, 4, 5})
    assert len(r.items) == 2 and r.estado == "aviso" and "se dejó de leer en la página 5" in r.detalle


def test_un_anuncio_no_es_una_critica_y_una_fecha_imposible_se_quita():
    """N9.594, visto en la web el 23-dic: 13 «announce new album» de Louder Than War contaban como críticas, y «Kevin Morby», de 2026, llevaba una de 2022."""
    from scraper.config import cargar_yaml
    from scraper.resenas import completar_resenas
    fuentes = {f["id"]: f for f in cargar_yaml("data/fuentes.yaml")["fuentes"]}
    ltw = lambda s: {"fuente": "louderthanwar", "nombre": "Louder Than War", "url": f"https://louderthanwar.com/{s}/", "fecha": "2026-10-28"}
    d = {"fecha": "2027-03-05", "fecha_exacta": True, "fuentes": [], "resenas": [ltw("the-chats-announce-new-album-half-cut"), ltw("the-chats-half-cut-album-review")]}
    completar_resenas(d, fuentes)
    assert [r["url"].split("/")[-2] for r in d["resenas"]] == ["the-chats-half-cut-album-review"] and d["resenas"][0]["fecha"] == "2026-10-28"
    wiki = lambda f: {"fuente": "wikipedia:x", "nombre": "X", "url": "https://x.test/a", "fecha": f}
    d = {"fecha": "2026-05-15", "fecha_exacta": True, "fuentes": [], "resenas": [wiki("2022-05-14"), wiki("2026-01-01"), wiki("2026-05-13"), wiki(None)]}
    completar_resenas(d, fuentes)
    assert [r["fecha"] for r in d["resenas"]] == [None, None, "2026-05-13", None]
