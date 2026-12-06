from scraper import tareas


def test_todas_las_tareas_dicen_como_se_comprueban():
    t, pasos = tareas.cargar()
    assert len(t) >= 50
    assert not tareas.problemas(t, pasos)
