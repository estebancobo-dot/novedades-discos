"""N9.628: cada comprobación automática se ha visto acertar con datos buenos y FALLAR con datos malos. Una que nunca falla no protege nada."""
import copy
import datetime as dt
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


def DW(i, **k):
    return {"id": f"d{i}", "artista": f"A{i}", "titulo": f"T{i}", "fecha": HOY.isoformat(), "fama": 40, **k}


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
MB = lambda x: "-".join(x * n for n in (8, 4, 4, 4, 12))
EVI = [{"fuente": "fuente", "etiqueta": "honky", "peso": 3, "subgenero": "honky", "via": "alias", "usada": True}]


def DM(n=1, **k):       # un disco como los guardados de verdad (data/modelo.yaml) y aquello a lo que está unido
    return D(n, **{"mbid": MB("a"), "mbid_artistas": [MB("b")], "resenas": RES, "fuentes": [{"id": "f1", "nombre": "F", "rol": "resena", "url": "https://x/1"}], "evidencia": EVI, **k})
UNIDO = {"data/artistas.json": {MB("b"): ARTISTA}, "data/fuentes.yaml": 'fuentes: [{id: f1, nombre: F, web: "https://x", rol: resena, lector: rss}]',
         "data/taxonomia.yaml": "familias: {country: {nombre: C, nombre_corto: C, nombre_en: C, nombre_corto_en: C, grupos: {G: {honky: {nombre: H, nombre_en: H, descripcion: d, descripcion_en: d}}}}}"}
TERMINOS = {"por_defecto": {"revisado": "2026-10-01"}, "dominios": {}}
SEMANAL = "on: {workflow_dispatch: {}}\njobs: {recoger: {}}\n"
def WIKI(g):
    """MusicBrainz dice «aor» y la propia lista de Wikipedia, `g`: lo que viene de ella no puede darse la razón a sí misma."""
    return {"data/referencia_wikipedia.json": {"discos": [{"artista": "Artista 1", "titulo": "Disco 1", "genero": g}]},
            "discos": [D(etiquetas_originales=[g] * 3, etiquetas_musicbrainz_bandcamp=["aor"])]}
CAPTURAS = {f"docs/capturas/{n}.jpg": "x" for n in ("portada-movil", "portada-escritorio", "ficha-movil", "ficha-escritorio", "lo-mejor-movil", "lo-mejor-escritorio",
                                                     "portada-movil-en", "ficha-movil-en")}
