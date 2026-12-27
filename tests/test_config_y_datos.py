"""Validación de la configuración real (fuentes, taxonomía, mapeo, reglas) y del formato de los datos.
Si alguien añade una fuente o un subgénero mal escrito, falla aquí antes de ejecutar nada."""
import csv
import os
import re

import jsonschema
import yaml

from scraper.clasificar import Taxonomia
from scraper.lectores import expandir
from scraper import lectores

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cargar(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as f:
        return yaml.safe_load(f)


CONFIG = cargar("data/config.yaml")
FUENTES = cargar("data/fuentes.yaml")
TAX = cargar("data/taxonomia.yaml")
LECTORES = {"texto", "rss", "wp_rest", "shopify", "sonda", "radar_musicbrainz", "radar_deezer", "radar_listenbrainz", "titulares"}
ROLES = {"listado", "resena", "noticia", "sello", "lista_anual", "sonda"}


def test_reglas_de_config_compilan():
    for k in ("reedicion", "ep", "ep_en_descripcion", "titulo_homonimo", "pistas_en_texto", "descripcion_ajena"):
        re.compile(CONFIG["reglas"][k])
    assert CONFIG["peticiones"]["intervalos"]["musicbrainz.org"] >= 1.0      # límite de MusicBrainz: 1/s
    assert CONFIG["peticiones"]["intervalos"]["bandcamp.com"] >= 4.0         # pedido por el usuario: 1 cada 4 s
    assert CONFIG["peticiones"]["respetar_robots_txt"] is True


def test_fuentes_bien_definidas():
    familias = set(TAX["familias"]) | {"todas", "ninguna"}
    lectores.MACROS.clear()
    lectores.MACROS.update({k: str(v) for k, v in FUENTES["macros"].items()})
    ids = [f["id"] for f in FUENTES["fuentes"]]
    assert len(ids) == len(set(ids)), "ids de fuente repetidos"
    for f in FUENTES["fuentes"]:
        assert {"id", "nombre", "lector", "familia"} <= set(f), f["id"]
        assert f["lector"] in LECTORES, f["id"]
        assert f["familia"] in familias, f"{f['id']}: familia {f['familia']}"
        assert f.get("rol", "listado") in ROLES, f["id"]
        for p in f.get("patrones") or []:
            rx = re.compile(expandir(p))
            assert not re.search(r"\{\{\w+\}\}", expandir(p)), f"{f['id']}: macro sin definir"
            assert rx.groupindex, f"{f['id']}: patrón sin grupos con nombre"
        for k in ("filtro", "excluir", "nota", "cabecera_fecha"):
            if f.get(k):
                re.compile(expandir(f[k]))
        for rx in (f.get("campos_contenido") or {}).values():
            re.compile(rx)
        if f.get("activa", True) and f["lector"] in ("texto", "rss"):
            assert f.get("urls") or f.get("paginacion"), f"{f['id']}: sin direcciones"


def test_taxonomia_coherente():
    tax = Taxonomia(TAX)
    ids = [sid for fd in TAX["familias"].values() for subs in fd["grupos"].values() for sid in subs]
    assert len(ids) == len(set(ids)), "subgénero repetido en dos familias"
    # ninguna genérica debería ser a la vez alias (el alias gana y la genérica no serviría)
    assert not (set(tax.genericas) & set(tax.alias))


def test_mapeo_de_etiquetas_valido():
    tax = Taxonomia(TAX)
    with open(os.path.join(RAIZ, "data/mapeo_etiquetas.csv"), encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    assert filas
    for r in filas:
        for s in r["subgenero"].split("|"):
            assert s in tax.sub or s in ("ninguno", "pendiente"), f"{r['etiqueta']}: {s}"


DISCO_ESQUEMA = {
    "type": "object",
    "required": ["id", "artista", "titulo", "fecha", "familias", "subgeneros", "fuentes"],
    "properties": {
        "id": {"type": "string", "minLength": 3},
        "artista": {"type": "string", "minLength": 1},
        "titulo": {"type": "string", "minLength": 1},
        "fecha": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
        "familias": {"type": "array", "items": {"type": "string"}},
        "subgeneros": {"type": "array", "items": {"type": "string"}},
        "fuentes": {"type": "array", "minItems": 1},
    },
}


def test_formato_de_los_discos_de_verdad(discos_reales):
    tax = Taxonomia(TAX)
    ids = set()
    validador = jsonschema.validators.validator_for(DISCO_ESQUEMA)(DISCO_ESQUEMA)   # N9.70: compilado una vez (validate() lo revisaba por disco: 60 s)
    for x in discos_reales:
        validador.validate(x)
        # sin género solo está lo que sale en una lista de lo mejor (N9.665) o lo que es de otra música, con su motivo y lo que dice cada fuente (N9.676)
        de_otro = x.get("motivo_sin_subgenero") == "de_otro_genero" and not x["subgeneros"] and any(e.get("via") == "ajeno" for e in x.get("evidencia") or [])
        assert x["familias"] or x.get("listas") or any(f.get("rol") == "lista_anual" for f in x["fuentes"]) or de_otro, f"sin género y sin motivo: {x['id']}"
        assert x["id"] not in ids, f"id repetido: {x['id']}"
        ids.add(x["id"])
        assert all(s in tax.sub for s in x["subgeneros"]), x["id"]
        assert all(fam in TAX["familias"] for fam in x["familias"]), x["id"]


def test_reedicion_en_descripciones_largas_no_confunde_formatos_ni_aniversarios():
    import re
    reglas = cargar("data/config.yaml")["reglas"]
    rx = re.compile(reglas["reedicion_en_descripcion"])
    for nuevo in ["Vinyl; Purple Marble Vinyl; Box Set, containing CD, splatter vinyl and cassette",
                  "his 21st studio album, marking his 50th anniversary as a recording artist; 13 tracks"]:
        assert not rx.search(nuevo), nuevo
    for viejo in ["Retroactive Records vinyl reissue", "35th Anniversary Remix & Remaster",
                  "a newly curated archival release celebrating the 30th anniversary of Lost Dogs",
                  "releases a deluxe version of his well-received album", "Ulterium Records 2LP re-release"]:
        assert rx.search(viejo), viejo


def test_titulares_de_noticia_no_son_discos():
    import re
    from scraper.config import cargar_config
    rx = re.compile(cargar_config()["reglas"]["no_es_disco"])
    for t in ("Mine to Love – A Premiere from Ever More Nest", "RÓIS signs to Domino – MO LÉAN to be given a global release",
              "Ed Askew – Tough Guys” / “Boy with a Hat” Exhibition Announced", "Darlin’ Brando Song Premiere – How It Is",
              "A Monday Morning Brew Special (#174) – Celebrating “Down Home Music", "Bonus Monday Video – David Garza", "Will Wilde – Portsmouth Gig",
              "Iron Maiden – Somewhere in Time: The Graphic Album", "Iron Maiden – The Number of the Beast: Eddie Toy", "Brian Eno – Bloom: Living World - Single",
              "Black Stone Cherry – RSD 2025 release, the band really like it",
              "Violeta García releases IN / OUT – recorded in a cave in Geneva", "Re-release Review: Cowboy Junkies – Whites Off Earth Now!!"):
        assert rx.search(t), t
    for t in ("Filth – Death Exhibition", "Mega Colossus – Watch Out!", "Varg – Live at Wolfszeit Festival 2024",
              "Iommi – From the Dark", "U2 – Carnaval de Luz", "Oasis – Unreleased Great Gig and Recording",
              "Bombay Bicycle Club – Toy", "Neal Casal – Book of Stories", "Nina Simone – A Single Woman"):
        assert not rx.search(t), t


def test_artista_generico_no_es_un_artista():
    """Heavy Harmonies pone los recopilatorios de varios bajo el "artista" Compilations (29-nov)."""
    import re
    from scraper.config import cargar_config
    rx = re.compile(cargar_config()["reglas"]["artista_generico"])
    for a in ("Compilations", "Various Artists", "VA", "V/A", "Soundtrack", " various "):
        assert rx.match(a), a
    for a in ("The Compilations Band", "Vaughan", "Ava", "Various Cruelties", "Ostrich"):
        assert not rx.match(a), a


def test_direcciones_por_anio_desde_la_ventana():
    import datetime as dt
    from scraper.lectores import _urls
    cfg = {"_anio_ventana": 2025, "paginacion": {"anios": {
        "plantillas": ["https://x/List_of_{anio}_albums_(Jan)", "https://x/List_of_{anio}_albums_(Jul)"],
        "desde": "ventana", "hasta": "siguiente"}}}
    u = _urls(cfg, dt.date(2026, 11, 29))
    assert u[0] == "https://x/List_of_2025_albums_(Jan)" and u[-1] == "https://x/List_of_2027_albums_(Jul)" and len(u) == 6


def test_cargar_2025_es_cambiar_un_numero():
    from scraper.config import cargar_config, cargar_fuentes
    config = cargar_config()
    config["ventana"] = {**config["ventana"], "anios_completos": [2025, 2026]}
    wiki = next(f for f in cargar_fuentes(config) if f["id"] == "wikipedia")
    assert wiki["_anio_ventana"] == 2025


def test_titular_leido_como_artista_se_corrige_con_las_etiquetas():
    """'REVIEW: Jack Barksdale Finds His Place on “Battleground”' → el artista es la etiqueta 'Jack Barksdale';
    un nombre de grupo que empieza por una etiqueta ('Buck Owens and the Buckaroos') no se toca."""
    from scraper.recoger import artista_desde_etiquetas
    from scraper.config import cargar_config
    rx = re.compile(cargar_config()["reglas"]["artista_resto_titular"])
    assert artista_desde_etiquetas("Jack Barksdale Finds His Place on", ["Reviews", "Jack Barksdale"], rx) == "Jack Barksdale"
    assert artista_desde_etiquetas("Michael Hurley’s 1964", ["News", "Michael Hurley"], rx) == "Michael Hurley"
    assert artista_desde_etiquetas("Charley Crockett Surprise", ["Charley Crockett"], rx) == "Charley Crockett"
    assert artista_desde_etiquetas("Lance Roark Proves He Is Here To Stay With Killer", ["country music", "lance roark"], rx) == "Lance Roark"
    assert artista_desde_etiquetas("Clay Street Unit’s Eclectic Sound Shines On Heavily Anticipated", ["clay street unit"], rx) == "Clay Street Unit"
    for a, e in [("Corey Ledet Zydeco & Black Magic", "corey ledet"), ("Billy Price featuring The Billy Price Band", "billy price"),
                 ("Buck Owens and the Buckaroos", "Buck Owens"), ("Brad Wolfe & the Moon", "Brad Wolfe"),
                 ("Ned Hill Band", "Ned Hill"), ("Ritchie Blackmore’s RAINBOW", "Ritchie Blackmore"),
                 ("Bruce Springsteen", "Bruce")]:
        assert artista_desde_etiquetas(a, [e], rx) == a


def test_lecturas_parciales_conservan_los_descartes_anteriores():
    """La recogida semanal (solo relee las últimas semanas) y --solo no borran por qué se descartó un disco."""
    from scraper.recoger import fusionar_descartados
    previos = [
        {"artista": "Friko", "titulo": "Something Worth Waiting For", "motivo": "x", "fuentes": ["wikipedia"], "fecha": "2026-03-01"},
        {"artista": "Viejo", "titulo": "Fuera de ventana", "motivo": "x", "fuentes": ["klof"], "fecha": "2025-01-01"},
        {"artista": "Ya Entró", "titulo": "Disco", "motivo": "x", "fuentes": ["klof"], "fecha": "2026-05-01"},
        {"artista": "Releído", "titulo": "Disco", "motivo": "x", "fuentes": ["radar_deezer"], "fecha": "2026-05-01"},
    ]
    nuevos = [{"artista": "Nuevo", "titulo": "Disco", "motivo": "y", "fuentes": ["radar_deezer"], "fecha": "2026-11-01"}]
    aceptados = [{"artista": "Ya entró", "titulo": "Disco"}]
    res = fusionar_descartados(previos, nuevos, aceptados, {"radar_deezer"})
    assert [x["artista"] for x in res] == ["Friko", "Viejo", "Nuevo"]
    # semanal (sin --solo): lo releído también se conserva si no ha vuelto a salir
    res = fusionar_descartados(previos, nuevos, aceptados, None)
    assert [x["artista"] for x in res] == ["Friko", "Viejo", "Releído", "Nuevo"]


def test_rnb_solo_no_es_de_nuestros_generos():
    """«R&B» es alias de Soul-blues y R&B, pero el R&B actual no es blues (K2): solo no basta; con «Blues» sí."""
    from scraper.clasificar import Taxonomia
    from scraper.config import cargar_config, cargar_yaml
    from scraper.criticas_wikipedia import es_de_nuestras_familias
    from scraper.util import normalizar
    config = cargar_config()
    tax = Taxonomia(cargar_yaml(config["rutas"]["taxonomia"]))
    amb = {normalizar(a) for a in config["reglas"]["alias_ambiguos"]}
    assert not es_de_nuestras_familias("Pop, R&B", tax, amb)
    assert es_de_nuestras_familias("Pop, R&B", tax)                 # sin la regla, sí contaba (13-dic: «R&B» sigue siendo alias de Soul-blues)
    assert es_de_nuestras_familias("Blues rock, R&B", tax, amb)


def test_etiquetas_que_no_son_genero_estan_configuradas():
    from scraper.config import cargar_config
    from scraper.util import normalizar
    nog = {normalizar(x) for x in cargar_config()["reglas"]["etiquetas_no_genero"]}
    assert "female vocals" in nog and "grunge" not in nog and "country" not in nog


def test_yaml_sin_claves_repetidas():
    """Una clave repetida en un YAML se come a la anterior sin avisar (pasó con la fase W12 de requisitos.yaml)."""
    import glob
    import yaml

    class Estricto(yaml.SafeLoader):
        pass

    def mapa(loader, nodo, deep=False):
        vistas = set()
        for k, _ in nodo.value:
            clave = "<<" if k.tag == "tag:yaml.org,2002:merge" else loader.construct_object(k, deep=deep)      # `<<` hereda campos (data/modelo.yaml)
            assert clave not in vistas, f"clave repetida «{clave}» en línea {k.start_mark.line + 1}"
            vistas.add(clave)
        return yaml.SafeLoader.construct_mapping(loader, nodo, deep)

    Estricto.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapa)
    for f in glob.glob("data/*.yaml"):
        try:
            yaml.load(open(f, encoding="utf-8"), Loader=Estricto)
        except AssertionError as e:
            raise AssertionError(f"{f}: {e}")


def test_el_lector_rapido_de_yaml_da_lo_mismo():
    """N9.680: el lector en C de la librería tarda diez veces menos; si un fichero nuestro se leyera distinto, se vería aquí."""
    import glob
    import yaml
    from scraper.config import leer_yaml
    for f in glob.glob("data/*.yaml"):
        texto = open(f, encoding="utf-8").read()
        assert repr(leer_yaml(texto)) == repr(yaml.safe_load(texto)), f
