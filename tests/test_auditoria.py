"""La auditoría de mensajes: cada petición del usuario debe tener evidencia real, y el cruce debe ser coherente."""
from scraper import auditoria


def test_todas_las_peticiones_tienen_evidencia():
    filas, pet = auditoria.auditar()
    assert len(filas) == len(pet["peticiones"])
    sin = [f["id"] for f in filas if f["nivel"] == "sin_prueba"]
    assert not sin, f"peticiones sin ninguna prueba que las compruebe: {sin}"


def test_peticion_de_web_no_se_da_por_buena_solo_con_datos():
    """Las peticiones cuyos requisitos son de la capa web deben tener prueba en navegador (salvo rendimiento medido con Lighthouse)."""
    import yaml
    from scraper.auditoria import RAIZ
    reqs = {r["id"]: r for r in yaml.safe_load((RAIZ / "data/requisitos.yaml").read_text(encoding="utf-8"))["requisitos"]}
    filas, _ = auditoria.auditar()
    flojas = []
    for f in filas:
        for rid in f["requisitos"]:
            r = reqs[rid]
            if r["capa"] == "web" and r.get("comprobaciones") and not any(c.startswith("web:") for c in r.get("comprobaciones", [])) and rid not in ("R39", "F5"):
                flojas.append((f["id"], rid))
    assert not flojas, f"requisitos de web comprobados solo con datos: {flojas}"
