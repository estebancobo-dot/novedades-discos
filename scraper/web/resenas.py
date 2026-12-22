"""Reseñas, notas y puntuación: nota sobre 10, resumen, destacados, listas por medio, filtro de medios y puesto del año."""
from __future__ import annotations

import re
from ..util import normalizar



def etiquetas_visibles(d: dict, tax_obj, mapeo: dict, maximo: int = 10) -> list[str]:
    """Etiquetas de estilo que las fuentes dan al disco (como los descriptores de RYM o los estilos
    de AllMusic). Solo las que se sabe que son estilos musicales: alias de la taxonomía, genéricas
    o etiquetas ya mapeadas a un subgénero. Fuera lugares, personas, sellos y ruido de los feeds."""
    vistas, out = set(), []
    for e in d.get("etiquetas_originales", []) + d.get("etiquetas_musicbrainz_bandcamp", [])[:8]:
        n = normalizar(e)
        if not n or n in vistas or len(n) > 30:
            continue
        m = mapeo.get(n) or {}
        if not (n in tax_obj.alias or n in tax_obj.genericas or m.get("subgenero") not in (None, "", "ninguno", "pendiente")):
            continue
        vistas.add(n)
        out.append(e.strip().lower() if e.isupper() else e.strip())
        if len(out) >= maximo:
            break
    return out     # p. ej. https://usuario.github.io/novedades-discos/


def nota_10(texto: str | None) -> float | None:
    """Nota sobre 10. La normalización vive en UN solo sitio: `scraper.resenas.nota_10` (escalas, %, letras y dobles de data/medios.yaml)."""
    from ..resenas import nota_10 as _nota_10
    return _nota_10(texto, _medios())


def _medios() -> dict:
    from ..resenas import cargar_medios
    return cargar_medios()


def nota_agregada_disco(resenas: list[dict]) -> float | None:
    """Nota publicada del disco: `scraper.resenas.nota_agregada` (peso por medio y mínimo `notas.minimo_medios` de data/medios.yaml)."""
    from ..resenas import nota_agregada
    return nota_agregada(resenas, _medios())


def medios_filtro(discos: list[dict], salida: list[dict], cfg_fuentes: dict, minimo: int) -> list[dict]:
    """N9.62: los medios que reseñaron al menos `minimo` discos (data/config.yaml → web.filtro_medios.minimo_discos) para el filtro «Reseñado por».
    Devuelve [{"id", "n", "d"}] (más discos primero) y pone en cada disco de `salida` «medios»: los números de esa lista, que van en el índice."""
    # N9.560: se agrupa por medio (scraper.resenas.medio_id), no por la fuente que trajo la reseña. El id público sigue siendo el de su fuente
    # con más discos, así los enlaces ya compartidos (?medio=…) valen.
    from ..resenas import medio_id
    medios = _medios()
    por_medio: dict[str, dict[str, set]] = {}
    nombres, de_disco = {}, {}
    for d in discos:
        for r in d.get("resenas", []):
            if r.get("fuente"):
                mid = medio_id(r.get("nombre"), medios)
                por_medio.setdefault(mid, {}).setdefault(r["fuente"], set()).add(d["id"])
                nombres.setdefault(r["fuente"], nombre_publico(r["nombre"], cfg_fuentes.get(r["fuente"])))
                de_disco.setdefault(d["id"], set()).add(mid)
    total = {mid: len(set().union(*fs.values())) for mid, fs in por_medio.items()}
    publico = {mid: max(sorted(fs), key=lambda f: len(fs[f])) for mid, fs in por_medio.items()}
    elegidos = sorted((mid for mid, n in total.items() if n >= minimo), key=lambda mid: (-total[mid], publico[mid]))
    posicion = {mid: i for i, mid in enumerate(elegidos)}
    por_id = {i: sorted(posicion[mid] for mid in ms if mid in posicion) for i, ms in de_disco.items()}
    for x in salida:
        if por_id.get(x["id"]):
            x["medios"] = sorted(set(por_id[x["id"]]))
    return [{"id": publico[mid], "n": nombres[publico[mid]], "d": total[mid]} for mid in elegidos]


def puestos_del_anio(discos: list[dict], maximo: int) -> None:
    """«n.º X de AAAA» de cada disco (N9.80): puesto por puntos y, a igual puntuación, el más reciente primero; solo los `maximo`
    primeros de cada año. Va en el detalle del disco: así la ficha no baja el archivo del año entero (722 KB) para calcularlo.
    Debe coincidir con puestoAnio() de site/app.js (que lo calcula con el año cargado si el detalle no lo trae)."""
    por_anio: dict[str, list[dict]] = {}
    for d in discos:
        por_anio.setdefault(d["fecha"][:4], []).append(d)
    for ds in por_anio.values():
        orden = sorted(sorted(ds, key=lambda x: x["fecha"], reverse=True), key=lambda x: -(x.get("puntos") or 0))
        for i, x in enumerate(orden[:maximo]):
            if (x.get("puntos") or 0) > 0:
                x["puesto_anio"] = i + 1


def cita(d: dict, maximo: int = 200) -> dict | None:
    """La reseña con frase y mejor nota del disco: {f: frase, m: medio, n: nota de 10}."""
    con = [r for r in d.get("resenas", []) if r.get("frase")]
    if not con:
        return None
    r = max(con, key=lambda r: (nota_10(r.get("nota")) or -1, bool(r.get("url"))))
    f = r["frase"] if len(r["frase"]) <= maximo else r["frase"][:maximo].rsplit(" ", 1)[0] + "…"
    n = nota_10(r.get("nota"))
    return {"f": f, "m": r["nombre"], **({"n": round(n, 1)} if n is not None else {})}