REED = {"reglas": {"reedicion": r"(?i)deluxe"}}
DE_LISTAS = {"discos_de_las_listas": {"desde": 2025, "max_pct": 5, "motivos_validos": "EP"}}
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
    "modelo_de_datos": ({"discos": [DM()], **UNIDO}, {"discos": [DM(fecha="marzo")], **UNIDO}, "fallo"),
    "sellos_revisados": ({"discos": [D(1, sello="Epic"), D(2, sello="Sub Pop")], "data/sellos.yaml": "palabras_flojas: [music]"},
                         {"discos": [D(1, sello="Frontiers"), D(2, sello="Frontiers Music")], "data/sellos.yaml": "palabras_flojas: [music]"}, "aviso"),
    "cobertura_campos": ({"discos": [D(sello="Epic")], "umb": {"cobertura_min_pct": {"sello": 90}}}, {"umb": {"cobertura_min_pct": {"sello": 90}}}, "fallo"),
    "cobertura_portadas": ({"discos": [D(portada="img/p/a.webp")]}, {"discos": [D(1, portada="x"), D(2)]}, "fallo"),
    "portadas_primera_pantalla": ({"web": {"discos": [DW(i, portada="p") for i in range(3)] + [DW(3)]}}, {"web": {"discos": [DW(0, portada="p"), DW(1)]}}, "fallo"),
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
    "fichas_sellos": ({"discos": [D(1, sello="Sub Pop", mbid="r1")], "data/sellos.yaml": "finales: [Records]", "data/sellos_info.json": {"subpop": {"pais": "US"}}},
                      {"discos": [D(1, sello="Sub Pop", mbid="r1")], "data/sellos.yaml": "finales: [Records]", "data/sellos_info.json": {"subpop": {"pais": "US", "logo": {"u": "img/sellos/no-esta.svg"}}}}, "fallo"),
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
    "acuerdo_wikipedia": (WIKI("Pop, AOR"), WIKI("Honky tonk"), "fallo"),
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
    "criticas_de_wikipedia": ({"data/cache/criticas_wikipedia.json": {"A": {"fecha": HOY.isoformat(), "criticas": [{"medio": "Mojo"}]}}},
                              {"data/cache/criticas_wikipedia.json": {"A": {"fecha": "2026-01-01", "criticas": [{"medio": "Mojo"}]}}}, "fallo"),
    "fuente_wikipedia": (est(wikipedia="ok"), est(wikipedia="error"), "fallo"),
    "radares_activos": (est(radar_musicbrainz="ok", radar_deezer="ok"), est(radar_musicbrainz="ok"), "fallo"),
    "anios_por_plantilla": (fte(urls=["https://x/{anio}/best-of-2026"]), fte(urls=["https://x/best-of-2026"]), "fallo"),
    # --- las reglas del usuario: qué discos entran
    "solo_ingles": ({"discos": [D(1, idioma="eng"), D(2, idioma="zxx"), D(3, idioma="mul"), D(4, idioma="fra", listas_anuales=["L"])], "config": {"reglas": {}, "recogida": {"listas_de_cualquier_idioma": True}}}, {"discos": [D(idioma="spa")]}, "fallo"),
    "sin_ep": ({"discos": [D(1), D(2, tipo=None, pistas=7)]}, {"discos": [D(tipo=None, pistas=6)]}, "fallo"),
    "sin_reediciones": ({"config": REED}, {"config": REED, "discos": [D(titulo="Rumours (Deluxe Edition)")]}, "fallo"),
    "duplicados": ({"discos": varios(2)}, {"discos": [D(1), D(2, artista="ARTISTA 1", titulo="Disco 1!")]}, "fallo"),
    "datos_que_se_contradicen": ({"discos": varios(2)}, {"discos": [D(1, deezer={"id": 7}), D(2, deezer={"id": 7})]}, "aviso"),
    "duplicados_parecidos": ({"discos": [D(1, titulo="Live Vol. 3"), D(2, artista="Artista 1", titulo="Live Vol. 4")], "umb": {"duplicados_parecidos_max": 0}},
                             {"discos": [D(1, titulo="Midnight Train"), D(2, artista="Artista 1", titulo="Midnight Trains")], "umb": {"duplicados_parecidos_max": 0}}, "aviso"),
    "fuente_por_disco": ({}, {"discos": [D(fuentes=[{"nombre": "x"}])]}, "fallo"),
    "disco_solo_de_fuente_prohibida": ({**est(f1="prohibida", f2="ok"), "discos": [D(fuentes=[{"id": "f1"}, {"id": "f2"}])]}, est(f1="prohibida", f2="ok"), "fallo"),
    "taxonomia_valida": ({}, {"discos": [D(subgeneros=["inventado"])]}, "fallo"),
    "varios_subgeneros": ({"discos": [D(1, subgeneros=["honky", "aor"])] + varios(9)}, {"discos": [D(1, subgeneros=["honky", "aor"])] + varios(10)}, "fallo"),
    "canciones": ({"fichas": {str(i): {"canciones": ["x"] if i < 6 else []} for i in range(10)}}, {"fichas": {str(i): {"canciones": ["x"] if i < 5 else []} for i in range(10)}}, "fallo"),
    "resenas_cobertura": ({"discos": [D(1, resenas=RES), D(2)]}, {"discos": [D(1, resenas=RES), D(2), D(3)]}, "fallo"),
    "cobertura_universo": (UNIVERSO("Artista 1"), UNIVERSO("Otra"), "fallo"),
    "discos_de_las_listas": ({"data/listas_anuales.json": {"2025": {"a": {"artista": "Artista 1", "titulo": "Disco 1"}}}, "umb": DE_LISTAS}, {"data/listas_anuales.json": {"2025": {"a": {"artista": "Dolly", "titulo": "Otro"}}}, "umb": DE_LISTAS}, "fallo"),
    "listas_anuales": ({"data/listas_anuales.json": {"2025": {"a": 1}}, "umb": LISTAS}, {"data/listas_anuales.json": {"2024": {"a": 1}}, "umb": LISTAS}, "fallo"),
    "descubrimiento_referencias": (REFERENCIA(9, 1), REFERENCIA(8, 1), "fallo"),
    # --- clasificación revisada por una persona
    "alias_dudosos": (ALIAS("acierta", 4), ALIAS("acierta", 3), "aviso"),
    # --- salud de las fuentes
    "fuente_apagada_con_nota": (fte(activa=False, nota="cerró"), fte(activa=False, nota=" "), "fallo"),
    "fuente_con_aporte_unico": ({"discos": [D(fecha="2026-11-01")]}, {"discos": [D(fecha="2026-11-01", fuentes=[{"id": "f1"}, {"id": "f2"}])]}, "aviso"),
    "lectura_llega_al_inicio_de_ventana": ({**fte(wp_rest=True), "estado_fuentes": {"ventana": ["2026-01-25", ""]}},
                                           {**fte(wp_rest=True), "estado_fuentes": {"ventana": ["2026-01-23", ""]}}, "aviso"),
    "lo_leido_deja_rastro": ({"estado_fuentes": {"rastro": {"candidatos": 9, "faltaban_al_empezar": 0, "total": 0, "ejemplos": []}}},
                             {"estado_fuentes": {"rastro": {"candidatos": 9, "faltaban_al_empezar": 0, "total": 1, "ejemplos": ["A – T (leído en f1)"]}}}, "fallo"),
    "fuente_sin_aportacion": ({"estado_fuentes": {"fuentes": {"f1": {"estado": "ok", "aporta": {}}}}},
                              {"estado_fuentes": {"fuentes": {"f1": {"estado": "ok", "aporta": {}, "aviso_aportacion": "3 cargas sin aportar"}}}}, "aviso"),
    "reglas_y_cache_al_dia": ({"data/estado_pipeline.json": {"contadores": {"a": {"red": 100, "repetidas": 2}}}}, {"data/estado_pipeline.json": {"contadores": {"a": {"red": 100, "repetidas": 3}}}}, "aviso"),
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
SIN_DATOS = ["portadas_primera_pantalla", "discos_de_las_listas", "cobertura_campos", "cobertura_portadas", "enlace_directo", "pruebas_por_fuente", "resenas_discos_conocidos", "resenas_por_mes", "modelo_de_datos", "sellos_revisados",
             "taxonomia_util", "coherencia_fuentes", "generos_apoyados", "famosos_presentes", "reseñas_con_frase", "resumen_corto", "nombres_de_medios", "fuentes_estado", "acierto_por_fuente",
             "datos_al_dia", "origen_artistas", "discografia_artistas", "fama_cobertura", "fichas_sellos", "popularidad_discos", "acuerdo_wikipedia", "rendimiento_movil", "metricas_por_fuente_guardadas", "lo_leido_deja_rastro"]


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
    "calidad_artistas": "test_calidad_validar", "discografias_vacias": "test_una_discografia_a_cero_con_un_disco_en_musicbrainz_es_un_fallo", "aportacion_fuentes_artistas": "test_estado_y_validar_muestran_las_fuentes",
    "tamano_ficheros": "test_tamano_ficheros_avisa_al_70_y_falla_al_95", "portadas_de_casa": "test_portadas_de_casa_cuenta_cada_origen",
    "cache_fuera_de_git": "test_cache_fuera_de_git_detecta_paginas_versionadas", "ejecucion_sin_parar": "test_ejecucion_sin_parar_avisa_si_la_carga_quedo_parcial",
    "pruebas_web_que_faltan": "test_pruebas_web_que_faltan_cuenta_las_que_no_estan_en_e2e", "peticiones_registradas": "test_un_mensaje_sin_apuntar_o_una_tarea_inventada_se_ve",
    "apagados_revisados": "test_lo_apagado_sin_apuntar_o_sin_revisar_a_tiempo_falla",
    "acierto_jerarquico": "test_el_acierto_jerarquico_solo_vigila"}                                  # solo informa: no falla nunca, a propósito


