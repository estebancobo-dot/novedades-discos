"""N9.43: cada cambio de la lista de verificación tiene su marca en los archivos de la web (rama) y su tarea existe."""
from scraper import tareas, verificacion


def test_las_marcas_estan_en_la_rama():
    res = verificacion.comprobar(local=True)
    assert len(res) >= 15
    assert [c["tarea"] for c in res if not c["ok"]] == []


def test_las_tareas_existen():
    ids = {x["id"] for x in tareas.cargar()[0]}
    assert [c["tarea"] for c in verificacion.cargar() if c["tarea"] not in ids] == []
