"""Notas, portadas, lecturas guardadas (reanudar), orquestador de fases y mapeo con Wikidata."""
import datetime as dt
import json
import os
import re

import pytest

from scraper import pipeline
from scraper.clasificar import Taxonomia
from scraper.lectores import Item, ResultadoFuente
from scraper.mapear import resolver
from scraper.recoger import _fecha_mb, _fin_periodo, _huella, cargar_lectura, guardar_lectura
from scraper.web import _portadas, nota_10, srcset_portada


# ------------------------------------------------------------------ notas y portadas
@pytest.mark.parametrize("texto,esperado", [
    ("8/10", 8.0), ("7.5 / 10", 7.5), ("4/5", 8.0), ("3.5/5", 7.0), ("85%", 8.5), ("17/20", 8.5),   # escala 20 válida en data/medios.yaml (notas.escalas)
    ("9", None), ("11/10", None), (None, None), ("", None), ("8,5/10", 8.5),
])
def test_nota_10(texto, esperado):
    assert nota_10(texto) == esperado


def test_portadas_tamanos_y_respaldo():
    assert _portadas("https://coverartarchive.org/release-group/x/front-250", None)[1].endswith("front-500")
    assert _portadas(None, {"portada": "dz250", "portada_grande": "dz1000"}) == ("dz250", "dz1000")
    assert _portadas("https://coverartarchive.org/release-group/x/front-250", {"portada": "dz250"})[0] == "dz250"   # Deezer primero
    assert _portadas(None, None) == (None, None)
    peq, gra = _portadas("https://f4.bcbits.com/img/a123_10.jpg", None)
    assert peq.endswith("_2.jpg") and gra.endswith("_16.jpg")


# ------------------------------------------------------------------ fechas de MusicBrainz
def test_fechas_mb_parciales():
    assert _fecha_mb("2026-09-25") == (dt.date(2026, 9, 25), True)
    assert _fecha_mb("2026-09") == (dt.date(2026, 9, 1), False)
    assert _fecha_mb("2026") == (dt.date(2026, 1, 1), False)
    assert _fecha_mb("raro") == (None, False) and _fecha_mb(None) == (None, False)
    assert _fin_periodo("2026") == dt.date(2026, 12, 31)
    assert _fin_periodo("2026-02") == dt.date(2026, 2, 28)
    assert _fin_periodo("2026-12") == dt.date(2026, 12, 31)


# ------------------------------------------------------------------ lecturas guardadas
def _res():
    it = Item(fuente="f", artista="A", titulo="T", fecha=dt.date(2026, 11, 1),
              fecha_publicacion=dt.date(2026, 11, 2), etiquetas=["x"], resenas_extra=[{"medio": "M", "nota": "8/10"}])
    return ResultadoFuente("f", "ok", "", 3, [it])


def test_lectura_guardada_ida_y_vuelta(tmp_path):
    h = _huella({"id": "f", "urls": ["u"]}, dt.date(2026, 1, 1))
    guardar_lectura(str(tmp_path), _res(), h)
    r = cargar_lectura(str(tmp_path), "f", h, 30)
    assert r is not None and r.items[0].fecha == dt.date(2026, 11, 1) and r.items[0].resenas_extra[0]["medio"] == "M"


def test_lectura_guardada_se_descarta_si_cambia_algo(tmp_path):
    h = _huella({"id": "f", "urls": ["u"]}, dt.date(2026, 1, 1))
    guardar_lectura(str(tmp_path), _res(), h)
    assert cargar_lectura(str(tmp_path), "f", _huella({"id": "f", "urls": ["otra"]}, dt.date(2026, 1, 1)), 30) is None
    assert cargar_lectura(str(tmp_path), "f", h, 0) is None                     # --refrescar
    p = tmp_path / "f.json"
    d = json.loads(p.read_text())
    d["leida"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=31)).isoformat()
    p.write_text(json.dumps(d))
    assert cargar_lectura(str(tmp_path), "f", h, 30) is None                    # caducada
    p.write_text("{roto")
    assert cargar_lectura(str(tmp_path), "f", h, 30) is None                    # dañada: se relee


def test_lectura_con_error_vacia_o_bloqueada_no_se_reutiliza(tmp_path):
    h = "h"
    for estado in ("error", "vacia", "bloqueada", "prohibida"):
        guardar_lectura(str(tmp_path), ResultadoFuente("f", estado, "x"), h)
        assert cargar_lectura(str(tmp_path), "f", h, 30) is None, estado


