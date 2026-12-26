"""Géneros: taxonomía, mapeo de etiquetas, muestra ciega y acierto."""
from __future__ import annotations

import csv
import json
import os
import re
from collections import Counter, defaultdict

from ..ficheros import escribir
from ..clasificar import clasificar_disco, de_que_es, etiquetas_de
from ..config import ruta
from ..util import clave_nombre, normalizar
from .comun import R, _publicados, _subgeneros_actuales, comprobacion, leer_csv, sobre_discos


@comprobacion
@sobre_discos
def taxonomia_valida(c):
    malos = [d for d in c.discos if any(s not in c.tax.sub for s in d.get("subgeneros", []))
             or any(f not in c.tax_datos["familias"] for f in d.get("familias", []))]
    return R("fallo" if malos else "ok", len(malos), "subgéneros y familias que no existen en la taxonomía",
             [f"{d['artista']} – {d['titulo']}: {d.get('subgeneros')}" for d in malos])


@comprobacion
def varios_subgeneros(c):
    """M3: un disco puede tener varios subgéneros. No basta con que haya uno: debe ser una parte real (`validacion.varios_subgeneros_min_pct`, 10 %)."""
    n = sum(1 for d in c.discos if len(d.get("subgeneros", [])) >= 2)
    if not c.discos:
        return R("sin_datos")
    pct = round(100 * n / len(c.discos), 1)
    minimo = float(c.umb.get("varios_subgeneros_min_pct", 10))
    return R("ok" if pct >= minimo else "fallo", n, f"discos con dos o más subgéneros: {pct} % (mínimo {minimo} %)")


@comprobacion
def mapeo_sin_pendientes(c):
    pend_total = sum(1 for v in c.mapeo.values() if v["subgenero"] == "pendiente")
    pend_sin_sub = set()
    for d in c.discos:
        if d.get("subgeneros"):
            continue
        for e, _ in etiquetas_de(d, c.tax):
            v = c.mapeo.get(normalizar(e))
            if v and v["subgenero"] == "pendiente":
                pend_sin_sub.add(e)
    malos_ids = [k for k, v in c.mapeo.items() if v["subgenero"] not in ("pendiente", "ninguno", "")
                 and any(s not in c.tax.sub for s in v["subgenero"].split("|"))]
    estado = "fallo" if malos_ids else ("aviso" if pend_sin_sub else "ok")
    return R(estado, {"pendientes": pend_total, "en_discos_sin_subgenero": len(pend_sin_sub), "ids_invalidos": len(malos_ids)},
             "etiquetas pendientes que dejan discos sin subgénero; ids que no existen", sorted(pend_sin_sub)[:10] + malos_ids[:5])


@comprobacion
def coherencia_fuentes(c):
    """La familia de la fuente debe aparecer en los subgéneros del disco, o en una familia afín
    (`validacion.familias_afines`: una web de americana también reseña folk y blues)."""
    afines = c.umb.get("familias_afines") or {}
    total = bien = 0
    malos = []
    for d in c.discos:
        if not d.get("subgeneros"):
            continue
        fams = {c.fuentes[x["id"]].get("familia") for x in d.get("fuentes", [])
                if x["id"] in c.fuentes and not c.fuentes[x["id"]].get("mixta")} - {None, "todas", "ninguna"}
        for f in fams:
            total += 1
            validas = {f} | set(afines.get(f, []))
            if any(c.tax.sub[s]["familia"] in validas for s in d["subgeneros"] if s in c.tax.sub):
                bien += 1
            else:
                malos.append(f"{d['artista']} – {d['titulo']}: fuente de {f}, subgéneros {d['subgeneros']}")
    pct = round(100 * bien / total, 1) if total else None
    minimo = float(c.umb.get("coherencia_fuentes_min_pct", 90))
    if pct is None:
        return R("sin_datos")
    return R("ok" if pct >= minimo else "fallo", pct, f"{bien} de {total}; mínimo {minimo} %", malos)


RUTA_MUESTRA = "data/revision_clasificacion.csv"


COLUMNAS_MUESTRA = ["id", "artista", "titulo", "subgeneros", "familias", "resultado", "nota", "esperado", "no_esperado",
                    "familia_esperada", "familia_no_esperada", "fuera", "conjunto", "prediccion", "revision", "revisor", "esperado_2"]


_ESPERA = ("esperado", "no_esperado", "familia_esperada", "familia_no_esperada", "fuera")


_sp = lambda x: set(filter(None, (x or "").split("|")))


