"""Estado del proyecto que se enseña al usuario."""


def test_estado_del_proyecto_suma_lo_que_falta():
    from scraper.estado import texto_estado
    val = {"fecha": "2026-12-05", "totales": {"ok": 9, "fallo": 1},
           "requisitos": {"A": {"estado": "ok"}, "B": {"estado": "fallo"}, "C": {"estado": "ok"}},
           "peticiones": {"total": 4, "cumplida": 2, "rechazada": 1, "pendiente": 1,
                          "lista": [{"id": "Q1", "mensaje": 3, "pide": "algo", "estado": "pendiente", "faltan": ["B"]}]},
           "fases": {"W1": {"ok": 2, "total": 2}, "W10": {"ok": 1, "total": 1}}}
    val["requisitos"]["B"].update(texto="algo roto", rojo_seguidas=3)
    plan = [{"bloque": "1. Fotos", "orden": 1, "estado": "en_curso"}, {"bloque": "1. Fotos", "orden": 2, "estado": "pendiente"},
            {"bloque": "2. Datos", "orden": 3, "estado": "pendiente"}]
    en_marcha = {"modo": "completa", "inicio": "2026-12-05T07:29", "terminada": False,
                 "fases": {"recoger": {"estado": "hecha"}, "web": {"estado": "en_curso"}}}
    t = texto_estado(val, en_marcha, plan, ["recoger", "web", "validar"], "ahora")
    assert "**90 %**" in t and "2 de 3 cumplidas" in t and "fase **web** (2 de 3)" in t and "Faltan: validar" in t
    assert "**3 tareas abiertas**" in t and "| 1. Fotos | 1 | 1 |" in t and "| 2. Datos | 1 | 0 |" in t and "días" not in t and "Q1 (mensaje 3)" in t      # N9.493
    assert "B: algo roto — **sin tarea que lo arregle** (lleva 3 validaciones" in t
    assert "W1 2/2 · W10 1/1" in t
    t2 = texto_estado(val, {**en_marcha, "terminada": True, "fin": "2026-12-05T09:00"}, plan, ["recoger"], "ahora")
    assert "- Nada." in t2
