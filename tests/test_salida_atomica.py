"""informe/auditoria/referencias: escritura atómica y protección «cero datos»."""
import pytest

from scraper import informe


def test_cero_datos():
    with pytest.raises(SystemExit):
        informe.exigir_discos([], "informe")
    informe.exigir_discos([{"id": 1}], "informe")


def test_escritura_atomica(tmp_path):
    d = tmp_path / "i.md"
    d.write_text("viejo")
    informe.escribir_atomico(str(d), "nuevo")
    assert d.read_text() == "nuevo" and not list(tmp_path.glob("*.tmp"))
    with pytest.raises(TypeError):
        informe.escribir_atomico(str(d), 5)          # falla a mitad: el anterior queda intacto
    assert d.read_text() == "nuevo" and not list(tmp_path.glob("*.tmp"))
