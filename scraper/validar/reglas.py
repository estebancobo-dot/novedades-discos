"""Alcance: solo discos en inglés, sin EP, sin reediciones, dentro de la ventana."""
from __future__ import annotations

import csv
import os
import re
from collections import Counter

from ..config import ruta
from ..util import clave_nombre, de_una_lista
from .comun import R, comprobacion, sobre_discos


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
    listas = bool((c.config.get("recogida") or {}).get("listas_de_cualquier_idioma"))      # mensaje 631: los de las listas de lo mejor, en cualquier idioma
    malos = [d for d in c.discos if d.get("idioma") and d["idioma"] not in permitidos and not (listas and de_una_lista(d))]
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
        return R("aviso", len(fuera), "la web no los enseña y siguen en los datos: recopilatorios, bandas sonoras y EP según el título o la reseña, títulos en otro alfabeto y discos que nadie más confirma", fuera)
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
