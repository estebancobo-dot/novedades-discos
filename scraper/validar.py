"""Validación automática de todas las capas: python -m scraper.validar

Para cada requisito de data/requisitos.yaml ejecuta sus comprobaciones (funciones de este módulo, o
resultados de la prueba en navegador "web:NOMBRE" leídos de data/validacion_web.json) y escribe:
  - data/validacion.json: estado de cada comprobación, requisito y capa;
  - docs/validacion.md: el mismo resultado para leer (semáforo por capa, fallos y por qué);
  - data/historial_validacion.json: cifras de cada ejecución, para ver saltos semana a semana.
Estados: ok · aviso · fallo · sin_datos (no se puede medir todavía) · sin_comprobar (no hay comprobación).
Umbrales en data/config.yaml → validacion. Nada se revisa a mano: todo sale de los datos."""
from __future__ import annotations

import csv
import datetime as dt
import functools
import glob
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from functools import cached_property

import yaml

from .ficheros import escribir
from .clasificar import Taxonomia, cargar_mapeo, etiquetas_de
from .config import RAIZ, cargar_config, cargar_yaml, codigo_web, ruta
from .consolidar import canon, publicables
from .http import guardar_json
from .util import clave_nombre, normalizar

ORDEN = {"fallo": 0, "aviso": 1, "sin_datos": 2, "sin_comprobar": 3, "ok": 4}
ICONO = {"ok": "🟢", "aviso": "🟡", "fallo": "🔴", "sin_datos": "⚪", "sin_comprobar": "⚫"}
NOMBRE_ESTADO = {"ok": "cumple", "aviso": "aviso", "fallo": "no cumple", "sin_datos": "sin datos todavía",
                 "sin_comprobar": "sin comprobación automática"}
COMPROBACIONES = {}


def comprobacion(f):
    COMPROBACIONES[f.__name__] = f
    return f


def sobre_discos(f):
    """N9.103-7.3: una comprobación que recorre los discos NO puede dar «ok» sin discos (0 fallos de 0 casos no mide nada):
    sin discos devuelve «sin datos». Va por debajo de `@comprobacion`."""
    @functools.wraps(f)
    def envuelta(c):
        if not c.discos:
            return R("sin_datos", 0, "no hay discos que comprobar (sin datos no hay «ok»)")
        return f(c)
    return envuelta


def R(estado: str, valor=None, detalle: str = "", ejemplos: list | None = None) -> dict:
    return {"estado": estado, "valor": valor, "detalle": detalle, "ejemplos": (ejemplos or [])[:10]}


def _leer(rel, defecto=None):
    p = ruta(rel)
    if not os.path.exists(p):
        return defecto
    with open(p, encoding="utf-8") as f:
        return json.load(f) if p.endswith(".json") else f.read()


def _subgeneros_actuales(tax: dict) -> dict:
    """id de subgénero → familia, de data/taxonomia.yaml."""
    res = {}
    for fk, f in tax["familias"].items():
        grupos = f["grupos"]
        for g in (grupos.values() if isinstance(grupos, dict) else grupos):
            for s in g:
                res.setdefault(s, fk)
    return res


class Contexto:
    """Todo lo que miran las comprobaciones, cargado una vez."""

    def __init__(self):
        self.config = cargar_config()
        self.umb = self.config.get("validacion") or {}
        self.rutas = self.config["rutas"]
        self.tax_datos = cargar_yaml(self.rutas["taxonomia"])
        self.tax = Taxonomia(self.tax_datos)
        self.fuentes = {f["id"]: f for f in cargar_yaml(self.rutas["fuentes"])["fuentes"]}
        # N9.478: se valida lo que enseña la web; lo que la regla ya deja fuera al generarla se cuenta aparte (hasta que `clasificar` lo descarte)
        self.discos, self.no_discos = publicables(_leer(self.rutas["discos"], []) or [], self.config)
        self.descartados = _leer(self.rutas["descartados"], []) or []
        self.estado_fuentes = _leer(self.rutas["estado_fuentes"], {}) or {}
        self.mapeo = cargar_mapeo(ruta(self.rutas["mapeo_etiquetas"]))
        self.web = _leer("site/data/discos.json", {}) or {}
        self.web_pruebas = _leer("data/validacion_web.json", {}) or {}
        self.hoy = dt.date.today()

    @cached_property
    def fichas(self) -> dict:
        """El detalle de cada ficha publicada (site/data/d/<id>.json), leído una sola vez para todas las comprobaciones."""
        res = {}
        for p in glob.glob(ruta("site/data/d/*.json")):
            with open(p, encoding="utf-8") as f:
                res[os.path.basename(p)[:-5]] = json.load(f)["f"]
        return res


# ---------------------------------------------------------------- alcance y reglas
@comprobacion
def familias_presentes(c):
    cuenta = Counter(f for d in c.discos for f in d.get("familias", []))
    minimo = int(c.umb.get("discos_min_por_familia", 20))
    pocas = {f: cuenta.get(f, 0) for f in c.tax_datos["familias"] if cuenta.get(f, 0) < minimo}
    return R("fallo" if pocas else "ok", dict(cuenta), f"mínimo {minimo} por familia",
             [f"{f}: {n}" for f, n in pocas.items()])


@comprobacion
@sobre_discos
def solo_ingles(c):
    permitidos = set(c.config["reglas"].get("idiomas_permitidos", ["eng"])) | {"zxx", "mul"}
    malos = [d for d in c.discos if d.get("idioma") and d["idioma"] not in permitidos]
    sin = sum(1 for d in c.discos if not d.get("idioma"))
    return R("fallo" if malos else ("aviso" if sin > len(c.discos) * 0.5 else "ok"), len(malos),
             f"{sin} discos sin idioma verificado", [f"{d['artista']} – {d['titulo']} ({d['idioma']})" for d in malos])


@comprobacion
@sobre_discos
def sin_ep(c):
    tope = int(c.config["reglas"].get("pistas_max_ep", 6))
    # la misma regla que la recogida: el tipo de MusicBrainz/Deezer manda; sin tipo, el nº de pistas
    malos = [d for d in c.discos if (d.get("tipo") or "").lower() in ("ep", "single")
             or (not d.get("tipo") and d.get("pistas") and d["pistas"] <= tope and not d.get("tipo_verificado"))]
    return R("fallo" if malos else "ok", len(malos), f"EP, sencillos o ≤ {tope} pistas entre los discos",
             [f"{d['artista']} – {d['titulo']} ({d.get('tipo') or ''} {d.get('pistas') or ''} pistas)" for d in malos])


@comprobacion
def descartes_con_resenas(c):
    """V3: un disco descartado que reseñan dos o más fuentes especializadas suele ser un error de una regla
    (Deezer da el sencillo de adelanto, un género mal leído…). Aviso con la lista; el idioma no cuenta."""
    rol = lambda f: (c.fuentes.get(f.split(":")[0]) or {}).get("rol")
    raros = [x for x in c.descartados
             if sum(1 for f in set(x.get("fuentes", [])) if rol(f) == "resena") >= 2
             and not re.match(r"((clasificación: )?idioma|fuera de la ventana|mencionado solo antes|no es nuevo|clasificación: no es un disco nuevo|clasificación: fuera de la ventana)", x["motivo"])]
    # los ya revisados (data/revision_descartes.csv, con sus pruebas) no vuelven a avisar; los nuevos, sí
    p = ruta("data/revision_descartes.csv")
    revisados = set()
    if os.path.exists(p):
        with open(p, encoding="utf-8", newline="") as f:
            revisados = {(clave_nombre(r["artista"]), clave_nombre(r["titulo"])) for r in csv.DictReader(f)}
    pendientes = [x for x in raros if (clave_nombre(x["artista"]), clave_nombre(x["titulo"])) not in revisados]
    return R("aviso" if pendientes else "ok", len(pendientes),
             f"descartados con 2 o más reseñas especializadas sin revisar (revisar la regla); {len(raros) - len(pendientes)} ya revisados",
             [f"{x['artista']} – {x['titulo']}: {x['motivo'][:60]}" for x in pendientes])


@comprobacion
def registros_danados(c):
    """N9.81-C-T-C1: cuenta los candidatos que `clasificar` apartó con el motivo «clasificación: registro dañado» (sin artista,
    título o fecha, o que fallaron al clasificarse). Un disco así no para la carga, pero tampoco debe pasar sin que se vea."""
    malos = [x for x in c.descartados if x.get("motivo") == "clasificación: registro dañado"]
    return R("aviso" if malos else "ok", len(malos), f"{len(malos)} registros dañados apartados por clasificar (candidatos con datos rotos)",
             [f"{x.get('artista')} – {x.get('titulo')}: {str(x.get('error'))[:80]}" for x in malos[:20]])


@comprobacion
def descartes_revisados_sin_publicar(c):
    """Un disco cuyo descarte se revisó a mano y era correcto (data/revision_descartes.csv) no puede estar en la web
    (nació del caso The Darkness – Crock of Hits, un recopilatorio publicado a pesar de la revisión)."""
    p = ruta("data/revision_descartes.csv")
    if not os.path.exists(p):
        return R("sin_datos")
    with open(p, encoding="utf-8", newline="") as f:
        malos = {(clave_nombre(r["artista"]), clave_nombre(r["titulo"])): f"{r['artista']} – {r['titulo']} ({r['motivo_real']})"
                 for r in csv.DictReader(f) if r.get("veredicto") == "descarte correcto"}
    publicados = {(clave_nombre(d["artista"]), clave_nombre(d["titulo"])) for d in c.discos}
    dentro = [v for k, v in malos.items() if k in publicados]
    return R("fallo" if dentro else "ok", len(dentro), f"{len(malos)} descartes revisados a mano; los publicados son errores", dentro)


@comprobacion
def titulos_de_noticia(c):
    """R41: en la web solo hay discos. Fallo si pasa algo que la regla reglas.no_es_disco descarta; aviso con
    ejemplos si aparecen palabras de titular (validacion.titulos_sospechosos), para ampliar la regla."""
    rx_regla = re.compile(c.config["reglas"]["no_es_disco"]) if c.config["reglas"].get("no_es_disco") else None
    rx_sosp = re.compile(c.umb["titulos_sospechosos"]) if c.umb.get("titulos_sospechosos") else None
    texto = lambda d: f"{d['artista']} – {d['titulo']}"
    colados = [texto(d) for d in c.discos if rx_regla and rx_regla.search(texto(d))]
    dudosos = [texto(d) for d in c.discos if rx_sosp and rx_sosp.search(texto(d)) and texto(d) not in colados]
    if colados:
        return R("fallo", len(colados), "titulares de noticia publicados como discos", colados)
    fuera = [texto(d) for d in getattr(c, "no_discos", [])]
    if fuera:
        return R("aviso", len(fuera), "no son discos o repiten identificador: siguen en los datos y la web ya los deja fuera (los quitará la próxima clasificación)", fuera)
    return R("aviso" if dudosos else "ok", len(dudosos), "títulos con palabras de titular (revisar si son discos)", dudosos)


@comprobacion
@sobre_discos
def sin_reediciones(c):
    rx = [re.compile(x) for x in (c.config["reglas"].get("reedicion"), (c.config.get("consolidacion") or {}).get("titulo_no_nuevo")) if x]
    malos = [d for d in c.discos if any(r.search(d["titulo"]) for r in rx)]
    return R("fallo" if malos else "ok", len(malos), "títulos de reedición o edición especial entre los discos",
             [f"{d['artista']} – {d['titulo']}" for d in malos])


@comprobacion
def ventana_y_meses(c):
    ventana = c.estado_fuentes.get("ventana") or []
    fuera = [d for d in c.discos if ventana and not (ventana[0] <= d["fecha"] <= ventana[1])]
    minimo = int(c.umb.get("discos_min_por_mes", 30))
    por_mes = Counter(d["fecha"][:7] for d in c.discos)
    pocos = []
    for anio in c.config["ventana"].get("anios_completos") or []:
        for m in range(1, 13):
            k = f"{anio}-{m:02d}"
            if k <= c.hoy.isoformat()[:7] and por_mes.get(k, 0) < minimo:
                pocos.append(f"{k}: {por_mes.get(k, 0)}")
    estado = "fallo" if fuera else ("aviso" if pocos else "ok")
    return R(estado, dict(sorted(por_mes.items())), f"ventana {ventana}; mínimo {minimo} por mes",
             [f"fuera: {d['artista']} – {d['titulo']} ({d['fecha']})" for d in fuera] + pocos)


