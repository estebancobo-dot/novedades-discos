"""N9.103-4.13 y 4.7: la clasificación NO cambia al separarla en capas (interpretar / decidir / aplicar) ni al dejar de guardar en el
mapeo las decisiones de la regla «sin palabra de género».

La prueba parte de una muestra CONGELADA (tests/fixtures/equivalencia_clasificar.json): 300 discos reales (uno de cada 57 de los 17.188 de la
rama `datos` del 20-dic-2026, recortados a los campos que lee la clasificación), la taxonomía y la política de ese día, las filas del mapeo que
tocan y el resultado que daba el código ANTES de la refactorización. Cambiar la taxonomía no la rompe (lleva la suya); cambiar el código de
clasificación de forma que altere una salida, sí. Para regenerar el resultado esperado tras una decisión consciente: `python tests/test_clasificar_equivalencia.py`.
Medida sobre los 17.188 discos completos (informe de la tarea): 0 discos con salida distinta."""
from __future__ import annotations

import copy
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper import clasificar as C                                  # noqa: E402
from scraper.mapear import quitar_decisiones_de_regla                # noqa: E402
from scraper.util import normalizar                                  # noqa: E402

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "equivalencia_clasificar.json")


def _cargar():
    with open(RUTA, encoding="utf-8") as f:
        return json.load(f)


def _tax(fx: dict, al_momento: bool):
    politica = copy.deepcopy(fx["politica"])
    politica["reglas"]["mapeo_regla_al_momento"] = al_momento
    tax = C.Taxonomia(copy.deepcopy(fx["taxonomia"]), politica)
    tax.palabras_extra = list(fx["palabras_extra"])
    for d in fx["discos"]:
        tax.ignorar.add(normalizar(d.get("artista")))
    tax.ignorar.discard("")
    return tax


def salidas(fx: dict, tax, mapeo: dict) -> tuple[dict, set]:
    """Por disco: la decisión completa (las tres capas); y las etiquetas que quedan sin reconocer."""
    desc, ej = Counter(), {}
    out = {}
    for d in copy.deepcopy(fx["discos"]):
        r = C.clasificar_disco(d, tax, mapeo, desc, ej)
        familias, motivo = C.aplicar(d, r, fx["fuentes"], tax, "si_no_hay_subgeneros_claros", 2)
        out[d["id"]] = {"subgeneros": r["subgeneros"], "familias": sorted(familias), "familias_genericas": r["familias_genericas"],
                        "familias_suman": r["familias_suman"], "puntos": dict(sorted(r["puntos"].items())),
                        "motivo_sin_subgenero": r["motivo_sin_subgenero"], "motivo": motivo,
                        "evidencia": r["evidencia"]}
    return out, set(desc)


def test_capas_dan_la_misma_salida_congelada():
    fx = _cargar()
    obtenido, _ = salidas(fx, _tax(fx, False), copy.deepcopy(fx["mapeo"]))
    esperado = fx["esperado"]
    assert set(obtenido) == set(esperado)
    malos = [k for k in esperado if json.loads(json.dumps(obtenido[k])) != esperado[k]]
    assert not malos, f"{len(malos)} discos cambian de salida: {malos[:5]}"
    assert sum(1 for v in esperado.values() if v["subgeneros"]) > 100          # la muestra no es trivial


def test_capas_existen_y_clasificar_disco_las_compone():
    fx = _cargar()
    tax = _tax(fx, False)
    d = copy.deepcopy(fx["discos"][0])
    a = C.clasificar_disco(copy.deepcopy(d), tax, fx["mapeo"], Counter(), {})
    b = C.decidir(d, tax, C.interpretar(copy.deepcopy(d), tax, fx["mapeo"], Counter(), {}))
    assert a == b


