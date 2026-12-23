"""N9.628: cada comprobación automática se ha visto acertar con datos buenos y FALLAR con datos malos. Una que nunca falla no protege nada."""
import copy
import glob
import json
import os
from types import SimpleNamespace

import pytest

from scraper import validar
from scraper.clasificar import Taxonomia

from conftest import HOY, RAIZ

SUB = {"nombre": "Honky", "nombre_en": "Honky", "descripcion": "d", "descripcion_en": "d", "alias": ["honky tonk"]}
TAX = {"familias": {"country": {"nombre": "Country", "nombre_en": "Country", "grupos": {"clasico": {"honky": SUB}}, "grupos_en": {"clasico": "classic"}},
                    "rock": {"nombre": "Rock", "nombre_en": "Rock", "grupos": {"duro": {"aor": {**SUB, "alias": ["aor"]}}}, "grupos_en": {"duro": "hard"}}},
       "reglas": {"peso_media_global": 5}}


def D(n=1, **k):
    return {"id": f"d{n}", "artista": f"Artista {n}", "titulo": f"Disco {n}", "fecha": "2026-03-10", "fecha_exacta": True, "fecha_origen": "fuente", "estado": "publicado",
            "familias": ["country"], "subgeneros": ["honky"], "tipo": "álbum", "detectado": "2026-03-01", "resenas": [], "mbid": f"r{n}", "mbid_artistas": [f"m{n}"],
            "fuentes": [{"id": "f1", "nombre": "F", "rol": "resena", "url": "https://x/1", "fecha": "2026-03-10", "fecha_tipo": "lanzamiento"}], **k}


def varios(n, **k):
    return [D(i, **k) for i in range(n)]


BASE = dict(discos=[D()], descartados=[], no_discos=[], umb={}, rutas={}, web={}, web_pruebas={}, mapeo={}, fichas={}, hoy=HOY, tax_datos=TAX, estado_fuentes={},
            fuentes={"f1": {"id": "f1", "nombre": "F", "web": "https://revista.com", "lector": "rss", "familia": "country", "rol": "resena"}},
            config={"rutas": {}, "reglas": {}, "ventana": {"anios_completos": [2025]}, "peticiones": {}, "web": {"idiomas": ["es", "en"]}})
ARTISTA = {"origen": {"pais": "US"}, "fecha_discografia": "2026-01-01"}
real = lambda rel: open(os.path.join(RAIZ, rel), encoding="utf-8").read()
est = lambda **k: {"estado_fuentes": {"fuentes": {i: {"estado": e, "nombre": i} for i, e in k.items()}}}
fte = lambda **k: {"fuentes": {"f1": {**BASE["fuentes"]["f1"], **k}}}
RES = [{"fuente": "f1", "nombre": "F"}]
TERMINOS = {"por_defecto": {"revisado": "2026-10-01"}, "dominios": {}}
SEMANAL = "on: {workflow_dispatch: {}}\njobs: {recoger: {}}\n"
WIKI = lambda g: {"data/cache/lecturas/wikipedia.json": {"items": [{"artista": "Artista 1", "titulo": "Disco 1", "genero": g}]}}
CAPTURAS = {f"docs/capturas/{n}.jpg": "x" for n in ("portada-movil", "portada-escritorio", "ficha-movil", "ficha-escritorio", "lo-mejor-movil", "lo-mejor-escritorio",
                                                     "portada-movil-en", "ficha-movil-en")}
REED = {"reglas": {"reedicion": r"(?i)deluxe"}}
LISTAS = {"listas_anuales_desde": 2025, "listas_anuales_min": 1}
SITIO = {"tamano_sitio": {"limite_mib": 100 / 1024 / 1024}}
UNIVERSO = lambda a: {"data/universo_mb.json": {"discos": [{"artista": a, "titulo": "Disco 1", "etiquetas": ["honky tonk", "x"]}, {"artista": "Una", "titulo": "Z", "etiquetas": ["honky tonk"]}]}}
REFERENCIA = lambda en_web, perdido: {"data/referencias.json": {"referencias": {"r": {"nombre": "R", "estado": "ok", "items": [
    {"artista": "A", "titulo": "T", "resultado": x} for x in ["en_web"] * en_web + ["perdido"] * perdido]}}}}
