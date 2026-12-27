"""C2 (N9.81-B): plantillas de Wikipedia mal formadas no cuelgan ni se tragan el resto del artículo."""
import time

from scraper.criticas_wikipedia import criticas

N = ["Album ratings"]


def test_plantilla_bien_formada_con_anidadas():
    t = """x {{Album ratings|rev1=''[[AllMusic]]''|rev1Score={{Rating|4|5}}<ref name=a>{{Cite web|url=https://x.test/1|title=[[Uno]] review|first=Ana|last=Paz|date=1 May 2026}}</ref>
        |rev2=B|rev2score=7.5/10<ref name="a" />|rev3=C|rev3score={{Rating-10|8}}<ref>[https://x.test/3 Tres]</ref>|MC=80/100}} y {{Otra|z=1}}"""
    cita = {"url": "https://x.test/1", "titulo": "Uno review", "autor": "Ana Paz", "fecha": "1 May 2026"}
    assert criticas(t, N) == ([{"medio": "AllMusic", "nota": "4/5", **cita}, {"medio": "B", "nota": "7.5/10", **cita}, {"medio": "C", "nota": "8/10", "url": "https://x.test/3"}], {"MC": "80/100"})


def test_plantilla_sin_cerrar_no_devuelve_el_resto_del_articulo():
    assert criticas("intro {{Album ratings|rev1=A|rev1Score=4\n== Siguiente disco ==\n{{Infobox album|name=Otro}} texto largo " * 3, N) == ([], {})
    assert criticas("{{Album ratings|rev1=A", N) == ([], {})


def test_ref_sin_cerrar_no_cuelga():
    t0 = time.time()
    criticas("{{Album ratings|rev1=A|rev1Score=4 <ref name=a>sin cierre " + "x " * 20000 + "}}", N)
    assert time.time() - t0 < 2


def test_dos_discos_no_se_mezclan_si_el_primero_esta_roto():
    assert [c["medio"] for c in criticas("{{Album ratings|rev1=A|rev1Score=3 ... {{Album ratings|rev1=B|rev1Score=5}}", N)[0]] == ["B"]


def test_un_comentario_o_el_nombre_antiguo_de_la_tabla_no_la_esconden():
    """22-dic: tablas reales de «I Feel the Everblack…» (comentario tras el nombre) y «Weezer (Gold Album)» («Album reviews»)."""
    from scraper.config import cargar_config
    nombres = cargar_config()["criticas_wikipedia"]["plantillas"]
    una = "| rev1 = [[AllMusic]]\n| rev1score = {{Rating|4|5}}\n}}"
    for cabeza in ("{{Music ratings <!-- Only use notable critics\n from reliable sources | in the template. -->\n", "{{Music ratings\n<!-- no more than 10 -->\n", "{{Album reviews\n"):
        assert criticas(cabeza + una, nombres)[0] == [{"medio": "AllMusic", "nota": "4/5"}], cabeza


def test_dos_notas_en_dos_lineas_no_se_pegan():
    """FKA twigs, «Eusexua»: «9.1/10<br>8.0/10» se leía «9.1/108.0/10» y salía un 0 (N9.673)."""
    from scraper.resenas import nota_10
    r = criticas("{{Album ratings|rev1=Pitchfork|rev1Score=9.1/10<br />8.0/10<ref>[https://x.test/1 Uno]</ref>}}", N)[0]
    assert r[0]["nota"] == "9.1/10 8.0/10" and 8 < nota_10(r[0]["nota"]) < 9.1
    r = criticas("{{Album ratings|rev1=Clash|rev1Score=8/10 (Pt.1), 6/10 (Pt.2)|rev2=Ox-Fanzine|rev2Score=Mildly Positive}}", N)[0]
    assert [x["nota"] for x in r] == ["8/10 6/10", "Mildly Positive"]                       # se cortaba en 20 letras: «8/10 (Pt.1), 6/10 (P»


def test_un_medio_con_enlace_a_otra_wikipedia_conserva_su_nombre():
    """Metalitalia, Soundi o Powermetal.de salían como «'» y se tomaban por el mismo medio (27-dic)."""
    r = criticas("{{Album ratings|rev1=''{{ill|Metalitalia|it}}''|rev1Score=8/10|rev2={{Interlanguage link|Soundi (lehti)|fi|lt=''Soundi''}}|rev2Score=3/5"
                 "|rev3=''{{desconocida|x}}''|rev3Score=1/5}}", N)[0]
    assert [(x["medio"], x["nota"]) for x in r] == [("Metalitalia", "8/10"), ("Soundi", "3/5")]


def test_las_criticas_contadas_en_el_texto_tambien_cuentan():
    """N9.673: sin tabla, las reseñas del apartado de recepción; ni noticias, ni listas, ni Metacritic, ni lo de otros apartados."""
    from scraper.config import cargar_config
    cfg, ref = cargar_config()["criticas_wikipedia"]["en_texto"], lambda n, m, t, u="https://x.test/reviews/a": f'<ref name="{n}">{{{{cite web |url={u} |title={t} |work=[[{m}]] |date=1 May 2026}}}}</ref>'
    t = f"""{{{{Infobox album|name=X}}}} Uno.<ref name="k" />
== Background ==
''Mojo'' said it was coming.{ref("m", "Mojo", "X review")}
== Critical reception ==
Writing for ''[[Kerrang!]]'', Ana Paz called it "a joy" and gave it four and a half stars out of five.{ref("k", "Kerrang!", "X", "https://x.test/k")} ''Clash'' felt it was long.{ref("c", "Clash", "Artist – X")}
''Uncut'' ranked it among the best albums.{ref("u", "Uncut", "X review")} ''NME'' shared the video.{ref("n", "NME", "Artist shares X", "https://x.test/news/n")}
[[Metacritic]] gave it 80 out of 100.{ref("mc", "Metacritic", "X Reviews")} Fans liked it.{ref("q", "The Quietus", "X review")}
== Track listing ==
''Paste'' liked this one.{ref("p", "Paste", "X review")}"""
    r = criticas(t, N, cfg)[0]
    assert [(c["medio"], c["nota"], c["url"]) for c in r] == [("Kerrang!", "4.5/5", "https://x.test/k"), ("Clash", None, "https://x.test/reviews/a")] and criticas(t, N) == ([], {})
    assert criticas(t.replace("Infobox album", "Infobox song"), N, cfg) == ([], {})          # el artículo de la canción que se llama como el disco
    assert criticas("{{Album ratings|rev1=B|rev1score=7/10}}" + t, N, cfg)[0] == [{"medio": "B", "nota": "7/10"}]      # con tabla, manda la tabla


def test_la_nota_escrita_en_una_frase():
    from scraper.criticas_wikipedia import nota_en_frase as n
    assert [n(x) for x in ("four out of five stars", "gave it 8 out of 10", "7.5/10", "three and a half stars out of five", "77/100")] == ["4/5", "8/10", "7.5/10", "3.5/5", "77/100"]
    assert [n(x) for x in ("one of three singles", "8/10 and then 9/10", "24/7", "9 out of 5", "")] == [None] * 5