# ---------------------------------------------------------------- clasificación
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
            if any(validas & set(c.tax.sub[s]["familias"]) for s in d["subgeneros"] if s in c.tax.sub):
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
    `correcto` = una persona confirma que subgeneros/familias/prediccion de la fila son lo que debía salir;
    `corregido` = una persona ha rellenado `esperado` (lista COMPLETA de subgéneros correctos), `familia_esperada` y/o `fuera`.
    `revisor` (13-dic): quién rellenó la revisión; «claude» = revisión automática contra los datos, NO humana (no la lee la medición)."""
    p = ruta(RUTA_MUESTRA)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def verdad_de_fila(r: dict) -> dict | None:
    """Lo que una persona dio por bueno en una fila: {fuera, pos, neg, fpos, fneg, completa} o None si está por revisar.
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
    """Por qué la clasificación actual no coincide con lo que dio por bueno la persona (vacío = bien)."""
    subs, fams = (set(d.get("subgeneros", [])), set(d.get("familias", []))) if d else (set(), set())
    if v["fuera"]:
        return ["debía quedar fuera"] if d else []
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
    """Acierto de la clasificación contra lo que una persona revisó (data/revision_clasificacion.csv), disco a disco, cada semana.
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
            fuera["tp" if not d else "fn"] += 1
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
    from .clasificacion_metricas import arbol_de_taxonomia, casos_desde_filas, doble_pasada, metricas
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


def leer_csv(rel: str) -> list[dict]:
    p = ruta(rel)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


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


def _familias_de_texto(c, texto: str) -> set[str]:
    """Familias que nombra un texto de géneros ("Americana, alt-country, folk rock") según la taxonomía,
    sus genéricas y la tabla de etiquetas."""
    fams = set()
    for trozo in re.split(r"\s*[,;/]\s*", texto or ""):
        n = normalizar(trozo)
        subs = set(c.tax.alias.get(n, ()))
        v = c.mapeo.get(n)
        if v and v["subgenero"] not in ("pendiente", "ninguno", ""):
            subs |= set(v["subgenero"].split("|"))
        for s in subs:
            if s in c.tax.sub and not c.tax.sub[s]["frontera"]:
                fams |= set(c.tax.sub[s]["familias"])
        if n in c.tax.genericas:
            fams.add(c.tax.genericas[n])
    return fams


@comprobacion
def acuerdo_wikipedia(c):
    """¿Coincide la familia que damos con el género que pone Wikipedia para ese disco? (Wikipedia también
    es una de nuestras fuentes, así que no es del todo independiente: sirve para detectar desvíos.)"""
    p = ruta(os.path.join(c.rutas.get("cache_lecturas", "data/cache/lecturas"), "wikipedia.json"))
    if not os.path.exists(p):
        return R("sin_datos")
    items = json.load(open(p, encoding="utf-8")).get("items", [])
    por_clave = {(normalizar(d["artista"]), canon(d["titulo"]).replace(" ", "")): d for d in c.discos}
    total = bien = 0
    malos = []
    for it in items:
        d = por_clave.get((normalizar(it.get("artista")), canon(it.get("titulo")).replace(" ", "")))
        esperadas = _familias_de_texto(c, it.get("genero"))
        if not d or not esperadas:
            continue
        total += 1
        if esperadas & set(d.get("familias", [])):
            bien += 1
        else:
            malos.append(f"{d['artista']} – {d['titulo']}: Wikipedia «{it.get('genero')}», aquí {d.get('familias')}")
    if not total:
        return R("sin_datos")
    pct = round(100 * bien / total, 1)
    minimo = float(c.umb.get("acuerdo_wikipedia_min_pct", 85))
    return R("ok" if pct >= minimo else "fallo", pct, f"{bien} de {total} discos con la familia que indica Wikipedia; mínimo {minimo} %", malos)


# ---------------------------------------------------------------- fuentes
@comprobacion
def fuentes_estado(c):
    est = c.estado_fuentes.get("fuentes") or {}
    if not est:
        return R("sin_datos")
    malas = {k: v for k, v in est.items() if v.get("estado") != "ok"}
    pct = round(100 * (len(est) - len(malas)) / len(est), 1)
    minimo = float(c.umb.get("fuentes_ok_min_pct", 90))
    return R("ok" if pct >= minimo else "fallo", pct, f"{len(est) - len(malas)} de {len(est)} fuentes leídas bien",
             [f"{v.get('nombre', k)}: {v.get('estado')} {v.get('detalle', '')[:80]}" for k, v in malas.items()])


@comprobacion
def fuentes_por_familia(c):
    """R15 (K6): 5 fuentes especializadas por familia. Cuentan las activas y las candidatas ya probadas y descartadas con
    su motivo (data/fuentes_candidatas.yaml: robots.txt, 403, 404, sin artista y título…): buscar y proponer es el encargo
    (Q008). Fallo si una candidata «activada» no está en fuentes.yaml, o una «descartada» no trae su motivo."""
    minimo = int(c.umb.get("fuentes_min_por_familia", 5))
    cuenta, probadas = Counter(), Counter()
    for f in c.fuentes.values():
        if f.get("activa", True) is False:
            continue
        for fam in ([f.get("familia")] + [f.get("familia_sin_subgenero")]):
            if fam in c.tax_datos["familias"]:
                cuenta[fam] += 1
    mal = []
    for x in ((_leer_yaml("data/fuentes_candidatas.yaml") or {}).get("candidatas") or []):
        if x["resultado"] == "activada":
            if x.get("id") not in c.fuentes:
                mal.append(f"{x['nombre']}: dice activada pero «{x.get('id')}» no está en fuentes.yaml")
        elif x["resultado"] == "descartada":
            if not x.get("motivo"):
                mal.append(f"{x['nombre']}: descartada sin motivo")
            else:
                probadas[x["familia"]] += 1
    pocas = [f"{fam}: {cuenta.get(fam, 0)} activas + {probadas.get(fam, 0)} probadas y descartadas"
             for fam in c.tax_datos["familias"] if cuenta.get(fam, 0) + probadas.get(fam, 0) < minimo]
    if mal:
        return R("fallo", len(mal), "candidatas de fuentes mal anotadas", mal)
    return R("aviso" if pocas else "ok", {"activas": dict(cuenta), "descartadas": dict(probadas)},
             f"fuentes especializadas por familia (mínimo {minimo} entre activas y probadas con motivo)", pocas)


@comprobacion
def ritmo_peticiones(c):
    iv = c.config["peticiones"].get("intervalos") or {}
    bc = max([v for k, v in iv.items() if "bandcamp" in k] or [0])
    mb = max([v for k, v in iv.items() if "musicbrainz" in k] or [0])
    ok = bc >= 4.0 and mb >= 1.0
    return R("ok" if ok else "fallo", {"bandcamp": bc, "musicbrainz": mb}, "Bandcamp ≥ 4 s, MusicBrainz ≥ 1 s")


@comprobacion
def tamano_ficheros(c):
    """N9.84/A12, N9.309: ningún fichero de datos se acerca al bloqueo de GitHub (100 MiB): aviso al 85 % (85 MiB), fallo al 95 %. Umbrales en `validacion.tamano_ficheros`."""
    u = {"limite_mib": 100, "aviso_pct": 85, "fallo_pct": 95, **(c.umb.get("tamano_ficheros") or {})}
    limite = float(u["limite_mib"]) * 1024 * 1024
    grandes, fuera = [], {c.rutas.get(k) for k in (c.config.get("persistencia") or {}).get("fuera_de_git") or []}      # lo que no va a git no choca con su tope
    for base in ("data", "site/data", "docs"):
        for dirpath, dirs, ficheros in os.walk(ruta(base)):
            dirs[:] = [d for d in dirs if d not in ("cache", "node_modules", ".git")]      # las cachés no van a git
            for f in ficheros:
                p = os.path.join(dirpath, f)
                if os.path.relpath(p, RAIZ) in fuera:
                    continue
                try:
                    grandes.append((os.path.getsize(p), os.path.relpath(p, RAIZ)))
                except OSError:
                    pass
    grandes.sort(reverse=True)
    if not grandes:
        return R("sin_datos", None, "sin ficheros de datos que medir")
    peor = grandes[0][0] / limite * 100
    ej = [f"{n}: {t / 1024 / 1024:.1f} MiB ({t / limite * 100:.0f} % del aviso de GitHub)" for t, n in grandes[:5]
          if t / limite * 100 >= float(u["aviso_pct"])]
    estado = "fallo" if peor >= float(u["fallo_pct"]) else "aviso" if peor >= float(u["aviso_pct"]) else "ok"
    return R(estado, round(peor, 1), f"el fichero más grande ocupa el {peor:.0f} % de {u['limite_mib']} MiB (aviso {u['aviso_pct']} %, fallo {u['fallo_pct']} %)", ej)


# ---- N9.308 / N9.309 (bloque propio): tamaño del sitio publicado e identificadores únicos
def estado_presupuesto(ocup: list, u: dict) -> tuple[str, float, str, list]:
    """N9.436: cuánto se acerca cada tipo de fichero de la web a su tope (`web.presupuesto_bytes`): avisa antes de llegar."""
    peor, tipo, *_ = ocup[0]
    aviso, fallo = float(u.get("aviso_pct", 70)), float(u.get("fallo_pct", 90))
    return ("fallo" if peor >= fallo else "aviso" if peor >= aviso else "ok", peor,
            f"el que más se acerca a su tope es «{tipo}», al {peor:.0f} % (aviso {aviso:.0f} %, fallo {fallo:.0f} %)",
            [f"{t}: {m / 1e6:.2f} MB de {p / 1e6:.2f} ({pct:.0f} %)" for pct, t, m, p in ocup if pct >= aviso])


def etiquetas_dominantes(discos: list[dict], pct_max: float, minimo: int) -> list[tuple[str, int, float]]:
    """N9.542: etiquetas que, ellas solas, sostienen el género de demasiados discos (todas las usadas del disco son esa). Habría cazado a tiempo
    vaporwave, R&B y los muros de ruido: si una sola está mal traducida, mete de golpe cientos de discos ajenos."""
    from .util import normalizar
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
    sin = 100 * sum(1 for d in c.discos if not d.get("subgeneros")) / len(c.discos)
    tope = float(u.get("sin_subgenero_max_pct", 8))
    ej = [f"«{e}» sostiene ella sola {n} discos ({p} %)" for e, n, p in dom] + ([f"{sin:.1f} % de los discos sin subgénero (tope {tope:g} %)"] if sin > tope else [])
    return R("aviso" if ej else "ok", len(dom), f"etiquetas que sostienen solas demasiados discos; {sin:.1f} % sin subgénero", ej)


@comprobacion
def presupuesto_web(c):
    from .web.manifiesto import ocupacion
    ocup = ocupacion(ruta("site"), (c.config.get("web") or {}).get("presupuesto_bytes"))
    if not any(t == "anio" for _, t, *_ in ocup):
        return R("sin_datos", None, "la web no está generada")
    return R(*estado_presupuesto(ocup, c.umb.get("presupuesto_web") or {}))


@comprobacion
def tamano_sitio(c):
    """N9.308: GitHub Pages admite un sitio publicado de hasta 1 GB. Mide `site/` y avisa al 70 %, falla al 90 % (umbrales en `validacion.tamano_sitio`)."""
    u = {"limite_mib": 1024, "aviso_pct": 85, "fallo_pct": 95, **(c.umb.get("tamano_sitio") or {})}
    total = 0
    for dirpath, dirs, ficheros in os.walk(ruta("site")):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git")]
        for f in ficheros:
            try:
                total += os.path.getsize(os.path.join(dirpath, f))
            except OSError:
                pass
    if not total:
        return R("sin_datos", None, "no hay site/ que medir")
    pct = total / (float(u["limite_mib"]) * 1024 * 1024) * 100
    estado = "fallo" if pct >= float(u["fallo_pct"]) else "aviso" if pct >= float(u["aviso_pct"]) else "ok"
    return R(estado, round(pct, 1), f"site/ ocupa {total / 1e6:,.0f} MB, el {pct:.0f} % de {u['limite_mib']} MiB de GitHub Pages (aviso {u['aviso_pct']} %, fallo {u['fallo_pct']} %)")


@comprobacion
def portadas_de_casa(c):
    """N9.527: qué parte de las portadas sale de nuestras copias (`pa:` = repositorio del año, `img/` = este sitio) y no de una web ajena, que es de donde venía la espera."""
    portadas = [(d, d.get("portada") or "") for d in c.web.get("discos") or []]
    con = [(d, p) for d, p in portadas if p]
    if not con:
        return R("sin_datos", None, "no hay portadas que medir")
    fuera = [(d, p) for d, p in con if not p.startswith(("pa:", "img/"))]
    ajenas = [(d, p) for d, p in fuera if not p.startswith("dz:")]      # Deezer prohíbe guardar copia: las suyas se enseñan desde su sitio a propósito (N9.503)
    pct = 100 * (1 - len(ajenas) / len(con))
    de = Counter("Deezer" if p.startswith("dz:") else "Cover Art Archive" if p.startswith("caa:") else "otras webs" for _, p in fuera)
    detalle = f"{pct:.1f} % de {len(con)} portadas son copia nuestra o de Deezer, que no deja copiarlas; fuera: {', '.join(f'{k} {v}' for k, v in de.most_common()) or 'ninguna'}; {len(portadas) - len(con)} discos sin portada; " \
        f"la foto grande de la ficha también es nuestra en el {100 * sum(p.startswith(('pa:', 'img/caa/', 'img/ext/')) for _, p in con) / len(con):.1f} %"      # las de img/p son de 400 px: la grande se pide fuera
    return R("ok" if pct >= float(c.umb.get("portadas_de_casa_pct_min", 98)) else "aviso", round(pct, 1), detalle, [f"{d.get('artista')} – {d.get('titulo')}" for d, _ in ajenas])


@comprobacion
@sobre_discos
def ids_unicos(c):
    """N9.309: ningún identificador de disco se repite (cada uno es una página `d/<id>`); 18.091 discos tienen que dar 18.091 páginas."""
    cuenta = Counter(d.get("id") for d in c.discos)
    repetidos = sorted(k for k, v in cuenta.items() if v > 1)
    return R("fallo" if repetidos else "ok", len(repetidos), "identificadores de disco repetidos", [f"{k} ×{cuenta[k]}" for k in repetidos])


@comprobacion
def disco_solo_de_fuente_prohibida(c):
    """F1-05: ningún disco tiene como único origen una fuente en estado `prohibida` (robots.txt vetado)."""
    est = c.estado_fuentes.get("fuentes") or {}
    vetadas = {k for k, v in est.items() if v.get("estado") == "prohibida"}
    if not est:
        return R("sin_datos", None, "sin estado de fuentes todavía")
    malos = [f"{d.get('artista')} – {d.get('titulo')} ({', '.join(sorted({f.get('id') for f in d['fuentes']}))})"
             for d in c.discos if d.get("fuentes") and {f.get("id") for f in d["fuentes"]} <= vetadas]
    return R("fallo" if malos else "ok", len(malos), "discos cuyo único origen es una fuente prohibida por su robots.txt", malos)


@comprobacion
def fuente_apagada_con_nota(c):
    """F2-31: toda fuente con `activa: false` deja escrito el motivo en `nota` (no hay fuentes apagadas sin explicar)."""
    sin = [k for k, f in c.fuentes.items() if f.get("activa") is False and not str(f.get("nota") or "").strip()]
    return R("fallo" if sin else "ok", len(sin), "fuentes apagadas sin `nota` con el motivo", sin)


@comprobacion
def reglas_y_cache_al_dia(c):
    """N9.99: aviso si hay discos clasificados con una versión de reglas (`version_reglas`) distinta de la actual, y si el
    % de peticiones servidas desde la caché (`contadores` de estado_pipeline.json) baja del mínimo (`validacion.cache_minimo_pct`)."""
    from .clasificar import version_reglas
    actual = version_reglas(c.tax_datos, c.mapeo, c.config.get("reglas"))
    con = [d for d in c.discos if d.get("version_reglas")]
    viejos = [d for d in con if d["version_reglas"] != actual]
    avisos, ej = [], []
    if viejos:
        avisos.append(f"{len(viejos)} de {len(con)} discos con reglas de otra versión (la actual es {actual[:8]})")
        ej += [f"{d.get('artista')} – {d.get('titulo')}: {str(d['version_reglas'])[:8]}" for d in viejos[:5]]
    minimo = float((c.umb.get("reglas_y_cache_al_dia") or {}).get("cache_minimo_pct", 50))
    e = _leer(c.rutas.get("estado_pipeline", "data/estado_pipeline.json"), None) or {}
    cont = e.get("contadores") or {}
    red = sum(v.get("red", 0) for v in cont.values())
    cache = sum(v.get("cache", 0) + v.get("304", 0) for v in cont.values())
    pct = None
    if red + cache >= 50:
        pct = round(cache / (red + cache) * 100, 1)
        if pct < minimo and e.get("modo") != "completa":       # una carga completa sale a la red a propósito
            avisos.append(f"solo el {pct} % de las peticiones vino de la caché (mínimo {minimo:.0f} %)")
    if not con and pct is None:
        return R("sin_datos", None, "ningún disco con version_reglas ni contadores de caché todavía")
    return R("aviso" if avisos else "ok", {"discos_viejos": len(viejos), "cache_pct": pct},
             "; ".join(avisos) or f"reglas al día ({actual[:8]})" + (f", caché {pct} %" if pct is not None else ""), ej)


@comprobacion
def cache_fuera_de_git(c):
    """N9.84/A1: las cachés de páginas y lecturas (127.000 ficheros) no están en git: viajan en la caché de Actions como un solo fichero."""
    from .pipeline import rutas_fuera_de_git
    fuera = rutas_fuera_de_git(c.config)
    obligadas = {"data/cache/http", "data/cache/lecturas"}
    if not obligadas <= set(fuera):
        return R("fallo", fuera, "persistencia.fuera_de_git debe incluir cache_http y cache_lecturas")
    try:
        r = subprocess.run(["git", "ls-files", "--", *fuera], cwd=RAIZ, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return R("sin_datos", None, "git no disponible")
    if r.returncode != 0:
        return R("sin_datos", None, "no es un repositorio git")
    n = len([x for x in r.stdout.split("\n") if x])
    return R("ok" if n == 0 else "fallo", n, "ficheros de caché versionados en git (deben ser 0; el siguiente guardado de la carga los saca con `git rm --cached`)", r.stdout.split("\n")[:3] if n else [])


@comprobacion
def ejecucion_sin_parar(c):
    """N9.84/A4: una carga parada por tiempo (estado `parcial`) o fallida se ve en la validación y no se deja caducar sin continuar."""
    e = _leer(c.rutas.get("estado_pipeline", "data/estado_pipeline.json"), None)
    if not e:
        return R("sin_datos", None, "todavía no hay ninguna ejecución registrada")
    malas = [f"{k}: {v.get('estado')}" for k, v in (e.get("fases") or {}).items() if v.get("estado") in ("fallida", "parcial", "en_curso")]
    if e.get("terminada") and malas:           # terminar no es salir bien: una fase fallida o parcial en una carga «terminada» se ve
        return R("aviso", "terminada con fases sin cerrar", "la última ejecución terminó pero con fases fallidas, parciales o abiertas", malas)
    if e.get("terminada"):
        return R("ok", "terminada", "la última ejecución terminó")
    return R("aviso", "parcial" if e.get("parcial") else "a medias",
             f"la ejecución del {str(e.get('inicio'))[:16]} sigue a medias ({e.get('motivo_parcial') or 'sin terminar'}); la diaria la continúa", malas)


@comprobacion
def portadas_respetan_bloqueo(c):
    """Las portadas van despacio y pasan por la capa de red común, que para ante 403/429/503 y cumple robots.txt (D.2.1, N9.81-A8)."""
    iv = float((c.config.get("portadas_anio") or {}).get("intervalo", 0))
    fuera = [f for f in ("scraper/portadas.py", "scraper/portadas_anio.py") if "urllib.request" in open(ruta(f), encoding="utf-8").read()]
    return R("ok" if iv >= 1.0 and not fuera else "fallo", {"intervalo": iv, "por_su_cuenta": fuera},
             "portadas_anio.intervalo ≥ 1 s y ninguna portada se pide fuera de scraper/http.py", fuera)


def terminos_de(fuente: dict, terminos: dict) -> tuple[str, dict | None]:
    """N9.322: (dominio, términos) de una fuente: la entrada de `dominios` cuyo nombre es el final del dominio de su `web`; si no hay,
    `por_defecto`. Sin `web` → (\"\", None)."""
    from urllib.parse import urlparse
    host = (urlparse(fuente.get("web") or "").hostname or "").lower()
    if not host:
        return "", None
    for dom, t in (terminos.get("dominios") or {}).items():
        if host == dom or host.endswith("." + dom):
            return dom, t
    return "por_defecto", terminos.get("por_defecto")


def terminos_pendientes(fuentes: dict, terminos: dict, hoy: dt.date, raiz_site: str | None = None, apis: list[str] | None = None) -> list[str]:
    """N9.322: problemas del registro de términos (data/terminos.yaml): fuente activa sin términos, sin fecha `revisado` o con la
    revisión más vieja que `revision_max_dias`; servicio de enriquecido (`apis`) sin entrada propia (N9.416); y ficheros `no_publicar` que están en `site/` (la web generada)."""
    max_dias = int(terminos.get("revision_max_dias", 400))
    out, vistos = [], set()
    servicios = {u: {"web": u} for u in apis or []}
    for i, f in {**fuentes, **servicios}.items():
        if f.get("activa", f.get("activo")) is False:
            continue
        dom, t = terminos_de(f, terminos)
        if i in servicios and dom == "por_defecto":        # lo de «páginas de revistas» no vale para una API
            t = None
        if not t:
            out.append(f"{i}: sin términos en data/terminos.yaml")
            continue
        if dom in vistos:
            continue
        vistos.add(dom)
        try:
            dias = (hoy - dt.date.fromisoformat(str(t.get("revisado")))).days
        except ValueError:
            out.append(f"{dom}: falta la fecha `revisado` (AAAA-MM-DD)")
            continue
        if dias > max_dias:
            out.append(f"{dom}: términos revisados hace {dias} días (máximo {max_dias})")
    if raiz_site and os.path.isdir(raiz_site):
        prohibidos = {n for t in (terminos.get("dominios") or {}).values() for n in t.get("no_publicar") or []}
        for dp, _, ficheros in os.walk(raiz_site):
            out += [f"{os.path.join(dp, n)}: no debe publicarse (términos del servicio)" for n in ficheros if n in prohibidos]
    return out


@comprobacion
def terminos_fuentes(c):
    """N9.322: cada fuente activa tiene sus términos de uso revisados (data/terminos.yaml) y nada de lo que el servicio prohíbe
    publicar (p. ej. radar_deezer.json) está en la web generada."""
    p = ruta(c.rutas.get("terminos", "data/terminos.yaml"))
    if not os.path.exists(p):
        return R("fallo", None, "falta data/terminos.yaml")
    mal = terminos_pendientes(c.fuentes, cargar_yaml(p), c.hoy, ruta("site"), (c.config.get("peticiones") or {}).get("apis_documentadas"))
    n = sum(1 for f in c.fuentes.values() if f.get("activa", f.get("activo")) is not False)
    return R("fallo" if mal else "ok", n - len(mal), f"{n} fuentes activas; {len(mal)} con problemas de términos", mal)


@comprobacion
def fuente_con_aporte_unico(c):
    """Una fuente activa que en los últimos N días no aporta ningún disco que no tenga otra fuente es candidata a apagarse (D.5)."""
    dias = int(c.umb.get("aporte_unico_dias", 90))
    desde = (c.hoy - dt.timedelta(days=dias)).isoformat()
    total, unicos = Counter(), Counter()
    for d in c.discos:
        if d.get("fecha", "") < desde:
            continue
        ids = {x["id"] for x in d.get("fuentes", [])}
        for i in ids:
            total[i] += 1
            if len(ids) == 1:
                unicos[i] += 1
    if not total:
        return R("sin_datos")
    activas = [i for i, f in c.fuentes.items() if f.get("activa", True) and f.get("rol") != "lista_anual"]
    sin = [f"{i}: {total[i]} discos, 0 únicos" for i in activas if total[i] and not unicos[i]]
    return R("aviso" if sin else "ok", {i: [total[i], unicos[i]] for i in activas if total[i]},
             f"fuentes sin aporte único en los últimos {dias} días (discos con fecha desde {desde})", sin)


@comprobacion
def intervalo_y_crawl_delay(c):
    """El intervalo efectivo por web es ≥ el Crawl-delay conocido de su robots.txt (http.py lo lee y lo limita a `crawl_delay_maximo`)."""
    p = c.config["peticiones"]
    conocidos = p.get("crawl_delay_conocido") or {}
    tope = float(p.get("crawl_delay_maximo", 30))
    base = float(p.get("intervalo_por_defecto", 2))
    iv = p.get("intervalos") or {}
    mal = []
    for host, cd in conocidos.items():
        efectivo = max(float(iv.get(host, base)), min(float(cd), tope))
        if efectivo < float(cd):
            mal.append(f"{host}: intervalo efectivo {efectivo} s < Crawl-delay {cd} s (crawl_delay_maximo {tope})")
    return R("fallo" if mal else "ok", conocidos, "intervalo efectivo ≥ Crawl-delay de robots.txt", mal)


@comprobacion
def lectura_llega_al_inicio_de_ventana(c):
    """La fecha más antigua que aporta cada fuente de listados/reseñas no debe quedar por detrás del inicio de ventana
    sin explicación: si la lectura no llega hasta ahí, faltan discos del principio."""
    ventana = c.estado_fuentes.get("ventana") or []
    if not ventana or not c.discos:
        return R("sin_datos")
    margen = int(c.config.get("recogida", {}).get("margen_dias_ventana", 45))
    limite = (dt.date.fromisoformat(ventana[0]) + dt.timedelta(days=margen)).isoformat()
    # N9.543: una fuente de una sola página (calendarios, «lo último») no puede llegar más atrás: no es un fallo y tapaba las que sí se cortan.
    # Tampoco las que se leen por años enteros: acaban siempre en el último año pedido.
    pagina = {i: f for i, f in c.fuentes.items() if f.get("wp_rest") or (f.get("paginacion") or {}).get("plantilla")}
    minimas = {}
    for d in c.discos:
        for x in d.get("fuentes", []):
            f = x.get("fecha")
            if f and (x["id"] not in minimas or f < minimas[x["id"]]):
                minimas[x["id"]] = f
    cortas = lecturas_que_no_llegan(c.estado_fuentes.get("fuentes") or {}, pagina)
    dichas = {x.split(":")[0] for x in cortas}
    for i, fe in pagina.items():
        if i in dichas or not fe.get("activa", True) or fe.get("rol") not in ("listado", "resena") or fe.get("lector") == "sonda":
            continue
        m = minimas.get(i)
        if m and m > limite:
            cortas.append(f"{i}: su fecha más antigua es {m}, inicio de ventana {ventana[0]}")
    return R("aviso" if cortas else "ok", len(cortas), f"fuentes cuya lectura no llega a {limite} (o a su inicio de lectura)", cortas)


def lecturas_que_no_llegan(estado_fuentes: dict, fuentes: dict) -> list[str]:
    """Fuentes con páginas cuya lectura terminó por `tope` o `error_http` sin alcanzar la fecha de inicio de lectura (F2-02): lo dice la
    propia lectura (recoger guarda `fin` y `fecha_min` por fuente en estado_fuentes.json)."""
    mal = []
    for i, e in estado_fuentes.items():
        if i not in fuentes or fuentes[i].get("activa", True) is False or e.get("estado") not in ("ok", None):
            continue
        fin, fmin, desde = e.get("fin"), e.get("fecha_min"), e.get("lectura_desde")
        if fin in ("tope", "error_http") and desde and not (fmin and fmin <= desde):
            mal.append(f"{i}: la lectura paró por «{fin}» con fecha más antigua {fmin or 'ninguna'}; debía llegar a {desde}")
    return mal


# ---------------------------------------------------------------- salud de las fuentes (N9.81-F, 13-dic-2026)
def _mediana(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def fechas_amontonadas(discos: list, hoy: dt.date, minimo: int = 15, veces: float = 3) -> list[str]:
    """N9.589: un día por venir en el que una sola fuente pone ella sola `minimo` discos y `veces` más que en su siguiente día: casi siempre es una lista
    sin fecha (rumores, o los del año que viene) pegada al último día del calendario. El 23-dic: 47 el 28-may-2027 y 23 el 25-dic-2026."""
    por: dict = defaultdict(Counter)
    for d in discos:
        fs = d.get("fuentes") or []
        if len(fs) == 1 and not d.get("mbid") and (d.get("fecha") or "") > hoy.isoformat():
            por[fs[0]["id"]][d["fecha"]] += 1
    malas = []
    for i, c in por.items():
        (dia, n), *resto = c.most_common(2)
        if n >= minimo and n > veces * (resto[0][1] if resto else 0):
            malas.append(f"{i}: {n} discos que solo dice ella, todos el {dia}: mirar si es una lista sin fecha")
    return malas


def meses_perdidos(por_mes: dict, hoy: dt.date, minimo: float = 8, fraccion: float = 0.25) -> list[str]:
    """N9.582: meses ya pasados con menos de `fraccion` de la mediana de la fuente, entre su primer y su último mes con discos. Diciembre no
    cuenta (apenas salen discos: baja en todas). Pause & Play no daba marzo, abril, junio, julio ni septiembre porque su dirección no se escribe «mar»."""
    con = sorted(m for m, n in por_mes.items() if n and "" < m < hoy.isoformat()[:7])
    if not con:
        return []
    todos = [f"{a}-{m:02d}" for a in range(int(con[0][:4]), int(con[-1][:4]) + 1) for m in range(1, 12) if con[0] <= f"{a}-{m:02d}" <= con[-1]]
    mediana = _mediana([por_mes.get(m, 0) for m in todos]) or 0
    return [m for m in todos if mediana >= minimo and por_mes.get(m, 0) < fraccion * mediana]


def fuentes_sin_frescura(discos: list, fuentes: dict, hoy: dt.date, minimo_dias: int = 30, factor: float = 3.0,
                         fallo_dias: int = 180) -> tuple[list[str], list[str]]:
    """F1-36 / F2-30: por fuente activa, la fecha de su último item frente a su cadencia (mediana de los huecos entre fechas
    distintas). Aviso si lleva más de `max(minimo_dias, factor × mediana)` sin nada (o `frescura_dias` de la propia fuente);
    fallo si lleva además más de `fallo_dias`: una fuente parada tanto tiempo está obsoleta (holler: 13 meses) y se apaga."""
    fechas, meses = defaultdict(set), defaultdict(lambda: defaultdict(int))
    for d in discos:
        for x in d.get("fuentes", []):
            meses[x["id"]][(d.get("fecha") or "")[:7]] += 1
            f = x.get("fecha") or d.get("fecha")          # N9.582: un listado de lanzamientos no trae fecha propia: vale la del disco (Pause & Play llevaba 6 semanas parada sin aviso)
            if f and f <= hoy.isoformat():            # los calendarios de próximos traen fechas futuras: no son «frescura»
                fechas[x["id"]].add(f)
    avisos, fallos = fechas_amontonadas(discos, hoy), []
    for i, fe in fuentes.items():
        if fe.get("activa", True) is False or fe.get("rol") not in ("listado", "resena", "noticia", "sello") or fe.get("lector") == "sonda":
            continue
        fs = sorted(dt.date.fromisoformat(f) for f in fechas.get(i, ()))
        if len(fs) < 4:
            continue
        vacios = meses_perdidos(meses[i], hoy)
        if vacios:
            avisos.append(f"{i}: casi nada en {', '.join(vacios)}, y sí en los meses de alrededor")
        mediana = _mediana([(b - a).days for a, b in zip(fs, fs[1:])]) or 1
        umbral = float(fe.get("frescura_dias") or max(minimo_dias, factor * mediana))
        parada = (hoy - fs[-1]).days
        if parada > umbral:
            msg = f"{i}: último item {fs[-1]} ({parada} días; su cadencia es de {mediana:.0f} días y el umbral {umbral:.0f})"
            (fallos if parada > max(umbral, fallo_dias) else avisos).append(msg)
    return avisos, fallos


@comprobacion
def frescura_fuente(c):
    """F1-36 / F2-30: alarma de frescura por fuente (ver `fuentes_sin_frescura`)."""
    if not c.discos:
        return R("sin_datos")
    u = c.umb.get("frescura_fuente") or {}
    avisos, fallos = fuentes_sin_frescura(c.discos, c.fuentes, c.hoy, int(u.get("minimo_dias", 30)), float(u.get("factor", 3)),
                                          int(u.get("fallo_dias", 180)))
    return R("fallo" if fallos else "aviso" if avisos else "ok", len(avisos) + len(fallos),
             "fuentes activas que llevan mucho más de su cadencia sin aportar nada (fallo: obsoletas, más de 180 días)", fallos + avisos)


def caidas_de_items(estado_fuentes: dict, fuentes: dict, fraccion: float = 0.5, minimo_media: float = 10) -> list[str]:
    """F1-43 / F3-04: fuentes cuya última lectura da menos de `fraccion` de su media anterior (mismo modo: completa/incremental)
    o que `recoger` ya marcó con `aviso_caida`. `historial_items` = [[modo, items], …]; el último es el de esta carga."""
    mal = []
    for i, e in estado_fuentes.items():
        if (fuentes.get(i) or {}).get("activa", True) is False:
            continue
        fr = float((fuentes.get(i) or {}).get("caida_fraccion", fraccion))
        h = [x for x in (e.get("historial_items") or []) if isinstance(x, (list, tuple)) and len(x) == 2]
        if e.get("aviso_caida"):
            mal.append(f"{i}: {e['aviso_caida']}")
        elif len(h) >= 2:
            modo, ahora = h[-1]
            previas = [int(n) for m, n in h[:-1] if m == modo]
            if previas and sum(previas) / len(previas) >= minimo_media and int(ahora) < fr * sum(previas) / len(previas):
                mal.append(f"{i}: {ahora} items frente a una media de {sum(previas) / len(previas):.0f} en las lecturas anteriores ({modo})")
    return mal


@comprobacion
def caida_de_items(c):
    """F1-43 / F3-04: aviso si una fuente da muchos menos items que en sus cargas anteriores (¿caída o cambio de formato?)."""
    est = c.estado_fuentes.get("fuentes") or {}
    if not est:
        return R("sin_datos")
    u = c.umb.get("caida_de_items") or {}
    mal = caidas_de_items(est, c.fuentes, float(u.get("fraccion", 0.5)), float(u.get("minimo_media", 10)))
    return R("aviso" if mal else "ok", len(mal), "fuentes que dan menos de la mitad de su media de items", mal)


def fuentes_sin_aportacion(estado_fuentes: dict, fuentes: dict) -> list[str]:
    """N9.103-1.6: fuentes activas que `recoger` marcó con `aviso_aportacion` (varias cargas seguidas sin aportar disco, reseña ni
    mención). Solo se propone apagarlas o corregirlas (`activa: false` lo decide una persona); aquí no se apaga nada."""
    return [f"{i}: {e['aviso_aportacion']}" for i, e in estado_fuentes.items()
            if e.get("aviso_aportacion") and (fuentes.get(i) or {}).get("activa", True) is not False]


@comprobacion
def fuente_sin_aportacion(c):
    """N9.103-1.6: aviso si una fuente lleva `recogida.aportacion.cargas_con_cero` cargas sin aportar nada (lo calcula `recoger` en
    `estado_fuentes.json`: `aporta`, `historial_aporta`, `aviso_aportacion`). Sin dato (⚪) mientras ninguna fuente traiga `aporta`."""
    est = c.estado_fuentes.get("fuentes") or {}
    if not any("aporta" in e for e in est.values()):
        return R("sin_datos", None, "estado_fuentes.json todavía no trae `aporta` por fuente (la próxima carga lo guarda)")
    mal = fuentes_sin_aportacion(est, c.fuentes)
    return R("aviso" if mal else "ok", len(mal), "fuentes activas sin aportar nada en varias cargas seguidas", mal)


def metricas_sin_por_fuente(metricas: dict | None, fuentes: dict) -> tuple[str, str, list[str]]:
    """N9.103-1.1: (estado, detalle, ejemplos) de la última ejecución de data/metricas_carga.json: debe traer `por_fuente` con una
    entrada por cada fuente activa leída. Una carga que no lo guarda es un fallo (se perdería qué fuente gasta qué)."""
    ejec = [e for e in (metricas or {}).get("ejecuciones") or [] if "recoger" in (e.get("fases") or {"recoger": 1})]      # sin leer fuentes no hay nada que repartir
    if not ejec:
        return "sin_datos", "todavía no hay ninguna ejecución en metricas_carga.json", []
    ult = ejec[-1]
    por = ult.get("por_fuente")
    if not por:
        return "fallo", f"la ejecución {ult.get('inicio')} no trae `por_fuente` (peticiones y aportación por fuente)", []
    faltan = sorted(i for i, f in fuentes.items() if f.get("activa", True) is not False and i not in por)
    if faltan:
        return "aviso", f"{len(faltan)} fuentes activas sin entrada en `por_fuente` de la última ejecución", faltan
    return "ok", f"{len(por)} fuentes medidas en la última ejecución", []


@comprobacion
def metricas_por_fuente_guardadas(c):
    """N9.103-1.1: `metricas_carga.json` guarda por fuente sus peticiones y su aportación en cada carga."""
    estado, detalle, ej = metricas_sin_por_fuente(_leer("data/metricas_carga.json", None), c.fuentes)
    return R(estado, len(ej), detalle, ej)


def aciertos_bajos(estado_fuentes: dict, fuentes: dict, minimo: float = 0.10, entradas_minimas: int = 10) -> list[str]:
    """F2-22: fuentes de feed o de páginas donde casi ninguna entrada leída se convierte en item (quietus 1 de 32, dyingscene 0 de 10,
    blabbermouth 0 de 30). Necesita `leidas` por fuente en estado_fuentes.json (`ResultadoFuente.leidas`). `acierto_minimo` de la
    fuente cambia el umbral (0 = esta fuente es así por diseño: noticias con pocos anuncios de discos)."""
    mal = []
    for i, e in estado_fuentes.items():
        fe = fuentes.get(i) or {}
        if fe.get("activa", True) is False or fe.get("rol") in ("lista_anual", "listado") or fe.get("lector") in ("sonda",):
            continue
        leidas = e.get("leidas")
        if not leidas or leidas < entradas_minimas:
            continue
        piso = float(fe.get("acierto_minimo", minimo))
        acierto = (e.get("items") or 0) / leidas
        if acierto <= piso:
            mal.append(f"{i}: {e.get('items', 0)} items de {leidas} entradas leídas ({acierto:.0%}; mínimo {piso:.0%})")
    return mal


@comprobacion
def acierto_por_fuente(c):
    """F2-22: contador de acierto (items / entradas leídas) por fuente y alarma si es casi nulo."""
    est = c.estado_fuentes.get("fuentes") or {}
    con = [e for e in est.values() if e.get("leidas")]
    if not con:
        return R("sin_datos", None, "estado_fuentes.json todavía no trae `leidas` por fuente (la próxima carga lo guarda)")
    u = c.umb.get("acierto_por_fuente") or {}
    mal = aciertos_bajos(est, c.fuentes, float(u.get("minimo", 0.10)), int(u.get("entradas_minimas", 10)))
    return R("aviso" if mal else "ok", len(mal), "fuentes con acierto casi nulo (items / entradas leídas)", mal)


@comprobacion
def estado_sin_novedades_o_aviso(c):
    """F1-28 / F1-37: fuentes cuya última lectura quedó en `aviso` (falta un marcador de recorte) o `sin_novedades` (leyó entradas y
    ninguna encajó con los patrones: formato cambiado o fuente sin anuncios), con el detalle."""
    est = c.estado_fuentes.get("fuentes") or {}
    if not est:
        return R("sin_datos")
    mal = [f"{k}: {v.get('estado')} {str(v.get('detalle', ''))[:90]}" for k, v in est.items()
           if v.get("estado") in ("aviso", "sin_novedades") and (c.fuentes.get(k) or {}).get("activa", True) is not False]
    return R("aviso" if mal else "ok", len(mal), "fuentes en estado «aviso» o «sin_novedades»", mal)


def sin_url_del_anio(fuentes: dict, hoy: dt.date) -> list[str]:
    """F1-27: fuentes con direcciones del año escritas a mano (`anio_escrito`) que no tienen ninguna del año en curso."""
    mal = []
    for i, f in fuentes.items():
        if f.get("activa", True) is False or not f.get("anio_escrito"):
            continue
        urls = " ".join(f.get("urls") or [])
        if str(hoy.year) not in urls:
            mal.append(f"{i}: ninguna dirección de {hoy.year} en `urls` (añadir la del año nuevo; su nombre no sigue un patrón)")
    return mal


@comprobacion
def url_del_anio_en_curso(c):
    """F1-27: ninguna fuente de artículos «del año» se queda sin la dirección del año en curso (scm_radar en enero)."""
    mal = sin_url_del_anio(c.fuentes, c.hoy)
    return R("aviso" if mal else "ok", len(mal), "fuentes de artículos anuales sin la dirección del año en curso", mal)


@comprobacion
def robots_por_fuente(c):
    """F2-29 / F1-47: ninguna fuente activa queda en `prohibida` por su robots.txt, y las apagadas por robots llevan la fecha de su última
    revisión (`revision_robots`, trimestral: F1-48). Si estado_fuentes trae `robots` por web (hash, fecha, crawl-delay) se enseña."""
    est = c.estado_fuentes.get("fuentes") or {}
    prohibidas = [f"{k}: {v.get('detalle', '')[:90]}" for k, v in est.items()
                  if v.get("estado") == "prohibida" and (c.fuentes.get(k) or {}).get("activa", True) is not False]
    if prohibidas:
        return R("fallo", len(prohibidas), "fuentes activas cuya URL el robots.txt no permite (apagarlas con nota)", prohibidas)
    limite = (c.hoy - dt.timedelta(days=int(c.umb.get("revision_robots_dias", 92)))).isoformat()
    sin_revisar = []
    for i, f in c.fuentes.items():
        if f.get("activa", True) is False and f.get("apagada_por") == "robots":
            r = str(f.get("revision_robots") or "")
            if r < limite:
                sin_revisar.append(f"{i}: apagada por robots.txt, última revisión {r or 'nunca'}")
    robots = c.estado_fuentes.get("robots") or {}
    ahora_permiten = [f"{h}: su robots.txt ya permite leer" for h, v in robots.items()
                      if v.get("apagada_por_robots") and v.get("estado") == 200 and not v.get("veta")]
    if ahora_permiten:
        return R("fallo", len(ahora_permiten), "fuentes apagadas por robots.txt que ahora lo permiten (revisar y volver a encender)", ahora_permiten)
    return R("aviso" if sin_revisar else "ok", len(robots), "webs con robots.txt registrado en la última carga; apagadas por robots revisadas cada trimestre", sin_revisar)





@comprobacion
def bloqueos_respetados(c):
    """R18: la detección de bloqueos (captcha, 403) tiene sus textos y las fuentes que se ven bloqueadas o prohibidas salen como
    aviso con su motivo (se dejan de leer; no se intenta saltar el bloqueo)."""
    est = c.estado_fuentes.get("fuentes") or {}
    bloq = [f"{v.get('nombre', k)}: {v.get('detalle', '')[:80]}" for k, v in est.items() if v.get("estado") in ("bloqueada", "prohibida")]
    textos = (c.config.get("bloqueo") or {}).get("textos") or []
    if not textos:
        return R("fallo", len(bloq), "no hay textos de detección de bloqueos en data/config.yaml → bloqueo.textos", bloq)
    return R("aviso" if bloq else "ok", len(bloq), "fuentes bloqueadas o prohibidas ahora mismo (se dejan de leer)", bloq)


@comprobacion
def configuracion_valida(c):
    malas = []
    for f in c.fuentes.values():
        falta = {"id", "nombre", "lector", "familia"} - set(f)
        if falta or f.get("familia") not in set(c.tax_datos["familias"]) | {"todas", "ninguna"}:
            malas.append(f"{f.get('id')}: falta {falta or ''} familia {f.get('familia')}")
    return R("fallo" if malas else "ok", len(c.fuentes), "fuentes configuradas", malas)


@comprobacion
def fuente_wikipedia(c):
    e = (c.estado_fuentes.get("fuentes") or {}).get("wikipedia", {})
    return R("ok" if e.get("estado") == "ok" else "fallo", e.get("items"), e.get("detalle", ""))


@comprobacion
def radares_activos(c):
    est = c.estado_fuentes.get("fuentes") or {}
    r = {k: est.get(k, {}).get("estado") for k in ("radar_musicbrainz", "radar_deezer")}
    return R("ok" if all(v == "ok" for v in r.values()) else "fallo", r)


@comprobacion
def listas_anuales(c):
    p = ruta(c.rutas.get("listas_anuales", "data/listas_anuales.json"))
    if not os.path.exists(p):
        return R("fallo", detalle="no hay listas anuales")
    listas = json.load(open(p, encoding="utf-8"))
    desde, minimo = int(c.umb.get("listas_anuales_desde", 2019)), int(c.umb.get("listas_anuales_min", 20))
    pocas = [f"{a}: {len(listas.get(str(a), {}))}" for a in range(desde, c.hoy.year) if len(listas.get(str(a), {})) < minimo]
    return R("fallo" if pocas else "ok", {a: len(v) for a, v in listas.items()}, f"discos en listas de fin de año por año (mínimo {minimo})", pocas)


@comprobacion
def anios_por_plantilla(c):
    """Cargar otro año debe ser cambiar un número: ninguna fuente con un año escrito a mano en sus direcciones."""
    con_anio = [(f, u) for f in c.fuentes.values() if f.get("activa", True) for u in f.get("urls", [])
                if re.search(r"(?<!\d)20\d\d(?!\d)", u) and "{anio}" not in u]
    malas = [f"{f['id']}: {u}" for f, u in con_anio if not f.get("anio_escrito") and not f.get("buscar")]      # con `buscar`, la de cada año nuevo se encuentra sola
    # excepciones con motivo (anio_escrito): artículos cuyo nombre no sigue un patrón; para otro año se añaden a mano
    conocidas = sorted({f"{f['id']}: {f['anio_escrito']}" for f, u in con_anio if f.get("anio_escrito")})
    if malas:
        return R("fallo", len(malas), "direcciones con el año escrito a mano", malas)
    # P1 pide "solo configuración": las excepciones se resuelven añadiendo su dirección en data/fuentes.yaml
    return R("ok", len(conocidas),
             "fuentes por año con plantilla; excepciones con motivo (para otro año se añade su dirección en data/fuentes.yaml)",
             conocidas)


# ---------------------------------------------------------------- datos por disco
CAMPOS = {"portada": lambda d: d.get("portada") or (d.get("deezer") or {}).get("portada"),
          "fecha_exacta": lambda d: d.get("fecha_exacta"), "sello": lambda d: d.get("sello"),
          "pistas": lambda d: d.get("pistas"), "subgenero": lambda d: d.get("subgeneros"),
          "enlace_escucha": lambda d: any(k in (d.get("enlaces") or {}) for k in ("deezer", "bandcamp", "apple", "spotify", "qobuz"))
          or (d.get("deezer") or {}).get("url")}


def _publicados(c):
    return [d for d in c.discos if d["fecha"] <= c.hoy.isoformat()]


@comprobacion
def cobertura_campos(c):
    pub = _publicados(c)
    if not pub:
        return R("sin_datos")
    minimos = c.umb.get("cobertura_min_pct") or {}
    pct = {k: round(100 * sum(1 for d in pub if f(d)) / len(pub), 1) for k, f in CAMPOS.items()}
    bajos = [f"{k}: {v} % (mínimo {minimos[k]} %)" for k, v in pct.items() if k in minimos and v < minimos[k]]
    return R("fallo" if bajos else "ok", pct, f"{len(pub)} discos ya publicados", bajos)


@comprobacion
def cobertura_portadas(c):
    pub = _publicados(c)
    pct = round(100 * sum(1 for d in pub if CAMPOS["portada"](d)) / len(pub), 1) if pub else None
    minimo = (c.umb.get("cobertura_min_pct") or {}).get("portada", 95)
    return R("sin_datos") if pct is None else R("ok" if pct >= minimo else "fallo", pct, f"mínimo {minimo} %")


@comprobacion
def enlace_directo(c):
    """N2.6: qué parte de los discos publicados tiene enlace directo (no solo búsqueda) en Tidal, Spotify y Apple Music."""
    pub = _publicados(c)
    if not pub:
        return R("sin_datos")
    minimos = c.umb.get("enlace_directo_min_pct") or {}
    # 11-dic (N0.24): como las reseñas, se mide en los discos con alguna fuente editorial; los que solo traen los radares (33 %
    # del total) casi no tienen enlaces directos (tidal 23,7 %, apple 31,5 %) y se vigilan con su propio tope (resenas_cobertura)
    pub = [d for d in pub if not all(str(f.get("id", "")).startswith("radar") for f in d.get("fuentes", []))] or pub
    pct = {k: round(100 * sum(1 for d in pub if (d.get("enlaces") or {}).get(k)) / len(pub), 1) for k in minimos}
    bajos = [f"{k} {v} % (mínimo {minimos[k]} %)" for k, v in pct.items() if v < minimos[k]]
    return R("fallo" if bajos else "ok", " · ".join(f"{k} {v} %" for k, v in pct.items()), "enlace directo por servicio", bajos)


@comprobacion
@sobre_discos
def fuente_por_disco(c):
    malos = [d for d in c.discos if not d.get("fuentes") or not any(x.get("id") for x in d["fuentes"])]
    return R("fallo" if malos else "ok", len(malos), "discos sin fuente", [f"{d['artista']} – {d['titulo']}" for d in malos])


@comprobacion
def pruebas_por_fuente(c):
    """P7 (K5): cada disco con sus fuentes y fechas, una confianza en su fecha (alta / media / baja según cuántas
    pruebas independientes coinciden) y, por fuente, qué parte de sus fechas de lanzamiento coincide con la publicada
    (data/confianza_fuentes.json, lo escribe la fase web). Aviso si una fuente de lanzamientos acierta menos del
    mínimo (validacion.fuente_exactitud_min) con 30 fechas o más: hay que revisarla o bajarle el peso."""
    from .web import confianza_fecha
    if not c.discos:
        return R("sin_datos")
    niveles = Counter(confianza_fecha(d)[0] for d in c.discos)
    con_fuente = sum(1 for d in c.discos if d.get("fuentes"))
    ex = _leer("data/confianza_fuentes.json", None)
    if ex is None:
        return R("fallo", None, "falta data/confianza_fuentes.json (se escribe al construir la web)")
    minimo = float(c.umb.get("fuente_exactitud_min", 50))
    bajas = [f"{k}: {v['exactitud']} % de {v['con_fecha']} fechas" for k, v in ex.items() if v["con_fecha"] >= 30 and v["exactitud"] < minimo]
    detalle = (f"{con_fuente} de {len(c.discos)} discos con fuente; confianza en la fecha: {niveles['alta']} alta, "
               f"{niveles['media']} media, {niveles['baja']} baja; {len(ex)} fuentes medidas")
    return R("aviso" if bajas else "ok", dict(niveles), detalle, bajas)


@comprobacion
@sobre_discos
def duplicados(c):
    vistos, dup = {}, []
    for d in c.discos:
        k = (clave_nombre(d["artista"]), canon(d["titulo"]).replace(" ", ""))
        if k in vistos:
            dup.append(f"{d['artista']} – {d['titulo']} ({d['fecha']} y {vistos[k]})")
        vistos[k] = d["fecha"]
    mb = Counter(d.get("mbid") for d in c.discos if d.get("mbid"))
    dup += [f"MusicBrainz {k} repetido {n} veces" for k, n in mb.items() if n > 1]
    return R("fallo" if dup else "ok", len(dup), "mismo artista y título, o mismo disco de MusicBrainz", dup)


@comprobacion
def resenas_discos_conocidos(c):
    """Los discos conocidos (con nota de Metacritic en su artículo de Wikipedia) deben tener sus críticas: ≥ 3
    reseñas. Nació del caso Ella Langley – Dandelion (4-dic): muy conocido y sin ninguna reseña en la web."""
    conocidos = [d for d in _publicados(c) if (d.get("notas_agregadas") or {}).get("MC")]
    if not conocidos:
        return R("sin_datos")
    minimo_n = int(c.umb.get("resenas_conocidos_min", 3))
    pocos = [d for d in conocidos if len(d.get("resenas", [])) < minimo_n]
    pct = round(100 * (len(conocidos) - len(pocos)) / len(conocidos), 1)
    minimo = float(c.umb.get("resenas_conocidos_min_pct", 90))
    return R("ok" if pct >= minimo else "fallo", pct,
             f"{len(conocidos) - len(pocos)} de {len(conocidos)} discos con nota de Metacritic tienen ≥ {minimo_n} reseñas (mínimo {minimo} %)",
             [f"{d['artista']} – {d['titulo']}: {len(d.get('resenas', []))} reseñas" for d in pocos])


@comprobacion
def resenas_enlazan_a_su_disco(c):
    """N9.103-2.7: casi todas las revistas ponen el artista y el título en la dirección de la reseña. Si no aparece ninguno de los dos, la reseña es de otro
    disco o el disco se emparejó mal. Es una prueba independiente de nuestro emparejado, con todos los discos y no con una muestra. No cuentan las páginas
    con varios discos (misma dirección en dos fichas) ni las webs cuyas direcciones no llevan nombres (archive.org)."""
    from urllib.parse import unquote, urlparse
    palabras = lambda s: {x for x in re.findall(r"[a-z0-9]{2,}", normalizar(s or "")) if x not in {"the", "of", "and", "an", "in", "to", "for", "de", "la", "el"}}
    veces = Counter(u for d in c.discos for u in {r["url"] for r in d.get("resenas") or [] if r.get("url")})
    por_web, malas = defaultdict(lambda: [0, 0]), []
    for d in c.discos:
        nombres = palabras(d.get("artista")) | palabras(d.get("titulo"))
        for r in d.get("resenas") or []:
            camino = normalizar(unquote(urlparse(r.get("url") or "").path))
            if not nombres or veces[r.get("url")] != 1 or len(re.findall(r"[a-z]{3,}", camino)) < 3:
                continue
            web, junto = urlparse(r["url"]).netloc.removeprefix("www."), re.sub(r"[^a-z0-9]", "", camino)
            bien = any(x in junto for x in nombres)
            por_web[web][0] += 1
            por_web[web][1] += bien
            if not bien:
                malas.append((web, f"{d['artista']} – {d['titulo']}: {r['url']}"))
    con_nombres = {w for w, (n, b) in por_web.items() if n >= 5 and b >= 0.7 * n}
    n, malas = sum(por_web[w][0] for w in con_nombres), [x for w, x in malas if w in con_nombres]
    if not n:
        return R("sin_datos")
    pct = round(100 * (1 - len(malas) / n), 2)
    return R("ok" if pct >= float(c.umb.get("resenas_de_su_disco_min_pct", 98)) else "fallo", pct,
             f"{n - len(malas)} de {n} direcciones de reseña nombran a su disco ({len(con_nombres)} webs)", malas)


@comprobacion
def resenas_cobertura(c):
    """N9.103-3.11: UNA sola cifra de cobertura de reseñas: % de los discos publicados (todos, también los que solo trae un radar) con
    alguna reseña (`valor`; mínimo `validacion.resenas_min_pct`). El resto (tres o más, por familia, peso de los «solo radar») es
    desglose en el detalle: el tope de «solo radar» sigue vigilándose, pero ya no cambia el denominador de la cifra."""
    from .resenas import cobertura_resenas
    pub = _publicados(c)
    if not pub:
        return R("sin_datos")
    m = cobertura_resenas(pub)
    solo_radar = [d for d in pub if all(str(f.get("id", "")).startswith("radar") for f in d.get("fuentes", []))]
    pct_radar = round(100 * len(solo_radar) / len(pub), 1)
    minimo = float(c.umb.get("resenas_min_pct", 50))
    minimo_fam = float(c.umb.get("resenas_familia_min_pct", 0))
    tope_radar = float(c.umb.get("solo_radar_max_pct", 40))
    flojas = {f: v for f, v in m["por_familia"].items() if v["pct"] < minimo_fam}
    ok = m["con_resena_pct"] >= minimo and pct_radar <= tope_radar and not flojas
    por_fam = "; ".join(f"{f} {v['pct']} %" for f, v in m["por_familia"].items())
    return R("ok" if ok else "fallo", m["con_resena_pct"],
             f"{m['con_resena']} de {m['total']} discos publicados tienen reseña = {m['con_resena_pct']} % (mínimo {minimo} %); "
             f"tres o más: {m['con_3_o_mas_pct']} %; por familia: {por_fam}; {len(solo_radar)} discos solo de radar = {pct_radar} % "
             f"(máximo {tope_radar} %)",
             [f"familia {f}: {v['pct']} % (mínimo {minimo_fam} %)" for f, v in flojas.items()])


@comprobacion
def reseñas_con_frase(c):
    total = con = 0
    sin_cabeza = []
    for v in c.fichas.values():
        for r in v.get("resenas", []):
            total += 1
            con += bool(r.get("frase"))
            if re.match(r"[a-z’',;)]", r.get("frase") or ""):          # N9.588: «’s debut album arrives…»: le falta el sujeto
                sin_cabeza.append(f"{r.get('medio')}: {r['frase'][:60]}")
    pct = round(100 * con / total, 1) if total else None
    if pct is None:
        return R("sin_datos")
    texto = f"{con} de {total} reseñas con frase; {len(sin_cabeza)} empiezan a medias"
    muchas = len(sin_cabeza) > con * c.umb.get("frase_a_medias_max_pct", 2) / 100
    return R("fallo" if pct < c.umb.get("frase_min_pct", 50) else "aviso" if muchas else "ok", pct, texto, sin_cabeza[:20])


@comprobacion
def canciones(c):
    total = con = 0
    for v in c.fichas.values():
        total += 1
        con += bool(v.get("canciones"))
    pct = round(100 * con / total, 1) if total else None
    return R("sin_datos") if pct is None else R("ok" if pct >= c.umb.get("canciones_min_pct", 60) else "fallo", pct, f"{con} de {total} fichas con lista de canciones")


# ---------------------------------------------------------------- web y publicación
@comprobacion
def mejores_del_anio(c):
    m = (c.web.get("mejores") or {}).get(str(c.hoy.year))
    return R("ok" if m else "fallo", m.get("tipo") if m else None, f"'lo mejor de {c.hoy.year}' en la web")


def ranking_orden_bayesiano(peso: float, media_global: float = 7.0) -> tuple[bool, float, float]:
    """N9.103-7.3: ejecuta `puntuacion` (la de «Lo mejor») con el peso de la taxonomía: cinco notas de 8,5 deben ir por delante de una
    sola de 10 (la razón de ser de la media bayesiana). Devuelve (cumple, puntos de 5×8,5, puntos de 1×10)."""
    from .web.resenas import puntuacion
    cinco = puntuacion([8.5] * 5, 0, 2, 1, False, media_global, peso)      # mismas reseñas y fuentes: solo cuenta la nota
    una = puntuacion([10.0], 0, 2, 1, False, media_global, peso)
    return cinco > una, cinco, una


@comprobacion
def ranking_ponderado(c):
    """F5: la media bayesiana de «Lo mejor» se EJECUTA (no basta con que el peso sea > 0): con el peso de la taxonomía, cinco notas
    de 8,5 ganan a una de 10."""
    peso = float((c.tax_datos.get("reglas") or {}).get("peso_media_global", 0))
    cumple, cinco, una = ranking_orden_bayesiano(peso)
    return R("ok" if cumple else "fallo", peso, f"media bayesiana: 5 notas de 8,5 → {cinco} puntos; 1 nota de 10 → {una}")


@comprobacion
def rendimiento_movil(c):
    """R39 / U10 / K5: nota de rendimiento de Lighthouse en móvil de la web publicada (data/lighthouse.json, que
    escribe la Action cada semana con `python -m scraper.validar --lighthouse informe.json`). Mínimo en config."""
    lh = _leer("data/lighthouse.json")
    if not lh:
        return R("sin_datos", detalle="aún no hay medición de Lighthouse")
    minimo = int(c.umb.get("lighthouse_min", 90))
    return R("ok" if lh["puntuacion"] >= minimo else "fallo", lh["puntuacion"],
             f"Lighthouse móvil {lh['puntuacion']} (mínimo {minimo}) · {lh['fecha']} · LCP {lh.get('lcp')} · bloqueo {lh.get('tbt')} · "
             f"{lh.get('elementos')} elementos", [f"{k}: {v}" for k, v in lh.items() if k not in ("puntuacion",)])


def resumir_lighthouse(origen: str) -> dict:
    """Lo que interesa del informe completo de Lighthouse (que no se guarda: pesa mucho)."""
    with open(origen, encoding="utf-8") as f:
        r = json.load(f)
    a = r["audits"]
    return {"fecha": r.get("fetchTime", "")[:10], "url": r.get("finalDisplayedUrl") or r.get("finalUrl"),
            "puntuacion": round(100 * (r["categories"]["performance"]["score"] or 0)),
            "lcp": a["largest-contentful-paint"].get("displayValue"), "tbt": a["total-blocking-time"].get("displayValue"),
            "cls": a["cumulative-layout-shift"].get("displayValue"), "fcp": a["first-contentful-paint"].get("displayValue"),
            "elementos": a["dom-size"].get("numericValue"), "peso": a["total-byte-weight"].get("displayValue")}


@comprobacion
@sobre_discos
def web_publicada(c):
    n_web = len(c.web.get("discos", []))
    ok = os.path.exists(ruta("site/index.html")) and n_web == len(c.discos)
    return R("ok" if ok else "fallo", n_web, f"la web tiene {n_web} discos y los datos {len(c.discos)}")


@comprobacion
def rss_y_calendarios(c):
    rss, ics = glob.glob(ruta("site/rss/*.xml")), glob.glob(ruta("site/cal/*.ics"))
    return R("ok" if rss and ics else "fallo", {"rss": len(rss), "calendarios": len(ics)})


@comprobacion
def sin_rastreo(c):
    html = _leer("site/index.html", "") or ""
    malos = re.findall(r"google-analytics|googletagmanager|gtag\(|facebook\.net|hotjar|doubleclick", html)
    return R("fallo" if malos else "ok", len(malos), "scripts de rastreo o publicidad en la web", malos)


@comprobacion
def capturas_al_dia(c):
    """Capturas de portada, ficha y lo mejor (móvil y escritorio, y móvil en inglés) de la última prueba en navegador."""
    nombres = [f"{p}-{d}.jpg" for p in ("portada", "ficha", "lo-mejor") for d in ("movil", "escritorio")]
    nombres += ["portada-movil-en.jpg", "ficha-movil-en.jpg"]
    faltan = [n for n in nombres if not os.path.exists(ruta(f"docs/capturas/{n}"))]
    if faltan:
        return R("aviso", len(faltan), "capturas que faltan en docs/capturas (se hacen con CAPTURAS=1 en la Action)", faltan)
    hecha = _leer("docs/capturas/fecha.json", {}).get("fecha")         # N9.521: la escribe la propia prueba; la del fichero en GitHub es la de la descarga
    if not hecha:
        return R("aviso", None, "no consta cuándo se hicieron las capturas (falta docs/capturas/fecha.json)")
    dias, tope = (c.hoy - dt.date.fromisoformat(hecha[:10])).days, int(c.umb.get("capturas_dias", 8))
    return R("ok" if dias <= tope else "aviso", dias, f"días desde las capturas (máximo {tope})")





# ---------------------------------------------------------------- procesos
@comprobacion
def llm_sin_pago(c):
    """R12: ni la configuración ni ningún workflow usan una clave de API de pago (solo el plan Pro, CLAUDE_CODE_OAUTH_TOKEN)."""
    llm = (c.config.get("enriquecimiento") or {}).get("llm") or {}
    malos = ["data/config.yaml: enriquecimiento.llm.activo"] if llm.get("activo") else []
    for f in sorted(glob.glob(ruta(".github/workflows/*.yml"))):
        if "ANTHROPIC_API_KEY" in open(f, encoding="utf-8").read():
            malos.append(os.path.relpath(f, RAIZ) + ": usa ANTHROPIC_API_KEY")
    return R("fallo" if malos else "ok", len(malos), "API de pago desactivada en la configuración y sin clave en los workflows", malos)


@comprobacion
def pruebas_web_que_faltan(c):
    """N9.103-7.11: requisitos con `web:NOMBRE` en data/requisitos.yaml cuyo NOMBRE no aparece como texto en ninguna prueba de tests/e2e
    (sin esa prueba el requisito se queda en «sin comprobar» para siempre). Excluye los requisitos `descartado`. Es estático: no ejecuta
    el navegador ni mira data/validacion_web.json. Aviso (nunca fallo) con el recuento; el motivo para retirar un requisito va en
    `descartado:`, no se quita en silencio. No inventa pruebas: solo dice cuántas faltan."""
    datos = yaml.safe_load(open(ruta("data/requisitos.yaml"), encoding="utf-8"))
    pedidas = {}
    for r in datos.get("requisitos") or []:
        if r.get("descartado"):
            continue
        for n in r.get("comprobaciones") or []:
            if n.startswith("web:"):
                pedidas.setdefault(n[4:], []).append(r["id"])
    fuentes = glob.glob(ruta("tests/e2e/*.mjs")) + glob.glob(ruta("tests/e2e/*.cjs"))
    if not fuentes:
        return R("sin_datos", None, "no hay tests/e2e en este checkout")
    texto = "\n".join(open(f, encoding="utf-8").read() for f in fuentes)
    faltan = sorted(n for n in pedidas if not re.search(r"""['"`]""" + re.escape(n) + r"""['"`]""", texto))
    return R("ok" if not faltan else "aviso", len(faltan),
             f"{len(faltan)} de {len(pedidas)} nombres web: sin prueba en tests/e2e (escribir la prueba o retirar el requisito con `descartado:` y motivo)",
             [f"{n} ({', '.join(pedidas[n])})" for n in faltan])


@comprobacion
def modulos_con_prueba(c):
    """R38: cada módulo de `scraper/` aparece en alguna prueba de `tests/` (se importa o se nombra). Mide cobertura de módulos,
    no cuántas pruebas hay; los módulos sin ninguna son el aviso."""
    pruebas = "\n".join(open(f, encoding="utf-8").read() for f in glob.glob(ruta("tests/*.py")) + glob.glob(ruta("tests/*/*.py")))
    sin = sorted(os.path.basename(f)[:-3] for f in glob.glob(ruta("scraper/*.py"))
                 if not os.path.basename(f).startswith("_") and not re.search(r"\b" + os.path.basename(f)[:-3] + r"\b", pruebas))
    return R("ok" if not sin else "aviso", len(sin), "módulos de scraper/ que ninguna prueba nombra", sin)


@comprobacion
def sin_secretos(c):
    try:
        archivos = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True).stdout.split()
    except OSError:
        return R("sin_datos")
    rx = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|xox[bp]-[0-9A-Za-z-]{20,}")
    malos = []
    for a in archivos:
        p = os.path.join(RAIZ, a)
        if not os.path.isfile(p):
            continue                                  # listado en git pero ya no está en disco
        if os.path.getsize(p) > 2_000_000 or a.endswith((".jpg", ".png")):
            continue
        try:
            if rx.search(open(p, encoding="utf-8", errors="ignore").read()):
                malos.append(a)
        except OSError:
            pass
    return R("fallo" if malos else "ok", len(malos), "claves o tokens escritos en el repositorio", malos)





@comprobacion
def estudio_repetible(c):
    cap = _leer("docs/estado-del-arte/capturas.json", {}) or {}
    ok = os.path.exists(ruta("estudio/capturar.mjs")) and os.path.exists(ruta("estudio/referencias.yaml")) and cap
    if not ok:
        return R("fallo", detalle="falta el estudio repetible o sus capturas")
    dias = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(cap["fecha"].replace("Z", "+00:00"))).days
    maximo = int(c.umb.get("estudio_max_dias", 120))
    return R("ok" if dias <= maximo else "aviso", dias, f"días desde el último estudio (máximo {maximo})")