# ------------------------------------------------------------------ orquestador
def test_pipeline_reanuda_tras_un_fallo(tmp_path, monkeypatch):
    p_estado = tmp_path / "estado.json"
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {"rutas": {"estado_pipeline": str(p_estado)}})
    monkeypatch.setattr(pipeline, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline.os.path, "exists", lambda p: True if p.endswith(".py") else os.path.isfile(p))
    llamadas = []

    fallar = {"clasificar"}

    def run(argv, espera=90):
        llamadas.append(argv[4])                     # python -u -m scraper.punto_control <módulo>
        return 1 if argv[4] == "scraper.clasificar" and "clasificar" in fallar else 0

    monkeypatch.setattr(pipeline, "_correr", run)
    assert pipeline.main([]) == 1
    assert llamadas == ["scraper.recoger", "scraper.enriquecer", "scraper.criticas_wikipedia", "scraper.busqueda_inversa", "scraper.clasificar"]
    estado = json.loads(p_estado.read_text())
    assert estado["fases"]["recoger"]["estado"] == "hecha" and estado["fases"]["clasificar"]["estado"] == "fallida"
    # se relanza: no repite recoger ni enriquecer
    fallar.clear()
    llamadas.clear()
    assert pipeline.main([]) == 0
    assert llamadas[0] == "scraper.clasificar" and "scraper.recoger" not in llamadas
    assert json.loads(p_estado.read_text())["terminada"]


def test_pipeline_no_reanuda_otro_modo_ni_lo_caducado():
    ahora = dt.datetime.now(dt.timezone.utc)
    viejo = {"modo": "completa", "inicio": (ahora - dt.timedelta(days=8)).isoformat(), "fases": {}}
    assert not pipeline.ejecucion_vigente(viejo, "completa", ahora)
    reciente = dict(viejo, inicio=ahora.isoformat())
    assert pipeline.ejecucion_vigente(reciente, "completa", ahora)
    assert not pipeline.ejecucion_vigente(reciente, "incremental", ahora)
    assert not pipeline.ejecucion_vigente(dict(reciente, terminada=True), "completa", ahora)
    assert not pipeline.ejecucion_vigente(None, "completa", ahora)


# ------------------------------------------------------------------ mapeo con Wikidata (sin red)
class WikidataFalso:
    def __init__(self, busquedas, entidades, falla=False):
        self.b, self.entidades_all, self.falla = busquedas, entidades, falla
        self.entidades = {}

    def buscar(self, t):
        return None if self.falla else self.b.get(t, [])

    def entidades_de(self, ids):
        for i in ids:
            if i in self.entidades_all:
                self.entidades[i] = self.entidades_all[i]
        return True


def _ent(qid, label, p31=(), p279=(), desc=""):
    claims = {"P31": [{"mainsnak": {"datavalue": {"value": {"id": x}}}} for x in p31],
              "P279": [{"mainsnak": {"datavalue": {"value": {"id": x}}}} for x in p279]}
    return {"id": qid, "labels": {"en": {"value": label}}, "aliases": {}, "claims": claims,
            "descriptions": {"en": {"value": desc}}}


TAXW = {"familias": {"country": {"grupos": {"g": {"americana": {"alias": ["americana"]}}}}}}


def test_mapear_sube_por_la_jerarquia():
    wd = WikidataFalso({"nordicana": [{"id": "Q1", "label": "Nordicana"}]},
                       {"Q1": _ent("Q1", "Nordicana", p31=["Q188451"], p279=["Q2"]),
                        "Q2": _ent("Q2", "Americana", p31=["Q188451"])})
    sub, nota = resolver("nordicana", wd, Taxonomia(TAXW))
    assert sub == "americana" and "Q1" in nota


def test_mapear_no_genero_homonimo_y_sin_respuesta():
    tax = Taxonomia(TAXW)
    wd = WikidataFalso({"London": [{"id": "Q84", "label": "London"}]}, {"Q84": _ent("Q84", "London", p31=["Q515"])})
    assert resolver("London", wd, tax)[0] == "ninguno"
    wd = WikidataFalso({"Heart": [{"id": "Q9", "label": "Heartbeat"}]}, {})
    assert resolver("Heart", wd, tax)[0] == "ninguno"                    # ningún elemento con ese nombre exacto
    assert resolver("x", WikidataFalso({}, {}, falla=True), tax) is None  # Wikidata no responde: sigue pendiente


def test_mapear_genero_fuera_de_taxonomia_deja_la_cadena():
    wd = WikidataFalso({"trip hop": [{"id": "Q3", "label": "trip hop"}]},
                       {"Q3": _ent("Q3", "trip hop", p31=["Q188451"], p279=["Q4"]),
                        "Q4": _ent("Q4", "electronic music", p31=["Q188451"])})
    sub, nota = resolver("trip hop", wd, Taxonomia(TAXW))
    assert sub == "ninguno" and "electronic music" in nota


