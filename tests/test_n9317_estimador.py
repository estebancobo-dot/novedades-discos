"""N9.317: estimador de tiempo medido por fase (ritmo reciente), comparación con lo real, prueba de humo con el mismo SHA y resumen de la Action."""
import datetime as dt

from scraper import estado, humo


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


def test_estimacion_de_artistas_con_el_ritmo_reciente_acierta_20_por_ciento():
    m = _muestras_c_log()
    real = (10000 - m[-1][1]) / 1000 * 9 * 60                  # lo que de verdad faltaba: 9 min por cada 1.000
    est = estado.estimar_restante(m, 10000)
    assert est is not None and abs(est - real) / real <= 0.20, (est, real)
    # la media de toda la fase se equivocaba por mucho (por eso no se usa)
    media = (10000 - m[-1][1]) / (m[-1][1] / m[-1][0])
    assert abs(media - real) / real > 0.5


def test_registrar_unidades_y_desviacion():
    f = {}
    for i in range(100):
        estado.registrar_unidades(f, i * 10, 5000, i * 5, maximo=60)
    assert len(f["unidades"]["muestras"]) == 60 and f["unidades"]["total"] == 5000
    assert estado.desviacion_pct(100, 130) == 30.0 and estado.desviacion_pct(None, 5) is None
    hist = [{"fases": {"artistas": {"estado": "hecha", "segundos": 600}}}, {"fases": {"artistas": {"estado": "fallida", "segundos": 5}}}]
    assert estado.estimado_inicial(hist, "artistas") == 600.0


def test_resumen_por_fase_para_la_action():
    md = estado.resumen_fases_md({"fases": {"artistas": {"estado": "hecha", "segundos": 600, "estimado_seg": 500, "desviacion_pct": 20.0,
                                                          "unidades": {"hechas": 5000, "total": 5000, "muestras": [[0, 0], [540, 1000]]}}}})
    assert "| artistas | hecha | 600 | 5000/5000 | 9.0 | 500 | +20 % |" in md


def test_humo_solo_vale_con_el_mismo_sha():
    ahora = dt.datetime(2026, 12, 21, 12, tzinfo=dt.timezone.utc)
    res = {"ok": True, "codigo_sha": "abc", "fin": "2026-12-21T06:00:00+00:00"}
    assert humo.humo_vigente(res, "abc", ahora)[0] is True
    assert humo.humo_vigente(res, "otro", ahora)[0] is False
    assert humo.humo_vigente({**res, "ok": False}, "abc", ahora)[0] is False
    assert humo.humo_vigente({**res, "fin": "2026-12-19T06:00:00+00:00"}, "abc", ahora)[0] is False