ALIAS = lambda v, n: {"umb": {"alias_dudosos": [{"alias": "x", "subgenero": "honky"}]},
                      "data/revision_alias.csv": "alias,id,veredicto\n" + "".join(f"x,{i},{v if i < n else 'falla'}\n" for i in range(5))}
IDIOMAS = lambda en: {"site/i18n/es.json": {"a.b": "{n} discos"}, "site/i18n/en.json": {"a.b": en}, "site/index.html": '<p data-i18n="a.b">'}
JERGA = lambda t: {"data/respuestas.yaml": json.dumps({"sin_jerga": {"docs": ["d.md"], "prohibidas": ["workflow"]}}), "d.md": t}
CASOS = {     # comprobación: (datos buenos, datos malos, estado que debe dar con los malos); las claves con «/» son ficheros
    # --- discos
    "modelo_de_datos": ({"discos": [D(estado="publicado", mbid="a" * 36, mbid_artistas=["b" * 36], resenas=RES)], "data/modelo.yaml": real("data/modelo.yaml"), "data/artistas.json": {"m1": ARTISTA}},
                        {"data/modelo.yaml": real("data/modelo.yaml"), "discos": [D(fecha="marzo")]}, "fallo"),
    "sellos_revisados": ({"discos": [D(1, sello="Epic"), D(2, sello="Sub Pop")], "data/sellos.yaml": "palabras_flojas: [music]"},
                         {"discos": [D(1, sello="Frontiers"), D(2, sello="Frontiers Music")], "data/sellos.yaml": "palabras_flojas: [music]"}, "aviso"),
    "cobertura_campos": ({"discos": [D(sello="Epic")], "umb": {"cobertura_min_pct": {"sello": 90}}}, {"umb": {"cobertura_min_pct": {"sello": 90}}}, "fallo"),
    "cobertura_portadas": ({"discos": [D(portada="img/p/a.webp")]}, {"discos": [D(1, portada="x"), D(2)]}, "fallo"),
    "enlace_directo": ({"discos": [D(enlaces={"tidal": "u"}), D(2, fuentes=[{"id": "radar_deezer"}])], "umb": {"enlace_directo_min_pct": {"tidal": 60}}},
                       {"umb": {"enlace_directo_min_pct": {"tidal": 60}}}, "fallo"),
    "pruebas_por_fuente": ({"data/confianza_fuentes.json": {"f1": {"con_fecha": 30, "exactitud": 50}}}, {"data/confianza_fuentes.json": {"f1": {"con_fecha": 30, "exactitud": 49}}}, "aviso"),
    "resenas_discos_conocidos": ({"discos": [D(notas_agregadas={"MC": 80}, resenas=RES * 3)]}, {"discos": [D(notas_agregadas={"MC": 80}, resenas=RES * 2)]}, "fallo"),
    "reseñas_con_frase": ({"fichas": {"d1": {"resenas": [{"frase": "Gran disco"}, {}]}}}, {"fichas": {"d1": {"resenas": [{"frase": "Gran disco"}, {}, {}]}}}, "fallo"),
    "popularidad_discos": ({"data/popularidad.json": {"r1": {}}}, {"data/popularidad.json": {}}, "fallo"),
    "resenas_por_mes": ({"discos": [D(i, fecha=f"2025-0{m}-01", resenas=RES) for m in (1, 2, 3) for i in range(15)]},
                        {"discos": [D(i, fecha=f"2025-0{m}-01", resenas=RES if m < 3 else []) for m in (1, 2, 3) for i in range(15)]}, "fallo"),
    "famosos_presentes": ({"data/referencia_wikipedia.json": {"discos": [{"artista": "Artista 1", "titulo": "Disco 1", "nuestro": True}]}},
                          {"data/referencia_wikipedia.json": {"discos": [{"artista": "Dolly", "titulo": "Otro", "nuestro": True, "fecha": "2026-01-01"}]}}, "fallo"),
    "perdidos_reportados": ({"data/revision_perdidos.csv": "artista,titulo,causa\nArtista 1,Disco 1,\n"}, {"data/revision_perdidos.csv": "artista,titulo,causa\nDolly,Otro,\n"}, "fallo"),
    # --- artistas
    "origen_artistas": ({"data/artistas.json": {"m1": ARTISTA}}, {"discos": varios(2), "data/artistas.json": {"m1": ARTISTA}}, "fallo"),
    "discografia_artistas": ({"data/artistas.json": {"m1": ARTISTA}}, {"discos": varios(2), "data/artistas.json": {"m1": ARTISTA}}, "fallo"),
    "fama_cobertura": ({"data/fama_artistas.json": {"lb": {"m1": 5}}}, {"data/fama_artistas.json": {"lb": {"m7": 5}}}, "fallo"),
    # --- reglas
    "familias_presentes": ({"discos": [D(1), D(2, familias=["rock"])], "umb": {"discos_min_por_familia": 1}}, {"umb": {"discos_min_por_familia": 1}}, "fallo"),
    "descartes_con_resenas": ({"descartados": [{"artista": "A", "titulo": "T", "motivo": "idioma", "fuentes": ["f1", "f2"]}]},
                              {"descartados": [{"artista": "A", "titulo": "T", "motivo": "es un sencillo", "fuentes": ["f1", "f2"]}],
                               "fuentes": {"f1": {"rol": "resena"}, "f2": {"rol": "resena"}}}, "aviso"),
    "descartes_revisados_sin_publicar": ({"data/revision_descartes.csv": "artista,titulo,veredicto,motivo_real\nArtista 1,Disco 1,era un error,x\n"},
                                         {"data/revision_descartes.csv": "artista,titulo,veredicto,motivo_real\nArtista 1,Disco 1,descarte correcto,recopilatorio\n"}, "fallo"),
    "titulos_de_noticia": ({"config": {"reglas": {"no_es_disco": "(?i)announce"}}}, {"config": {"reglas": {"no_es_disco": "(?i)announce"}}, "discos": [D(titulo="Band announces tour")]}, "fallo"),
    "ventana_y_meses": ({"discos": [D(i, fecha=f"2025-{i:02d}-05") for i in range(1, 13)], "umb": {"discos_min_por_mes": 1}, "estado_fuentes": {"ventana": ["2025-01-01", "2026-12-31"]}},
                        {"discos": [D(fecha="2024-12-31")], "estado_fuentes": {"ventana": ["2025-01-01", "2026-12-31"]}}, "fallo"),
    # --- clasificación
    "mapeo_sin_pendientes": ({"mapeo": {"x": {"subgenero": "honky|aor"}}}, {"mapeo": {"x": {"subgenero": "honky|inventado"}}}, "fallo"),
    "coherencia_fuentes": ({}, {"discos": [D(subgeneros=["aor"])]}, "fallo"),
    "acuerdo_wikipedia": (WIKI("Honky tonk"), WIKI("Pop, AOR"), "fallo"),
    "generos_apoyados": ({}, {"discos": [D(subgeneros=[])]}, "aviso"),
    "taxonomia_traducida": ({}, {"tax_datos": {"familias": {"country": {"nombre": "C", "grupos": {}}}}}, "fallo"),
    "taxonomia_util": ({"discos": varios(1) + [D(9, familias=["rock"], subgeneros=["aor"])], "umb": {"taxonomia_min_discos_subgenero": 1, "taxonomia_max_pct_familia": 50}},
                       {"umb": {"taxonomia_min_discos_subgenero": 1, "taxonomia_max_pct_familia": 50}}, "fallo"),
    # --- web
    "presupuesto_web": ({"site/data/anio/2026.json": "x" * 10, "config": {"web": {"presupuesto_bytes": {"anio": 100}}}},
                        {"site/data/anio/2026.json": "x" * 95, "config": {"web": {"presupuesto_bytes": {"anio": 100}}}}, "fallo"),
    "mejores_del_anio": ({"web": {"mejores": {"2026": {"tipo": "notas"}}}}, {"web": {"mejores": {"2025": {"tipo": "notas"}}}}, "fallo"),
    "ranking_ponderado": ({}, {"tax_datos": {"reglas": {"peso_media_global": 0}}}, "fallo"),
    "rendimiento_movil": ({"data/lighthouse.json": {"puntuacion": 90, "fecha": "x"}}, {"data/lighthouse.json": {"puntuacion": 89, "fecha": "x"}}, "fallo"),
    "rss_y_calendarios": ({"site/rss/a.xml": "x", "site/cal/a.ics": "x"}, {"site/rss/a.xml": "x"}, "fallo"),
    "sin_rastreo": ({"site/index.html": "<html>"}, {"site/index.html": "<script src=https://www.googletagmanager.com/x>"}, "fallo"),
    "capturas_al_dia": ({**CAPTURAS, "docs/capturas/fecha.json": {"fecha": "2026-11-14"}}, {**CAPTURAS, "docs/capturas/fecha.json": {"fecha": "2026-11-13"}}, "aviso"),
    "resumen_corto": ({"fichas": {"d1": {"dicen": ["a", "b"]}}}, {"fichas": {"d1": {"dicen": ["The 50 Best"], "listas": ["The 50 Best"]}}}, "fallo"),
    "nombres_de_medios": ({"fichas": {"d1": {"resenas": [{"nombre": "Kerrang!"}]}}}, {"fichas": {"d1": {"fuentes": [{"nombre": "Kerrang! – reseñas"}]}}}, "fallo"),
    # --- procesos
    "llm_sin_pago": ({".github/workflows/a.yml": "x"}, {".github/workflows/a.yml": "ANTHROPIC_API_KEY: x"}, "fallo"),
    "modulos_con_prueba": ({"scraper/uno.py": "", "tests/test_a.py": "import uno"}, {"scraper/uno.py": "", "tests/test_a.py": "import dos"}, "aviso"),
    "estudio_repetible": ({"estudio/capturar.mjs": "x", "estudio/referencias.yaml": "x", "docs/estado-del-arte/capturas.json": {"fecha": "2126-01-01T00:00:00Z"}}, {}, "fallo"),
    "datos_al_dia": ({"estado_fuentes": {"fecha": "2026-11-14"}}, {"estado_fuentes": {"fecha": "2026-11-13"}}, "fallo"),
    "trabajo_largo_en_github": ({".github/workflows/semanal.yml": SEMANAL, ".github/workflows/publicar.yml": "ref: main\ndeploy-pages"},
                                {".github/workflows/semanal.yml": SEMANAL, ".github/workflows/publicar.yml": "ref: rama\ndeploy-pages"}, "fallo"),
    # --- fuentes
    "fuentes_estado": (est(a="ok"), est(a="ok", b="error"), "fallo"),
    "fuentes_por_familia": ({"umb": {"fuentes_min_por_familia": 1}, "fuentes": {"a": {"familia": "country"}, "b": {"familia": "rock"}}}, {"umb": {"fuentes_min_por_familia": 1}}, "aviso"),
    "ritmo_peticiones": ({"config": {"peticiones": {"intervalos": {"bandcamp.com": 4, "musicbrainz.org": 1}}}},
                         {"config": {"peticiones": {"intervalos": {"bandcamp.com": 3.9, "musicbrainz.org": 1}}}}, "fallo"),
    "portadas_respetan_bloqueo": ({"scraper/portadas.py": "", "scraper/portadas_anio.py": "", "config": {"portadas_anio": {"intervalo": 1}}},
                                  {"scraper/portadas.py": "import urllib.request", "scraper/portadas_anio.py": "", "config": {"portadas_anio": {"intervalo": 1}}}, "fallo"),
    "terminos_fuentes": ({"data/terminos.yaml": json.dumps(TERMINOS)}, {"data/terminos.yaml": json.dumps({**TERMINOS, "por_defecto": {"revisado": "2020-01-01"}})}, "fallo"),
    "metricas_por_fuente_guardadas": ({"data/metricas_carga.json": {"ejecuciones": [{"por_fuente": {"f1": {}}}]}}, {"data/metricas_carga.json": {"ejecuciones": [{"inicio": "x"}]}}, "fallo"),
    "acierto_por_fuente": ({"estado_fuentes": {"fuentes": {"f1": {"leidas": 10, "items": 2}}}}, {"estado_fuentes": {"fuentes": {"f1": {"leidas": 10, "items": 1}}}}, "aviso"),
    "estado_sin_novedades_o_aviso": (est(f1="ok"), est(f1="sin_novedades"), "aviso"),
    "url_del_anio_en_curso": (fte(anio_escrito="x", urls=["u/2026"]), fte(anio_escrito="x", urls=["u/2025"]), "aviso"),
    "robots_por_fuente": (est(f1="ok"), est(f1="prohibida"), "fallo"),
    "bloqueos_respetados": ({**est(f1="ok"), "config": {"bloqueo": {"textos": ["captcha"]}}}, {**est(f1="bloqueada"), "config": {"bloqueo": {"textos": ["captcha"]}}}, "aviso"),
    "configuracion_valida": ({}, fte(familia="pop"), "fallo"),
    "fuente_wikipedia": (est(wikipedia="ok"), est(wikipedia="error"), "fallo"),
    "radares_activos": (est(radar_musicbrainz="ok", radar_deezer="ok"), est(radar_musicbrainz="ok"), "fallo"),
    "anios_por_plantilla": (fte(urls=["https://x/{anio}/best-of-2026"]), fte(urls=["https://x/best-of-2026"]), "fallo"),
    # --- las reglas del usuario: qué discos entran
    "solo_ingles": ({"discos": [D(1, idioma="eng"), D(2, idioma="zxx"), D(3, idioma="mul")]}, {"discos": [D(idioma="spa")]}, "fallo"),
    "sin_ep": ({"discos": [D(1), D(2, tipo=None, pistas=7)]}, {"discos": [D(tipo=None, pistas=6)]}, "fallo"),
    "sin_reediciones": ({"config": REED}, {"config": REED, "discos": [D(titulo="Rumours (Deluxe Edition)")]}, "fallo"),
    "duplicados": ({"discos": varios(2)}, {"discos": [D(1), D(2, artista="ARTISTA 1", titulo="Disco 1!")]}, "fallo"),
    "duplicados_parecidos": ({"discos": [D(1, titulo="Live Vol. 3"), D(2, artista="Artista 1", titulo="Live Vol. 4")], "umb": {"duplicados_parecidos_max": 0}},
                             {"discos": [D(1, titulo="Midnight Train"), D(2, artista="Artista 1", titulo="Midnight Trains")], "umb": {"duplicados_parecidos_max": 0}}, "aviso"),
    "fuente_por_disco": ({}, {"discos": [D(fuentes=[{"nombre": "x"}])]}, "fallo"),
    "disco_solo_de_fuente_prohibida": ({**est(f1="prohibida", f2="ok"), "discos": [D(fuentes=[{"id": "f1"}, {"id": "f2"}])]}, est(f1="prohibida", f2="ok"), "fallo"),
    "taxonomia_valida": ({}, {"discos": [D(subgeneros=["inventado"])]}, "fallo"),
    "varios_subgeneros": ({"discos": [D(1, subgeneros=["honky", "aor"])] + varios(9)}, {"discos": [D(1, subgeneros=["honky", "aor"])] + varios(10)}, "fallo"),
    "canciones": ({"fichas": {str(i): {"canciones": ["x"] if i < 6 else []} for i in range(10)}}, {"fichas": {str(i): {"canciones": ["x"] if i < 5 else []} for i in range(10)}}, "fallo"),
    "resenas_cobertura": ({"discos": [D(1, resenas=RES), D(2)]}, {"discos": [D(1, resenas=RES), D(2), D(3)]}, "fallo"),
    "cobertura_universo": (UNIVERSO("Artista 1"), UNIVERSO("Otra"), "fallo"),
    "listas_anuales": ({"data/listas_anuales.json": {"2025": {"a": 1}}, "umb": LISTAS}, {"data/listas_anuales.json": {"2024": {"a": 1}}, "umb": LISTAS}, "fallo"),
    "descubrimiento_referencias": (REFERENCIA(9, 1), REFERENCIA(8, 1), "fallo"),
    # --- clasificación revisada por una persona
    "alias_dudosos": (ALIAS("acierta", 4), ALIAS("acierta", 3), "aviso"),
    # --- salud de las fuentes
    "fuente_apagada_con_nota": (fte(activa=False, nota="cerró"), fte(activa=False, nota=" "), "fallo"),
    "fuente_con_aporte_unico": ({"discos": [D(fecha="2026-11-01")]}, {"discos": [D(fecha="2026-11-01", fuentes=[{"id": "f1"}, {"id": "f2"}])]}, "aviso"),
    "lectura_llega_al_inicio_de_ventana": ({**fte(wp_rest=True), "estado_fuentes": {"ventana": ["2026-01-25", ""]}},
                                           {**fte(wp_rest=True), "estado_fuentes": {"ventana": ["2026-01-23", ""]}}, "aviso"),
    "fuente_sin_aportacion": ({"estado_fuentes": {"fuentes": {"f1": {"estado": "ok", "aporta": {}}}}},
                              {"estado_fuentes": {"fuentes": {"f1": {"estado": "ok", "aporta": {}, "aviso_aportacion": "3 cargas sin aportar"}}}}, "aviso"),
    "reglas_y_cache_al_dia": ({"data/estado_pipeline.json": {"contadores": {"a": {"red": 25, "cache": 25}}}}, {"data/estado_pipeline.json": {"contadores": {"a": {"red": 26, "cache": 25}}}}, "aviso"),
    # --- la web generada
    "tamano_sitio": ({"site/a": "x" * 84, "umb": SITIO}, {"site/a": "x" * 96, "umb": SITIO}, "fallo"),
    "web_publicada": ({"site/index.html": "x", "web": {"discos": [{}]}}, {"site/index.html": "x", "web": {"discos": []}}, "fallo"),
    "paginas_de_disco": ({"web": {"discos": [{"id": "d1"}]}, "site/d/d1.html": '<meta property="og:title"> #disco=d1'}, {"web": {"discos": [{"id": "d1"}, {"id": "d2"}]}, "site/d/d1.html":
                         '<meta property="og:title"> #disco=d1'}, "fallo"),
    "idiomas_completos": (IDIOMAS("{n} discs"), IDIOMAS("discs"), "fallo"),
    "sin_jerga": (JERGA("la web"), JERGA("el workflow"), "fallo"),
    # --- respuestas dadas al usuario que deben seguir escritas
    **{f"respuesta_{k.lower()}": ({"data/respuestas.yaml": json.dumps({"respuestas": {k: {"docs": ["d.md"], "contiene": ["Tidal"]}}}), "d.md": "usamos tidal"},
                                  {"data/respuestas.yaml": json.dumps({"respuestas": {k: {"docs": ["d.md"], "contiene": ["Tidal"]}}}), "d.md": "nada"}, "fallo") for k in ("R25", "M10", "M7", "M8")},
}
SIN_DATOS = ["cobertura_campos", "cobertura_portadas", "enlace_directo", "pruebas_por_fuente", "resenas_discos_conocidos", "resenas_por_mes", "modelo_de_datos", "sellos_revisados",
             "taxonomia_util", "coherencia_fuentes", "generos_apoyados", "famosos_presentes", "reseñas_con_frase", "resumen_corto", "nombres_de_medios", "fuentes_estado", "acierto_por_fuente",
             "datos_al_dia", "origen_artistas", "discografia_artistas", "fama_cobertura", "popularidad_discos", "acuerdo_wikipedia", "rendimiento_movil", "metricas_por_fuente_guardadas"]


