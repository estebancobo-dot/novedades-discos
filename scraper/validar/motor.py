"""Ejecuta las comprobaciones de data/requisitos.yaml, escribe el informe y decide la puerta a main."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import sys
from collections import Counter, defaultdict

import yaml

from ..ficheros import escribir
from ..config import cargar_config, ruta
from ..http import guardar_json
from .clasificacion import COLUMNAS_ALIAS, RUTA_ALIAS, RUTA_MUESTRA, construir_muestra_ciega, construir_revision_alias, escribir_muestra
from .comun import COMPROBACIONES, Contexto, ICONO, NOMBRE_ESTADO, ORDEN, R, _leer, _yaml
from .web import resumir_lighthouse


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
    res_req, web_vieja = {}, navegador_de_otra_web()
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
                from ..tareas import prueba_existe
                estados.append("ok" if prueba_existe(nombre[7:]) else "fallo")
            else:
                estados.append(res_comp.get(nombre, {"estado": "sin_comprobar"})["estado"])
        estado = min(estados, key=lambda e: ORDEN[e]) if estados else "sin_comprobar"
        res_req[r["id"]] = {"estado": estado, "capa": r["capa"], "texto": r["texto"], "comprobaciones": r["comprobaciones"],
                            **sev[r["id"]], **({"tarea": r["tarea"]} if r.get("tarea") else {})}
        if web_vieja and estado == "fallo" and all(n.startswith("web:") for n, e in zip(r["comprobaciones"], estados) if e == "fallo"):
            res_req[r["id"]]["de_la_web_anterior"] = True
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


def navegador_de_otra_web() -> bool:
    """La prueba en navegador guardada es de antes de rehacer la web (dentro de la carga se valida primero y se prueba después): sus rojos aún pueden cambiar."""
    prueba, web = ruta("data/validacion_web.json"), ruta("site/data/inicio.json")
    return os.path.exists(prueba) and os.path.exists(web) and os.path.getmtime(prueba) < os.path.getmtime(web)


def apuntar_rojos(res_req: dict, previos: dict) -> None:
    """N9.489: cuántas validaciones seguidas lleva en rojo cada requisito. Lo que ya estaba en rojo no cierra la puerta, y sin esto nadie lo reclamaba."""
    for i, r in res_req.items():
        if r["estado"] == "fallo":
            r["rojo_seguidas"] = (not r.get("de_la_web_anterior")) + ((previos.get(i) or {}).get("rojo_seguidas", 1) if (previos.get(i) or {}).get("estado") == "fallo" else 0)


def rojos_sin_tarea(requisitos: dict, seguidas: int = 2) -> list[str]:
    return sorted(i for i, r in requisitos.items() if r["estado"] == "fallo" and r.get("rojo_seguidas", 1) >= seguidas
                  and not r.get("tarea") and not r.get("de_la_web_anterior"))


def estado_peticiones(res_req: dict) -> dict:
    """Estado de cada petición del usuario, calculado con sus requisitos y sus tareas (no se escribe a mano): `tareas.estado_peticion`."""
    from .. import tareas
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
    from ..estado import escribir_sin_fallar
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