# ---------------------------------------------------------------- idiomas de la web (L3–L5)
def _textos_idioma(l):
    t = _leer(f"site/i18n/{l}.json")
    return t if isinstance(t, dict) else None


def _marcas(texto):
    return sorted(set(re.findall(r"\{(\w+)\}", texto)))


@comprobacion
def idiomas_completos(c):
    """Cada idioma de web.idiomas tiene su archivo con las mismas claves, plurales y huecos ({n}…) que el
    principal, sin textos vacíos; y toda clave que usan app.js e index.html existe."""
    idiomas = (c.config.get("web") or {}).get("idiomas") or ["es"]
    textos = {l: _textos_idioma(l) for l in idiomas}
    faltan_archivos = [l for l, t in textos.items() if t is None]
    if faltan_archivos:
        return R("fallo", detalle="faltan archivos de idioma", ejemplos=[f"site/i18n/{l}.json" for l in faltan_archivos])
    base, problemas = textos[idiomas[0]], []
    for l in idiomas[1:]:
        t = textos[l]
        problemas += [f"{l}: falta «{k}»" for k in base if k not in t]
        problemas += [f"{l}: sobra «{k}»" for k in t if k not in base]
        for k, v in base.items():
            if k not in t:
                continue
            w = t[k]
            if isinstance(v, dict) != isinstance(w, dict):
                problemas.append(f"{l}: «{k}» con y sin plural")
                continue
            formas = v.keys() if isinstance(v, dict) else [None]
            for fo in formas:
                a, b = (v[fo], w.get(fo)) if fo else (v, w)
                if not b or not str(b).strip():
                    problemas.append(f"{l}: «{k}»{'/' + fo if fo else ''} vacío")
                elif _marcas(str(a)) != _marcas(str(b)):
                    problemas.append(f"{l}: «{k}» con huecos distintos {_marcas(str(a))} / {_marcas(str(b))}")
    app = codigo_web()
    html = _leer("site/index.html", "") or ""
    # claves pedidas: t("clave"…) en app.js, data-i18n y data-i18n-attr en index.html
    pedidas = set(re.findall(r'\bt\(\s*"([^"]+)"', app)) | set(re.findall(r'data-i18n="([^"]+)"', html))
    pedidas |= {k for attrs in re.findall(r'data-i18n-attr="([^"]+)"', html) for k in re.findall(r"=([\w.]+)", attrs)}
    prefijos = tuple({k for k in pedidas if k.endswith((".", "_"))} | set(re.findall(r'"([a-z_]+\.)"\s*\+', app)))      # t("lista." + estado): claves por prefijo
    problemas += [f"clave usada en la web y sin texto: «{k}»" for k in sorted(pedidas) if k not in base and k not in prefijos]
    # textos que salen de los datos: el tipo de disco ("álbum (directo)") tiene su texto en cada idioma
    tipos = {d.get("tipo") for d in c.web.get("discos", []) if d.get("tipo") and d.get("tipo") != "álbum"}
    problemas += [f"tipo de disco sin texto: «ficha.tipo.{x}»" for x in sorted(tipos) if f"ficha.tipo.{x}" not in base]
    # sin usar: ni pedidas ni escritas como texto en app.js (p. ej. t(n >= 8 ? "nota.a" : "nota.b"))
    literales = set(re.findall(r'"([a-z_]+\.[\w.]+)"', app))
    sin_usar = [k for k in base if not k.startswith("_") and k not in pedidas | literales and not k.startswith(prefijos)]
    if problemas:
        return R("fallo", len(problemas), "textos de la web incompletos entre idiomas", problemas)
    return R("aviso" if sin_usar else "ok", len(base),
             f"textos en {', '.join(idiomas)} completos y con los mismos huecos"
             + (f"; {len(sin_usar)} sin usar" if sin_usar else ""), sin_usar)