def test_mapear_lo_que_se_llama_metal_no_acaba_en_punk():
    """N9.422: las 185 etiquetas que resolvió Wikidata, repasadas una a una el 22-dic (tests/datos/etiquetas_wikidata.json), siguen valiendo con la regla nueva."""
    from scraper.config import cargar_yaml
    from scraper.mapear import de_su_familia
    tax = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
    wd = WikidataFalso({"horror metal": [{"id": "Q1", "label": "horror metal"}]},
                       {"Q1": _ent("Q1", "horror metal", p31=["Q188451"], p279=["Q2"]), "Q2": _ent("Q2", "punk", p31=["Q188451"])})
    assert resolver("horror metal", wd, tax)[0] == "ninguno"
    with open(os.path.join(os.path.dirname(__file__), "datos/etiquetas_wikidata.json"), encoding="utf-8") as f:
        buenas = json.load(f)
    assert len(buenas) > 150 and [e for e, s in buenas.items() if not de_su_familia(e, set(s.split("|")), tax)] == []


def test_mapear_ciclos_en_la_jerarquia_no_cuelgan():
    wd = WikidataFalso({"a": [{"id": "Q1", "label": "a"}]},
                       {"Q1": _ent("Q1", "a", p31=["Q188451"], p279=["Q2"]),
                        "Q2": _ent("Q2", "b", p31=["Q188451"], p279=["Q1"])})
    assert resolver("a", wd, Taxonomia(TAXW))[0] == "ninguno"


def test_pipeline_solo_reanudar_sin_nada_pendiente(tmp_path, monkeypatch):
    import datetime as dt
    import pytest
    p_estado, p_fu, pers = tmp_path / "estado.json", tmp_path / "fuentes.json", {}
    p_fu.write_text(json.dumps({"fecha": dt.date.today().isoformat()}))
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {"rutas": {"estado_pipeline": str(p_estado), "estado_fuentes": str(p_fu)}, "persistencia": pers})
    monkeypatch.setattr(pipeline, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline, "_correr", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debía ejecutar")))
    assert pipeline.main(["--solo-reanudar"]) == pipeline.NADA
    p_estado.write_text(json.dumps({"modo": "completa", "inicio": "2020-01-01T00:00:00+00:00", "fases": {}}))
    assert pipeline.main(["--solo-reanudar"]) == pipeline.NADA        # caducada: tampoco
    # N9.517: con datos de hace 8 días no se lanza nada solo, salvo que la semanal automática esté puesta (5-dic)
    p_fu.write_text(json.dumps({"fecha": (dt.date.today() - dt.timedelta(days=8)).isoformat()}))
    assert pipeline.main(["--solo-reanudar"]) == pipeline.NADA
    pers["semanal_automatica"] = True
    with pytest.raises(AssertionError, match="no debía ejecutar"):
        pipeline.main(["--solo-reanudar"])


def test_pipeline_desde_una_fase(tmp_path, monkeypatch):
    p_estado = tmp_path / "estado.json"
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {"rutas": {"estado_pipeline": str(p_estado), "estado_pipeline_manual": str(tmp_path / "manual.json")}})
    monkeypatch.setattr(pipeline, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline.os.path, "exists", lambda p: True if p.endswith(".py") else os.path.isfile(p))
    llamadas = []

    monkeypatch.setattr(pipeline, "_correr", lambda argv, *a, **k: llamadas.append(argv[4]) or 0)
    assert pipeline.main(["--desde=enriquecer"]) == 0
    assert llamadas[0] == "scraper.enriquecer" and "scraper.recoger" not in llamadas
    assert pipeline.main(["--desde=no-existe"]) == 2


def test_srcset_portada_coincide_con_la_web():
    assert srcset_portada("https://coverartarchive.org/release-group/x/front-250") == \
        "https://coverartarchive.org/release-group/x/front-250 250w, https://coverartarchive.org/release-group/x/front-500 500w"
    dz = srcset_portada("https://cdn-images.dzcdn.net/images/cover/a/250x250-000000-80-0-0.jpg")
    assert dz.endswith("/500x500-000000-80-0-0.webp 500w") and "/350x350-000000-80-0-0.webp 350w" in dz      # N9.94: webp (−46 % de bytes)
    assert srcset_portada("https://f4.bcbits.com/img/a123_2.jpg") == \
        "https://f4.bcbits.com/img/a123_2.jpg 350w, https://f4.bcbits.com/img/a123_16.jpg 700w"
    apple = srcset_portada("https://is1-ssl.mzstatic.com/image/thumb/a/b.jpg/250x250bb.jpg")
    assert apple.endswith("/500x500bb.jpg 500w") and "/350x350bb.jpg 350w" in apple
    assert srcset_portada("https://otra.web/x.jpg") is None and srcset_portada(None) is None