def leer_muestra() -> list[dict]:
    """Filas de data/revision_clasificacion.csv. Columnas nuevas (N9.103-4.2): `conjunto` (calibracion | prueba; vacío = calibracion),
    `prediccion` (dentro | fuera: lo que decidió el código al extraer la fila) y `revision`: vacío = por revisar (NO se mide);
    `correcto` = quien revisa (hasta hoy, siempre Claude: columna `revisor`) confirma que subgeneros/familias/prediccion de la fila son lo que debía salir;
    `corregido` = quien revisa ha rellenado `esperado` (lista COMPLETA de subgéneros correctos), `familia_esperada` y/o `fuera`.
    `revisor` (13-dic): quién rellenó la revisión; «claude» = revisión automática contra los datos, NO humana (no la lee la medición)."""
    p = ruta(RUTA_MUESTRA)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def verdad_de_fila(r: dict) -> dict | None:
    """Lo que se dio por bueno al revisar una fila: {fuera, pos, neg, fpos, fneg, completa} o None si está por revisar.
    `completa`: la lista de subgéneros es entera (revision correcto/corregido), así que lo que no está es falso; en las filas
    antiguas (sin `revision`) `esperado` y `no_esperado` son solo lo que se sabía."""
    rev = (r.get("revision") or "").strip()
    fuera_antes = r.get("prediccion") == "fuera"
    if rev == "correcto" and not any(r.get(k) for k in _ESPERA):
        if fuera_antes:
            return {"fuera": True, "pos": set(), "neg": set(), "fpos": set(), "fneg": set(), "completa": True, "estaba_fuera": True}
        return {"fuera": False, "pos": _sp(r.get("subgeneros")), "neg": set(), "fpos": _sp(r.get("familias")), "fneg": set(), "completa": True,
                "estaba_fuera": False}
    if rev in ("correcto", "corregido") or (not rev and any(r.get(k) for k in _ESPERA)):
        return {"fuera": r.get("fuera") == "si", "pos": _sp(r.get("esperado")), "neg": _sp(r.get("no_esperado")),
                "fpos": _sp(r.get("familia_esperada")), "fneg": _sp(r.get("familia_no_esperada")), "completa": bool(rev), "estaba_fuera": fuera_antes}
    return None


def disco_de_fila(r: dict, por_id: dict, por_clave: dict) -> dict | None:
    # si el disco cambió de identificador ("& Fine Ground" → "& the Fine Ground"), se busca por artista y título
    return por_id.get(r["id"]) or por_clave.get(clave_nombre(r["artista"]) + "|" + clave_nombre(r["titulo"]))


def _indices(discos: list[dict]) -> tuple[dict, dict]:
    return ({d["id"]: d for d in discos},
            {clave_nombre(d["artista"]) + "|" + clave_nombre(d["titulo"]): d for d in discos})


def fallos_de_fila(v: dict, d: dict | None) -> list[str]:
    """Por qué la clasificación actual no coincide con lo que se dio por bueno al revisar (vacío = bien)."""
    subs, fams = (set(d.get("subgeneros", [])), set(d.get("familias", []))) if d else (set(), set())
    if v["fuera"]:
        return ["debía quedar fuera"] if d and (subs or fams) else []      # sin género nuestro está bien clasificado: entró por una lista de lo mejor (N9.665)
    if not d:
        return ["debía estar en la web y se descartó"] if v["estaba_fuera"] else ["ha desaparecido de la web"]
    out = []
    if v["completa"]:
        if v["pos"] - subs:
            out.append(f"le falta {'|'.join(sorted(v['pos'] - subs))}")
        if subs - v["pos"]:
            out.append(f"sobra {'|'.join(sorted(subs - v['pos']))}")
    else:
        if v["pos"] and not v["pos"] & subs:
            out.append(f"le falta {'|'.join(sorted(v['pos']))}")
        if v["neg"] & subs:
            out.append(f"sobra {'|'.join(sorted(v['neg'] & subs))}")
    if v["fpos"] - fams:
        out.append(f"falta la familia {'|'.join(sorted(v['fpos']))}")
    if v["fneg"] & fams:
        out.append(f"sobra la familia {'|'.join(sorted(v['fneg'] & fams))}")
    return out


def medir_muestra(filas: list[dict], discos: list[dict]) -> dict:
    """Acierto por conjunto: solo cuentan las filas revisadas; las demás se cuentan como `por_revisar`. Los discos que ya no están
    en la web (cambio de título o artista) van aparte como `desaparecidos` y no cuentan como fallo de clasificación (N9.103-4.3)
    salvo que la persona los diera por «fuera»."""
    por_id, por_clave = _indices(discos)
    res = {}
    for r in filas:
        conj = (r.get("conjunto") or "calibracion").strip() or "calibracion"
        m = res.setdefault(conj, {"filas": 0, "revisadas": 0, "por_revisar": 0, "bien": 0, "desaparecidos": [], "errores": []})
        m["filas"] += 1
        v = verdad_de_fila(r)
        if v is None:
            m["por_revisar"] += 1
            continue
        d = disco_de_fila(r, por_id, por_clave)
        if not d and not v["fuera"] and not v["estaba_fuera"]:
            m["desaparecidos"].append(f"{r['artista']} – {r['titulo']}")
            continue
        m["revisadas"] += 1
        fallos = fallos_de_fila(v, d)
        if fallos:
            m["errores"].append(f"{r['artista']} – {r['titulo']}: " + "; ".join(fallos))
        else:
            m["bien"] += 1
    return res