@comprobacion
def paginas_de_disco(c):
    """C1: cada disco publicado tiene su página propia (site/d/<id>.html) con la vista previa para compartir."""
    ids = [d["id"] for d in c.web.get("discos", [])]
    if not ids:
        return R("sin_datos", detalle="la web aún no está generada")
    if (_leer("site/data/generado.json", {}) or {}).get("modo") == "previa" or not os.path.isdir(ruta("site/d")):
        return R("sin_datos", detalle="la web se generó solo en modo previa: no escribe las páginas de disco, no hay nada que comprobar")
    faltan, sin_vista = [], []
    for i in ids:
        p = ruta(f"site/d/{i}.html")
        if not os.path.exists(p):
            faltan.append(i)
        elif i == ids[0] or len(sin_vista) < 10:
            with open(p, encoding="utf-8") as f:
                txt = f.read()
            if 'property="og:title"' not in txt or f"#disco={i}" not in txt:
                sin_vista.append(i)
    sobran = len(glob.glob(ruta("site/d/*.html"))) - (len(ids) - len(faltan))
    malos = faltan + sin_vista
    return R("fallo" if malos else "ok", len(ids) - len(faltan),
             f"páginas de disco de {len(ids)} (faltan {len(faltan)}, sin vista previa {len(sin_vista)}, sobran {sobran})", malos)