def test_ninguna_comprobacion_se_queda_sin_verse_fallar():
    pruebas = "\n".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(RAIZ, "tests/*.py")))
    assert set(validar.COMPROBACIONES) == set(CASOS) | set(APARTE), "añade a CASOS un dato malo que la haga fallar"
    assert [t for t in APARTE.values() if f"def {t}(" not in pruebas] == []


# ------------------------------------------------------------------------------------------------ N9.626: qué contesta exactamente cada comprobación de los discos
def r_(estado, valor, detalle, *ejemplos):
    return {"estado": estado, "valor": valor, "detalle": detalle, "ejemplos": list(ejemplos)}


@pytest.fixture
def vale(pasar):
    def f(nombre, datos, estado, valor, detalle, *ejemplos):
        assert pasar(nombre, datos) == r_(estado, valor, detalle, *ejemplos)
    return f


ANTES = {"fecha": "2027-01-01"}          # sale después de «hoy» (22-nov-2026): no cuenta como publicado


def test_enlaces_portadas_y_campos_cuentan_solo_lo_publicado(vale):
    discos = [D(1, enlaces={"tidal": "u", "apple": "u"}, portada="p"), D(2, enlaces={"tidal": ""}), D(3), D(4, enlaces={"tidal": "u"}, fuentes=[{"id": "radar_deezer"}], portada="p"), D(5, portada="p", **ANTES)]
    minimos = {"umb": {"enlace_directo_min_pct": {"tidal": 33.3, "apple": 34}}, "discos": discos}
    vale("enlace_directo", minimos, "fallo", "tidal 33.3 % · apple 33.3 %", "enlace directo por servicio", "apple 33.3 % (mínimo 34 %)")          # el que solo trae un radar no se mide…
    vale("enlace_directo", {**minimos, "discos": discos[3:4]}, "fallo", "tidal 100.0 % · apple 0.0 %", "enlace directo por servicio", "apple 0.0 % (mínimo 34 %)")      # …salvo que no haya otros
    vale("cobertura_portadas", {"discos": discos}, "fallo", 50.0, "mínimo 95 %")
    vale("cobertura_portadas", {"discos": discos, "umb": {"cobertura_min_pct": {"portada": 50}}}, "ok", 50.0, "mínimo 50 %")


def test_la_cobertura_de_campos_dice_cual_baja(pasar):
    r = pasar("cobertura_campos", {"discos": [D(1, sello="E"), D(2), D(3, sello="E"), D(4, sello="E", **ANTES)], "umb": {"cobertura_min_pct": {"sello": 66.8, "portada": 0, "inventado": 5}}})
    assert (r["estado"], r["valor"]["sello"], r["valor"]["portada"], r["detalle"], r["ejemplos"]) == ("fallo", 66.7, 0.0, "3 discos ya publicados", ["sello: 66.7 % (mínimo 66.8 %)"])


