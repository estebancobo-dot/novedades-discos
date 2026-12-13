"""N1.9 (7-dic): el código (main y la rama de trabajo) no guarda datos generados; esos viven en la rama `datos`."""
import fnmatch
import os
import subprocess

import pytest

from scraper import ramas

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rama():
    return os.environ.get("GITHUB_REF_NAME") or subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=RAIZ,
                                                                capture_output=True, text=True).stdout.strip()


def test_el_codigo_no_guarda_datos_generados():
    if _rama() == ramas.RAMA_DATOS:
        pytest.skip("en la rama `datos` los datos generados SÍ se guardan")
    pats = ramas.patrones_generados()
    versionados = [f for f in subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True).stdout.split("\n")
                   if f and ramas.es_generado(f, pats)]
    assert not versionados, f"{len(versionados)} ficheros de datos generados en el código (deben ir solo a `datos`): {versionados[:5]}"


def test_el_gitignore_cubre_cada_patron_de_datos_generados():
    """Si se añade un patrón a publicacion.datos_de_la_rama, su carpeta también debe estar ignorada en el código."""
    ejemplos = ["data/discos.json", "data/cache/musicbrainz.json", "data/candidatos/2026-12.json", "data/mapeo_etiquetas.csv", "site/data/discos.json",
                "site/data/fichas/x.json", "site/d/x.html", "site/img/caa/x.jpg", "site/rss/x.xml", "site/cal/x.ics",
                "docs/estado.md", "docs/validacion.md", "docs/informe.md", "docs/auditoria-mensajes.md", "docs/capturas/a.png"]
    for e in ejemplos:
        assert ramas.es_generado(e, ramas.patrones_generados()), f"{e} no está en datos_de_la_rama"
        r = subprocess.run(["git", "check-ignore", "-q", e], cwd=RAIZ)
        assert r.returncode == 0, f"{e} no está en .gitignore"


def test_ni_main_ni_la_rama_de_trabajo_sincronizan_el_gitignore_a_datos():
    assert any(fnmatch.fnmatch(".gitignore", p) for p in ramas.NO_SINCRONIZAR)
