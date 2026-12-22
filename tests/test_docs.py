"""Regla 12 de CLAUDE.md: los documentos escritos a mano son pocos y se listan en docs/README.md."""
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
A_MANO = {"README.md", "relevo.md", "progreso.md", "requisitos.md", "arquitectura.md", "web.md", "fuentes-y-generos.md"}
GENERADOS = {"tareas.md", "mejoras-backlog.md", "verificacion.md", "taxonomia-propuesta.md",
             "estado.md", "validacion.md", "informe.md", "auditoria-mensajes.md"}


def test_no_hay_documentos_sueltos_nuevos():
    extra = {p.name for p in DOCS.glob("*.md")} - A_MANO - GENERADOS
    assert not extra, f"documento nuevo en docs/: {sorted(extra)}. Añade una sección a uno de los 7 (docs/README.md)"


def test_el_indice_los_lista_todos():
    indice = (DOCS / "README.md").read_text(encoding="utf-8")
    for n in A_MANO - {"README.md"}:
        assert n in indice, n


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