def test_lo_mejor_una_sola_resena_de_10_no_gana_a_cinco_buenas():
    from scraper.web import puntuacion
    una = puntuacion([10.0], 0, 1, 1, True, media_global=7.45)
    cinco = puntuacion([8.5, 8.5, 8.0, 9.0, 8.5], 0, 5, 5, True, media_global=7.45)
    assert cinco > una
    assert puntuacion([8.0], 2, 1, 1, True) > puntuacion([9.0], 0, 1, 1, True)      # dos listas de fin de año pesan
    assert puntuacion([], 0, 0, 1, False) < puntuacion([6.0], 0, 1, 1, False)        # sin nota, al final


def test_regla_sin_palabra_de_genero():
    from scraper.config import cargar_yaml
    from scraper.mapear import tiene_palabra_de_genero
    from tests.conftest import RAIZ
    t = cargar_yaml(f"{RAIZ}/data/taxonomia.yaml")
    tax, extra = Taxonomia(t), t["reglas"]["palabras_de_genero"]
    for nombre in ["Bart Billekens", "Alvin Youngblood Hart", "Abbey Road", "Ain't Wasting Time"]:
        assert not tiene_palabra_de_genero(nombre, tax, extra), nombre          # → "ninguno" sin LLM
    for genero in ["A24 OSDM", "noisegaze", "#acousticblues", "zydeco", "Blackened Crust", "deathcore"]:
        assert tiene_palabra_de_genero(genero, tax, extra), genero              # → se revisa (LLM o sesión)


def test_resumen_sin_citas_ni_tienda():
    from scraper.config import cargar_config
    from scraper.web import resumen
    cfg = cargar_config()["web"]
    r = resumen(['"The rock legends return" (9/10- Rolling Stone). "Humdrum" (4/10 - The Arts desk)',
                 "their 16th studio album; producer: Jacknife Lee; See here; Vinyl; Deluxe Vinyl Box Set; Merch"], cfg)
    assert r == ["Their 16th studio album; producer: Jacknife Lee"]
    assert resumen(["corto"], cfg) == []


def test_nombre_publico_sin_descripcion_interna():
    from scraper.web import nombre_publico
    assert nombre_publico("Angry Metal Guy – reseñas") == "Angry Metal Guy"
    assert nombre_publico("Dying Scene (punk)") == "Dying Scene"
    assert nombre_publico("Louder (Classic Rock / Prog) – reseñas") == "Louder"
    assert nombre_publico("Radar de artistas (MusicBrainz)", {"nombre_web": "MusicBrainz"}) == "MusicBrainz"
    assert nombre_publico("Pitchfork") == "Pitchfork"


def test_traducciones_de_la_taxonomia():
    from scraper.web import _sub, _traducciones, _en_idiomas
    sd = {"nombre": "Cantautor", "nombre_en": "Singer-songwriter", "descripcion": "Canciones", "descripcion_en": "Songs"}
    s = _sub("cantautor", sd, "cantautores", ["es", "en"])
    assert s["nombre"] == "Cantautor" and s["i18n"] == {"en": {"nombre": "Singer-songwriter", "descripcion": "Songs"}}
    # sin traducción: no se exporta nada (la web usa el nombre principal)
    assert "i18n" not in _sub("aor", {"nombre": "AOR"}, "hardrock", ["es", "en"])
    assert _traducciones(["es"], nombre=_en_idiomas({"nombre": "x"}, "nombre", ["es"])) == {}


def test_fama_pone_primero_a_los_conocidos():
    """R42: la fama junta seguidores del artista (la mejor de Deezer y ListenBrainz), oyentes del disco, reseñas,
    listas y Wikipedia; un artista con muchos seguidores en Deezer y ninguno en ListenBrainz (country comercial) cuenta."""
    from scraper.web import fama, interes, cortes_fama
    s = {
        "famoso_deezer": {"fans": 900000, "oyentes_artista": 0, "oyentes_disco": 0, "resenas": 3, "listas": 0, "wikipedia": 1},
        "famoso_lb": {"fans": 0, "oyentes_artista": 50000, "oyentes_disco": 900, "resenas": 2, "listas": 1, "wikipedia": 0},
        "medio": {"fans": 2000, "oyentes_artista": 300, "oyentes_disco": 5, "resenas": 1, "listas": 0, "wikipedia": 0},
        "desconocido": {"fans": 10, "oyentes_artista": 0, "oyentes_disco": 0, "resenas": 0, "listas": 0, "wikipedia": 0},
        "sin_nada": {"fans": 0, "oyentes_artista": 0, "oyentes_disco": 0, "resenas": 0, "listas": 0, "wikipedia": 0},
    }
    f = fama(s)
    assert f["famoso_deezer"] > f["medio"] > f["desconocido"] > f["sin_nada"] == 0
    assert f["famoso_lb"] > f["medio"]
    n = interes(f)
    assert max(n.values()) == 5 and min(n["famoso_deezer"], n["famoso_lb"]) >= 4 and n["sin_nada"] == 1
    cortes = cortes_fama(f, n)
    # la web calcula los puntos con los cortes: tiene que dar lo mismo que el servidor
    assert all(1 + sum(f[k] >= c for c in cortes) == n[k] for k in f)


