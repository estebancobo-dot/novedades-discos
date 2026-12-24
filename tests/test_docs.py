"""Regla 12 de CLAUDE.md: los documentos escritos a mano son pocos, cortos y se listan en docs/README.md."""
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
A_MANO = {"README.md", "progreso.md", "requisitos.md", "arquitectura.md", "web.md", "fuentes-y-generos.md"}
GENERADOS = {"tareas.md", "estado.md", "validacion.md", "informe.md", "auditoria-mensajes.md"}


def test_no_hay_documentos_sueltos_nuevos():
    extra = {p.name for p in DOCS.glob("*.md")} - A_MANO - GENERADOS
    assert not extra, f"documento nuevo en docs/: {sorted(extra)}. Añade una sección a uno de los que hay (docs/README.md)"


def test_el_indice_los_lista_todos():
    indice = (DOCS / "README.md").read_text(encoding="utf-8")
    for n in A_MANO - {"README.md"}:
        assert n in indice, n


def test_los_documentos_a_mano_se_pueden_leer_enteros():
    """N9.495: eran 1,35 MB en 7 ficheros y nadie los leía. Si uno crece, se corrige lo que dice en vez de añadir otra sección."""
    peso = {n: (DOCS / n).stat().st_size for n in A_MANO}
    assert sum(peso.values()) < 150_000 and max(peso.values()) < 60_000, peso


def test_informe_sin_textos_obsoletos():
    """D.1.4: el informe no lleva la «primera carga» ni la ventana fija de 5 meses: salen de los datos y de config.yaml."""
    fuente = open("scraper/informe.py", encoding="utf-8").read()
    assert "primera carga" not in fuente and "(5 meses atrás)" not in fuente


def test_los_enlaces_de_la_web_a_documentos_del_repositorio_existen():
    """N9.519: el enlace «Fuentes» del pie apuntaba a docs/fuentes.md, que ya no existía (404 en la web publicada)."""
    import re
    enlaces = re.findall(r"novedades-discos/blob/(\w+)/([^\"#]+)", (DOCS.parent / "site/index.html").read_text(encoding="utf-8"))
    assert enlaces
    malos = [ruta for rama, ruta in enlaces if not ((DOCS.parent / ruta).exists() or (rama == "datos" and Path(ruta).name in GENERADOS))]
    assert not malos, malos


def test_las_respuestas_dadas_al_usuario_siguen_en_los_documentos():
    """24-dic: al resumir un documento se borró la respuesta a M7 y solo se vio en la validación de una carga, horas después."""
    import yaml
    leer = lambda p: (DOCS.parent / p).read_text(encoding="utf-8")
    for clave, r in yaml.safe_load(leer("data/respuestas.yaml"))["respuestas"].items():
        texto = " ".join(leer(d) for d in r["docs"]).lower()
        assert not [x for x in r["contiene"] if x.lower() not in texto], clave


def test_cada_fuente_candidata_activada_se_usa_de_verdad():
    import yaml
    leer = lambda p: yaml.safe_load((DOCS.parent / p).read_text(encoding="utf-8"))
    bi = leer("data/config.yaml")["busqueda_inversa"]
    usadas = {f["id"] for f in leer("data/fuentes.yaml")["fuentes"] + bi["solo_titulares"] + bi["por_mapa"]}
    assert not [x["nombre"] for x in leer("data/fuentes_candidatas.yaml")["candidatas"] if x["resultado"] == "activada" and x.get("id") not in usadas]
