"""git_guardar debe añadir con -f: site/img (portadas copiadas) está en .gitignore de main y sin -f los ficheros nuevos
no se guardaban en la rama datos (8-dic-2026: 148 portadas bajadas y perdidas, 404 en la web).
N9.84/A1: pero las cachés de páginas y lecturas (127.000 ficheros) NO van a git; la prueba con un repositorio real está en test_persistencia.py."""
import inspect

from scraper import pipeline


def test_git_guardar_fuerza_la_adicion():
    assert '"-f"' in inspect.getsource(pipeline.git_guardar)
