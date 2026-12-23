"""N9.486/N9.495: el repaso fichero a fichero (data/revision_ficheros.yaml) cubre todo el código, la configuración, los workflows y los documentos."""
import re
import subprocess
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
VEREDICTOS = {"se_queda", "simplificar", "sustituir", "archivar"}


def _apuntados():
    bloques = yaml.safe_load((RAIZ / "data/revision_ficheros.yaml").read_text(encoding="utf-8"))["bloques"]
    return [(f, x) for fs in bloques.values() for f, x in fs.items()]


def test_cada_fichero_esta_una_vez_en_un_bloque():
    apuntados = [f for f, _ in _apuntados()]
    assert len(apuntados) == len(set(apuntados))
    en_git = subprocess.run(["git", "ls-files", "scraper", "site/js", "site/index.html", "site/sw.js", "site/styles.css", ".github", "scripts", "data/*.yaml",
                             "docs/*.md", "CLAUDE.md"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.split("\n")
    faltan = [f for f in en_git if re.search(r"\.(py|js|css|html|ya?ml|sh|md)$", f) and f != "scraper/__init__.py" and f not in apuntados]
    assert not faltan, f"ficheros sin apuntar en data/revision_ficheros.yaml: {faltan}"
    sobran = [f for f in apuntados if not (RAIZ / f).exists()]
    assert not sobran, f"ya no existen: {sobran}"


def test_un_fichero_con_veredicto_se_ha_leido():
    for f, x in _apuntados():
        v = x.get("veredicto")
        assert v is None or (v in VEREDICTOS and x.get("leido") and x.get("alternativa")), f"{f}: veredicto sin leer, sin alternativa mirada o desconocido"


def test_lo_que_hay_que_cambiar_tiene_una_tarea_abierta():
    """N9.559 (22-dic): 27 ficheros marcados para cambiar o quitar se quedaron sin tarea al cerrar o unir las suyas. Al hacerla, el fichero se borra de aquí o pasa a se_queda."""
    from scraper.tareas import abiertas, cargar      # 23-dic (mensaje 526): contaba también las cerradas y no podía fallar
    vivas = {t["id"] for t in abiertas(cargar())}
    sin = [f for f, x in _apuntados() if x.get("veredicto") not in (None, "se_queda") and not vivas & set(x.get("tareas") or [])]
    assert not sin, f"marcados para cambiar y sin tarea abierta: {sin}"