@comprobacion
def resumen_corto(c):
    """C19: el resumen de la ficha tiene 1 o 2 frases y ninguna es una cita de reseña ni datos de tienda."""
    cfg = c.config.get("web") or {}
    maximo = int(cfg.get("resumen_max", 2))
    total = con = 0
    largos = []
    for i, d in c.fichas.items():
        total += 1
        if d.get("dicen"):
            con += 1
            if len(d["dicen"]) > maximo:
                largos.append(f"{i}: {len(d['dicen'])} frases")
            if set(d["dicen"]) & set(d.get("listas") or []):
                largos.append(f"{i}: el nombre de una lista de fin de año sale como resumen")
    if not total:
        return R("sin_datos", detalle="la web aún no está generada")
    return R("fallo" if largos else "ok", round(100 * con / total, 1),
             f"% de fichas con resumen ({con} de {total}); todas con 1–{maximo} frases", largos)


@comprobacion
def nombres_de_medios(c):
    """Los medios y fuentes de la ficha publicada salen con su nombre, sin la descripción interna de
    data/fuentes.yaml en español ("– reseñas", "(punk)"): se verían igual en la web en inglés."""
    malos = {}
    for d in c.fichas.values():
        for x in d.get("resenas", []) + d.get("fuentes", []):
            if re.search(r"\s[–—]\s|\(", x.get("nombre") or ""):
                malos[x["nombre"]] = malos.get(x["nombre"], 0) + 1
    if not c.fichas:
        return R("sin_datos", detalle="la web aún no está generada")
    return R("fallo" if malos else "ok", len(malos), "nombres de medios con descripción interna en la web",
             [f"{n} ({k} fichas)" for n, k in sorted(malos.items(), key=lambda x: -x[1])])


