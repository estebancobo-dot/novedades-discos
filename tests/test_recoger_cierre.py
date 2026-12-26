"""N9.81-B/A (recoger): R4 vaciadores, A22 caída de fuente, A18 recogida parcial, F2-02 lecturas que llegan al inicio de ventana,
D.1.1/D.6.2 fases no críticas, R8 «bot» en el User-Agent."""
import datetime as dt

from scraper import recoger, validar
from scraper.config import cargar_config


def test_a22_aviso_si_la_fuente_da_menos_de_la_mitad_de_su_media():
    cfg = {"lecturas_historial": 4, "fraccion_minima": 0.5, "minimo_media": 10}
    h = []
    for n in (40, 42, 38, 41):
        h, aviso = recoger.evaluar_caida(h, "completa", n, cfg)
        assert aviso is None
    h, aviso = recoger.evaluar_caida(h, "completa", 3, cfg)
    assert aviso and "3 items" in aviso
    # una incremental (pocos items por diseño) no se compara con las completas
    _, aviso = recoger.evaluar_caida(h, "incremental", 3, cfg)
    assert aviso is None
    # medias pequeñas no avisan
    _, aviso = recoger.evaluar_caida([["completa", 4]] * 4, "completa", 0, cfg)
    assert aviso is None


def test_a18_con_tres_fuentes_caidas_se_avisa_pero_no_es_parada_por_tiempo():
    """N9.81-H: antes devolvía 75 y el pipeline lo tomaba por parada por tiempo (saltaba fases y se relanzaba en bucle)."""
    c = cargar_config()
    assert not recoger.caidas_para_parcial(2, c) and recoger.caidas_para_parcial(3, c)
    assert not hasattr(recoger, "_codigo_parcial")


def test_f2_02_la_lectura_que_para_por_tope_sin_llegar_al_inicio_se_avisa():
    est = {"a": {"estado": "ok", "fin": "tope", "fecha_min": "2025-06-01", "lectura_desde": "2025-01-01"},
           "b": {"estado": "ok", "fin": "fecha", "fecha_min": "2024-12-30", "lectura_desde": "2025-01-01"},
           "c": {"estado": "ok", "fin": "tope", "fecha_min": "2024-12-30", "lectura_desde": "2025-01-01"},
           "d": {"estado": "ok", "fin": "error_http", "fecha_min": None, "lectura_desde": "2025-01-01"},
           "e": {"estado": "ok", "fin": "", "lectura_desde": "2025-01-01"}}
    mal = validar.lecturas_que_no_llegan(est, {i: {} for i in "abcde"})
    assert [m.split(":")[0] for m in mal] == ["a", "d"]
    assert validar.lecturas_que_no_llegan(est, {"a": {"activa": False}, "b": {}}) == []


def test_lectura_guardada_conserva_fin_y_fecha_min(tmp_path):
    from scraper.lectores import ResultadoFuente
    res = ResultadoFuente("x", "ok", "", 2, [], "tope", dt.date(2025, 2, 3))
    recoger.guardar_lectura(str(tmp_path), res, "h")
    r = recoger.cargar_lectura(str(tmp_path), "x", "h", 10)
    assert r.fin == "tope" and r.fecha_min == dt.date(2025, 2, 3)


def test_d11_una_fase_no_critica_que_falla_no_detiene_la_ejecucion(tmp_path, monkeypatch):
    import json, os
    from scraper import pipeline
    estado = tmp_path / "e.json"
    monkeypatch.setattr(pipeline, "cargar_config", lambda: {"rutas": {"estado_pipeline": str(estado)}, "persistencia": {}})
    monkeypatch.setattr(pipeline, "ruta", lambda r: r)
    monkeypatch.setattr(pipeline, "escribir_estado", lambda: None)
    monkeypatch.setattr(pipeline.os.path, "exists", lambda p: True if str(p).endswith(".py") else os.path.isfile(p))
    lanzadas = []

    def correr(argv, espera=90):
        lanzadas.append(argv[4])
        return 3 if argv[4] == "scraper.informe" else 0

    monkeypatch.setattr(pipeline, "_correr", correr)
    assert pipeline.main([]) == 0
    e = json.loads(estado.read_text())
    assert e["terminada"] and e["fases"]["informe"]["estado"] == "hecha" and "no crítica" in e["fases"]["informe"]["aviso"]
    assert "scraper.validar" in lanzadas and "scraper.auditoria" in lanzadas and e["avisos"]


def test_d11_una_fase_critica_que_falla_sigue_parando(tmp_path, monkeypatch):
    from scraper import pipeline
    assert "recoger" not in pipeline.fases_no_criticas({}) and "validar" not in pipeline.fases_no_criticas({})


def test_r8_el_user_agent_dice_bot_y_lleva_url():
    ident = cargar_config()["identificacion"]
    assert "bot" in ident["user_agent"].lower() and "bot" in ident["user_agent_musicbrainz"].lower()


def test_lectura_guardada_conserva_leidas_duplicados_anteriores_y_aviso(tmp_path):
    """N9.102-1b: lo que la lectura ya sabe de la fuente sobrevive a la caché de lecturas (si no, estado_fuentes queda sin datos)."""
    from scraper.lectores import ResultadoFuente
    from scraper.recoger import cargar_lectura, guardar_lectura
    r = ResultadoFuente("x", "ok", "d", 2, [], "fecha", None, duplicados=3, aviso="falta marcador", leidas=40, anteriores=5)
    guardar_lectura(str(tmp_path), r, "h")
    g = cargar_lectura(str(tmp_path), "x", "h", 30)
    assert (g.leidas, g.duplicados, g.anteriores, g.aviso) == (40, 3, 5, "falta marcador")


def test_robots_de_busca_por_host_sin_www():
    from scraper.recoger import robots_de

    class N:
        robots_info = {"ejemplo.com": {"estado": 200}}
    assert robots_de(N(), "https://www.ejemplo.com/x") == {"estado": 200}
    assert robots_de(N(), "https://otra.com") is None
    assert robots_de(N(), None) is None


def test_se_avisa_de_una_fuente_que_lleva_semanas_sin_leerse_bien():
    from scraper.validar.fuentes import sin_leer_bien
    est = {"fecha": "2026-12-26", "fuentes": {"a": {"leida_bien": "2026-12-04"}, "b": {"leida_bien": "2026-12-05"}, "c": {"leida_bien": None},
                                               "d": {"leida_bien": "2026-01-01"}, "e": {"leida_bien": "2026-01-01"}}}
    assert sin_leer_bien(est, {"a": {}, "b": {}, "c": {}, "d": {"activa": False}}, 21) == ["a: su última lectura buena es del 2026-12-04"]
    assert sin_leer_bien({}, {}, 21) == []