def test_fuentes_y_fechas_de_cada_disco(vale):
    vale("fuente_por_disco", {"discos": [D(1), D(2, fuentes=[]), D(3, fuentes=[{"id": ""}]), D(4, fuentes=[{}, {"id": "f1"}])]}, "fallo", 2, "discos sin fuente", "Artista 2 – Disco 2", "Artista 3 – Disco 3")
    ex = {"data/confianza_fuentes.json": {"a": {"con_fecha": 30, "exactitud": 49.9}, "b": {"con_fecha": 29, "exactitud": 1}, "c": {"con_fecha": 31, "exactitud": 50}}}
    f = {**D()["fuentes"][0], "rol": "listado"}
    discos = [D(1, fuentes=[f]), D(2, fuentes=[]), D(3, fuentes=[f, {**f, "id": "f2"}])]
    detalle = "2 de 3 discos con fuente; confianza en la fecha: 1 alta, 1 media, 1 baja; 3 fuentes medidas"
    vale("pruebas_por_fuente", {"discos": discos, **ex}, "aviso", {"alta": 1, "media": 1, "baja": 1}, detalle, "a: 49.9 % de 30 fechas")
    vale("pruebas_por_fuente", {"discos": discos, **ex, "umb": {"fuente_exactitud_min": 49.9}}, "ok", {"alta": 1, "media": 1, "baja": 1}, detalle)


def test_sin_la_confianza_de_las_fuentes_falla(vale):
    vale("pruebas_por_fuente", {}, "fallo", None, "falta data/confianza_fuentes.json (se escribe al construir la web)")


def test_datos_que_se_contradicen(vale):
    texto = "datos que se contradicen entre sí o con lo que se ve (aviso a partir de 1)"
    album = {"enlaces": {"bandcamp": "https://a.bandcamp.com/album/uno", "spotify": "https://open.spotify.com/artist/x"}, "deezer": {}}
    vale("datos_que_se_contradicen", {"discos": [D(1, **album), D(2, **album), D(3, sello="Pr\ufffd\ufffdtz"), D(4, resenas=[{"frase": "Uno &ndash; dos"}]),
         D(5, canciones=[{"t": "Rock & Roll; no", "s": None}, {"t": "x", "s": 0}]), D(6, titulo="Rhythm & Blues; vol. 2")]}, "aviso", 4, texto,
         "canciones de 0 segundos en Artista 5 – Disco 5", "letras rotas en Artista 3 – Disco 3: Pr\ufffd\ufffdtz", "letras rotas en Artista 4 – Disco 4: Uno &ndash; dos",
         "mismo álbum en Bandcamp: Artista 1 – Disco 1 | Artista 2 – Disco 2")


def test_duplicados_por_nombre_o_por_musicbrainz(vale):
    texto = "mismo artista y título, o mismo disco de MusicBrainz"
    vale("duplicados", {"discos": [D(1, mbid=None), D(2, mbid=None, artista="ARTISTA 1", titulo="Disco 1!", fecha="2026-04-01"), D(3, mbid="z"), D(4, mbid="z"), D(5, mbid="z")]}, "fallo", 2, texto,
         "ARTISTA 1 – Disco 1! (2026-04-01 y 2026-03-10)", "MusicBrainz z repetido 3 veces")
    vale("duplicados", {"discos": [D(1, titulo="Igual"), D(2, titulo="Igual")]}, "ok", 0, texto)
    vale("duplicados_parecidos", {"discos": [D(1, artista="A", titulo="Midnight Train"), D(2, artista="A", titulo="Midnight Trains")]}, "ok", 1, "1 pares sospechosos (aviso a partir de 30)",
         "A: «Midnight Train» ~ «Midnight Trains» (97)")
    vale("duplicados_parecidos", {"discos": [D(1, artista="A", titulo="Midnight Train"), D(2, artista="A", titulo="Midnight Trains")], "umb": {"duplicados_parecidos_min": 97}}, "ok", 0,
         "0 pares sospechosos (aviso a partir de 30)")