def _artistas_publicados(c):
    """(MBID del artista principal de cada disco publicado, datos de data/artistas.json)."""
    discos = c.discos["discos"] if isinstance(c.discos, dict) else c.discos
    mbids = [(d.get("mbid_artistas") or [None])[0] for d in discos]
    return [m for m in mbids if m], _leer(c.config["rutas"].get("artistas", "data/artistas.json"), {}) or {}


@comprobacion
def origen_artistas(c):
    """J4: de los discos cuyo artista está en MusicBrainz, cuántos tienen su país de origen (scraper/artistas.py)."""
    mbids, arts = _artistas_publicados(c)
    if not arts:
        return R("sin_datos", detalle="aún no se ha ejecutado la fase artistas")
    con = sum(1 for m in mbids if ((arts.get(m) or {}).get("origen") or {}).get("pais"))
    pct = round(100 * con / len(mbids), 1) if mbids else 0
    minimo = float((c.config.get("validacion") or {}).get("origen_min_pct", 80))
    return R("ok" if pct >= minimo else "fallo", pct, f"% de discos (con artista en MusicBrainz) con el país del artista (mínimo {minimo:g} %)")


@comprobacion
def discografia_artistas(c):
    """J6: artistas publicados (con identificador de MusicBrainz) que tienen su discografía."""
    mbids, arts = _artistas_publicados(c)
    if not arts:
        return R("sin_datos", detalle="aún no se ha ejecutado la fase artistas")
    unicos = set(mbids)
    con = sum(1 for m in unicos if "fecha_discografia" in (arts.get(m) or {}))
    pct = round(100 * con / len(unicos), 1) if unicos else 0
    minimo = float((c.config.get("validacion") or {}).get("discografia_min_pct", 80))
    return R("ok" if pct >= minimo else "fallo", pct, f"% de artistas con su discografía consultada en MusicBrainz (mínimo {minimo:g} %)")


@comprobacion
def popularidad_discos(c):
    """J5: popularidad de ListenBrainz (oyentes). Solo la tienen los discos que alguien ha escuchado allí: se
    comprueba que la consulta se hizo y trae datos, y el porcentaje queda como dato."""
    discos = c.discos["discos"] if isinstance(c.discos, dict) else c.discos
    pop = _leer(c.config["rutas"].get("popularidad", "data/popularidad.json"), None)
    if pop is None:
        return R("sin_datos", detalle="aún no se ha consultado ListenBrainz")
    con_mbid = [d for d in discos if d.get("mbid")]
    con = sum(1 for d in con_mbid if d["mbid"] in pop)
    pct = round(100 * con / len(con_mbid), 1) if con_mbid else 0
    minimo = float((c.config.get("validacion") or {}).get("popularidad_min_pct", 5))
    return R("ok" if pct >= minimo else "fallo", pct, f"% de discos (con identificador) con oyentes en ListenBrainz (mínimo {minimo:g} %)")


@comprobacion
def resenas_por_mes(c):
    """30-nov: las reseñas tienen que llegar a todo el año, no solo a los últimos meses (las fuentes se leían hasta
    un número fijo de páginas y de enero a junio faltaban: Ella Langley – Dandelion). Por familia y mes: % de discos
    con alguna reseña; fallo si un mes (con 15 discos o más) queda por debajo de la mitad de la media de su familia
    (validacion.resenas_mes_min_fraccion)."""
    anios = {str(a) for a in c.config["ventana"].get("anios_completos") or []}
    pub = [d for d in _publicados(c) if d.get("fecha", "")[:4] in anios]
    cuenta = {}
    for d in pub:
        for f in d.get("familias") or []:
            t, n = cuenta.get((f, d["fecha"][:7]), (0, 0))
            cuenta[(f, d["fecha"][:7])] = (t + 1, n + (1 if d.get("resenas") else 0))
    # 6-dic: las reseñas tardan semanas en salir; un mes solo se mide cuando han pasado `resenas_mes_espera_dias`
    # desde su último día (noviembre no se mide hasta el 30 de diciembre)
    espera = int(c.umb.get("resenas_mes_espera_dias", 30))
    limite = (dt.date.today() - dt.timedelta(days=espera)).isoformat()[:7]
    cuenta = {k: v for k, v in cuenta.items() if v[0] >= 15 and k[1] < limite}
    if not cuenta:
        return R("sin_datos")
    fr = float(c.umb.get("resenas_mes_min_fraccion", 0.5))
    excepciones = set(c.umb.get("resenas_mes_excepciones") or [])      # documentadas en data/config.yaml
    tabla, bajos = {}, []
    for f in sorted({k[0] for k in cuenta}):
        pct = {m: round(100 * n / t, 1) for (g, m), (t, n) in sorted(cuenta.items()) if g == f}
        media = sum(pct.values()) / len(pct)
        tabla[f] = pct
        bajos += [f"{f} {m}: {v} % (media de la familia {media:.0f} %)" for m, v in pct.items()
                  if v < fr * media and f"{f} {m}" not in excepciones]
    return R("fallo" if bajos else "ok", tabla, f"% de discos con reseña por familia y mes; ningún mes por debajo del {fr:.0%} de su media", bajos)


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
def descubrimiento_referencias(c):
    """¿Perdemos discos? Frente a referencias independientes (scraper/referencias.py): de los discos de
    nuestros géneros que tiene la referencia, cuántos no tenemos."""
    ref = _leer("data/referencias.json", {}) or {}
    if not ref.get("referencias"):
        return R("sin_datos", detalle="sin lectura de referencias (python -m scraper.referencias)")
    tope = float(c.umb.get("perdidos_max_pct", 10))
    peor, detalle, ejemplos = "ok", [], []
    for rid, r in ref["referencias"].items():
        cnt = Counter(i["resultado"] for i in r["items"])
        base = cnt["en_web"] + cnt["perdido"]
        pct = round(100 * cnt["perdido"] / base, 1) if base else None
        detalle.append(f"{r['nombre']}: {r['estado']}, {len(r['items'])} discos · en la web {cnt['en_web']} · perdidos {cnt['perdido']} "
                       f"({pct} %) · descartados con motivo {cnt['descartado']} · no son novedad {cnt['no_es_nuevo']} · "
                       f"de otros géneros {cnt['fuera_de_genero']} · sin poder saber su género {cnt['sin_genero']}")
        ejemplos += [f"perdido: {i['artista']} – {i['titulo']} ({', '.join(i.get('generos', [])[:3])})" for i in r["items"] if i["resultado"] == "perdido"]
        ejemplos += [f"sin género: {i['artista']} – {i['titulo']}" for i in r["items"] if i["resultado"] == "sin_genero"]
        if r["estado"] != "ok" or pct is None:
            peor = "aviso" if peor == "ok" else peor
        elif pct > tope:
            peor = "fallo"
    return R(peor, None, " | ".join(detalle) + f" (máximo {tope} % perdidos)", ejemplos)


# ---------------------------------------------------------------- peticiones del usuario y discos conocidos (4-dic)
def _yaml(rel, defecto=None):
    p = ruta(rel)
    return yaml.safe_load(open(p, encoding="utf-8")) if os.path.exists(p) else defecto


@comprobacion
def peticiones_registradas(c):
    """Cada petición del chat (data/peticiones.yaml) nombra requisitos que existen, y todos los mensajes del
    usuario están apuntados (en una petición, como repetición o como «sin petición»)."""
    pet = _yaml("data/peticiones.yaml")
    if not pet:
        return R("fallo", 0, "falta data/peticiones.yaml")
    ids = {r["id"] for r in yaml.safe_load(open(ruta("data/requisitos.yaml"), encoding="utf-8"))["requisitos"]}
    malas = [f"{p['id']}: sin requisitos" for p in pet["peticiones"] if not p.get("requisitos")]
    malas += [f"{p['id']}: requisito desconocido {r}" for p in pet["peticiones"] for r in p.get("requisitos", []) if r not in ids]
    from . import tareas
    hay = {x["id"] for x in tareas.cargar()}
    malas += [f"{p['id']}: la tarea {t} no existe" for p in pet["peticiones"] for t in tareas.tareas_de(p) if t not in hay]
    vistos = {p["mensaje"] for p in pet["peticiones"]} | {m for p in pet["peticiones"] for m in p.get("tambien", [])} \
        | set(pet.get("mensajes_sin_peticion") or [])
    ultimo = max(vistos - {0}) if vistos - {0} else 0
    huecos = sorted(set(range(1, ultimo + 1)) - vistos)
    malas += [f"mensaje {m} sin apuntar" for m in huecos]
    return R("fallo" if malas else "ok", len(pet["peticiones"]),
             f"{len(pet['peticiones'])} peticiones de {ultimo} mensajes; todas con requisito", malas)


@comprobacion
def datos_al_dia(c):
    """Los discos de cada semana entran solos: la última recogida de todas las fuentes (la semanal o una completa)
    no tiene más de `datos_max_dias` días. Una lectura parcial de unas pocas fuentes no cuenta (va aparte)."""
    f = (c.estado_fuentes or {}).get("fecha")
    if not f:
        return R("sin_datos")
    dias = (c.hoy - dt.date.fromisoformat(f[:10])).days
    tope = int(c.umb.get("datos_max_dias", 8))
    return R("ok" if dias <= tope else "fallo", dias, f"última recogida de todas las fuentes el {f[:10]} (hace {dias} días; máximo {tope})")