def test_artista_de_deezer_desde_las_canciones():
    from scraper.artistas_fama import artista_deezer
    cs = [{"artist": {"id": 7, "name": "Invitado"}}, {"artist": {"id": 3, "name": "Ella Langley"}},
          {"artist": {"id": 3, "name": "Ella Langley"}}]
    assert artista_deezer(cs, "Ella Langley") == 3
    assert artista_deezer([{"artist": {"id": 7, "name": "Invitado"}}] * 2 + cs[1:2], "Ella Langley") == 3
    assert artista_deezer([], "X") is None


def test_la_fama_del_artista_vale_para_todos_sus_discos():
    from scraper.web import compartir_fama_artista
    s = {"a": {"fans": 500000, "oyentes_artista": 0, "oyentes_disco": 10, "resenas": 0, "listas": 0, "wikipedia": 0},
         "b": {"fans": 0, "oyentes_artista": 0, "oyentes_disco": 0, "resenas": 0, "listas": 0, "wikipedia": 0}}
    compartir_fama_artista(s, {"a": "Miranda Lambert", "b": "MIRANDA LAMBERT"})
    assert s["b"]["fans"] == 500000 and s["b"]["oyentes_disco"] == 0


def test_estado_del_proyecto_suma_lo_que_falta():
    from scraper.estado import texto_estado
    val = {"fecha": "2026-12-05", "totales": {"ok": 9, "fallo": 1},
           "requisitos": {"A": {"estado": "ok"}, "B": {"estado": "fallo"}, "C": {"estado": "ok"}},
           "peticiones": {"total": 4, "cumplida": 2, "rechazada": 1, "pendiente": 1,
                          "lista": [{"id": "Q1", "mensaje": 3, "pide": "algo", "estado": "pendiente", "faltan": ["B"]}]},
           "fases": {"W1": {"ok": 2, "total": 2}, "W10": {"ok": 1, "total": 1}}}
    val["requisitos"]["B"].update(texto="algo roto", rojo_seguidas=3)
    plan = [{"bloque": "1. Fotos", "orden": 1, "estado": "en_curso"}, {"bloque": "1. Fotos", "orden": 2, "estado": "pendiente"},
            {"bloque": "2. Datos", "orden": 3, "estado": "pendiente"}]
    en_marcha = {"modo": "completa", "inicio": "2026-12-05T07:29", "terminada": False,
                 "fases": {"recoger": {"estado": "hecha"}, "web": {"estado": "en_curso"}}}
    t = texto_estado(val, en_marcha, plan, ["recoger", "web", "validar"], "ahora")
    assert "**90 %**" in t and "2 de 3 cumplidas" in t and "fase **web** (2 de 3)" in t and "Faltan: validar" in t
    assert "**3 tareas abiertas**" in t and "| 1. Fotos | 1 | 1 |" in t and "| 2. Datos | 1 | 0 |" in t and "días" not in t and "Q1 (mensaje 3)" in t      # N9.493
    assert "B: algo roto — **sin tarea que lo arregle** (lleva 3 validaciones" in t
    assert "W1 2/2 · W10 1/1" in t
    t2 = texto_estado(val, {**en_marcha, "terminada": True, "fin": "2026-12-05T09:00"}, plan, ["recoger"], "ahora")
    assert "- Nada." in t2


def test_una_sola_nota_no_sube_por_reseñas_sin_nota():
    """11-dic: 1 nota + 4 reseñas no puede pasar por delante de 11 notas de nota parecida (prueba F5 de la web)."""
    from scraper.web import puntuacion
    poco = puntuacion([7.0], 0, 4, 5, False, media_global=7.61)
    mucho = puntuacion([6.7] * 11, 0, 11, 5, False, media_global=7.61)
    assert poco < mucho


def test_una_sola_resena_no_gana_a_seis_de_nota_parecida():
    """N9.501: casos reales de la carga del 22-dic («Diamonds» > «In Metal», «Domination» > «Play»); en listas de fin de año sí suma."""
    from scraper.web import puntuacion
    assert puntuacion([7.8], 0, 1, 5, True, 7.62) < puntuacion([7.4] * 6, 0, 6, 5, False, 7.62)
    assert puntuacion([5.0], 0, 1, 5, False, 7.62) < puntuacion([5.9] * 10, 0, 10, 1, False, 7.62)
    assert puntuacion([7.8], 2, 1, 5, True, 7.62) > puntuacion([7.8], 0, 1, 5, True, 7.62) + 3


