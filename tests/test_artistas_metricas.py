"""N9.103-5.12: medidas por trabajo de la fase artistas."""
import json

from scraper.artistas_metricas import Medidor, resumen


class _Nav:
    def __init__(self):
        self.contadores = {}

    def sumar(self, web, **kw):
        c = self.contadores.setdefault(web, {"red": 0, "cache": 0, "304": 0, "404_cache": 0, "errores": 0})
        for k, v in kw.items():
            c[k] = c.get(k, 0) + v


def test_cada_trabajo_solo_cuenta_sus_webs():
    nav, t = _Nav(), iter([0.0, 2.5, 3.0, 4.0])
    m = Medidor(nav, ahora=lambda: next(t))
    nav.sumar("musicbrainz.org", red=100)                       # antes del trabajo: no cuenta
    with m.trabajo("fichas", ["musicbrainz.org"]):
        nav.sumar("musicbrainz.org", red=40, cache=5, **{"304": 2}, errores=1, bytes=900)
        nav.sumar("api.deezer.com", red=77)                      # otra web (otro hilo): no es de este trabajo
    with m.trabajo("fama_dz", ["api.deezer.com"]):
        pass
    f = m.registro()["trabajos"]
    assert f["fichas"] == {"segundos": 2.5, "peticiones": 40, "cache": 7, "errores": 1, "bytes": 900,
                           "por_web": {"musicbrainz.org": {"red": 40, "cache": 5, "304": 2, "errores": 1, "bytes": 900}}}
    assert f["fama_dz"]["peticiones"] == 0 and f["fama_dz"]["por_web"] == {}


def test_un_fallo_dentro_del_bloque_tambien_se_mide():
    nav, m = _Nav(), Medidor(_Nav())
    try:
        with m.trabajo("x", ["a.org"]):
            raise RuntimeError("boom")
    except RuntimeError:
        pass
    assert "x" in m.registro()["trabajos"]


def test_mismo_trabajo_dos_veces_se_suma():
    nav = _Nav()
    m = Medidor(nav)
    for _ in range(2):
        with m.trabajo("p", ["lb.org"]):
            nav.sumar("lb.org", red=3)
    assert m.registro()["trabajos"]["p"]["peticiones"] == 6 and m.registro()["trabajos"]["p"]["por_web"]["lb.org"]["red"] == 6


def test_guardar_es_idempotente_y_limita(tmp_path):
    nav, p = _Nav(), str(tmp_path / "sub" / "metricas_artistas.json")
    m = Medidor(nav)
    with m.trabajo("a", ["w.org"]):
        nav.sumar("w.org", red=1)
    m.guardar(p)
    m.guardar(p)
    assert len(json.load(open(p))["ejecuciones"]) == 1
    for i in range(5):
        m2 = Medidor(nav)
        m2.inicio = f"2026-01-0{i + 1}"
        m2.guardar(p, maximo=3)
    assert [e["inicio"] for e in json.load(open(p))["ejecuciones"]] == ["2026-01-03", "2026-01-04", "2026-01-05"]


def test_resumen_ordena_por_segundos():
    r = {"trabajos": {"a": {"segundos": 1.5, "peticiones": 2, "cache": 0, "errores": 0}, "b": {"segundos": 9.0, "peticiones": 5, "cache": 1, "errores": 2}}}
    assert resumen(r)[0].startswith("b: 9,0 s · 5 peticiones") and len(resumen(r)) == 2