def _clave_titulo(t: str) -> str:
    from .util import clave_nombre
    return clave_nombre(re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", t or "")) or clave_nombre(t)


@comprobacion
def famosos_presentes(c):
    """De los discos conocidos de nuestros géneros (con artículo en las listas «List of AAAA albums» de
    Wikipedia, que guarda la fase criticas en data/referencia_wikipedia.json), cuántos están en la web."""
    from .util import clave_nombre
    ref = _leer(c.rutas.get("referencia_wikipedia", "data/referencia_wikipedia.json"), None)
    if not ref:
        return R("sin_datos")
    pub = _publicados(c)
    claves = {(clave_nombre(d["artista"]), _clave_titulo(d["titulo"])) for d in pub}
    por_artista = defaultdict(list)
    for d in pub:
        por_artista[clave_nombre(d["artista"])].append(_clave_titulo(d["titulo"]))
    desc = {(clave_nombre(x.get("artista")), _clave_titulo(x.get("titulo"))): x.get("motivo") for x in c.descartados}
    hoy = c.hoy.isoformat()
    nuestros = [x for x in ref.get("discos", []) if x.get("nuestro") and not x.get("ep") and (x.get("fecha") or "") <= hoy]
    if not nuestros:
        return R("sin_datos")
    faltan, explicados = [], []
    rx_valido = re.compile(c.umb["famosos_motivos_validos"]) if c.umb.get("famosos_motivos_validos") else None
    for x in nuestros:
        a, t = clave_nombre(x["artista"]), _clave_titulo(x["titulo"])
        if (a, t) in claves:
            continue
        # «Ei8ht» / «Eight», «Part III» / «Pt. III»: mismo artista y título muy parecido
        import difflib
        if any(difflib.SequenceMatcher(None, t, o).ratio() >= 0.8 for o in por_artista.get(a, [])):
            continue
        motivo = desc.get((a, t))
        texto = f"{x['artista']} – {x['titulo']} ({x.get('genero') or 's/g'})" + (f": descartado, {motivo}" if motivo else "")
        # apartado por una regla del usuario (EP, reedición, recopilatorio, otro idioma…): no es un disco perdido
        (explicados if motivo and rx_valido and rx_valido.search(motivo) else faltan).append(texto)
    base = len(nuestros) - len(explicados)
    pct = round(100 * (base - len(faltan)) / base, 1) if base else None
    minimo = float(c.umb.get("famosos_min_pct", 95))
    return R("ok" if pct is not None and pct >= minimo else "fallo", pct,
             f"{base - len(faltan)} de {base} discos conocidos de nuestros géneros están en la web (mínimo {minimo} %); "
             f"{len(explicados)} apartados por las reglas (EP, reedición, otro idioma…)", faltan + [f"(regla) {e}" for e in explicados])



def _respuestas(c):
    return (_leer_yaml("data/respuestas.yaml") or {})


def _leer_yaml(rel):
    p = ruta(rel)
    return yaml.safe_load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def _documentado(clave):
    """K4: la respuesta dada al usuario sigue escrita en la documentación (data/respuestas.yaml)."""
    def f(c):
        r = (_respuestas(c).get("respuestas") or {}).get(clave)
        if not r:
            return R("sin_datos")
        texto = "\n".join((_leer(d, "") or "") for d in r["docs"]).lower()
        faltan = [t for t in r["contiene"] if t.lower() not in texto]
        return R("fallo" if faltan else "ok", len(r["contiene"]) - len(faltan),
                 f"{clave}: respuesta documentada en {', '.join(r['docs'])}", faltan)
    f.__name__ = f"respuesta_{clave.lower()}"
    f.__doc__ = f"K4: la respuesta de {clave} sigue en la documentación."
    return comprobacion(f)


for _k in ("R25", "M10", "M7", "M8"):
    _documentado(_k)





@comprobacion
def sin_jerga(c):
    """M5: los textos escritos para el usuario no llevan jerga técnica (data/respuestas.yaml, sin_jerga)."""
    r = _respuestas(c).get("sin_jerga")
    if not r:
        return R("sin_datos")
    malos = []
    for d in r["docs"]:
        # las líneas «- Q0xx» citan lo que pidió el usuario con sus propias palabras: no se tocan
        t = "\n".join(l for l in (_leer(d, "") or "").lower().splitlines() if not l.startswith("- q")).lower()
        for w in r["prohibidas"]:
            if re.search(r"(?<![\w-])" + re.escape(w.lower()) + r"(?![\w-])", t):
                malos.append(f"{d}: «{w}»")
    return R("fallo" if malos else "ok", len(malos), "textos para el usuario sin jerga técnica", malos)

@comprobacion
def perdidos_reportados(c):
    """Los discos que el usuario dijo que faltaban (data/revision_perdidos.csv) están en la web, o tienen apuntada
    una causa comprobada que lo impide (p. ej. sale después de la última recogida)."""
    from .util import clave_nombre
    p = ruta("data/revision_perdidos.csv")
    if not os.path.exists(p):
        return R("sin_datos")
    filas = list(csv.DictReader(open(p, encoding="utf-8")))
    claves = {(clave_nombre(d["artista"]), _clave_titulo(d["titulo"])) for d in _publicados(c)}
    faltan, explicados = [], []
    for f in filas:
        if (clave_nombre(f["artista"]), _clave_titulo(f["titulo"])) in claves:
            continue
        (explicados if (f.get("causa") or "").strip() else faltan).append(
            f"{f['artista']} – {f['titulo']}" + (f": {f['causa']}" if f.get("causa") else ""))
    estado = "fallo" if faltan else ("aviso" if explicados else "ok")
    return R(estado, len(filas) - len(faltan) - len(explicados),
             f"{len(filas) - len(faltan) - len(explicados)} de {len(filas)} en la web; {len(explicados)} con causa apuntada",
             faltan + explicados)


@comprobacion
def fama_cobertura(c):
    """R42: cada disco publicado tiene alguna medida de lo conocido que es (seguidores del artista en Deezer, oyentes
    en ListenBrainz o reseñas) para ponerlo en su sitio; sin ninguna, quedaría al final aunque fuera famoso."""
    from .web import senales_fama
    fama_art = _leer(c.rutas.get("fama_artistas", "data/fama_artistas.json"), None)
    if not fama_art:
        return R("sin_datos", detalle="aún no hay data/fama_artistas.json (fase artistas)")
    pop = _leer(c.rutas.get("popularidad", "data/popularidad.json"), {})
    pub = _publicados(c)
    sin = [d for d in pub if not any(v for k, v in senales_fama(d, fama_art, pop).items() if k != "wikipedia")]
    pct = round(100 * (len(pub) - len(sin)) / len(pub), 1) if pub else None
    if pct is None:
        return R("sin_datos")
    minimo = float(c.umb.get("fama_min_pct", 95))
    return R("ok" if pct >= minimo else "fallo", pct, f"{len(pub) - len(sin)} de {len(pub)} discos con alguna medida de fama (mínimo {minimo} %)",
             [f"{d['artista']} – {d['titulo']}" for d in sin])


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


@comprobacion
def trabajo_largo_en_github(c):
    """P10 (5-dic): las tareas largas no dependen de la sesión. La Action se puede lanzar a mano (también en la rama de
    trabajo, con modo completa o incremental) y solo publica la web desde main."""
    p = ruta(".github/workflows/semanal.yml")
    if not os.path.exists(p):
        return R("fallo", None, "falta .github/workflows/semanal.yml")
    with open(p, encoding="utf-8") as f:
        wf = yaml.safe_load(f)
    disparadores = wf.get("on") or wf.get(True) or {}
    malos = []
    if "workflow_dispatch" not in disparadores:
        malos.append("no se puede lanzar a mano (workflow_dispatch)")
    pub = ruta(".github/workflows/publicar.yml")           # desde 7-dic la publicación vive en su propio workflow
    if not os.path.exists(pub):
        malos.append("falta .github/workflows/publicar.yml (la publicación de la web)")
    else:
        with open(pub, encoding="utf-8") as f:
            texto = f.read()
        if "deploy-pages" not in texto or "ref: main" not in texto:
            malos.append("publicar.yml no despliega desde main")
    if "publicar" in (wf.get("jobs") or {}):
        malos.append("semanal.yml vuelve a publicar la web: debe hacerlo solo publicar.yml")
    return R("fallo" if malos else "ok", len(malos), "la Action hace lo largo en cualquier rama y la web se publica solo desde main (publicar.yml)", malos)





# ---------------------------------------------------------------- motor
SEVERIDADES = ("bloquea", "vigila", "info")


def cargar_requisitos() -> dict:
    """data/requisitos.yaml leído UNA vez y con su forma comprobada: un requisito mal escrito es un error, no un ⚫ silencioso."""
    datos = yaml.safe_load(open(ruta("data/requisitos.yaml"), encoding="utf-8"))
    problemas = problemas_de_forma(datos)
    if problemas:
        raise ValueError("data/requisitos.yaml mal formado: " + "; ".join(problemas[:10]))
    return datos


def problemas_de_forma(datos: dict, comprobaciones: dict | None = None, severidades: tuple = SEVERIDADES) -> list[str]:
    """N9.103-7.4: cada requisito tiene id único, capa, texto y una regla ejecutable por cada nombre de `comprobaciones`
    («id sin regla» = nombre que no existe aquí ni como web:); las fases y la severidad apuntan a ids que existen."""
    comp = COMPROBACIONES if comprobaciones is None else comprobaciones
    malos, ids = [], set()
    for r in datos.get("requisitos") or []:
        i = r.get("id")
        if not i or i in ids:
            malos.append(f"id repetido o vacío: {i!r}")
        ids.add(i)
        for k in ("texto", "capa", "comprobaciones"):
            if k not in r:
                malos.append(f"{i}: falta {k}")
        if not isinstance(r.get("comprobaciones"), list):
            malos.append(f"{i}: comprobaciones debe ser una lista")
            continue
        malos += [f"{i}: la regla «{n}» no existe" for n in r["comprobaciones"] if not n.startswith(("web:", "prueba:")) and n not in comp]
        if not r["comprobaciones"] and not r.get("sin_comprobacion") and not r.get("descartado"):
            malos.append(f"{i}: sin comprobaciones y sin `sin_comprobacion` (el motivo)")
    for f, lista in (datos.get("fases") or {}).items():
        malos += [f"fase {f}: {i} no existe" for i in lista if i not in ids]
    for i, sev in (datos.get("severidad") or {}).items():
        if i not in ids or sev not in severidades:
            malos.append(f"severidad de {i}: {sev!r} no válida")
    return malos


def reglas_sin_requisito(datos: dict, comprobaciones: dict | None = None) -> list[str]:
    """«Regla sin id»: función registrada con @comprobacion que ningún requisito usa (no puede fallar a nadie)."""
    usadas = {n for r in datos["requisitos"] for n in r["comprobaciones"]}
    return sorted(n for n in (COMPROBACIONES if comprobaciones is None else comprobaciones) if n not in usadas)


def severidades(datos: dict, cfg_publicacion: dict, umbrales: dict | None = None) -> dict:
    """id → {severidad, fase_duena}. Por defecto: los requisitos de una fase de `publicacion.fases` (W1-W12) bloquean; los de
    fases posteriores (W13+) y los que no son de ninguna fase vigilan; los que no tienen comprobación son informativos. Lo
    que diga `severidad:` en requisitos.yaml manda. La fase dueña sale de la capa (`validacion.fase_duena_por_capa`)."""
    publicadas = set(cfg_publicacion.get("fases") or [])
    en_fase = defaultdict(set)
    for f, lista in (datos.get("fases") or {}).items():
        for i in lista:
            en_fase[i].add(f)
    explicita = datos.get("severidad") or {}
    duena = (umbrales or {}).get("fase_duena_por_capa") or {}
    res = {}
    for r in datos["requisitos"]:
        i = r["id"]
        if i in explicita:
            sev = explicita[i]
        elif not r["comprobaciones"]:
            sev = "info"
        elif en_fase[i] & publicadas:
            sev = "bloquea"
        else:
            sev = "vigila"
        res[i] = {"severidad": sev, "fase_duena": r.get("duena") or duena.get(r["capa"]) or r["capa"]}
    return res


def ejecutar() -> dict:
    c = Contexto()
    datos = cargar_requisitos()
    reqs = datos["requisitos"]
    sev = severidades(datos, c.config.get("publicacion") or {}, c.umb)
    res_comp = {}
    for nombre, f in COMPROBACIONES.items():
        try:
            res_comp[nombre] = f(c)
        except Exception as e:      # una comprobación rota no tumba las demás: se ve como fallo
            res_comp[nombre] = R("fallo", detalle=f"error al comprobar: {type(e).__name__}: {e}")
    res_req = {}
    for r in reqs:
        estados = []
        for nombre in r["comprobaciones"]:
            if nombre.startswith("web:"):
                v = c.web_pruebas.get(nombre[4:])
                # sin resultado: si la prueba en navegador ya se ejecutó, es que esa comprobación no existe aún
                if v is None:
                    estados.append("sin_comprobar" if c.web_pruebas else "sin_datos")
                else:
                    ok = v.get("ok") if isinstance(v, dict) else v     # misma regla que auditoria.evidencia_requisito
                    estados.append("ok" if ok else "fallo")
            elif nombre.startswith("prueba:"):            # N9.489: lo comprueba una prueba que corre en cada subida; aquí, que siga existiendo
                from .tareas import prueba_existe
                estados.append("ok" if prueba_existe(nombre[7:]) else "fallo")
            else:
                estados.append(res_comp.get(nombre, {"estado": "sin_comprobar"})["estado"])
        estado = min(estados, key=lambda e: ORDEN[e]) if estados else "sin_comprobar"
        res_req[r["id"]] = {"estado": estado, "capa": r["capa"], "texto": r["texto"], "comprobaciones": r["comprobaciones"],
                            **sev[r["id"]], **({"tarea": r["tarea"]} if r.get("tarea") else {})}
    previos = (_leer("data/validacion.json", {}) or {}).get("requisitos") or {}
    apuntar_rojos(res_req, previos)
    capas = defaultdict(Counter)
    for v in res_req.values():
        capas[v["capa"]][v["estado"]] += 1
    resumen = {k: dict(v) for k, v in sorted(capas.items())}
    fases = {}
    for f, lista in (datos.get("fases") or {}).items():
        faltan = [i for i in lista if res_req.get(i, {}).get("estado") != "ok"]
        fases[f] = {"total": len(lista), "ok": len(lista) - len(faltan), "faltan": faltan, "lista": not faltan}
    por_sev = {s: dict(Counter(v["estado"] for v in res_req.values() if v["severidad"] == s)) for s in SEVERIDADES}
    salida = {"fecha": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "capas": resumen,
              "requisitos": res_req, "comprobaciones": res_comp, "fases": fases,
              "totales": dict(Counter(v["estado"] for v in res_req.values())), "por_severidad": por_sev,
              "peticiones": estado_peticiones(res_req)}
    return salida, c


def apuntar_rojos(res_req: dict, previos: dict) -> None:
    """N9.489: cuántas validaciones seguidas lleva en rojo cada requisito. Lo que ya estaba en rojo no cierra la puerta, y sin esto nadie lo reclamaba."""
    for i, r in res_req.items():
        if r["estado"] == "fallo":
            r["rojo_seguidas"] = 1 + ((previos.get(i) or {}).get("rojo_seguidas", 1) if (previos.get(i) or {}).get("estado") == "fallo" else 0)


def rojos_sin_tarea(requisitos: dict, seguidas: int = 2) -> list[str]:
    return sorted(i for i, r in requisitos.items() if r["estado"] == "fallo" and r.get("rojo_seguidas", 1) >= seguidas and not r.get("tarea"))


def estado_peticiones(res_req: dict) -> dict:
    """Estado de cada petición del usuario, calculado con sus requisitos y sus tareas (no se escribe a mano): `tareas.estado_peticion`."""
    from . import tareas
    generales = {r["id"] for r in cargar_requisitos()["requisitos"] if r.get("general")}
    acaba, lista = tareas.como_acaba(tareas.cargar()), []
    for p in (_yaml("data/peticiones.yaml") or {}).get("peticiones") or []:
        mal = {r for r in p.get("requisitos", []) if res_req.get(r, {}).get("estado") != "ok"}
        estado, faltan = tareas.estado_peticion(p, mal, generales, acaba)
        lista.append({"id": p["id"], "mensaje": p["mensaje"], "pide": p["pide"], "estado": estado, "faltan": faltan,
                      **({"rechazada": p["rechazada"]} if p.get("rechazada") else {})})
    return {"total": len(lista), **Counter(x["estado"] for x in lista), "lista": lista}


def historial(salida: dict, c: Contexto) -> list[str]:
    """Cifras de esta ejecución frente a la anterior: avisa de saltos grandes por fuente, familia y motivo."""
    p = ruta("data/historial_validacion.json")
    hist = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
    motivo = lambda m: re.sub(r"\(.*|«.*|\d{4}-\d\d(-\d\d)?|:.*", "", m).strip()[:50]
    modo = (_leer(c.rutas.get("estado_pipeline", "data/estado_pipeline.json"), {}) or {}).get("modo") or "completa"
    foto = {"fecha": salida["fecha"][:10], "modo": modo, "discos": len(c.discos), "descartados": len(c.descartados),
            "por_familia": dict(Counter(f for d in c.discos for f in d.get("familias", []))),
            "por_fuente": {k: v.get("items", 0) for k, v in (c.estado_fuentes.get("fuentes") or {}).items()},
            "por_motivo": dict(Counter(motivo(x["motivo"]) for x in c.descartados)),
            # mensaje 513: cada fuente guarda SU última lectura, y dentro de la misma carga una puede ser completa y otra solo de lo nuevo
            "lectura": {k: h[-1][0] for k, v in (c.estado_fuentes.get("fuentes") or {}).items() if (h := v.get("historial_items"))}}
    avisos = []
    # se compara con la última ejecución del mismo tipo: una incremental lee solo las últimas semanas
    ant = next((h for h in reversed(hist) if h.get("modo", "completa") == modo and h["fecha"] != foto["fecha"]), None)
    if ant:
        tope = float(c.umb.get("salto_max_pct", 30)) / 100
        otra = lambda clave, k: clave == "por_fuente" and foto["lectura"].get(k) != (ant.get("lectura") or {}).get(k)      # completa frente a «solo lo nuevo»: no se comparan
        for clave in ("por_familia", "por_fuente", "por_motivo"):
            for k, v in foto[clave].items():
                a = ant.get(clave, {}).get(k)
                if a and a >= 20 and abs(v - a) / a > tope and not otra(clave, k):
                    avisos.append(f"{clave.replace('por_', '')} «{k}»: {a} → {v}")
        for k in ant.get("por_fuente", {}):
            if ant["por_fuente"][k] and not foto["por_fuente"].get(k):
                avisos.append(f"fuente «{k}» ha dejado de dar discos ({ant['por_fuente'][k]} → 0)")
    if hist and hist[-1]["fecha"] == foto["fecha"] and hist[-1].get("modo", "completa") == modo:
        hist[-1] = foto
    else:
        hist.append(foto)
    guardar_json(p, hist[-104:], ensure_ascii=False, indent=0)
    return avisos


def escribir_md(salida: dict, avisos: list[str]) -> str:
    L = [f"# Validación automática · {salida['fecha'][:10]}", "",
         "Generado por `python -m scraper.validar` (cada semana en la Action). Cada requisito de "
         "`data/requisitos.yaml` se comprueba solo, con los datos; nada se revisa a mano.", "",
         "🟢 cumple · 🟡 aviso · 🔴 no cumple · ⚪ sin datos todavía · ⚫ sin comprobación automática", "",
         "## Por capa", "", "| Capa | 🟢 | 🟡 | 🔴 | ⚪ | ⚫ |", "|---|---:|---:|---:|---:|---:|"]
    for capa, cnt in salida["capas"].items():
        L.append(f"| {capa} | {cnt.get('ok', 0)} | {cnt.get('aviso', 0)} | {cnt.get('fallo', 0)} | {cnt.get('sin_datos', 0)} | {cnt.get('sin_comprobar', 0)} |")
    t = salida["totales"]
    L += ["", f"**Total: {sum(t.values())} requisitos** · cumplen {t.get('ok', 0)} · aviso {t.get('aviso', 0)} · "
          f"no cumplen {t.get('fallo', 0)} · sin datos {t.get('sin_datos', 0)} · sin comprobación {t.get('sin_comprobar', 0)}", ""]
    ps = salida.get("por_severidad") or {}
    if ps:
        L += ["**Por severidad** (cierra la puerta solo lo que *bloquea*): " + " · ".join(
            f"{k} {sum(v.values())} (🔴 {v.get('fallo', 0)}, 🟡 {v.get('aviso', 0)})" for k, v in ps.items()), ""]
        cierran = [f"{i} ({r['estado']})" for i, r in salida["requisitos"].items() if r.get("severidad") == "bloquea" and r["estado"] in ("fallo", "aviso")]
        if cierran:
            L += ["Requisitos que bloquean y hoy no cumplen: " + ", ".join(cierran), ""]
    if avisos:
        L += ["## Cambios bruscos frente a la ejecución anterior", ""] + [f"- {a}" for a in avisos] + [""]
    L += ["## Comprobaciones que fallan o avisan", ""]
    for n, r in sorted(salida["comprobaciones"].items(), key=lambda kv: ORDEN[kv[1]["estado"]]):
        if r["estado"] in ("fallo", "aviso"):
            val = r["valor"] if not isinstance(r["valor"], dict) else ", ".join(f"{k} {v}" for k, v in list(r["valor"].items())[:8])
            L.append(f"- {ICONO[r['estado']]} **{n}**: {r['detalle']} — {val}")
            L += [f"    - {e}" for e in r["ejemplos"][:5]]
    pe = salida.get("peticiones") or {}
    if pe.get("lista"):
        L += ["", "## Tus peticiones (`data/peticiones.yaml`)", "",
              f"**{pe['total']} peticiones** sacadas del chat · cumplidas {pe.get('cumplida', 0)} · pendientes "
              f"{pe.get('pendiente', 0)} · sin comprobar {pe.get('sin_comprobar', 0)} · rechazadas por una regla tuya {pe.get('rechazada', 0)}. "
              "Cumplida: todos sus requisitos en verde y todas sus tareas hechas. Sin comprobar: nada mira lo que se pidió.", "",
              "| Petición | Mensaje | Qué pediste | Estado | Qué falta |", "|---|---:|---|---|---|"]
        icono = {"cumplida": "🟢", "pendiente": "🔴", "rechazada": "⛔", "sin_comprobar": "⚪"}
        for x in sorted(pe["lista"], key=lambda x: ({"pendiente": 0, "sin_comprobar": 1, "rechazada": 2, "cumplida": 3}[x["estado"]], x["id"])):
            L.append(f"| {x['id']} | {x['mensaje'] or '—'} | {x['pide'][:110]} | {icono[x['estado']]} {x['estado'].replace('_', ' ')} | "
                     f"{', '.join(x['faltan']) if x['estado'] == 'pendiente' else (x.get('rechazada', '')[:80] or '—')} |")
    ma = salida.get("metricas_acierto")
    if ma:
        pr, fj, ab = ma["principal"], ma["f1_jerarquica"], ma["abstencion"]
        L += ["", "## Acierto de la clasificación (muestra ciega revisada)", "",
              f"{ma['casos']} casos. Acierto del subgénero principal **{pr['acierto']}** ({pr['bien']} de {pr['n']}) · F1 jerárquica **{fj['hF']}** "
              f"(hP {fj['hP']}, hR {fj['hR']}) · cobertura {ab['cobertura']} (acierto sobre los respondidos {ab['acierto_sobre_respondidos']}).", "",
              "| Nivel | Precisión | Recuerdo | F1 |", "|---|---:|---:|---:|"]
        L += [f"| {n} | {v['precision']} | {v['recuerdo']} | {v['f1']} |" for n, v in ma["f1_nivel"].items()]
        L += ["", "| Familia | Casos | Bien | Acierto |", "|---|---:|---:|---:|"]
        L += [f"| {f} | {v['n']} | {v['bien']} | {v['acierto']} |" for f, v in ma["por_familia"].items()]
    if salida.get("fases"):
        L += ["", "## Fases de la web: ¿se pueden publicar?", "",
              "Una fase se publica solo si cumplen **todos** sus requisitos (`python -m scraper.validar --fase W2`).", "",
              "| Fase | Cumplen | Faltan |", "|---|---|---|"]
        for f, v in salida["fases"].items():
            L.append(f"| {f} | {'🟢 ' if v['lista'] else ''}{v['ok']} de {v['total']} | {', '.join(v['faltan']) or '—'} |")
    L += ["", "## Todos los requisitos", "", "| ID | Requisito | Capa | Severidad | Fase dueña | Estado |", "|---|---|---|---|---|---|"]
    for i, r in salida["requisitos"].items():
        L.append(f"| {i} | {r['texto'][:90]} | {r['capa']} | {r.get('severidad', '')} | {r.get('fase_duena', '')} | {ICONO[r['estado']]} {NOMBRE_ESTADO[r['estado']]} |")
    return "\n".join(L) + "\n"


def puerta(salida: dict, cfg: dict, base: dict | None = None) -> tuple[bool, list[str]]:
    """¿Se puede fusionar a main? Cierra SOLO lo que `bloquea`: un requisito de una fase de `publicacion.fases` que no cumple y
    tiene severidad «bloquea», salvo los de `publicacion.aceptados` (pendientes conocidos), y
    cualquier requisito «bloquea» que esté en fallo aunque no sea de ninguna fase. Lo que «vigila» o es «info» se cuenta
    aparte y no cierra. Devuelve (sí/no, líneas).
    N9.479: con `base` (la última validación de la rama `datos`), lo que ya no cumplía antes no cierra (no lo rompe este cambio: suele depender de una carga)
    y se enseña aparte; cierra lo que cumplía y deja de cumplir. Sin `base`, cierra todo lo que no cumple."""
    aceptados = set(cfg.get("aceptados") or [])
    de_antes = set()
    if base and base.get("requisitos"):
        de_antes = {i for f in cfg.get("fases") or [] for i in ((base.get("fases") or {}).get(f) or {}).get("faltan") or []}
        de_antes |= {i for i, r in base["requisitos"].items() if r.get("estado") == "fallo"}
    antiguos = set()
    reqs = salida.get("requisitos") or {}
    bloquea = lambda i: (reqs.get(i) or {}).get("severidad", "bloquea") == "bloquea"
    ok, lineas, vistos = True, [], set()
    for f in cfg.get("fases") or []:
        v = salida["fases"].get(f)
        if not v:
            ok = False
            lineas.append(f"Fase {f}: no existe en data/requisitos.yaml")
            continue
        vistos |= set(v["faltan"])
        faltan = [i for i in v["faltan"] if i not in aceptados and bloquea(i)]
        antiguos |= set(faltan) & de_antes
        faltan = [i for i in faltan if i not in de_antes]
        solo_vigila = [i for i in v["faltan"] if i not in aceptados and not bloquea(i)]
        lineas.append(f"Fase {f}: " + ("cumple" if not faltan else "faltan " + ", ".join(faltan))
                      + (f" (no cierran, vigila/info: {', '.join(solo_vigila)})" if solo_vigila else ""))
        ok = ok and not faltan
    sueltos = [i for i, r in reqs.items() if r.get("severidad") == "bloquea" and r.get("estado") == "fallo"
               and i not in aceptados and i not in vistos]
    antiguos |= set(sueltos) & de_antes
    sueltos = [i for i in sueltos if i not in de_antes]
    if sueltos:
        ok = False
        lineas.append("Requisitos que bloquean fuera de las fases: " + ", ".join(sueltos))
    if antiguos:
        lineas.append("Ya no cumplían antes de este cambio (no cierran): " + ", ".join(sorted(antiguos)))
    lineas.append("PUERTA: " + ("abierta, se puede fusionar" if ok else "cerrada"))
    return ok, lineas


def main(args: list[str] | None = None) -> int:
    args = sys.argv[1:] if args is None else args
    if "--lighthouse" in args:               # resumen de un informe de Lighthouse → data/lighthouse.json
        resumen = resumir_lighthouse(args[args.index("--lighthouse") + 1])
        guardar_json(ruta("data/lighthouse.json"), resumen, ensure_ascii=False, indent=1)
        print(f"Lighthouse móvil: {resumen['puntuacion']} ({resumen['url']})")
    if "--muestra" in args or "--alias" in args:       # prepara las muestras de revisión (no pide red; solo lee los datos)
        c = Contexto()
        if "--muestra" in args:
            filas = construir_muestra_ciega(c)
            escribir_muestra(filas)
            n = sum(1 for r in filas if r.get("conjunto") == "prueba")
            print(f"{RUTA_MUESTRA}: {len(filas)} filas ({n} de prueba ciega, por revisar)")
        if "--alias" in args:
            filas = construir_revision_alias(c)
            with escribir(ruta(RUTA_ALIAS), newline="") as f:
                w = csv.DictWriter(f, fieldnames=COLUMNAS_ALIAS, lineterminator="\n")
                w.writeheader()
                w.writerows(filas)
            print(f"{RUTA_ALIAS}: {len(filas)} filas")
        return 0
    salida, c = ejecutar()
    salida["metricas_clasificacion"] = getattr(c, "metricas_clasificacion", None)
    salida["metricas_acierto"] = getattr(c, "metricas_acierto", None)
    avisos = historial(salida, c)
    salida["avisos_historial"] = avisos
    guardar_json(ruta("data/validacion.json"), salida, ensure_ascii=False, indent=1)
    with escribir(ruta("docs/validacion.md")) as f:
        f.write(escribir_md(salida, avisos))
    from .estado import escribir_sin_fallar
    escribir_sin_fallar()                    # docs/estado.md: hecho, en marcha y pendiente
    t = salida["totales"]
    print(f"Validación: {sum(t.values())} requisitos · 🟢 {t.get('ok', 0)} · 🟡 {t.get('aviso', 0)} · 🔴 {t.get('fallo', 0)} · "
          f"⚪ {t.get('sin_datos', 0)} · ⚫ {t.get('sin_comprobar', 0)}")
    for capa, cnt in salida["capas"].items():
        peor = min(cnt, key=lambda e: ORDEN[e])
        print(f"  {ICONO[peor]} {capa}: " + " · ".join(f"{NOMBRE_ESTADO[e]} {n}" for e, n in sorted(cnt.items(), key=lambda kv: ORDEN[kv[0]])))
    if sin := rojos_sin_tarea(salida["requisitos"]):
        print(f"::warning title=Requisitos en rojo sin tarea::{', '.join(sin)}: llevan al menos dos validaciones seguidas en rojo y ninguna tarea los arregla")
    if avisos:
        print("Cambios bruscos: " + "; ".join(avisos[:5]))
    if "--puerta" in args:            # puerta para fusionar a main sin intervención (workflow publicar-rama.yml)
        cfg = (cargar_config().get("publicacion") or {})
        p_base = next((a.split("=", 1)[1] for a in args if a.startswith("--base=")), None)
        ok, lineas = puerta(salida, cfg, _leer(p_base, {}) if p_base else None)
        print("\n".join(lineas))
        return 0 if ok else 1
    if "--fase" in args:              # puerta para publicar una fase de la web
        f = args[args.index("--fase") + 1]
        v = salida["fases"].get(f)
        if not v:
            print(f"Fase {f}: no existe en data/requisitos.yaml"); return 1
        print(f"Fase {f}: cumplen {v['ok']} de {v['total']}" + (f" · faltan: {', '.join(v['faltan'])}" if v["faltan"] else " · se puede publicar"))
        for i in v["faltan"]:
            r = salida["requisitos"][i]
            print(f"  {ICONO[r['estado']]} {i} {r['texto'][:80]}")
        return 0 if v["lista"] else 1
    return 1 if "--estricto" in args and t.get("fallo") else 0


def cobertura_universo_pct(universo: list[dict], tax, en_web: set, descartados: set) -> tuple[int, int, int]:
    """(total, en la web, descartados con motivo) de los álbumes del universo de MusicBrainz con 2 o más etiquetas y alguna
    etiqueta de nuestros géneros (alias de la taxonomía que no sean géneros ajenos). Subconjunto elegido el 11-dic (N0.20):
    los álbumes con una sola etiqueta o ninguna de las nuestras no se consideran alcanzables."""
    from .util import normalizar
    total = web = desc = 0
    for x in universo:
        et = x.get("etiquetas") or []
        if len(et) < 2 or not any(normalizar(t) in tax.alias and normalizar(t) not in tax.ajenos for t in et):
            continue
        total += 1
        k = (clave_nombre(x.get("artista")), _clave_titulo(x.get("titulo")))
        if k in en_web:
            web += 1
        elif k in descartados:
            desc += 1
    return total, web, desc


@comprobacion
def cobertura_universo(c):
    """N0.20: ¿qué parte de lo que MusicBrainz tiene de nuestros géneros (2025-26) está en la web o descartada con motivo?
    Sin el volcado (data/universo_mb.json, workflow universo.yml) no hay medida."""
    u = (_leer("data/universo_mb.json", {}) or {}).get("discos")
    if not u:
        return R("sin_datos", detalle="falta data/universo_mb.json")
    k = lambda d: (clave_nombre(d.get("artista")), _clave_titulo(d.get("titulo")))
    total, web, desc = cobertura_universo_pct(u, c.tax, {k(d) for d in c.discos}, {k(d) for d in c.descartados})
    if not total:
        return R("sin_datos")
    pct_web, pct_total = round(100 * web / total, 1), round(100 * (web + desc) / total, 1)
    minimo = float(c.umb.get("universo_min_pct", 40))
    return R("ok" if pct_total >= minimo else "fallo", pct_total,
             f"{total} álbumes de MusicBrainz con 2 o más etiquetas y alguna de las nuestras: {web} en la web ({pct_web} %), "
             f"{desc} descartados con motivo; mínimo {minimo} % (web + descartados)")


def titulos_casi_iguales(discos: list[dict], minimo: int = 88) -> list[tuple[dict, dict, int]]:
    """Pares del mismo artista con títulos casi iguales (rapidfuzz ≥ `minimo`) y los mismos números o cifras romanas
    («Vol. 3» ≠ «Vol. 4»). Medido el 12-dic (N0.21): 20 pares en 12.840 discos y unos 15 eran el mismo disco con una errata o un
    sufijo «(Live)»; solo se avisa, no se unen solos (un «Vol. 3» y un «Vol. 4» no son duplicados)."""
    import re
    from collections import defaultdict
    from rapidfuzz import fuzz
    from .util import normalizar
    por = defaultdict(list)
    for d in discos:
        por[normalizar(d["artista"])].append((d, normalizar(d["titulo"])))
    cifras = lambda t: set(re.findall(r"\b(?:\d+|[ivxlc]+)\b", t))
    out = []
    for lista in por.values():
        for i in range(len(lista)):
            for j in range(i + 1, len(lista)):
                (a, ta), (b, tb) = lista[i], lista[j]
                if ta != tb and cifras(ta) == cifras(tb):
                    r = fuzz.token_sort_ratio(ta, tb)
                    if r >= minimo:
                        out.append((a, b, round(r)))
    return out


@comprobacion
@sobre_discos
def duplicados_parecidos(c):
    """N0.21: discos del mismo artista con títulos casi iguales (errata, «(Live)», «No. 3»/«3»): posibles duplicados sin unir."""
    pares = titulos_casi_iguales(c.discos, int(c.umb.get("duplicados_parecidos_min", 88)))
    ejemplos = [f"{a['artista']}: «{a['titulo']}» ~ «{b['titulo']}» ({r})" for a, b, r in pares]
    maximo = int(c.umb.get("duplicados_parecidos_max", 30))
    return R("ok" if len(pares) <= maximo else "aviso", len(pares), f"{len(pares)} pares sospechosos (aviso a partir de {maximo})", ejemplos)


@comprobacion
def calidad_artistas(c):
    """N9.103-5.2 / 5.5 / 5.7 / 5.14 / N9.92: calidad de los datos de artista, por campo. Falla si (a) faltan parecidos_artistas, el índice
    de artistas o las biografías tras la carga; (b) un campo (ficha, discografía, biografía) supera su caducidad en más del
    `artistas_caducado_max_pct` % (10); (c) hay artistas con exactamente 100 filas de discografía sin marca `truncada`. Avisa si una sola
    semana concentra más del `artistas_semana_max_pct` % (15) de las próximas caducidades, o si los discos sin artista pasan de
    `artistas_sin_mbid_max_pct` % (18, N9.92)."""
    from . import artistas_ficha
    r = c.rutas
    cache = _leer(r.get("cache_artistas", "data/cache/artistas.json"), None)
    if cache is None:
        return R("sin_datos", detalle="aún no hay data/cache/artistas.json (fase artistas)")
    cfg = (c.config.get("artistas") or {})
    fallos, avisos, valor = [], [], {}
    for clave, defecto in (("parecidos_artistas", "data/parecidos_artistas.json"), ("indice_artistas", "data/artistas_indice.json"),
                           ("cache_bio_artistas", "data/cache/bio_artistas.json")):
        if not os.path.exists(ruta(r.get(clave, defecto))):
            fallos.append(f"falta {r.get(clave, defecto)} (la carga de artistas debe producirlo)")
    maxc, maxs = float(c.umb.get("artistas_caducado_max_pct", 10)), float(c.umb.get("artistas_semana_max_pct", 15))
    bios = _leer(r.get("cache_bio_artistas", "data/cache/bio_artistas.json"), {}) or {}
    parec = _leer(r.get("parecidos_artistas", "data/parecidos_artistas.json"), {}) or {}
    campos = {   # campo: ({clave: fecha}, días de vida, reparto)
        "ficha": ({m: e.get("fecha_ficha") for m, e in cache.items() if e.get("origen") is not None},
                  int(cfg.get("refrescar_ficha_dias", 180)), int(cfg.get("reparto_ficha_dias", 90))),
        "discografia": ({m: e.get("fecha_discografia") for m, e in cache.items() if e.get("discografia") is not None},
                        int(cfg.get("refrescar_discografia_dias", 60)), int(cfg.get("reparto_caducidad_dias", 60))),
        "biografia": ({q: e.get("f") for q, e in bios.items() if e.get("t")},
                      int((cfg.get("biografia") or {}).get("refrescar_dias", 180)), int((cfg.get("biografia") or {}).get("reparto_caducidad_dias", 60))),
        "parecidos": ({m: e.get("f") for m, e in parec.items()}, int((cfg.get("parecidos") or {}).get("refrescar_dias", 90)), int((cfg.get("parecidos") or {}).get("reparto_caducidad_dias", 60))),
    }
    for nombre, (fechas, dias, reparto) in campos.items():
        con_fecha = {k: f for k, f in fechas.items() if f}
        if not con_fecha:
            continue
        _, vencidas, _ = artistas_ficha.caducidades_por_semana(con_fecha, dias, reparto, c.hoy)
        pct = round(100 * vencidas / len(con_fecha), 1)
        valor[nombre] = {"con_fecha": len(con_fecha), "sin_fecha": len(fechas) - len(con_fecha), "caducados_pct": pct}
        if pct > maxc:
            fallos.append(f"{nombre}: {pct} % caducado (máximo {maxc:g} %)")
        semana = artistas_ficha.max_pct_semana(con_fecha, dias, reparto, c.hoy)
        valor[nombre]["max_semana_pct"] = semana
        if len(con_fecha) >= 100 and semana > maxs:
            avisos.append(f"{nombre}: {semana} % de las caducidades en una semana (máximo {maxs:g} %)")
    cortadas = [m for m, e in cache.items() if len(e.get("discografia") or []) == 100 and not e.get("truncada") and (e.get("rg_leidos") or 0) < (e.get("rg_total") or 101)]      # leídas todas (The Monkees, 119 de 119), 100 es casualidad
    if cortadas:
        fallos.append(f"{len(cortadas)} artistas con exactamente 100 filas de discografía sin marca truncada")
    sin_total = sum(1 for e in cache.values() if e.get("fecha_discografia") and "rg_total" not in e)
    valor["discografias_sin_total"] = sin_total          # N9.539: leídas con una sola página, sin saber cuántos discos hay
    if sin_total > len(cache) * float(c.umb.get("discografias_sin_total_max_pct", 5)) / 100:
        avisos.append(f"{sin_total} discografías leídas con una sola página: no consta si están enteras (N9.538)")
    discos = c.discos["discos"] if isinstance(c.discos, dict) else c.discos
    if discos:
        sin = sum(1 for d in discos if not (d.get("mbid_artistas") or []))
        pct_sin = round(100 * sin / len(discos), 1)
        valor["discos_sin_artista_pct"] = pct_sin
        tope = float(c.umb.get("artistas_sin_mbid_max_pct", 18))
        if pct_sin > tope:
            avisos.append(f"{pct_sin} % de los discos sin artista identificado (máximo {tope:g} %)")
    estado = "fallo" if fallos else ("aviso" if avisos else "ok")
    return R(estado, valor, "calidad por campo de los datos de artista (ficha, discografía, biografía, parecidos)", fallos + avisos)


@comprobacion
def aportacion_fuentes_artistas(c):
    """N9.103-5.12/J6: cada fuente de artistas (MusicBrainz, ListenBrainz, Deezer, Wikidata, TheAudioDB) enseña su aportación y su tasa de
    aciertos (`scraper/artistas_metricas.py`, también en `docs/estado.md`). Avisa (`aviso_aportacion`) si una no ha consultado nada, no
    acierta nunca o acierta menos de `artistas_fuente_tasa_min_pct` % (5), o dio más de la mitad de errores en la última carga."""
    from .artistas_metricas import cargar_aportacion
    f = cargar_aportacion(_leer, c.rutas, float(c.umb.get("artistas_fuente_tasa_min_pct", 5)))
    if f is None:
        return R("sin_datos", detalle="aún no hay data/cache/artistas.json (fase artistas)")
    avisos = [f"{x['nombre']}: {x['aviso_aportacion']}" for x in f.values() if x["aviso_aportacion"]]
    valor = {k: {"consultas": x["consultas"], "aciertos": x["aciertos"], "tasa_pct": x["tasa_pct"]} for k, x in f.items()}
    return R("aviso" if avisos else "ok", valor, "aportación y acierto de cada fuente de artistas", avisos)


if __name__ == "__main__":
    raise SystemExit(main())