def test_la_previa_de_index_no_lleva_direcciones_abreviadas(tmp_path, monkeypatch):
    """N9.94 (F1): discos.json lleva las portadas abreviadas ("dz:<id>", "caa:<id>"); la previa y la precarga de index.html las escribían tal cual
    (src="dz:…", que ningún navegador entiende: discos grises con el icono de imagen rota y precarga inútil). Tienen que salir con la dirección completa."""
    import json
    from scraper import web
    (tmp_path / "site/data").mkdir(parents=True)
    (tmp_path / "site/index.html").write_text("<html><!-- precarga:inicio --><!-- precarga:fin --><body><!-- previa:inicio --><!-- previa:fin --></body></html>", encoding="utf-8")
    dz, caa = "a" * 32, "12345678-1234-1234-1234-123456789abc"
    discos = [{"id": f"d{i}", "titulo": f"T{i}", "artista": f"A{i}", "fecha": "2026-12-08", "fama": 50 - i, "portada": p, "subgeneros": ["x"], "nota": None}
              for i, p in enumerate([f"dz:{dz}", f"caa:{caa}", "img/caa/propia.jpg", "https://otra.web/x.jpg"])]
    (tmp_path / "site/data/discos.json").write_text(json.dumps({"actualizado": "2026-12-12", "discos": discos}), encoding="utf-8")
    monkeypatch.setattr(web.comun, "ruta", lambda r: str(tmp_path / r))
    web.regenerar_previa()
    html = (tmp_path / "site/index.html").read_text(encoding="utf-8")
    assert "dz:" not in html.replace("dzcdn", "") and 'src="caa:' not in html and 'href="caa:' not in html and 'href="dz:' not in html
    assert f"https://cdn-images.dzcdn.net/images/cover/{dz}/250x250-000000-80-0-0.jpg" in html
    assert f"https://coverartarchive.org/release-group/{caa}/front-250" in html
    assert f"/{dz}/350x350-000000-80-0-0.webp 350w" in html           # el juego de imágenes en webp, también en la precarga
    for m in re.finditer(r'<(?:img|link)[^>]*?\b(?:src|href)="([^"]*)"', html):
        assert re.match(r"(https?://|img/|\./|/)", m.group(1)), m.group(1)
    assert 'class="t-estilo"' in html and "fantasma" in html          # F4: la previa mide lo mismo que la pantalla final


def test_versionar_shell_pone_el_hash_de_los_scripts_y_estilos(tmp_path):
    """N9.94 (F8) y N9.110: index.html pide js/<tema>.js?v=<hash> y styles.css?v=<hash> (el service worker puede servir la página guardada sin mezclar versiones)."""
    from scraper import web
    (tmp_path / "js").mkdir()
    (tmp_path / "js/01-base.js").write_text("a", encoding="utf-8")
    (tmp_path / "js/02-ficha.js").write_text("c", encoding="utf-8")
    (tmp_path / "styles.css").write_text("b", encoding="utf-8")
    (tmp_path / "index.html").write_text('<link rel="stylesheet" href="styles.css"><script src="js/01-base.js" defer></script><script src="js/02-ficha.js" defer></script>', encoding="utf-8")
    web._versionar_shell(str(tmp_path))
    h = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert re.search(r'href="styles\.css\?v=[0-9a-f]{8}"', h) and re.search(r'src="js/01-base\.js\?v=[0-9a-f]{8}"', h) and re.search(r'src="js/02-ficha\.js\?v=[0-9a-f]{8}"', h)
    web._versionar_shell(str(tmp_path))                                  # repetirlo no cambia nada
    assert (tmp_path / "index.html").read_text(encoding="utf-8") == h
    (tmp_path / "js/01-base.js").write_text("otro", encoding="utf-8")
    web._versionar_shell(str(tmp_path))
    assert (tmp_path / "index.html").read_text(encoding="utf-8") != h and h.count("?v=") == 3


def test_nota_10_web_delega_en_scraper_resenas():
    """N9.103-3.2: una sola normalización; la de la web da lo mismo que scraper.resenas.nota_10 (incluye letras y dobles)."""
    from scraper.resenas import cargar_medios, nota_10 as central
    for t in ["7.5/10", "4/5", "85%", "9", None, "B+", "1.5/5 4.0/5", "Positive", "3,5/5"]:
        assert nota_10(t) == central(t, cargar_medios()), t


def test_nota_publicada_es_la_agregada_con_minimo_de_medios():
    from scraper.web import nota_agregada_disco
    rs = lambda *n: [{"nombre": f"Medio{i}", "nota": x} for i, x in enumerate(n)]
    assert nota_agregada_disco(rs("8/10", "6/10")) is None          # menos de notas.minimo_medios
    assert nota_agregada_disco(rs("8/10", "6/10", "7/10")) == 7.0


