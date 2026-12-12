"""N9.24: la medida de contraste (WCAG 1.4.3 y 1.4.11) y de foco visible (2.4.7, 2.4.11) por pantalla está guardada y sin fallos."""
import yaml
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DATOS = yaml.safe_load((RAIZ / "data" / "contraste_foco.yaml").read_text(encoding="utf-8"))


def test_estan_las_12_pantallas_o_mas_en_los_cuatro_modos():
    assert len(DATOS["pantallas"]) >= 12
    for nombre, modos in DATOS["pantallas"].items():
        assert set(modos) == {"movil-light", "escritorio-light", "movil-dark", "escritorio-dark"}, nombre


def test_ninguna_pantalla_falla_contraste_tamano_ni_foco():
    for nombre, modos in DATOS["pantallas"].items():
        for modo, m in modos.items():
            assert "error" not in m, f"{nombre} {modo}: {m.get('error')}"
            assert m["texto_bajo_4_5_axe"] == 0, f"{nombre} {modo}: contraste de texto"
            assert m["campos_borde_bajo_3"] == 0, f"{nombre} {modo}: borde de campos {m['campos_borde_ejemplos']}"
            assert m["controles_menores_24"] == 0, f"{nombre} {modo}: controles pequeños"
            assert m["letra_menor_13"] == 0, f"{nombre} {modo}: letra pequeña"
            assert not m.get("foco_sin_contorno"), f"{nombre} {modo}: sin contorno {m['foco_sin_contorno']}"
            assert not m.get("foco_tapado"), f"{nombre} {modo}: foco tapado {m['foco_tapado']}"


def test_el_resumen_de_docs_cita_el_json():
    web = (RAIZ / "docs" / "web.md").read_text(encoding="utf-8")
    assert "data/contraste_foco.yaml" in web
