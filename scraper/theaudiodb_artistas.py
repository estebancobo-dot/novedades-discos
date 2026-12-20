"""N9.103-5.9: ¿se queda TheAudioDB como segunda opinión de los campos de artista? Se decide midiendo, no a ojo.

Qué hay aquí (sin red): `campos(respuesta)` normaliza la ficha de TheAudioDB (`search.php?s=`, clave pública 123) a {pais, inicio, fin,
genero, bio}; `acierto(pares)` calcula la TABLA DE ACIERTO frente a MusicBrainz (cobertura, acuerdo de país y de año de inicio, y
cuántos artistas sin país/inicio en MusicBrainz ganarían un dato) y `decision(tabla, umbrales)` aplica la regla escrita en
`data/config.yaml → artistas.theaudiodb_decision`. La muestra medida se guarda en tests/fixtures/theaudiodb_muestra.json y la prueba
reproduce la tabla y la decisión.

TheAudioDB ya se usa en `enriquecer.py` SOLO para género/estilo cuando lo demás no resolvió el subgénero (E4: 1.080 discos). Esta
medida es otra cosa: país, año de inicio y biografía del ARTISTA. Nada se borra por esta medida."""
from __future__ import annotations

from collections import Counter

# Umbrales por defecto (se pueden cambiar en data/config.yaml → artistas.theaudiodb_decision)
UMBRALES = {"acuerdo_pais_min": 95.0, "acuerdo_inicio_min": 80.0, "ganancia_pais_min": 10.0}   # % de los artistas SIN país en MusicBrainz a los que TheAudioDB daría uno


def _anio(v) -> str | None:
    v = str(v or "").strip()
    return v if v.isdigit() and len(v) == 4 and v != "0000" else None


def campos(a: dict | None) -> dict:
    """{pais (ISO), inicio, fin, genero, bio} de un artista de TheAudioDB. Lo vacío o «0» no se pone."""
    if not a:
        return {}
    pais = (a.get("strCountryCode") or "").strip().upper()
    genero = list(dict.fromkeys(x.strip() for x in (a.get("strGenre"), a.get("strStyle")) if x and x.strip()))
    out = {"pais": pais if len(pais) == 2 and pais.isalpha() else None, "inicio": _anio(a.get("intFormedYear")),
           "fin": _anio(a.get("intDiedYear")), "genero": genero or None, "bio": True if a.get("bio") else None}
    return {k: v for k, v in out.items() if v}


def acierto(filas: list[dict], similitud=None, umbral_nombre: float = 0.86) -> dict:
    """filas = [{"nombre", "mb": {pais, inicio, fin, tipo}, "tadb": ficha o None}]. Una ficha cuenta SOLO si el nombre se parece
    (misma regla que `enriquecer.theaudiodb`: similitud ≥ 0,86); si no, es «encontrado con otro nombre» = no cuenta como acierto."""
    if similitud is None:
        from .util import similitud
    c: Counter = Counter()
    for f in filas:
        c["artistas"] += 1
        t = f.get("tadb")
        if not t:
            continue
        c["encontrados"] += 1
        if similitud(t.get("strArtist"), f["nombre"]) < umbral_nombre:
            c["otro_nombre"] += 1
            continue
        c["validos"] += 1
        wd, mb = campos(t), f.get("mb") or {}
        for k in ("pais", "inicio"):
            if k == "inicio" and mb.get("tipo") == "Person":
                # Para una persona MusicBrainz guarda el nacimiento y TheAudioDB el inicio de su carrera: no son lo mismo (medido: 36 %).
                c["inicio_persona_distinto_sentido"] += bool(wd.get(k) and mb.get(k))
                continue
            if wd.get(k) and mb.get(k):
                c[k + "_comparables"] += 1
                c[k + "_iguales"] += wd[k] == mb[k]
            if wd.get(k) and not mb.get(k):
                c[k + "_nuevo"] += 1
        c["con_genero"] += "genero" in wd
        c["con_bio"] += "bio" in wd
    n = c["artistas"] or 1
    sin_pais = sum(1 for f in filas if not (f.get("mb") or {}).get("pais"))
    res = {"artistas": c["artistas"], "encontrados": c["encontrados"], "otro_nombre": c["otro_nombre"], "validos": c["validos"],
           "cobertura_pct": round(100 * c["validos"] / n, 1), "con_genero": c["con_genero"], "con_bio": c["con_bio"],
           "inicio_personas_no_comparado": c["inicio_persona_distinto_sentido"], "sin_pais_mb": sin_pais,
           "pais_nuevo_pct_de_sin_pais": round(100 * c["pais_nuevo"] / sin_pais, 1) if sin_pais else None}
    for k in ("pais", "inicio"):
        comp, ig = c[k + "_comparables"], c[k + "_iguales"]
        res[k] = {"comparables": comp, "iguales": ig, "acuerdo": round(100 * ig / comp, 1) if comp else None, "nuevo": c[k + "_nuevo"]}
    return res


def decision(tabla: dict, umbrales: dict | None = None) -> dict:
    """«guardar» como segunda opinión (país/año) solo si el acuerdo de país y de inicio (de grupos) llega a su mínimo Y aporta país
    a una parte suficiente de los artistas sin país; si no, «solo_genero» (lo que ya hace enriquecer.py). Nunca «quitar»
    automáticamente: quitar exige que lo confirme una persona. Los umbrales son una elección de quien escribió la regla, no un dato."""
    u = {**UMBRALES, **(umbrales or {})}
    ap, ai = tabla["pais"]["acuerdo"], tabla["inicio"]["acuerdo"]
    ok_pais = ap is not None and ap >= u["acuerdo_pais_min"]
    ok_inicio = ai is not None and ai >= u["acuerdo_inicio_min"]
    g = tabla.get("pais_nuevo_pct_de_sin_pais")
    ok_ganancia = g is not None and g >= u["ganancia_pais_min"]
    motivo = (f"acuerdo de país {ap} % (mín. {u['acuerdo_pais_min']}), de inicio de grupos {ai} % (mín. {u['acuerdo_inicio_min']}), "
              f"país nuevo para el {g} % de los sin país (mín. {u['ganancia_pais_min']})")
    if ok_pais and ok_inicio and ok_ganancia:
        return {"decision": "guardar_segunda_opinion", "motivo": motivo}
    return {"decision": "solo_genero", "motivo": motivo}