def test_ics_dos_generaciones_dan_el_mismo_md5(tmp_path):
    """N9.81-D-D.3.3: el DTSTAMP sale de la fecha de actualización (00:00Z), no de la hora actual."""
    import hashlib
    import time
    from scraper import web
    discos = [{"id": "a", "fecha": "2099-01-01", "artista": "A", "titulo": "T", "familias": ["country"], "sello": None}]
    fam = {"country": {"nombre": "C"}}

    def md5s(carpeta):
        web._ics(str(carpeta), discos, fam, "2026-12-13")
        return {str(p.relative_to(carpeta)): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted((carpeta / "cal").rglob("*.ics"))}
    a = md5s(tmp_path / "uno")
    time.sleep(1.1)
    b = md5s(tmp_path / "dos")
    assert a and a == b


def test_corte_a_mitad_deja_el_sitio_anterior_intacto(tmp_path):
    """N9.81-D-D.3.4: si la generación falla antes de intercambiar, fichas/, anio/, artistas/ y d/ anteriores siguen igual."""
    from scraper import web
    base = str(tmp_path)
    carpetas = ("anio", "mes", "artistas", "d")
    for c in carpetas:
        os.makedirs(tmp_path / c)
        (tmp_path / c / "viejo.html").write_text("v")
    web.comun._ATOMICO = True
    web.comun._PENDIENTES.clear()
    try:
        with pytest.raises(RuntimeError):
            for c in carpetas:
                nueva = web._carpeta_nueva(base, c)
                open(os.path.join(nueva, "n.html"), "w").write("n")
                if c == "anio":
                    raise RuntimeError("corte")
    finally:
        web.comun._ATOMICO = False
        web.comun._PENDIENTES.clear()
    for c in carpetas:
        assert (tmp_path / c / "viejo.html").read_text() == "v" and not (tmp_path / c / "n.html").exists()


# ---- N9.81-D-D.3.7: casos esquina de scraper.web (sin datos reales ni red)
def test_cita_esquinas():
    from scraper.web.resenas import cita
    assert cita({"resenas": []}) is None and cita({"resenas": [{"nombre": "M", "nota": "8/10"}]}) is None      # sin frase
    sin_nota = cita({"resenas": [{"nombre": "M", "frase": "Muy bueno"}]})
    assert sin_nota == {"f": "Muy bueno", "m": "M"}                                                              # sin nota: no hay «n»
    larga = cita({"resenas": [{"nombre": "M", "frase": "palabra " * 80, "nota": "8/10"}]}, maximo=20)
    assert larga["f"].endswith("…") and len(larga["f"]) <= 21 and larga["n"] == 8.0


def test_etiquetas_visibles_esquinas():
    from types import SimpleNamespace
    from scraper.web.resenas import etiquetas_visibles
    tax = SimpleNamespace(alias={"outlaw country"}, genericas={"rock"})
    d = {"etiquetas_originales": ["Outlaw Country", "outlaw country", "ROCK", "Texas", "", "x" * 40, "Folk"],
         "etiquetas_musicbrainz_bandcamp": []}
    mapeo = {"folk": {"subgenero": "folk"}, "texas": {"subgenero": "ninguno"}}
    assert etiquetas_visibles(d, tax, mapeo) == ["Outlaw Country", "rock", "Folk"]       # sin repetidas, sin ruido, MAYÚSCULAS en minúsculas
    assert etiquetas_visibles(d, tax, mapeo, maximo=1) == ["Outlaw Country"]


def test_confianza_fecha_y_exactitud_con_fuentes_sin_lanzamiento(monkeypatch):
    from scraper.web import confianza
    monkeypatch.setattr(confianza, "_SIN_LANZAMIENTO", {"alta_f"})
    rol = sorted(confianza.ROLES_CON_FECHA_DE_LANZAMIENTO)[0]
    d = {"fecha": "2026-01-01", "fuentes": [{"id": "a", "rol": rol, "fecha": "2026-01-01"},
                                           {"id": "b", "rol": rol, "fecha": "2026-01-01"},
                                           {"id": "alta_f", "rol": rol, "fecha": "2026-01-01"},      # fecha de alta, no de salida: no cuenta
                                           {"id": "c", "rol": rol, "fecha": "2025-12-01"}]}
    assert confianza.confianza_fecha(d) == ("alta", 2)
    assert confianza.confianza_fecha({"fecha": "2026-01-01"}) == ("baja", 0)
    assert confianza.confianza_fecha({"fecha": "2026-01-01", "fecha_origen": "musicbrainz"}) == ("media", 1)
    assert confianza.confianza_fecha({"fecha": "2026-01-01", "fecha_origen": "musicbrainz", "fecha_exacta": False}) == ("baja", 0)
    assert confianza.exactitud_fuentes([d, {"fecha": "x", "fuentes": []}]) == {
        "a": {"con_fecha": 1, "coinciden": 1, "exactitud": 100.0}, "b": {"con_fecha": 1, "coinciden": 1, "exactitud": 100.0},
        "c": {"con_fecha": 1, "coinciden": 0, "exactitud": 0.0}}