@pytest.fixture
def pasar(tmp_path, en_validar):
    def hacer(nombre, datos):
        for rel, x in datos.items():
            if "/" in rel or rel.endswith(".md"):
                p = tmp_path / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(x if isinstance(x, str) else json.dumps(x), encoding="utf-8")
        en_validar("ruta", lambda rel: str(tmp_path / rel))
        en_validar("codigo_web", lambda: 't("a.b")')
        c = {**copy.deepcopy(BASE), **{k: v for k, v in datos.items() if "/" not in k and not k.endswith(".md")}}
        c["config"] = {**BASE["config"], **c["config"]}
        c["tax"] = Taxonomia(TAX)
        return validar.COMPROBACIONES[nombre](SimpleNamespace(**c))
    return hacer


@pytest.mark.parametrize("nombre", CASOS)
def test_pasa_con_datos_buenos(nombre, pasar):
    r = pasar(nombre, CASOS[nombre][0])
    assert r["estado"] == "ok", r


@pytest.mark.parametrize("nombre", CASOS)
def test_falla_con_datos_malos_y_dice_cual(nombre, pasar):
    r = pasar(nombre, CASOS[nombre][1])
    assert r["estado"] == CASOS[nombre][2], r


@pytest.mark.parametrize("nombre", SIN_DATOS)
def test_sin_datos_no_dice_que_esta_bien(nombre, pasar):
    r = pasar(nombre, {"discos": [], "fuentes": {}})
    assert r["estado"] in ("sin_datos", "fallo"), r


