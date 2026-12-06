"""scraper/tareas.py: detecta tareas mal escritas y escribe docs/tareas.md."""
from scraper import tareas


def test_problemas_detecta_tareas_mal_escritas():
    pasos = {"N1"}
    malas = [{"id": "A", "paso": "N1", "valida": "", "cambios": [], "estado": "rara"},
             {"id": "A", "paso": "N9", "valida": "x", "cambios": ["f"], "estado": "hecha"}]
    p = tareas.problemas(malas, pasos)
    assert any("repetida" in x for x in p) and any("sin forma de comprobarla" in x for x in p)
    assert any("sin ficheros" in x for x in p) and any("no existe" in x for x in p) and any("estado raro" in x for x in p)


def test_escribir_cuenta_y_escribe_el_documento(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr(tareas, "RAIZ", tmp_path)
    monkeypatch.setattr(tareas, "cargar", lambda: ([{"id": "N1.1", "paso": "N1", "que": "q", "cambios": ["f"], "valida": "v", "estado": "hecha"}], {"N1"}))
    assert tareas.escribir() == 1
    assert "| N1.1 | q | f | v | hecha |" in (tmp_path / "docs/tareas.md").read_text(encoding="utf-8")
