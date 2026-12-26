"""Fechas parciales de MusicBrainz y lecturas de fuentes guardadas entre ejecuciones."""
import datetime as dt
import json
from scraper.lectores import Item, ResultadoFuente
from scraper.recoger import _fecha_mb, _fin_periodo
from scraper.recogida.lecturas import (_huella, aportacion_por_fuente, bloqueadas_nuevas, caidas_para_parcial, cargar_lectura, cuenta_en_historial,
                                       evaluar_aportacion, evaluar_caida, guardar_lectura, lo_mas_nuevo, semanas_cortas, ventana_huella)


def _res():
    it = Item(fuente="f", artista="A", titulo="T", fecha=dt.date(2026, 11, 1),
              fecha_publicacion=dt.date(2026, 11, 2), etiquetas=["x"], resenas_extra=[{"medio": "M", "nota": "8/10"}])
    return ResultadoFuente("f", "ok", "", 3, [it])


def test_fechas_mb_parciales():
    assert _fecha_mb("2026-09-25") == (dt.date(2026, 9, 25), True)
    assert _fecha_mb("2026-09") == (dt.date(2026, 9, 1), False)
    assert _fecha_mb("2026") == (dt.date(2026, 1, 1), False)
    assert _fecha_mb("raro") == (None, False) and _fecha_mb(None) == (None, False)
    assert _fin_periodo("2026") == dt.date(2026, 12, 31)
    assert _fin_periodo("2026-02") == dt.date(2026, 2, 28)
    assert _fin_periodo("2026-12") == dt.date(2026, 12, 31)


def test_lectura_guardada_ida_y_vuelta(tmp_path):
    h = _huella({"id": "f", "urls": ["u"]}, dt.date(2026, 1, 1))
    guardar_lectura(str(tmp_path), _res(), h)
    r = cargar_lectura(str(tmp_path), "f", h, 30)
    assert r is not None and r.items[0].fecha == dt.date(2026, 11, 1) and r.items[0].resenas_extra[0]["medio"] == "M"


def test_lectura_guardada_se_descarta_si_cambia_algo(tmp_path):
    h = _huella({"id": "f", "urls": ["u"]}, dt.date(2026, 1, 1))
    guardar_lectura(str(tmp_path), _res(), h)
    assert cargar_lectura(str(tmp_path), "f", _huella({"id": "f", "urls": ["otra"]}, dt.date(2026, 1, 1)), 30) is None
    assert cargar_lectura(str(tmp_path), "f", h, 0) is None                     # --refrescar
    p = tmp_path / "f.json"
    d = json.loads(p.read_text())
    d["leida"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=31)).isoformat()
    p.write_text(json.dumps(d))
    assert cargar_lectura(str(tmp_path), "f", h, 30) is None                    # caducada
    p.write_text("{roto")
    assert cargar_lectura(str(tmp_path), "f", h, 30) is None                    # dañada: se relee


def test_lectura_con_error_vacia_o_bloqueada_no_se_reutiliza(tmp_path):
    h = "h"
    for estado in ("error", "vacia", "bloqueada", "prohibida"):
        guardar_lectura(str(tmp_path), ResultadoFuente("f", estado, "x"), h)
        assert cargar_lectura(str(tmp_path), "f", h, 30) is None, estado


# N9.626: roturas a propósito que ninguna prueba cazaba (23-dic)
def test_la_lectura_reutilizada_conserva_todos_sus_datos(tmp_path):
    r = _res()
    r.detalle, r.fin, r.fecha_min, r.duplicados, r.aviso, r.leidas, r.anteriores, r.muestra = "d", "fecha", dt.date(2026, 10, 3), 4, "falta marcador", 7, 5, "Hola"
    r.items.append(Item(fuente="f", artista="B", titulo="Ñandú", puesto=3, mbid="m1"))
    guardar_lectura(str(tmp_path / "nueva"), r, "h")
    assert r.leida.endswith("+00:00")
    assert cargar_lectura(str(tmp_path / "nueva"), "f", "h", 30) == r
    assert "Ñandú" in (tmp_path / "nueva" / "f.json").read_text(encoding="utf-8")