@comprobacion
def muestra_de_referencia(c):
    """Acierto de la clasificación contra las filas revisadas (por Claude; data/revision_clasificacion.csv), disco a disco, cada semana.
    Manda la muestra ciega (`conjunto` = prueba) cuando tiene al menos `muestra_prueba_min_revisadas` filas revisadas; mientras no,
    manda la de calibración (la de siempre, sesgada hacia casos dudosos) y se dice cuántas filas ciegas faltan por revisar."""
    filas = leer_muestra()
    if not filas:
        return R("sin_datos", detalle="no hay muestra revisada")
    m = medir_muestra(filas, c.discos)
    minimo = float(c.umb.get("muestra_acierto_min_pct", 85))
    minimas = int(c.umb.get("muestra_prueba_min_revisadas", 60))
    prueba, cal = m.get("prueba"), m.get("calibracion")
    ciega = prueba and prueba["revisadas"] >= minimas
    base = prueba if ciega else cal
    if not base or not base["revisadas"]:
        return R("sin_datos")
    pct = round(100 * base["bien"] / base["revisadas"], 1)
    nota = ""
    if prueba:
        nota = (f"; muestra ciega: {prueba['revisadas']} revisadas y {prueba['por_revisar']} por revisar" +
                ("" if ciega else f" (mide la de calibración hasta llegar a {minimas} revisadas)"))
    des = base["desaparecidos"]
    ic = wilson(base["bien"], base["revisadas"])        # N9.319: la medida con su intervalo de confianza (solo informa; la puerta sigue con `pct`)
    c.muestra_ic95 = ic
    return R("ok" if pct >= minimo else "fallo", pct,
             f"{base['bien']} de {base['revisadas']} discos de {'prueba ciega' if ciega else 'calibración'} exactamente bien"
             + (f" (intervalo 95 %: {round(100 * ic[0], 1)}–{round(100 * ic[1], 1)} %)" if ic else "") + f"; mínimo {minimo} %"
             + nota + (f"; {len(des)} desaparecidos aparte (no cuentan como fallo)" if des else ""), base["errores"])


def frente_a_wikipedia(discos: list[dict], ref: list[dict], tax, mapeo: dict | None = None) -> dict | None:
    """N9.676: el género que ponen personas en las listas de Wikipedia, comparado con el que saldría hoy SIN lo que nos dio la propia Wikipedia (si no, se copia a
    sí misma: 94 % en lugar de 72 %). Cuentan también los discos que para ella son solo de géneros de fuera (pop, R&B, jazz…): ponerles uno nuestro es inventarlo."""
    por = {(clave_nombre(d["artista"]), clave_nombre(d["titulo"])): d for d in discos}
    n, mal, mapeo = Counter(), [], mapeo or {}
    for x in ref:
        d = por.get((clave_nombre(x["artista"]), clave_nombre(x["titulo"])))
        palabras = {t.strip() for t in re.split(r"[,/]", x.get("genero") or "")} - {""}
        dice = [f for f in (de_que_es(normalizar(t), tax, mapeo) for t in palabras) if f]
        if not d or not dice:
            continue
        suyas = frozenset().union(*dice) - {""}
        r = clasificar_disco({**d, "etiquetas_originales": [e for e in d.get("etiquetas_originales") or [] if e not in palabras | {x["genero"]}]}, tax, mapeo)
        nuestras = {tax.sub[s]["familia"] for s in r["subgeneros"]} | set(r["familias_suman"] if r["subgeneros"] else r["familias_genericas"])
        juez = {s for t in palabras for s in tax.alias.get(normalizar(t), ()) if normalizar(t) not in tax.ajenos}      # «R&B» a secas no es nuestro (decidido el 26-dic): tampoco aquí
        n.update(discos=1, justas=nuestras == suyas, de_fuera=not suyas, inventado=bool(nuestras and not suyas), con_juez=bool(juez), aciertan=bool(juez & set(r["subgeneros"])))
        if suyas:
            otra = bool(nuestras) and not suyas & nuestras
            n.update(otra_familia=otra, de_mas=bool(nuestras & suyas and nuestras - suyas), de_menos=bool(nuestras < suyas))
        if nuestras and not suyas & nuestras:
            mal.append(f"{d['artista']} – {d['titulo']}: Wikipedia dice «{x['genero']}» y saldría {', '.join(r['subgeneros'] or sorted(nuestras))}")
    return {**{k: int(v) for k, v in n.items()}, "mal": mal} if n["discos"] else None