def test_un_genero_que_acierta_poco_avisa(pasar, en_validar):
    """Cinco casos revisados: el aviso solo salta si ni el techo del margen llega al mínimo."""
    vacia = {k: "" for k in ("subgeneros", "familias", "resultado", "nota", "no_esperado", "familia_esperada", "familia_no_esperada", "fuera")}
    for revisado, estado in (("honky", "ok"), ("aor", "aviso")):
        filas = [{**vacia, "id": f"d{i}", "artista": "A", "titulo": "T", "subgeneros": "honky", "familias": "country", "esperado": revisado, "conjunto": "prueba",
                  "prediccion": "dentro", "revision": "correcto" if revisado == "honky" else "corregido"} for i in range(8)]
        en_validar("leer_muestra", lambda filas=filas: filas)
        r = pasar("metricas_clasificacion", {"discos": varios(8)})
        assert r["estado"] == estado and r["valor"] == 8, r
    en_validar("leer_muestra", lambda: [])
    assert pasar("metricas_clasificacion", {})["estado"] == "sin_datos"


def test_una_clave_escrita_en_el_repositorio_hace_fallar(tmp_path, en_validar, monkeypatch):
    def git(*a, **k):
        return SimpleNamespace(stdout="a.py\nborrado.py\nfoto.png\n")
    monkeypatch.setattr(validar.procesos.subprocess, "run", git)
    en_validar("RAIZ", str(tmp_path))
    clave = "ghp_" + "a1B2" * 9
    (tmp_path / "foto.png").write_text(clave)                                   # las imágenes no se miran
    for texto, estado in (("sin nada", "ok"), (f"t = '{clave}'", "fallo")):
        (tmp_path / "a.py").write_text(texto)
        r = validar.COMPROBACIONES["sin_secretos"](None)
        assert r["estado"] == estado and r["ejemplos"] == (["a.py"] if estado == "fallo" else [])


