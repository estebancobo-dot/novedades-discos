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