@comprobacion
def acuerdo_wikipedia(c):
    """N9.676: ¿acierta el método? Al menos un subgénero de Wikipedia (`wikipedia_acierta_min_pct`) y pocos discos en otra familia (`wikipedia_otra_familia_max_pct`),
    con alguna que sobra (`wikipedia_de_mas_max_pct`) o con una inventada (`wikipedia_inventado_max_pct`). Dos fuentes buenas solo dan justo las mismas familias en el 33-59 %."""
    p = ruta(c.rutas.get("referencia_wikipedia", "data/referencia_wikipedia.json"))
    m = frente_a_wikipedia(c.discos, json.load(open(p, encoding="utf-8")).get("discos") or [], c.tax, c.mapeo) if os.path.exists(p) else None
    if not m:
        return R("sin_datos")
    pct = lambda k, de: 100 * m[k] / de if de else 0.0
    nuestros = m["discos"] - m["de_fuera"]
    bien, otra, de_mas, de_menos = pct("aciertan", m["con_juez"]), *(pct(k, nuestros) for k in ("otra_familia", "de_mas", "de_menos"))
    inventado = pct("inventado", m["de_fuera"])
    tope = lambda k, v: float(c.umb.get(f"wikipedia_{k}", v))
    mal = m["con_juez"] and bien < tope("acierta_min_pct", 65) or otra > tope("otra_familia_max_pct", 15) or de_mas > tope("de_mas_max_pct", 35) or inventado > tope("inventado_max_pct", 40)
    return R("fallo" if mal else "ok", round(bien, 1), f"% de {m['con_juez']} discos en que acierta algún género de Wikipedia. Por géneros grandes, de {m['discos']}: justo los mismos, "
             f"{pct('justas', m['discos']):.0f} %; de los {nuestros} nuestros, en otro {otra:.1f} %, alguno de más {de_mas:.0f} %, alguno de menos {de_menos:.0f} %; "
             f"de los {m['de_fuera']} que no son de ninguno, le ponemos uno al {inventado:.0f} %", m["mal"])


def subgeneros_de_taxonomia(c) -> list[str]:
    return sorted(_subgeneros_actuales(c.tax_datos))


@comprobacion
def muestra_ciega_cobertura(c):
    """N9.103-4.2: la muestra ciega (`conjunto` = prueba) tiene al menos `muestra_min_filas_subgenero` filas por subgénero de la
    taxonomía (mirando lo que el código predijo al extraerla) y al menos `muestra_min_fuera` filas «fuera»."""
    filas = [r for r in leer_muestra() if (r.get("conjunto") or "") == "prueba"]
    if not filas:
        return R("fallo", 0, "no hay filas de prueba ciega en data/revision_clasificacion.csv (python -m scraper.validar --muestra)")
    cuenta = Counter(s for r in filas for s in (_sp(r.get("subgeneros")) | _sp(r.get("esperado"))))
    minimo, fuera_min = int(c.umb.get("muestra_min_filas_subgenero", 6)), int(c.umb.get("muestra_min_fuera", 40))
    pocos = [f"{s}: {cuenta[s]} filas (mínimo {minimo})" for s in subgeneros_de_taxonomia(c) if cuenta[s] < minimo]
    fuera = sum(1 for r in filas if r.get("prediccion") == "fuera" or r.get("fuera") == "si")
    if fuera < fuera_min:
        pocos.append(f"«fuera»: {fuera} filas (mínimo {fuera_min})")
    return R("fallo" if pocos else "ok", len(filas), f"{len(filas)} filas de prueba ciega; subgéneros con pocas filas: {len(pocos)}", pocos)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """Intervalo de Wilson al 95 % de una proporción k/n (None si n = 0)."""
    if not n:
        return None
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    mitad = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return round(max(0.0, centro - mitad), 3), round(min(1.0, centro + mitad), 3)