APARTE = {     # las que ya se ven fallar en otro fichero (23-dic: comprobado apuntando qué contesta cada una mientras corren las pruebas)
    "sin_secretos": "test_una_clave_escrita_en_el_repositorio_hace_fallar", "metricas_clasificacion": "test_un_genero_que_acierta_poco_avisa",
    "registros_danados": "test_validar_cuenta_registros_danados", "muestra_de_referencia": "test_muestra_de_referencia_manda_la_ciega_solo_con_filas_revisadas",
    "muestra_ciega_cobertura": "test_la_muestra_ciega_falla_si_un_subgenero_tiene_menos_de_6_filas", "intervalo_y_crawl_delay": "test_validar_intervalo_efectivo_menor_que_crawl_delay_falla",
    "frescura_fuente": "test_frescura_holler_falla_y_melodicrock_avisa", "caida_de_items": "test_caida_de_items_con_lecturas_simuladas",
    "ids_unicos": "test_ids_unicos_validar_detecta_repetidos", "resenas_enlazan_a_su_disco": "test_la_validacion_ve_las_resenas_de_otro_disco",
    "calidad_artistas": "test_calidad_validar", "aportacion_fuentes_artistas": "test_estado_y_validar_muestran_las_fuentes",
    "tamano_ficheros": "test_tamano_ficheros_avisa_al_70_y_falla_al_95", "portadas_de_casa": "test_portadas_de_casa_cuenta_cada_origen",
    "cache_fuera_de_git": "test_cache_fuera_de_git_detecta_paginas_versionadas", "ejecucion_sin_parar": "test_ejecucion_sin_parar_avisa_si_la_carga_quedo_parcial",
    "pruebas_web_que_faltan": "test_pruebas_web_que_faltan_cuenta_las_que_no_estan_en_e2e", "peticiones_registradas": "test_un_mensaje_sin_apuntar_o_una_tarea_inventada_se_ve",
    "acierto_jerarquico": "test_el_acierto_jerarquico_solo_vigila"}                                  # solo informa: no falla nunca, a propósito


def test_ninguna_comprobacion_se_queda_sin_verse_fallar():
    pruebas = "\n".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(RAIZ, "tests/*.py")))
    assert set(validar.COMPROBACIONES) == set(CASOS) | set(APARTE), "añade a CASOS un dato malo que la haga fallar"
    assert [t for t in APARTE.values() if f"def {t}(" not in pruebas] == []
