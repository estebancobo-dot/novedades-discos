"""N9.317: estimador de tiempo medido por fase (ritmo reciente), comparación con lo real, prueba de humo con el mismo SHA y resumen de la Action."""

from scraper import estado


def _muestras_c_log():
    """Ritmo real de c.log (artistas): al principio 59 min por 1.000, después 9 min por 1.000. Una muestra cada minuto."""
    t, h, m = 0.0, 0, []
    while h < 3000:                      # lento: 59 min por 1.000
        t += 60
        h += 1000 / 59
        m.append([t, round(h)])
    while h < 5000:                      # rápido: 9 min por 1.000
        t += 60
        h += 1000 / 9
        m.append([t, round(h)])
    return m


def test_resumen_por_fase_para_la_action():
    md = estado.resumen_fases_md({"fases": {"artistas": {"estado": "hecha", "segundos": 600, "estimado_seg": 500, "desviacion_pct": 20.0,
                                                          "unidades": {"hechas": 5000, "total": 5000, "muestras": [[0, 0], [540, 1000]]}}}})
    assert "| artistas | hecha | 600 | 5000/5000 | 9.0 | 500 | +20 % |" in md