def metricas_por_clase(filas: list[dict], discos: list[dict], tax_datos: dict, conjunto: str = "prueba") -> dict:
    """N9.103-4.3: precisión y recuerdo (con su intervalo de Wilson al 95 %) por subgénero y por familia sobre las filas REVISADAS
    del `conjunto`. Verdadero positivo = el código lo da y la persona lo da por bueno; falso positivo = lo da y la persona dice
    que no (en filas con lista completa, todo lo que no está en `esperado`; en las antiguas, solo `no_esperado`); falso negativo =
    la persona lo espera y el código no lo da. Los desaparecidos van aparte; los «fuera» tienen su propia fila."""
    por_id, por_clave = _indices(discos)
    sub_familia = _subgeneros_actuales(tax_datos)
    tablas = {"subgenero": defaultdict(lambda: Counter()), "familia": defaultdict(lambda: Counter())}
    fuera, revisadas, desaparecidos = Counter(), 0, []
    for r in filas:
        if ((r.get("conjunto") or "calibracion").strip() or "calibracion") != conjunto:
            continue
        v = verdad_de_fila(r)
        if v is None:
            continue
        d = disco_de_fila(r, por_id, por_clave)
        if not d and not v["fuera"] and not v["estaba_fuera"]:
            desaparecidos.append(f"{r['artista']} – {r['titulo']}")
            continue
        revisadas += 1
        if v["fuera"]:
            fuera["fn" if d and (d.get("subgeneros") or d.get("familias")) else "tp"] += 1
        elif not d:
            fuera["fp"] += 1                      # el código lo descartó y la persona dice que debía estar
        if not d or v["fuera"]:
            continue
        for tipo, pred, pos, neg in (("subgenero", set(d.get("subgeneros", [])), v["pos"], v["neg"]),
                                     ("familia", set(d.get("familias", [])), v["fpos"], v["fneg"])):
            universo = pred | pos | neg
            for x in universo:
                t = tablas[tipo][x]
                if x in pred and x in pos:
                    t["tp"] += 1
                elif x in pred and (x in neg or (v["completa"] and x not in pos)):
                    t["fp"] += 1
                elif x in pos and x not in pred:
                    t["fn"] += 1
    def tabla(tipo):
        out = {}
        for x in sorted(tablas[tipo]):
            t = tablas[tipo][x]
            out[x] = {"familia": sub_familia.get(x, x) if tipo == "subgenero" else x, "tp": t["tp"], "fp": t["fp"], "fn": t["fn"],
                      "precision": round(t["tp"] / (t["tp"] + t["fp"]), 3) if t["tp"] + t["fp"] else None,
                      "precision_ic95": wilson(t["tp"], t["tp"] + t["fp"]),
                      "recuerdo": round(t["tp"] / (t["tp"] + t["fn"]), 3) if t["tp"] + t["fn"] else None,
                      "recuerdo_ic95": wilson(t["tp"], t["tp"] + t["fn"])}
        return out
    return {"conjunto": conjunto, "revisadas": revisadas, "desaparecidos": desaparecidos,
            "fuera": {**dict(fuera), "precision_ic95": wilson(fuera["tp"], fuera["tp"] + fuera["fp"]),
                      "recuerdo_ic95": wilson(fuera["tp"], fuera["tp"] + fuera["fn"])},
            "subgeneros": tabla("subgenero"), "familias": tabla("familia")}


@comprobacion
def metricas_clasificacion(c):
    """N9.103-4.3: precisión y recuerdo por subgénero y por familia con su intervalo (la tabla entera va a validacion.json →
    `metricas_clasificacion`). Avisa de un subgénero con al menos 5 casos y el techo del intervalo de precisión bajo `metricas_precision_techo_min`."""
    m = metricas_por_clase(leer_muestra(), c.discos, c.tax_datos, "prueba")
    c.metricas_clasificacion = m
    if not m["revisadas"]:
        return R("sin_datos", 0, "ninguna fila de la muestra ciega está revisada todavía (columna `revision`)")
    techo = float(c.umb.get("metricas_precision_techo_min", 0.7))
    flojos = [f"{s}: precisión {t['precision']} (IC95 {t['precision_ic95'][0]}–{t['precision_ic95'][1]}, {t['tp'] + t['fp']} casos)"
              for s, t in m["subgeneros"].items() if t["tp"] + t["fp"] >= 5 and t["precision_ic95"][1] < techo]
    return R("aviso" if flojos else "ok", m["revisadas"],
             f"{m['revisadas']} filas ciegas revisadas, {len(m['subgeneros'])} subgéneros medidos, {len(m['desaparecidos'])} desaparecidos aparte", flojos)


@comprobacion
def acierto_jerarquico(c):
    """N9.105-2: acierto del subgénero principal y F1 jerárquica (subgénero, grupo, familia) frente a la muestra ciega revisada
    (`clasificacion_metricas.metricas`). Solo informa (severidad `vigila`): el detalle va a `docs/validacion.md`. Sin muestra revisada → sin datos."""
    from ..clasificacion_metricas import arbol_de_taxonomia, casos_desde_filas, doble_pasada, metricas
    casos = casos_desde_filas(leer_muestra(), c.discos)
    if not casos:
        return R("sin_datos", 0, "ninguna fila de la muestra ciega revisada con subgéneros esperados y disco clasificado")
    m = metricas(casos, arbol_de_taxonomia(c.tax_datos))
    ac = m["principal"]
    ic = wilson(round(ac["acierto"] * m["casos"]), m["casos"]) if isinstance(ac.get("acierto"), (int, float)) else None
    m["principal_ic95"] = ic
    dp = doble_pasada(leer_muestra(), subgeneros_de_taxonomia(c))     # N9.319: kappa entre dos pasadas de revisión (si hay segunda)
    m["doble_pasada"] = dp
    c.metricas_acierto = m
    return R("ok", m["casos"], f"{m['casos']} casos: acierto del principal {m['principal']['acierto']}"
             + (f" (intervalo 95 %: {ic[0]}–{ic[1]})" if ic else "") + f", F1 jerárquica {m['f1_jerarquica']['hF']}, "
             f"cobertura {m['abstencion']['cobertura']}" + (f"; kappa de la doble pasada {dp['kappa']} sobre {dp['filas']} filas" if dp["filas"] else "; sin segunda pasada"))


