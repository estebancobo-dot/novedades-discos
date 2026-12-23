"""N9.626: scripts/mutacion.py reparte todos los ficheros con pruebas, encuentra las suyas y no cuenta como cazado lo que no se probó."""
import importlib.util
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_e = importlib.util.spec_from_file_location("mutacion", RAIZ / "scripts/mutacion.py")
m = importlib.util.module_from_spec(_e)
_e.loader.exec_module(m)


def test_el_reparto_no_deja_fuera_ningun_fichero_con_pruebas():
    montones = [f for x in m.reparto(5) for f in x.split()]
    assert len(montones) == len(set(montones)) and set(montones) == {f for f in m.ficheros() if m.pruebas_de(f)}
    assert m.reparto(5, ["scraper/web/sellos.py", "scraper/fusion.py"]) == ["scraper/fusion.py", "scraper/web/sellos.py"]
    assert "tests/test_validar.py" in m.pruebas_de("scraper/validar/discos.py")
    assert "tests/test_lecturas_guardadas.py" in m.pruebas_de("scraper/recogida/disco.py")      # entra por scraper.recoger
    assert "tests/test_sellos.py" in m.pruebas_de("scraper/web/sellos.py") and "tests/test_fusion.py" in m.pruebas_de("scraper/fusion.py")


def test_la_tabla_dice_lo_que_no_se_probo():
    t = m.tabla([{"fichero": "a.py", "cazadas": 3, "escapadas": 1, "sin_probar": 0, "funciones": {"f": 1}}, {"fichero": "b.py", "cazadas": 0, "escapadas": 0, "sin_probar": 9, "fallo": "sin tiempo"}])
    assert t.startswith("**75 % de las roturas las caza alguna prueba** (3 de 4; 9 sin probar") and "| b.py | 0 | 0 | — | sin tiempo |" in t and "| a.py | 3 | 1 | 75 | f 1 |" in t