def test_resenas_de_los_conocidos_y_de_todos(vale):
    c = lambda n, r, **k: D(n, notas_agregadas={"MC": 80}, resenas=RES * r, **k)
    discos = [c(1, 3), c(2, 2), c(3, 4), D(4), c(5, 0, **ANTES)]
    vale("resenas_discos_conocidos", {"discos": discos}, "fallo", 66.7, "2 de 3 discos con nota de Metacritic tienen ≥ 3 reseñas (mínimo 90.0 %)", "Artista 2 – Disco 2: 2 reseñas")
    vale("resenas_discos_conocidos", {"discos": discos, "umb": {"resenas_conocidos_min": 2, "resenas_conocidos_min_pct": 100}}, "ok", 100.0, "3 de 3 discos con nota de Metacritic tienen ≥ 2 reseñas (mínimo 100.0 %)")
    radar = {"fuentes": [{"id": "radar_x"}]}
    discos = [D(1, resenas=RES * 3), D(2, resenas=RES), D(3, familias=["rock"], **radar), D(4, familias=["rock"], resenas=RES), D(5, resenas=RES, **ANTES)]
    txt = "3 de 4 discos publicados tienen reseña = 75.0 % (mínimo {} %); tres o más: 25.0 %; por familia: country 100.0 %; rock 50.0 %; 1 discos solo de radar = 25.0 % (máximo {} %)"
    vale("resenas_cobertura", {"discos": discos}, "ok", 75.0, txt.format("50.0", "40.0"))
    vale("resenas_cobertura", {"discos": discos, "umb": {"solo_radar_max_pct": 25, "resenas_min_pct": 75, "resenas_familia_min_pct": 50}}, "ok", 75.0, txt.format("75.0", "25.0"))
    vale("resenas_cobertura", {"discos": discos, "umb": {"resenas_familia_min_pct": 51}}, "fallo", 75.0, txt.format("50.0", "40.0"), "familia rock: 50.0 % (mínimo 51.0 %)")
    for umb, a, b in (({"solo_radar_max_pct": 24}, "50.0", "24.0"), ({"resenas_min_pct": 76}, "76.0", "40.0")):
        vale("resenas_cobertura", {"discos": discos, "umb": umb}, "fallo", 75.0, txt.format(a, b))


def test_frases_canciones_y_oyentes(vale):
    frases = lambda *x: {"fichas": {"d": {"resenas": [{"medio": "M", "frase": f} for f in x]}, "vacia": {}}}
    vale("reseñas_con_frase", frases("Bien", "’s debut" + "x" * 90, None), "aviso", 66.7, "2 de 3 reseñas con frase; 1 empiezan a medias", "M: ’s debut" + "x" * 52)
    vale("reseñas_con_frase", {**frases("Bien", "mal"), "umb": {"frase_a_medias_max_pct": 50, "frase_min_pct": 100}}, "ok", 100.0, "2 de 2 reseñas con frase; 1 empiezan a medias", "M: mal")
    vale("reseñas_con_frase", frases("Bien", "", ""), "fallo", 33.3, "1 de 3 reseñas con frase; 0 empiezan a medias")
    vale("canciones", {"fichas": {"a": {"canciones": [1]}, "b": {}, "c": {"canciones": [1]}}}, "ok", 66.7, "2 de 3 fichas con lista de canciones")
    vale("canciones", {"fichas": {}}, "sin_datos", None, "")
    discos, pop = [D(i) for i in range(19)] + [D(77, mbid=None)], {"data/popularidad.json": {"r3": {}, "rX": {}}}
    texto = "% de discos (con identificador) con oyentes en ListenBrainz (mínimo {} %)"
    vale("popularidad_discos", {"discos": discos, **pop}, "ok", 5.3, texto.format(5))
    vale("popularidad_discos", {"discos": discos, **pop, "config": {"validacion": {"popularidad_min_pct": 5.5}}}, "fallo", 5.3, texto.format(5.5))
    vale("popularidad_discos", {"discos": [D(mbid=None)], **pop}, "fallo", 0, texto.format(5))


def test_sin_consultar_los_oyentes_lo_dice(vale):
    vale("popularidad_discos", {}, "sin_datos", None, "aún no se ha consultado ListenBrainz")


def test_ningun_mes_se_queda_sin_resenas(vale, pasar):
    mes = lambda m, con, de=15, **k: [D(i, fecha=f"2025-{m:02}-01", resenas=RES if i < con else [], **k) for i in range(de)]
    base = mes(1, 15) + mes(2, 12) + mes(3, 4)                                         # 100, 80 y 26,7 %: la media es 69 y la mitad, 34
    texto = "% de discos con reseña por familia y mes; ningún mes por debajo del {} de su media"
    tabla = {"country": {"2025-01": 100.0, "2025-02": 80.0, "2025-03": 26.7}}
    vale("resenas_por_mes", {"discos": base + mes(4, 0, 14)}, "fallo", tabla, texto.format("50%"), "country 2025-03: 26.7 % (media de la familia 69 %)")          # abril, con 14 discos, no se mide
    vale("resenas_por_mes", {"discos": base, "umb": {"resenas_mes_min_fraccion": 0.38}}, "ok", tabla, texto.format("38%"))
    vale("resenas_por_mes", {"discos": base, "umb": {"resenas_mes_excepciones": ["country 2025-03"]}}, "ok", tabla, texto.format("50%"))
    vale("resenas_por_mes", {"discos": base + mes(3, 15, familias=["rock"])}, "fallo", {**tabla, "rock": {"2025-03": 100.0}}, texto.format("50%"), "country 2025-03: 26.7 % (media de la familia 69 %)")
    hoy = dt.date.today()
    este = [D(i, fecha=f"{hoy:%Y-%m}-01", estado="publicado") for i in range(20)]
    assert pasar("resenas_por_mes", {"discos": este, "hoy": hoy, "config": {"ventana": {"anios_completos": [hoy.year]}}})["estado"] == "sin_datos"          # el mes en curso aún no se mide