def _id_de_descartado(x: dict) -> str:
    return "fuera-" + re.sub(r"[^a-z0-9]+", "-", normalizar(f"{x.get('artista', '')} {x.get('titulo', '')}")).strip("-")[:90]


def construir_muestra_ciega(c, total: int | None = None) -> list[dict]:
    """N9.103-4.2: añade a data/revision_clasificacion.csv las filas de la muestra ciega (`conjunto` = prueba), SIN etiquetas
    esperadas: cada una lleva la predicción actual (`subgeneros`, `familias`, `prediccion`), `resultado` = por_revisar y `revision`
    vacía. Es repetible (semilla `validacion.muestra_semilla`) y no toca las filas que ya existen: si ya hay filas de prueba,
    completa hasta el total sin repetir discos. Reparto: primero los subgéneros más raros hasta `muestra_min_filas_subgenero`
    filas cada uno (un disco cuenta para todos los suyos), luego `muestra_min_fuera` descartados por género y el resto al azar
    entre los publicados. Los nombres de las filas «fuera» llevan en `nota` el motivo del descarte."""
    import random
    total = total or int(c.umb.get("muestra_total", 330))
    minimo, fuera_min = int(c.umb.get("muestra_min_filas_subgenero", 6)), int(c.umb.get("muestra_min_fuera", 40))
    rnd = random.Random(int(c.umb.get("muestra_semilla", 20261213)))
    filas = leer_muestra()
    for r in filas:
        r.setdefault("conjunto", "")
        r["conjunto"] = r["conjunto"] or "calibracion"
    ya = {r["id"] for r in filas} | {clave_nombre(r["artista"]) + "|" + clave_nombre(r["titulo"]) for r in filas}
    nuevas: list[dict] = []
    elegidos: set[str] = set()
    libre = lambda d: d["id"] not in ya and d["id"] not in elegidos and clave_nombre(d["artista"]) + "|" + clave_nombre(d["titulo"]) not in ya

    def fila(d, dentro=True, motivo=""):
        return {"id": d["id"], "artista": d["artista"], "titulo": d["titulo"], "subgeneros": "|".join(d.get("subgeneros") or []),
                "familias": "|".join(d.get("familias") or []), "resultado": "por_revisar", "nota": motivo, "esperado": "", "no_esperado": "",
                "familia_esperada": "", "familia_no_esperada": "", "fuera": "", "conjunto": "prueba",
                "prediccion": "dentro" if dentro else "fuera", "revision": ""}

    publicados = sorted((d for d in c.discos if libre(d)), key=lambda d: d["id"])
    ya_prueba = [r for r in filas if r["conjunto"] == "prueba"]
    cuenta = Counter(s for r in ya_prueba for s in _sp(r.get("subgeneros")))
    por_sub = defaultdict(list)
    for d in publicados:
        for sg in d.get("subgeneros") or []:
            por_sub[sg].append(d)
    for sg in sorted(subgeneros_de_taxonomia(c), key=lambda x: (len(por_sub[x]), x)):       # los más raros primero
        lista = por_sub[sg][:]
        rnd.shuffle(lista)
        for d in lista:
            if cuenta[sg] >= minimo:
                break
            if d["id"] in elegidos:
                continue
            elegidos.add(d["id"])
            nuevas.append(fila(d))
            for x in d.get("subgeneros") or []:
                cuenta[x] += 1
    n_fuera = sum(1 for r in ya_prueba if r.get("prediccion") == "fuera")
    en_web = {clave_nombre(d["artista"]) + "|" + clave_nombre(d["titulo"]) for d in c.discos}
    candidatos = []
    for x in c.descartados:
        m = str(x.get("motivo", ""))
        d = {"id": _id_de_descartado(x), "artista": x.get("artista", ""), "titulo": x.get("titulo", "")}
        if m.startswith(("otro género", "clasificación:")) and libre(d) and clave_nombre(d["artista"]) + "|" + clave_nombre(d["titulo"]) not in en_web:
            candidatos.append((d, m))
    candidatos.sort(key=lambda t: t[0]["id"])
    rnd.shuffle(candidatos)
    for d, m in candidatos:
        if n_fuera >= fuera_min:
            break
        if d["id"] in elegidos:
            continue
        elegidos.add(d["id"])
        nuevas.append(fila(d, False, "descartado: " + m[:120]))
        n_fuera += 1
    resto = [d for d in publicados if d["id"] not in elegidos]
    por_anio = defaultdict(list)                    # N9.319: el resto se reparte por año de salida (a turnos), no solo al azar
    for d in resto:
        por_anio[str(d.get("fecha", ""))[:4]].append(d)
    for lista in por_anio.values():
        rnd.shuffle(lista)
    anios = sorted(por_anio)
    while len(ya_prueba) + len(nuevas) < total and any(por_anio.values()):
        for a in anios:
            if por_anio[a] and len(ya_prueba) + len(nuevas) < total:
                nuevas.append(fila(por_anio[a].pop()))
    return filas + nuevas