def test_regla_al_momento_no_cambia_la_clasificacion_y_quita_filas():
    fx = _cargar()
    completo = copy.deepcopy(fx["mapeo"])
    antes, desc_antes = salidas(fx, _tax(fx, False), completo)
    tax = _tax(fx, True)
    compacto = copy.deepcopy(fx["mapeo"])
    extra = [str(x) for x in fx["taxonomia"]["reglas"]["palabras_de_genero"]] + fx["palabras_extra"]
    quitadas = quitar_decisiones_de_regla(compacto, tax, extra)
    n_regla = sum(1 for v in fx["mapeo"].values() if v["origen"] == "regla")
    assert quitadas > 0 and len(compacto) == len(fx["mapeo"]) - quitadas
    assert quitadas >= 0.9 * n_regla                                          # casi todas las de regla salen del mapeo
    despues, desc_despues = salidas(fx, tax, compacto)
    assert despues == antes                                                   # misma clasificación, disco a disco
    assert desc_despues <= desc_antes                                         # y no aparece ninguna etiqueta pendiente nueva
    assert quitar_decisiones_de_regla(compacto, tax, extra) == 0              # idempotente


def test_regla_al_momento_apagada_no_cambia_nada():
    fx = _cargar()
    tax = _tax(fx, False)
    assert tax.ruido_por_regla("faceless burial") is False
    assert _tax(fx, True).ruido_por_regla("faceless burial") is True
    assert _tax(fx, True).ruido_por_regla("death metal") is False


def _generar():
    """Regenera tests/fixtures/equivalencia_clasificar.json desde la rama `datos` (discos.json, mapeo_etiquetas.csv) en una carpeta que se pasa como argumento."""
    import csv
    from scraper.config import cargar_config, cargar_yaml
    base = sys.argv[1]
    cfg = cargar_config()
    discos = json.load(open(os.path.join(base, "discos.json"), encoding="utf-8"))[::57]
    campos = ["id", "artista", "titulo", "fecha", "sello", "etiquetas_originales", "etiquetas_musicbrainz_bandcamp", "etiquetas_extra", "descripciones",
              "deezer", "tipo_verificado", "resenas", "fuentes", "requiere_subgenero"]
    muestra = [{k: d[k] for k in campos if k in d and d[k] not in (None, "", [], {})} for d in discos]
    for d in muestra:
        d["resenas"] = [{"fuente": r["fuente"]} for r in d.get("resenas", [])]
        d["fuentes"] = [{"id": x["id"]} for x in d["fuentes"]]
        d["deezer"] = {"tipo": (d.get("deezer") or {}).get("tipo")} if d.get("deezer") else None
        d.setdefault("fuentes", [])
    mapeo = C.cargar_mapeo(os.path.join(base, "mapeo_etiquetas.csv"))
    taxo = cargar_yaml(cfg["rutas"]["taxonomia"])
    pol = C.cargar_politica()
    tax = C.Taxonomia(copy.deepcopy(taxo), {**pol, "reglas": {**pol["reglas"], "mapeo_regla_al_momento": False}})
    usados = set()
    for d in muestra:
        for e, _ in C.etiquetas_de(d, tax):
            usados |= {normalizar(e)} | {normalizar(t) for t in C._trocear(e, tax.rx_troceo)}
    fuentes = {f["id"]: {k: f[k] for k in ("familia", "mixta", "familia_sin_subgenero") if k in f} for f in cargar_yaml(cfg["rutas"]["fuentes"])["fuentes"]}
    fx = {"taxonomia": taxo, "politica": pol, "palabras_extra": list((cfg.get("reglas") or {}).get("palabras_de_genero_extra") or []),
          "fuentes": fuentes, "discos": muestra, "mapeo": {k: v for k, v in mapeo.items() if k in usados}}
    fx["politica"]["reglas"]["mapeo_regla_al_momento"] = False
    esperado, _ = salidas(fx, _tax(fx, False), copy.deepcopy(fx["mapeo"]))
    fx["esperado"] = json.loads(json.dumps(esperado))
    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(fx, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print(len(muestra), "discos,", len(fx["mapeo"]), "filas de mapeo →", RUTA)


if __name__ == "__main__":
    _generar()