def test_los_famosos_que_faltan_y_los_apartados_por_una_regla(vale):
    x = lambda a, t, **k: {"artista": a, "titulo": t, "nuestro": True, "fecha": "2026-01-01", **k}
    ref = {"data/referencia_wikipedia.json": {"discos": [
        x("Artista 1", "Disco 1"), x("artista 1", "Disco 1z"), x("Dolly", "Otro", genero="Country"), x("Willie", "Recop"), x("Waylon", "Raro"), x("Q", "EP", ep=True), x("Q", "No", nuestro=False), x("Q", "Luego", fecha="2026-11-23")]},
        "descartados": [{"artista": "Willie", "titulo": "Recop", "motivo": "recopilatorio"}, {"artista": "Waylon", "titulo": "Raro", "motivo": "idioma"}]}
    texto = "{} de {} discos conocidos de nuestros géneros están en la web (mínimo {} %); {} apartados por las reglas (EP, reedición, otro idioma…)"
    dolly, willie, waylon = "Dolly – Otro (Country)", "Willie – Recop (s/g): descartado, recopilatorio", "Waylon – Raro (s/g): descartado, idioma"
    vale("famosos_presentes", ref, "fallo", 40.0, texto.format(2, 5, "95.0", 0), dolly, willie, waylon)
    vale("famosos_presentes", {**ref, "umb": {"famosos_motivos_validos": "^recop", "famosos_min_pct": 50}}, "ok", 50.0, texto.format(2, 4, "50.0", 1), dolly, waylon, "(regla) " + willie)
    solo = {"data/referencia_wikipedia.json": {"discos": [x("Willie", "Recop")]}, "descartados": ref["descartados"], "umb": {"famosos_motivos_validos": "recop"}}
    vale("famosos_presentes", solo, "fallo", None, texto.format(0, 0, "95.0", 1), "(regla) " + willie)
    vale("famosos_presentes", {"data/referencia_wikipedia.json": {"discos": [x("Q", "EP", ep=True)]}}, "sin_datos", None, "")


def test_los_que_dijo_que_faltaban(vale):
    csv = "artista,titulo,causa\nArtista 1,Disco 1,\nDolly,Otro, \nWillie,Luego,sale en 2027\n"
    vale("perdidos_reportados", {"data/revision_perdidos.csv": csv}, "fallo", 1, "1 de 3 en la web; 1 con causa apuntada", "Dolly – Otro:  ", "Willie – Luego: sale en 2027")
    vale("perdidos_reportados", {"data/revision_perdidos.csv": csv.replace("Dolly,Otro, \n", "")}, "aviso", 1, "1 de 2 en la web; 1 con causa apuntada", "Willie – Luego: sale en 2027")


def test_cobertura_del_universo_con_descartados(vale, pasar):
    u = lambda *n: {"data/universo_mb.json": {"discos": [{"artista": f"Artista {i}", "titulo": f"Disco {i}", "etiquetas": ["honky tonk", "x"]} for i in n]}, "descartados": [{"artista": "Artista 2", "titulo": "Disco 2"}]}
    texto = "3 álbumes de MusicBrainz con 2 o más etiquetas y alguna de las nuestras: 1 en la web (33.3 %), 1 descartados con motivo; mínimo {} % (web + descartados)"
    vale("cobertura_universo", u(1, 2, 3), "ok", 66.7, texto.format("40.0"))
    vale("cobertura_universo", {**u(1, 2, 3), "umb": {"universo_min_pct": 66.8}}, "fallo", 66.7, texto.format("66.8"))
    vale("cobertura_universo", {"data/universo_mb.json": {"discos": [{"artista": "A", "titulo": "T"}]}}, "sin_datos", None, "")
    vale("cobertura_universo", {"data/universo_mb.json": {}}, "sin_datos", None, "falta data/universo_mb.json")


def test_modelo_ids_y_sellos(vale, pasar):
    r = pasar("modelo_de_datos", {**UNIDO, "discos": [DM(1), DM(2, mbid_artistas=[], sello="Epic", sello_origen="fuente"), DM(3, mbid_artistas=[MB("c"), MB("d")], sello="Anti")], "umb": {"procedencia_pct_min": 0}})
    assert (r["estado"], r["valor"]) == ("ok", 0) and "de 17 guardados (" in r["detalle"], r
    assert "discos sin artista 1, con un artista aún sin ficha 1; se sabe de quién es cada dato: fecha 100.0 %, subgeneros 100.0 %, sello 50.0 %" in r["detalle"]
    # N9.692: un dato que no se sabe de dónde sale para la carga; justo en el mínimo, no
    sellos = lambda minimo: pasar("modelo_de_datos", {**UNIDO, "discos": [DM(1, subgeneros=[], sello="Epic", sello_origen="fuente"), DM(2, subgeneros=[], sello="Anti")], "umb": {"procedencia_pct_min": minimo}})
    assert sellos(50)["estado"] == "ok" and (r := sellos(50.1))["estado"] == "fallo" and r["ejemplos"] == ["sello: solo se sabe de dónde sale en el 50.0 % de los discos (mínimo 50.1 %)"], r
    r = pasar("modelo_de_datos", {**UNIDO, "discos": [DM(7, subgeneros=["honky", "polka"], resenas=[{"fuente": 5, "nombre": "F"}])]})
    assert (r["estado"], r["valor"], r["ejemplos"]) == ("fallo", 2, ["resena · disco/d7/0: fuente: 5 is not of type 'string'", "disco.subgeneros → subgenero «polka»: no existe (en 1)"])
    vale("ids_unicos", {"discos": [D(2), D(1), D(2), D(1), D(1), D(3)]}, "fallo", 2, "identificadores de disco repetidos", "d1 ×3", "d2 ×2")
    vale("sellos_revisados", {"discos": [D(1, sello="Frontiers"), D(2, sello="Frontiers Music")], "data/sellos.yaml": "palabras_flojas: [music]"}, "aviso", 1,
         "grupos de sellos con nombre parecido y sin revisar", "Frontiers | Frontiers Music")


