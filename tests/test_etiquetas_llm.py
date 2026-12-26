"""Intercambio de etiquetas con un LLM por archivos: solo se aplican ids existentes y solo a pendientes."""
from scraper.clasificar import Taxonomia
from scraper.etiquetas_llm import aplicar, exportar

TAX = Taxonomia({"familias": {"country": {"grupos": {"g": {"americana": {}, "alt-country": {}}}}}})


def mapeo():
    return {"nordicana": {"etiqueta": "Nordicana", "subgenero": "pendiente", "veces": "3"},
            "london": {"etiqueta": "London", "subgenero": "pendiente", "veces": "9"},
            "x": {"etiqueta": "x", "subgenero": "pendiente", "veces": ""},
            "roots": {"etiqueta": "roots", "subgenero": "americana", "veces": "1"}}


def test_exportar_ordena_por_frecuencia_y_solo_pendientes():
    lista = exportar(mapeo())
    assert [e["etiqueta"] for e in lista] == ["London", "Nordicana", "x"]


def test_aplicar_valida_ids_y_no_toca_lo_decidido():
    m = mapeo()
    n, rech = aplicar(m, {"Nordicana": ["americana", ""], "London": "ninguno", "x": ["inventado", ""],
                          "roots": ["alt-country", ""], "no-existe": ["americana", ""], "raro": 5}, TAX)
    assert n == 2 and set(rech) == {"x", "raro"}
    assert m["nordicana"]["subgenero"] == "americana" and m["nordicana"]["origen"] == "llm"
    assert m["london"]["subgenero"] == "ninguno"
    assert m["x"]["subgenero"] == "pendiente"           # id inventado: sigue pendiente
    assert m["roots"]["subgenero"] == "americana"       # ya decidido: no se cambia


def test_aplicar_varios_ids_y_maximo_tres():
    m = mapeo()
    aplicar(m, {"Nordicana": ["americana|alt-country|americana", "mezcla"]}, TAX)
    assert m["nordicana"]["subgenero"] == "americana|alt-country" and m["nordicana"]["nota"] == "mezcla"


def test_main_sin_orden_valida_muestra_ayuda(monkeypatch, tmp_path, capsys):
    from scraper import etiquetas_llm as e
    monkeypatch.setattr(e, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    assert e.main([]) == 2
    assert e.main(["otra"]) == 2


def test_main_aplicar_sin_respuestas_o_con_formato_malo(monkeypatch, tmp_path, capsys):
    from scraper import etiquetas_llm as e
    monkeypatch.setattr(e, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    assert e.main(["aplicar", "no_existe.json"]) == 0
    assert "nada que aplicar" in capsys.readouterr().out
    (tmp_path / "mala.json").write_text("{no es json", encoding="utf-8")
    assert e.main(["aplicar", "mala.json"]) == 1
    assert "formato inválido" in capsys.readouterr().out


def test_las_respuestas_que_no_valen_se_quedan_para_corregirlas(monkeypatch, tmp_path, capsys):
    """Se borraba el fichero entero aunque no se hubiera podido aplicar ninguna."""
    import json
    from scraper import etiquetas_llm as e
    monkeypatch.setattr(e, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    guardado = []
    monkeypatch.setattr(e, "cargar_mapeo", lambda p: mapeo())
    monkeypatch.setattr(e, "guardar_mapeo", lambda p, m: guardado.append(m))
    monkeypatch.setattr(e, "cargar_yaml", lambda r: {"familias": {"country": {"grupos": {"g": {"americana": {}}}}}})
    r, pend = tmp_path / "r.json", tmp_path / "data_etiquetas_pendientes.json"
    pend.write_text("[]", encoding="utf-8")
    r.write_text(json.dumps({"Nordicana": ["americana", ""], "x": ["inventado", "nota"]}), encoding="utf-8")
    assert e.main(["aplicar", "r.json"]) == 1
    assert json.loads(r.read_text(encoding="utf-8")) == {"x": ["inventado", "nota"]} and pend.exists()
    assert guardado[-1]["nordicana"]["subgenero"] == "americana" and guardado[-1]["x"]["subgenero"] == "pendiente"
    r.write_text('["Nordicana"]', encoding="utf-8")
    assert e.main(["aplicar", "r.json"]) == 1 and r.exists() and len(guardado) == 1
    r.write_text(json.dumps({"x": ["americana", ""]}), encoding="utf-8")
    assert e.main(["aplicar", "r.json"]) == 0 and not r.exists() and not pend.exists()


def test_main_exportar_escribe_la_lista_de_pendientes(monkeypatch, tmp_path, capsys):
    from scraper import etiquetas_llm as e
    monkeypatch.setattr(e, "ruta", lambda r: str(tmp_path / r.replace("/", "_")))
    assert e.main(["exportar", "--max=5"]) == 0
    assert "etiquetas pendientes" in capsys.readouterr().out
