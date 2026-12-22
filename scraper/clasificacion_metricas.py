"""N9.105-2: métricas de clasificación contra la muestra revisada (funciones puras, sin red ni disco).

Un *caso* es {"id", "esperado": {subgéneros que la persona da por buenos}, "prediccion": [subgéneros del código, el principal primero]}.
El árbol (subgénero → grupo → familia) sale de `data/taxonomia.yaml` con `arbol_de_taxonomia`.
Predicción vacía = abstención (el código no se atreve): cuenta en la cobertura, no como fallo del acierto con abstención.
"""
from __future__ import annotations

from collections import defaultdict


def arbol_de_taxonomia(tax: dict) -> dict[str, tuple[str, str]]:
    """subgénero → (grupo, familia). El primer lugar donde aparece manda (un subgénero no está en dos familias)."""
    res: dict[str, tuple[str, str]] = {}
    for fk, f in tax["familias"].items():
        grupos = f["grupos"]
        items = grupos.items() if isinstance(grupos, dict) else enumerate(grupos)
        for gk, g in items:
            for s in g:
                res.setdefault(s, (f"{fk}/{gk}", fk))
    return res


def _nivel(subs, arbol: dict, nivel: str) -> set:
    """Proyecta subgéneros al nivel pedido; los ids fuera del árbol se ignoran."""
    i = {"grupo": 0, "familia": 1}.get(nivel)
    if nivel == "subgenero":
        return {s for s in subs if s in arbol}
    return {arbol[s][i] for s in subs if s in arbol}


def _f1(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": round(p, 4), "recuerdo": round(r, 4), "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0}


def acierto_principal(casos: list[dict]) -> dict:
    """El primer subgénero predicho es uno de los esperados. Sin predicción cuenta como fallo (para eso está `con_abstencion`)."""
    n = len(casos)
    ok = sum(1 for c in casos if c["prediccion"] and c["prediccion"][0] in set(c["esperado"]))
    return {"n": n, "bien": ok, "acierto": round(ok / n, 4) if n else None}


def f1_por_nivel(casos: list[dict], arbol: dict) -> dict:
    """F1 (micro) de subgénero, grupo y familia: los conjuntos predicho y esperado se proyectan al nivel y se cuentan juntos."""
    res = {}
    for nivel in ("subgenero", "grupo", "familia"):
        tp = fp = fn = 0
        for c in casos:
            p, e = _nivel(c["prediccion"], arbol, nivel), _nivel(c["esperado"], arbol, nivel)
            tp, fp, fn = tp + len(p & e), fp + len(p - e), fn + len(e - p)
        res[nivel] = _f1(tp, fp, fn)
    return res


def f1_jerarquica(casos: list[dict], arbol: dict) -> dict:
    """hP/hR/hF de Kiritchenko: cada conjunto se amplía con sus antepasados (grupo y familia) y se mide la intersección.
    Da crédito parcial al acertar la familia aunque falle el subgénero."""
    def ampliar(subs):
        out = set()
        for s in subs:
            if s in arbol:
                out |= {("s", s), ("g", arbol[s][0]), ("f", arbol[s][1])}
        return out
    inter = pred = esp = 0
    for c in casos:
        p, e = ampliar(c["prediccion"]), ampliar(c["esperado"])
        inter, pred, esp = inter + len(p & e), pred + len(p), esp + len(e)
    hp, hr = (inter / pred if pred else 0.0), (inter / esp if esp else 0.0)
    return {"hP": round(hp, 4), "hR": round(hr, 4), "hF": round(2 * hp * hr / (hp + hr), 4) if hp + hr else 0.0}


def acierto_por_familia(casos: list[dict], arbol: dict) -> dict:
    """Por familia esperada: cuántos casos y en cuántos sale esa familia entre los géneros puestos. (N9.541: antes solo se miraba el principal, y un
    disco de rock y metal bien puesto en las dos contaba como fallo en una: rock salía 42 % y es 90 %.)"""
    t = defaultdict(lambda: [0, 0])
    for c in casos:
        fams = sorted(_nivel(c["esperado"], arbol, "familia"))
        if not fams:
            continue
        pf = _nivel(c["prediccion"], arbol, "familia")
        for f in fams:
            t[f][0] += 1
            t[f][1] += 1 if f in pf else 0
    return {f: {"n": n, "bien": b, "acierto": round(b / n, 4)} for f, (n, b) in sorted(t.items())}