def test_cada_resena_nombra_a_su_disco(vale):
    url = lambda web, n: f"https://www.{web}/reviews/long-review-of-artista-{n}"
    r = lambda *u: [{"url": x} for x in u]
    discos = [D(i, titulo="Zeta", resenas=r(url("buena.com", i), "https://mala.com/algo-sin-nombres/" + "abc" * (i + 1), "https://otra.com/123/ab")) for i in range(5)]
    vale("resenas_enlazan_a_su_disco", {"discos": discos}, "ok", 100.0, "5 de 5 direcciones de reseña nombran a su disco (1 webs)")
    ajena = "https://buena.com/reviews/otra-cosa-distinta"
    vale("resenas_enlazan_a_su_disco", {"discos": discos + [D(9, resenas=r(ajena))]}, "fallo", 83.33, "5 de 6 direcciones de reseña nombran a su disco (1 webs)", f"Artista 9 – Disco 9: {ajena}")
    vale("resenas_enlazan_a_su_disco", {"discos": discos + [D(9, resenas=r(ajena))], "umb": {"resenas_de_su_disco_min_pct": 83}}, "ok", 83.33, "5 de 6 direcciones de reseña nombran a su disco (1 webs)",
         f"Artista 9 – Disco 9: {ajena}")
    vale("resenas_enlazan_a_su_disco", {"discos": discos[:4]}, "sin_datos", None, "")                                    # con cuatro direcciones no se sabe si esa web pone los nombres


def test_una_resena_vale_si_nombra_al_artista_o_al_titulo_pero_no_por_una_palabra_vacia(vale):
    """La dirección con guiones o «+» dentro del nombre también vale; que solo coincida «the», no. Las webs que casi nunca ponen el nombre no se miran."""
    d = lambda i, titulo, u: D(i, artista="Qqq", titulo=titulo, resenas=[{"url": f"https://www.buena.com/{u}"}])
    bien = [d(i, "Midnight Trains", f"midnight-trains-is-here{i}") for i in range(7)]
    mal = [d(10 + i, "The Of And An In To For De La El", f"new-music-friday/the-of-and-an-in-to-for-de-la-el-{i}") for i in range(3)]
    ejemplos = [f"Qqq – {x['titulo']}: {x['resenas'][0]['url']}" for x in mal]
    vale("resenas_enlazan_a_su_disco", {"discos": bien + mal, "umb": {"resenas_de_su_disco_min_pct": 70}}, "ok", 70.0, "7 de 10 direcciones de reseña nombran a su disco (1 webs)", *ejemplos)          # justo el 70 %
    vale("resenas_enlazan_a_su_disco", {"discos": bien + mal + [D(99, artista="Qqq", titulo="Zeta", resenas=[{"url": "https://buena.com/otra-cosa-nueva"}])]}, "sin_datos", None, "")          # 7 de 11: esa web no los pone
    dos = [d(i, "Midnight Trains", f"midnighttrains/abc/def/{i}") for i in range(5)]
    vale("resenas_enlazan_a_su_disco", {"discos": [D(50, resenas=[{"url": None}, {"url": "https://buena.com/corta"}, {"url": "https://buena.com/midnight-trains-xyz"}])] + dos}, "fallo", 83.33,
         "5 de 6 direcciones de reseña nombran a su disco (1 webs)", "Artista 50 – Disco 50: https://buena.com/midnight-trains-xyz")          # las que no dicen nada se saltan, no cortan la cuenta