def escribir_muestra(filas: list[dict]) -> None:
    with escribir(ruta(RUTA_MUESTRA), newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS_MUESTRA, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in filas:
            w.writerow({k: r.get(k, "") for k in COLUMNAS_MUESTRA})


RUTA_ALIAS = "data/revision_alias.csv"


COLUMNAS_ALIAS = ["alias", "subgenero", "id", "artista", "titulo", "etiquetas", "veredicto", "nota", "revisor"]


def _etiquetas_del_disco(d: dict) -> list[str]:
    out = []
    for e in (d.get("etiquetas_originales") or []) + (d.get("etiquetas_musicbrainz_bandcamp") or []):
        out += [t.strip() for t in re.split(r"\s*[,;/]\s*", e) if t.strip()]
    return out


def construir_revision_alias(c) -> list[dict]:
    """N9.103-4.5: para cada alias dudoso de `validacion.alias_dudosos` ({alias, subgenero}), `alias_revision_discos` discos al azar
    (semilla fija) que hoy tienen ese subgénero y traen ese alias entre sus etiquetas. `veredicto` queda VACÍO para la persona:
    `acierta` (el disco es de ese subgénero) o `falla`. No se mira nada más de la fila ni se inventa un veredicto."""
    import random
    rnd = random.Random(int(c.umb.get("muestra_semilla", 20261213)))
    n = int(c.umb.get("alias_revision_discos", 10))
    previas = {(r["alias"], r["id"]): r for r in leer_csv(RUTA_ALIAS)}
    filas = list(previas.values())
    for a in c.umb.get("alias_dudosos") or []:
        ya = [r for r in filas if r["alias"] == a["alias"]]
        cand = sorted((d for d in c.discos if a["subgenero"] in (d.get("subgeneros") or [])
                       and normalizar(a["alias"]) in {normalizar(t) for t in _etiquetas_del_disco(d)}
                       and (a["alias"], d["id"]) not in previas), key=lambda d: d["id"])
        rnd.shuffle(cand)
        for d in cand[:max(0, n - len(ya))]:
            filas.append({"alias": a["alias"], "subgenero": a["subgenero"], "id": d["id"], "artista": d["artista"], "titulo": d["titulo"],
                          "etiquetas": " | ".join(_etiquetas_del_disco(d))[:200], "veredicto": "", "nota": ""})
    return filas


@comprobacion
def alias_dudosos(c):
    """N9.103-4.5: cada alias dudoso (`validacion.alias_dudosos`) tiene su revisión en data/revision_alias.csv; los discos con
    `veredicto` (acierta | falla) dan el acierto del alias, y con al menos `alias_revisados_min` revisados y menos del
    `alias_acierto_min_pct` % (70) sale aviso: hay que quitar el alias o calificarlo. Sin veredictos todavía: sin datos."""
    filas = leer_csv(RUTA_ALIAS)
    lista = c.umb.get("alias_dudosos") or []
    if not lista:
        return R("sin_datos", detalle="validacion.alias_dudosos vacío en data/config.yaml")
    minimo, revisados_min = float(c.umb.get("alias_acierto_min_pct", 70)), int(c.umb.get("alias_revisados_min", 5))
    malos, revisados_total, sin_filas = [], 0, []
    for a in lista:
        propias = [r for r in filas if r["alias"] == a["alias"]]
        if not propias:
            sin_filas.append(a["alias"])
        hechos = [r for r in propias if (r.get("veredicto") or "").strip() in ("acierta", "falla")]
        revisados_total += len(hechos)
        if len(hechos) >= revisados_min:
            pct = round(100 * sum(1 for r in hechos if r["veredicto"].strip() == "acierta") / len(hechos), 1)
            if pct < minimo:
                malos.append(f"«{a['alias']}» → {a['subgenero']}: {pct} % de acierto en {len(hechos)} discos revisados (mínimo {minimo} %)")
    if sin_filas:
        return R("fallo", revisados_total, "alias dudosos sin filas en data/revision_alias.csv (python -m scraper.validar --alias)", sin_filas)
    if not revisados_total:
        return R("sin_datos", 0, f"{len(lista)} alias con {len(filas)} discos por revisar (columna `veredicto`)")
    return R("aviso" if malos else "ok", revisados_total, f"{revisados_total} discos de alias dudosos revisados", malos)


def etiquetas_dominantes(discos: list[dict], pct_max: float, minimo: int) -> list[tuple[str, int, float]]:
    """N9.542: etiquetas que, ellas solas, sostienen el género de demasiados discos (todas las usadas del disco son esa). Habría cazado a tiempo
    vaporwave, R&B y los muros de ruido: si una sola está mal traducida, mete de golpe cientos de discos ajenos."""
    from ..util import normalizar
    solas = Counter()
    for d in discos:
        ets = {normalizar(e["etiqueta"]) for e in d.get("evidencia") or [] if e.get("usada") and e.get("subgenero") and e.get("etiqueta")}
        if len(ets) == 1:
            solas[ets.pop()] += 1
    return [(e, n, round(100 * n / len(discos), 1)) for e, n in solas.most_common() if n >= minimo and 100 * n / len(discos) > pct_max]


@comprobacion
def generos_apoyados(c):
    """N9.542: ninguna etiqueta sostiene ella sola demasiados discos y hay pocos discos sin subgénero."""
    if not c.discos:
        return R("sin_datos", None, "sin discos")
    u = c.umb.get("generos_apoyados") or {}
    dom = etiquetas_dominantes(c.discos, float(u.get("etiqueta_sola_max_pct", 2)), int(u.get("minimo", 100)))
    nuestros = [d for d in c.discos if d.get("familias")] or c.discos      # los de otros géneros que entran por una lista de fin de año (N9.665) no cuentan
    sin = 100 * sum(1 for d in nuestros if not d.get("subgeneros")) / len(nuestros)
    tope = float(u.get("sin_subgenero_max_pct", 8))
    ej = [f"«{e}» sostiene ella sola {n} discos ({p} %)" for e, n, p in dom] + ([f"{sin:.1f} % de los discos sin subgénero (tope {tope:g} %)"] if sin > tope else [])
    return R("aviso" if ej else "ok", len(dom), f"etiquetas que sostienen solas demasiados discos; {sin:.1f} % sin subgénero", ej)


@comprobacion
def taxonomia_traducida(c):
    """Familias, grupos, nombres y descripciones de subgéneros con su texto en cada idioma (nombre_en, grupos_en,
    descripcion_en…). Desde el 5-dic los nombres de subgénero están en español («Country tradicional y honky-tonk»), así
    que cada uno necesita también su nombre en cada idioma."""
    idiomas = (c.config.get("web") or {}).get("idiomas") or ["es"]
    faltan = []
    for l in idiomas[1:]:
        for fk, fd in c.tax_datos["familias"].items():
            for campo in ("nombre", "nombre_corto"):
                if fd.get(campo) and not fd.get(f"{campo}_{l}"):
                    faltan.append(f"{l}: familia {fk} sin {campo}_{l}")
            gl = fd.get(f"grupos_{l}") or {}
            faltan += [f"{l}: grupo «{g}» de {fk} sin traducir" for g in fd["grupos"] if not gl.get(g)]
            for subs in fd["grupos"].values():
                faltan += [f"{l}: {sid} sin descripcion_{l}" for sid, sd in subs.items()
                           if sd.get("descripcion") and not sd.get(f"descripcion_{l}")]
                faltan += [f"{l}: {sid} sin nombre_{l}" for sid, sd in subs.items() if not sd.get(f"nombre_{l}")]
    return R("fallo" if faltan else "ok", len(faltan), "textos de la taxonomía sin traducir", faltan)


@comprobacion
def taxonomia_util(c):
    """R48 (5-dic): la lista de géneros está pensada para discos nuevos: cada subgénero tiene al menos
    `taxonomia_min_discos_subgenero` discos (si no, no ayuda a filtrar) y ninguna familia pasa de
    `taxonomia_max_pct_familia` % de los discos (una familia enorme no ayuda a elegir)."""
    pub = [d for d in _publicados(c) if d.get("familias")]
    if not pub:
        return R("sin_datos")
    fam, sub = (Counter(x for d in pub for x in d.get(k) or []) for k in ("familias", "subgeneros"))
    todos_ = _subgeneros_actuales(c.tax_datos)
    pocos = sorted(s for s in todos_ if sub[s] < int(c.umb.get("taxonomia_min_discos_subgenero", 10)))
    grandes = sorted(f for f, n in fam.items() if 100 * n / len(pub) > float(c.umb.get("taxonomia_max_pct_familia", 30)))
    malos = [f"familia con más del {c.umb.get('taxonomia_max_pct_familia', 30)} %: {f} ({fam[f]} de {len(pub)})" for f in grandes]
    malos += [f"subgénero con menos de {c.umb.get('taxonomia_min_discos_subgenero', 10)} discos: {s} ({sub[s]})" for s in pocos]
    return R("fallo" if malos else "ok", {"subgeneros_pocos": len(pocos), "familias_grandes": len(grandes)},
             f"{len(pocos)} de {len(todos_)} subgéneros con pocos discos; familias demasiado grandes: "
             f"{', '.join(grandes) or 'ninguna'}", malos)