def con_abstencion(casos: list[dict]) -> dict:
    """Cobertura (casos con predicción) y acierto del principal solo sobre los que el código se atrevió a clasificar."""
    resp = [c for c in casos if c["prediccion"]]
    ok = sum(1 for c in resp if c["prediccion"][0] in set(c["esperado"]))
    n = len(casos)
    return {"n": n, "respondidos": len(resp), "abstenciones": n - len(resp),
            "cobertura": round(len(resp) / n, 4) if n else None,
            "acierto_sobre_respondidos": round(ok / len(resp), 4) if resp else None}


def metricas(casos: list[dict], arbol: dict) -> dict:
    """Todo junto. Los casos sin `esperado` (sin revisar) se descartan y se cuentan aparte."""
    validos = [c for c in casos if c.get("esperado")]
    return {"casos": len(validos), "sin_esperado": len(casos) - len(validos),
            "principal": acierto_principal(validos), "f1_nivel": f1_por_nivel(validos, arbol),
            "f1_jerarquica": f1_jerarquica(validos, arbol), "por_familia": acierto_por_familia(validos, arbol),
            "abstencion": con_abstencion(validos)}


def casos_desde_filas(filas: list[dict], discos: list[dict], conjunto: str = "prueba") -> list[dict]:
    """Adaptador: filas revisadas de data/revision_clasificacion.csv + discos clasificados → casos. Solo filas con lista
    completa de subgéneros esperados (las «fuera» y las por revisar quedan fuera: no tienen subgénero que medir)."""
    from .validar import _indices, disco_de_fila, verdad_de_fila
    por_id, por_clave = _indices(discos)
    casos = []
    for r in filas:
        if ((r.get("conjunto") or "calibracion").strip() or "calibracion") != conjunto:
            continue
        v = verdad_de_fila(r)
        if v is None or v["fuera"] or not v["pos"]:
            continue
        d = disco_de_fila(r, por_id, por_clave)
        if d is None:
            continue
        casos.append({"id": r["id"], "esperado": set(v["pos"]), "prediccion": list(d.get("subgeneros") or [])})
    return casos


def kappa_cohen(pasada1: dict[str, set], pasada2: dict[str, set], universo) -> dict:
    """N9.319: acuerdo entre dos pasadas de revisión independientes (kappa de Cohen). Cada par (fila, subgénero del universo) es una
    decisión sí/no; solo cuentan las filas que tienen las dos pasadas. kappa None si no hay filas comunes o el acuerdo esperado es 1."""
    comunes = sorted(set(pasada1) & set(pasada2))
    uni = sorted(universo)
    n = len(comunes) * len(uni)
    if not n:
        return {"filas": len(comunes), "kappa": None, "acuerdo": None}
    a = [(s in pasada1[i], s in pasada2[i]) for i in comunes for s in uni]
    po = sum(x == y for x, y in a) / n
    p1, p2 = sum(x for x, _ in a) / n, sum(y for _, y in a) / n
    pe = p1 * p2 + (1 - p1) * (1 - p2)
    return {"filas": len(comunes), "acuerdo": round(po, 3), "kappa": None if pe >= 1 else round((po - pe) / (1 - pe), 3)}


def doble_pasada(filas: list[dict], universo, conjunto: str = "prueba") -> dict:
    """Kappa entre `esperado` (1.ª pasada, o lo que dio por bueno `revision`) y `esperado_2` (2.ª pasada independiente; «fuera» = ninguno)."""
    from .validar import _sp, verdad_de_fila
    p1, p2 = {}, {}
    for r in filas:
        if ((r.get("conjunto") or "calibracion").strip() or "calibracion") != conjunto or not (r.get("esperado_2") or "").strip():
            continue
        v = verdad_de_fila(r)
        if v is None:
            continue
        p1[r["id"]] = set() if v["fuera"] else set(v["pos"])
        p2[r["id"]] = set() if r["esperado_2"].strip() == "fuera" else _sp(r["esperado_2"])
    return kappa_cohen(p1, p2, universo)