def test_una_lectura_guardada_por_una_version_anterior_se_lee_sin_lo_que_le_falta(tmp_path):
    ahora = dt.datetime.now(dt.timezone.utc).isoformat()
    (tmp_path / "f.json").write_text(json.dumps({"leida": ahora, "huella": "h", "estado": "ok", "items": []}))
    assert cargar_lectura(str(tmp_path), "f", "h", 0.5) == ResultadoFuente("f", "ok", leida=ahora)
    (tmp_path / "g.json").write_text(json.dumps({"leida": ahora, "huella": "h", "estado": "ok", "items": [{"desconocido": 1}]}))
    assert cargar_lectura(str(tmp_path), "g", "h", 30) is None and cargar_lectura(str(tmp_path), "no_esta", "h", 30) is None


def test_el_tramo_leido_distingue_modo_ventana_y_fechas():
    cfg = {"recogida": {"dias_relectura_incremental": 9}, "ventana": {"meses_atras": 6, "anios_completos": [2025]}, "reglas": {"margen_dias": 10}}
    assert ventana_huella(cfg, [], True) == ["incremental", 9] and ventana_huella({}, [], True) == ["incremental", 21]
    assert ventana_huella(cfg, ["--x", "--fechas=2025-01=a"], False) == ["completa", 6, [2025], 10, "2025-01=a"]
    assert ventana_huella({}, [], False) == ["completa", None, None, None, None]
    assert _huella({"a": 1, "b": 2}, ["x"]) == _huella({"b": 2, "a": 1}, ["x"]) != _huella({"a": 1, "b": 2}, ["y"])


def test_aportacion_de_cada_fuente():
    salida = [{"fuentes": [{"id": "a"}, {"id": "a"}], "resenas": [{"fuente": "a"}, {"fuente": "agr:medio"}]},
              {"fuentes": [{"id": "a"}, {"id": "b"}], "resenas": None}, {"fuentes": None}]
    assert aportacion_por_fuente(salida, {"b": {"emparejadas": 3}, "c": {}}) == {
        "a": {"discos": 2, "unicos": 1, "resenas": 1, "menciones": 0}, "b": {"discos": 1, "unicos": 0, "resenas": 0, "menciones": 3},
        "agr": {"discos": 0, "unicos": 0, "resenas": 1, "menciones": 0}, "c": {"discos": 0, "unicos": 0, "resenas": 0, "menciones": 0}}


def test_aviso_de_fuente_que_no_aporta():
    assert evaluar_aportacion([5, 0], {"discos": 0}) == ([5, 0, 0], None)
    h, aviso = evaluar_aportacion([9, 9, 9, 5, 0, 0], None)
    assert h == [9, 9, 5, 0, 0, 0] and aviso.startswith("3 cargas seguidas sin aportar")
    assert evaluar_aportacion([0, 0], {"discos": 1, "resenas": 2, "menciones": 4, "unicos": 50}) == ([0, 0, 7], None)
    assert evaluar_aportacion(None, {}, cargas=1)[1] and evaluar_aportacion([0], {}, cargas=0) == ([0, 0], None)


def test_aviso_de_caida_compara_solo_con_lecturas_del_mismo_modo():
    h = [["completa", 900], ["incremental", 20], ["incremental", 20]]
    assert evaluar_caida(h, "incremental", 10)[1] is None                       # justo la mitad: todavía no avisa
    nuevo, aviso = evaluar_caida(h, "incremental", 9)
    assert nuevo == [*h, ["incremental", 9]] and aviso.startswith("9 items frente a una media de 20 en las últimas 2 lecturas")
    assert evaluar_caida([["completa", 9]], "completa", 0)[1] is None and evaluar_caida([["completa", 10]], "completa", 0)[1]
    assert evaluar_caida([], "completa", 0) == ([["completa", 0]], None)
    viejas = [["completa", 1000]] + [["completa", 10]] * 4
    assert evaluar_caida(viejas, "completa", 8)[1] is None                      # solo cuentan las cuatro últimas
    assert evaluar_caida(h, "incremental", 19, {"fraccion_minima": 1, "minimo_media": 20})[1]
    assert evaluar_caida([["completa", 5]] * 9, "completa", 5, {"lecturas_historial": 2})[0] == [["completa", 5]] * 4


def test_bloqueos_nuevos_y_carga_parcial():
    ahora = {"a": {"estado": "bloqueada", "detalle": " HTTP 403 ", "nombre": "Aa"}, "b": {"estado": "prohibida"}, "c": {"estado": "prohibida"}, "d": {"estado": "ok"}}
    assert bloqueadas_nuevas(ahora, {"a": {"estado": "ok"}, "c": {"estado": "bloqueada"}}) == {"Aa": "bloqueada: HTTP 403", "b": "prohibida: "}
    assert [caidas_para_parcial(n, {}) for n in (2, 3)] == [False, True]
    assert caidas_para_parcial(1, {"recogida": {"fuentes_caidas_para_parcial": 1}}) and not caidas_para_parcial(9, {"recogida": {"fuentes_caidas_para_parcial": 0}})