def test_ids_sin_lanzamiento_lee_el_yaml_y_tolera_que_falte(monkeypatch):
    from scraper.web import confianza
    monkeypatch.setattr(confianza, "_SIN_LANZAMIENTO", None)
    monkeypatch.setattr(confianza, "cargar_yaml", lambda p: {"fuentes": [{"id": "x", "fecha_es": "alta"}, {"id": "y", "fecha_es": "lanzamiento"}]})
    assert confianza._ids_sin_lanzamiento() == {"x"}
    monkeypatch.setattr(confianza, "_SIN_LANZAMIENTO", None)
    monkeypatch.setattr(confianza, "cargar_yaml", lambda p: (_ for _ in ()).throw(OSError("no hay")))
    assert confianza._ids_sin_lanzamiento() == set()


def test_idiomas_en_html_esquinas(tmp_path):
    from scraper.web.idiomas import _idiomas_en_html
    _idiomas_en_html(str(tmp_path), ["es", "en"], "es")                      # sin index.html: no hace nada ni falla
    assert not (tmp_path / "index.html").exists()
    (tmp_path / "index.html").write_text('<html lang="x"><body></body></html>', encoding="utf-8")
    _idiomas_en_html(str(tmp_path), ["es", "en"], "es")
    t = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert 'lang="es" data-idiomas="es en" data-defecto="es"' in t
    _idiomas_en_html(str(tmp_path), ["es", "en"], "es")                      # repetir no cambia nada
    assert (tmp_path / "index.html").read_text(encoding="utf-8") == t


def test_portada_permitida_esquinas():
    from scraper.web.portadas import portada_permitida
    assert portada_permitida(None, [".bcbits.com"]) is None and portada_permitida("", ["x"]) is None
    assert portada_permitida("img/p/abc.webp", [".bcbits.com"]) == "img/p/abc.webp"           # copia propia
    assert portada_permitida("https://f4.bcbits.com/img/a1_10.jpg", [".bcbits.com"])
    assert portada_permitida("https://malo.example.org/a.jpg", [".bcbits.com"]) is None
    assert portada_permitida("https://malo.example.org/a.jpg", []) == "https://malo.example.org/a.jpg"   # lista vacía: no se cierra nada


def test_textos_de_la_web_completos_y_sin_sobrantes():
    """22-dic: un texto que ya no se usaba paró la publicación en la puerta con las pruebas en verde. Aquí se ve al subir."""
    import yaml
    from scraper import validar as V
    from scraper.config import ruta
    with open(ruta("data/config.yaml"), encoding="utf-8") as f:
        c = type("C", (), {"config": yaml.safe_load(f), "web": {}})()
    r = V.idiomas_completos(c)
    assert r["estado"] == "ok", (r["detalle"], r["ejemplos"])


def test_un_homonimo_desconocido_no_lleva_la_fama_del_famoso():
    from scraper.web.fama import quitar_homonimos_deezer
    f = {"dz_disco": {"10": 1, "20": 1, "30": 2, "40": 3}, "dz": {"1": {"fans": 8_000_000}, "2": {"fans": 500}, "3": {"fans": 90_000}},
         "lb": {"famoso": 400_000}, "lb_fecha": {"otro": "2026-12-14", "famoso": "2026-12-14", "chico": "2026-12-14"}}
    def d(m, k): return {"artista": m, "mbid_artistas": [m], "deezer": {"id": k}}
    # se quita solo el desconocido con millones; ni el famoso, ni el pequeño, ni uno al que ListenBrainz aún no ha contestado
    assert quitar_homonimos_deezer([d("otro", 10), d("famoso", 20), d("chico", 30), d("sin_preguntar", 40)], f, 20000) == ["otro"]
    assert sorted(f["dz_disco"]) == ["20", "30", "40"]


def test_el_nombre_de_una_lista_no_es_un_resumen():
    """N9.569: «Consequence: The 50 Best Albums of 2026» ya sale en «En listas de fin de año»; el resumen es lo que alguien cuenta del disco."""
    from scraper.web.resenas import resumen
    lista, texto = "Consequence: The 50 Best Albums of 2026", "Nashville-based folk trio’s fourth album; producer: Micah Tawlks"
    assert resumen([lista, texto], {}, {lista}) == [texto] and resumen([lista], {}, {lista}) == []