# ------------------------------------------------------------------ RSS
def resumen(textos: list[str], cfg: dict, listas: set[str] | frozenset = frozenset()) -> list[str]:
    """Frases limpias para el "Resumen" de la ficha: fuera las citas de reseñas, la parte de tienda y los nombres de `listas` de fin de
    año, que ya tienen su sección (N9.569: 2.482 de 3.377 «resúmenes» eran «The 50 Best Albums of 2025»)."""
    cita = re.compile(cfg["resumen_cita_resena"]) if cfg.get("resumen_cita_resena") else None
    corte = re.compile(cfg["resumen_corte"]) if cfg.get("resumen_corte") else None
    out = []
    for t in textos:
        if len(t) <= 30 or t in listas or (cita and cita.search(t)):
            continue
        trozos = []
        for p in (x.strip() for x in t.split(";")):
            if corte and corte.search(p):
                break
            if p:
                trozos.append(p)
        txt = "; ".join(trozos[: int(cfg.get("resumen_max_trozos", 3))]).strip(" ;,")
        if len(txt) > 20:
            out.append(txt[0].upper() + txt[1:])
    return out[: int(cfg.get("resumen_max", 2))]


def nombre_publico(nombre: str | None, fuente: dict | None = None) -> str:
    """Nombre del medio para la web, sin la descripción interna de data/fuentes.yaml
    ("Angry Metal Guy – reseñas" → "Angry Metal Guy", "Dying Scene (punk)" → "Dying Scene").
    Si la fuente tiene `nombre_web`, se usa ese."""
    if fuente and fuente.get("nombre_web"):
        return str(fuente["nombre_web"])
    n = re.split(r"\s+[–—]\s+", nombre or "", maxsplit=1)[0]
    return re.sub(r"\s*\([^)]*\)\s*$", "", n).strip() or (nombre or "")


def _clave_disco(artista: str, titulo: str) -> tuple:
    return tuple(re.sub(r"\W", "", normalizar(x or "")) for x in (artista, titulo))


def listas_con_foto(por_lista: list[dict], indice: list[dict]) -> list[dict]:
    """N9.557: cada disco de una lista de fin de año que está en la web lleva también su id y su portada ([artista, título, id, portada]); los demás se quedan como estaban."""
    nuestros = {_clave_disco(x["artista"], x["titulo"]): x for x in indice if x.get("portada")}
    for li in por_lista:
        li["d"] = [[*d[:2], x["id"], x["portada"]] if (x := nuestros.get(_clave_disco(*d[:2]))) else d for d in li["d"]]
    return por_lista


def listas_por_medio(entradas: dict) -> list[dict]:
    """X28: de «disco → listas en las que sale» a «lista → discos»: [{"n": nombre, "d": [[artista, título], …]}], las más largas primero.
    N4.7: si la fuente da el puesto de todos sus discos, la lista sale en ese orden y lleva "o": 1 (los números son reales);
    si no, sale por orden alfabético y sin numerar."""
    por, puestos = {}, {}
    for e in entradas.values():
        for nombre in e.get("listas", []):
            por.setdefault(nombre, []).append([e["artista"], e["titulo"]])
            puestos.setdefault(nombre, []).append((e.get("puestos") or {}).get(nombre))
    salida = []
    for n, ds in sorted(por.items(), key=lambda kv: (-len(kv[1]), kv[0].lower())):
        con_puesto = all(p is not None for p in puestos[n])
        if con_puesto:
            ds = [d for _, d in sorted(zip(puestos[n], ds), key=lambda x: x[0])]
            salida.append({"n": n, "o": 1, "d": ds})
        else:
            salida.append({"n": n, "d": sorted(ds, key=lambda x: (x[0].lower(), x[1].lower()))})
    return salida


def es_destacado(notas: list[float], n_listas: int, media_global: float, peso: float, nota_min: float, listas_min: int) -> bool:
    """N4.11: la misma regla para todos los años: nota ponderada (bayesiana, como «Lo mejor») ≥ nota_min, o en listas_min o más listas."""
    ponderada = (sum(notas) + media_global * peso) / (len(notas) + peso) if notas else None
    return bool((ponderada is not None and ponderada >= nota_min) or n_listas >= listas_min)


def puntuacion(notas: list[float], n_listas: int, n_resenas: int, n_fuentes: int, destacado: bool,
               media_global: float = 7.0, peso_prior: float = 2.0) -> float:
    """Puntos para "lo mejor del año": nota media ponderada (bayesiana) + listas de fin de año
    + reseñas y fuentes (con tope) + destacado."""
    ponderada = (sum(notas) + peso_prior * media_global) / (len(notas) + peso_prior) if notas else 0
    # 11-dic: con una sola nota (o ninguna) las reseñas sin nota suman como mucho 2: «The Rub» (1 nota y 4 reseñas) pasaba por delante
    # de «O My Beloved» (11 notas de nota parecida) y rompía la prueba F5
    tope_resenas = 5 if len(notas) >= 2 else 2
    # N9.501 (22-dic): una sola reseña no basta para ganar a seis de nota parecida: no suma por «destacado» (salvo que esté en listas) y, si es
    # baja, la media general no la sube (un 5,0 suelto quedaba por encima de un 5,9 con diez reseñas)
    if len(notas) == 1:
        ponderada = min(ponderada, notas[0])
        destacado = destacado and n_listas > 0
    return round(ponderada + 1.5 * n_listas + 0.3 * min(n_resenas, tope_resenas) + 0.2 * min(n_fuentes, 5) + (1 if destacado else 0), 2)