def test_una_lectura_reanudada_cuenta_una_sola_vez():
    r = ResultadoFuente("f", "ok", leida="t1")
    assert cuenta_en_historial(r, None) and not cuenta_en_historial(r, "t1") and not cuenta_en_historial(r, None, tramo=True)
    assert not cuenta_en_historial(ResultadoFuente("f", "caida", leida="t2"), "t1")
    assert cuenta_en_historial(ResultadoFuente("f", "ok", "10 items"), None) and not cuenta_en_historial(ResultadoFuente("f", "ok", "10 (lectura guardada)"), None)


def test_lo_mas_nuevo_avisa_si_la_pagina_parece_cambiada():
    hoy, f = dt.date(2026, 12, 23), {"rol": "resena"}
    def res(*fechas, muestra="Inicio"):
        return ResultadoFuente("f", items=[Item("f", "A", "T", fecha=x) for x in fechas], muestra=muestra)
    futuro = dt.date(2027, 1, 5)
    assert lo_mas_nuevo(f, res(hoy, dt.date(2026, 12, 1), futuro), hoy) == "lo más nuevo: 2026-12-23"
    assert lo_mas_nuevo(f, res(dt.date(2026, 12, 2)), hoy) == "lo más nuevo: 2026-12-02"                        # 21 días: aún vale
    assert lo_mas_nuevo(f, res(dt.date(2026, 12, 1)), hoy) == "lo más nuevo: 2026-12-01 · ¿ha cambiado? Inicio"
    assert lo_mas_nuevo({"rol": "listado", "frescura_dias": 40}, res(dt.date(2026, 12, 1)), hoy) == "lo más nuevo: 2026-12-01"
    assert lo_mas_nuevo({"rol": "noticia"}, res(futuro), hoy) == "nada ya salido · ¿ha cambiado? Inicio"
    assert lo_mas_nuevo(f, res(muestra=""), hoy) == "" == lo_mas_nuevo({"rol": "lista_anual"}, res(hoy), hoy)


def test_una_lectura_con_aviso_vale_unas_horas_y_no_mas(tmp_path):
    """N9.655: al reanudar una carga cortada se volvía a leer entera la fuente que había dado un aviso."""
    guardar_lectura(str(tmp_path), ResultadoFuente("f", "aviso", aviso="1 consulta sin respuesta", items=[Item("f", "A", "T")]), "h")
    assert cargar_lectura(str(tmp_path), "f", "h", 30, 6).aviso and cargar_lectura(str(tmp_path), "f", "h", 30) is None
    p = tmp_path / "f.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["leida"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=7)).isoformat()
    p.write_text(json.dumps(d), encoding="utf-8")
    assert cargar_lectura(str(tmp_path), "f", "h", 30, 6) is None


def test_una_semana_que_se_queda_corta_se_ve_aunque_el_total_no_baje():
    """N9.679: Pause & Play cambió de formato y la semana del 21 de agosto pasó de 61 discos a 1; la fuente seguía dando 2.991."""
    vie = [dt.date(2026, 8, 14), dt.date(2026, 8, 21), dt.date(2026, 12, 11)]
    conocido = lambda f, n, fuente="pp": [{"fuentes": [{"id": fuente, "salida": f.isoformat()}, {"id": "otra"}]} for _ in range(n)]
    leido = lambda f, n, tipo="lanzamiento": [Item("pp", "A", str(i), fecha=f, fecha_tipo=tipo) for i in range(n)]
    antes = conocido(vie[0], 20) + conocido(vie[1], 40) + conocido(vie[2], 9)
    mira = lambda items, desde=dt.date(2026, 1, 1), hasta=dt.date(2026, 12, 26), fuente="pp": semanas_cortas(items, antes, fuente, desde, hasta)
    assert mira(leido(vie[0], 20) + leido(vie[1], 1) + leido(vie[1], 30, "publicacion")) == "semanas con muchos menos discos que antes: 2026-08-17 (1 de 40)"
    assert mira(leido(vie[0], 10) + leido(vie[1], 20)) is None                    # la mitad vale, y con 9 discos no se compara
    assert mira([], desde=dt.date(2026, 8, 20)) is None and mira([], hasta=dt.date(2026, 8, 9)) is None and mira([], fuente="otra") is None      # fuera de lo leído, o sin fecha suya