def test_los_limites_de_cada_umbral(vale, pasar):
    rad = {"fuentes": [{"id": "radar_x"}, {}]}                                  # una fuente sin identificar no convierte el disco en «solo de radar»
    assert "0 discos solo de radar" in pasar("resenas_cobertura", {"discos": [D(1, **rad)]})["detalle"]
    assert pasar("resenas_cobertura", {"discos": [D(1, resenas=RES), D(2, familias=["rock"])], "umb": {"resenas_min_pct": 50}})["estado"] == "ok"          # sin mínimo por familia, un 0 % en una no falla
    assert pasar("canciones", {"fichas": {"a": {"canciones": [1]}}, "umb": {"canciones_min_pct": 101}})["estado"] == "fallo"
    assert pasar("reseñas_con_frase", {"fichas": {"a": {"resenas": [{"frase": "Bien"}]}}, "umb": {"frase_min_pct": 101}})["estado"] == "fallo"
    assert pasar("popularidad_discos", {"discos": varios(20), "data/popularidad.json": {"r1": 1}})["estado"] == "ok"                                       # justo el 5 %
    assert pasar("cobertura_portadas", {"discos": [D(1, portada="p"), D(2), D(3)]})["valor"] == 33.3
    vale("duplicados", {"discos": [D(1, mbid="z"), D(2, mbid="z"), D(3, artista="A", titulo="Long Gone"), D(4, artista="A", titulo="LongGone")]}, "fallo", 2,
         "mismo artista y título, o mismo disco de MusicBrainz", "A – LongGone (2026-03-10 y 2026-03-10)", "MusicBrainz z repetido 2 veces")
    hoy = {"artista": "Dolly", "titulo": "Hoy", "nuestro": True, "fecha": HOY.isoformat()}
    assert pasar("famosos_presentes", {"data/referencia_wikipedia.json": {"discos": [hoy]}, "discos": varios(1)})["ejemplos"] == ["Dolly – Hoy (s/g)"]


def test_lo_apagado_sin_apuntar_o_sin_revisar_a_tiempo_falla(monkeypatch):
    """N9.660: Discogs se apagó con un solo 403 y nadie volvió a mirarlo hasta que lo preguntó el usuario."""
    import datetime as dt
    from scraper.validar import procesos
    hoy, a = dt.date.today(), {"fuente": "x", "fecha": dt.date(2026, 12, 1), "respuesta": "HTTP 403", "causa": "sin saber"}
    datos = {"data/fuentes.yaml": {"fuentes": [{"id": "x", "activa": False}, {"id": "y"}]}, "data/apagado.yaml": {"apagado": [{**a, "revisar": hoy}]}}
    monkeypatch.setattr(procesos, "_yaml", lambda r: datos[r])
    assert procesos.apagados_revisados(None)["estado"] == "ok"
    datos["data/apagado.yaml"]["apagado"] = [{**a, "revisar": hoy - dt.timedelta(days=1)}]
    assert "HTTP 403" in procesos.apagados_revisados(None)["ejemplos"][0]                  # se pasó la fecha
    datos["data/apagado.yaml"]["apagado"] = [{k: v for k, v in a.items() if k != "causa"} | {"revisar": hoy}]
    assert procesos.apagados_revisados(None)["estado"] == "fallo"                           # sin causa
    datos["data/apagado.yaml"]["apagado"] = []
    assert procesos.apagados_revisados(None)["valor"] == 1                                  # sin apuntar


def test_de_las_listas_solo_faltan_los_apartados_por_una_regla(pasar):
    x = lambda a, t: {"artista": a, "titulo": t}
    datos = {"umb": DE_LISTAS, "discos": varios(2), "descartados": [{**x("Dolly", "Cuatro"), "motivo": "EP según MusicBrainz"}, {**x("Cash", "Pop"), "motivo": "otro género"}],
             "data/listas_anuales.json": {"2024": {"z": x("Viejo", "Disco")}, "2025": {"a": x("Artista 1 Band", "Disco 1"), "b": x("Dolly", "Cuatro"), "c": x("Cash", "Pop"), "d": x("Nadie", "Nada")}}}
    r = pasar("discos_de_las_listas", datos)
    assert r["estado"] == "fallo" and r["ejemplos"] == ["2025 · Cash – Pop: otro género", "2025 · Nadie – Nada: sin rastro"] and "de 4 discos" in r["detalle"]


def test_los_generos_frente_a_wikipedia_se_cuentan_tambien_por_familias():
    """N9.676: justo las mismas familias, alguna de más, alguna de menos u otra: cada disco, en un solo montón."""
    from scraper.clasificar import Taxonomia
    from scraper.config import cargar_yaml
    from scraper.validar.clasificacion import frente_a_wikipedia
    tax = Taxonomia(cargar_yaml("data/taxonomia.yaml"))
    casos = [("Uno", "honky tonk", ["honky tonk"]), ("Dos", "honky tonk", ["honky tonk", "death metal"]), ("Tres", "honky tonk, death metal", ["honky tonk"]),
             ("Cuatro", "honky tonk", ["death metal"]), ("Cinco", "Pop, R&B", ["death metal"]), ("Seis", "Jazz", ["jazz", "hip hop", "soul", "death metal"])]
    m = frente_a_wikipedia([{"id": t, "artista": "Grupo", "titulo": t, "etiquetas_musicbrainz_bandcamp": e} for t, _, e in casos],
                           [{"artista": "Grupo", "titulo": t, "genero": g} for t, g, _ in casos], tax)
    assert [m[k] for k in ("discos", "justas", "de_mas", "de_menos", "otra_familia", "de_fuera", "inventado")] == [6, 2, 1, 1, 1, 2, 1]
