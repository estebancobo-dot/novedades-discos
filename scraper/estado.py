"""Estado del proyecto para el usuario, sin tener que preguntar a la sesión:  python -m scraper.estado → docs/estado.md

Lo escriben solos el orquestador (al empezar y al acabar cada fase) y la validación. Junta:
- cuánto está hecho: requisitos en verde (data/validacion.json) y peticiones del chat cumplidas (data/peticiones.yaml);
- qué está en marcha: la ejecución de data/estado_pipeline.json (fase actual y cuántas van);
- qué falta: las tareas abiertas de data/tareas.yaml, por bloques, y lo que está en rojo con la tarea que lo arregla;
- cada petición pendiente con los requisitos que le faltan."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

import yaml

from .ficheros import escribir as escribir_fichero
from .config import ruta

ICONO = {"ok": "🟢", "aviso": "🟡", "fallo": "🔴", "sin_datos": "⚪", "sin_comprobar": "⚫"}


def _json(p, defecto=None):
    p = ruta(p)
    if not os.path.exists(p):
        return defecto
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ritmo_reciente(muestras: list, ventana_seg: float = 1200.0) -> float | None:
    """Unidades por segundo en los últimos `ventana_seg` (no la media de toda la fase: un ritmo que cambia de 59 a 9 min por 1.000
    daría una estimación absurda con la media). None si no hay dos muestras con avance."""
    if len(muestras) < 2:
        return None
    t1, h1 = muestras[-1]
    antes = [m for m in muestras if t1 - m[0] <= ventana_seg] or muestras[-2:]
    t0, h0 = antes[0] if len(antes) >= 2 else muestras[-2]
    if t1 <= t0 or h1 <= h0:
        return None
    return (h1 - h0) / (t1 - t0)


def estimado_inicial(ejecuciones: list, fase: str) -> float | None:
    """Segundos que tardó esta fase la última vez que acabó bien en el histórico (data/metricas_carga.json): el estimado al empezar."""
    for e in reversed(ejecuciones or []):
        f = (e.get("fases") or {}).get(fase) or {}
        if f.get("estado") == "hecha" and f.get("segundos"):
            return float(f["segundos"])
    return None


def mas_larga(ejecuciones: list, fase: str, ultimas: int = 10) -> float | None:
    """Lo más que ha tardado esta fase en las `ultimas` veces que acabó bien: contra esto se avisa de que va lenta. Contra la última vez salían 10 avisos
    en 31 cargas, casi todos falsos: tras una carga pequeña (678 s), cualquier carga normal parecía lenta."""
    s = [float(f["segundos"]) for e in ejecuciones or [] if (f := (e.get("fases") or {}).get(fase) or {}).get("estado") == "hecha" and f.get("segundos")]
    return max(s[-ultimas:], default=None)


def desviacion_pct(estimado: float | None, real: float | None) -> float | None:
    """Cuánto se equivocó el estimado respecto a lo real (en %; positivo = tardó más de lo estimado)."""
    return None if not estimado or real is None else round(100 * (real - estimado) / estimado, 1)


def cache_de_fase(f: dict) -> str:
    """N9.450: cuántas páginas salieron de las guardadas y cuántas se pidieron a la red en esta fase."""
    s = list((f.get("servicios") or {}).values())
    if not s:
        return "—"
    red, cache = (sum(int(x.get(k, 0)) for x in s for k in ks) for ks in (("red",), ("cache", "304", "404_cache")))
    return f"{cache} / {red} ({100 * cache / ((red + cache) or 1):.0f} % guardadas)"


def resumen_fases_md(estado: dict) -> str:
    """Tabla para GITHUB_STEP_SUMMARY: por fase, segundos, unidades, ritmo (minutos por 1.000) y estimado frente a real."""
    L = ["### Tiempo medido por fase", "", "| Fase | Estado | Segundos | Unidades | Min por 1.000 | Estimado | Desvío | Guardadas / pedidas |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for n, f in (estado.get("fases") or {}).items():
        u = f.get("unidades") or {}
        r = ritmo_reciente(u.get("muestras") or [])
        ritmo = "—" if not r else "%.1f" % (1000 / r / 60)
        desv = f.get("desviacion_pct")
        L.append(f"| {n} | {f.get('estado', '—')} | {f.get('segundos', '—')} | {u.get('hechas', '—')}/{u.get('total', '—')} | "
                 f"{ritmo} | {f.get('estimado_seg', '—')} | {'—' if desv is None else '%+.0f %%' % desv} | {cache_de_fase(f)} |")
    return "\n".join(L) + "\n"


def lineas_tareas(tareas: list[dict]) -> list[str]:
    """N9.493: lo que falta, por bloques de data/tareas.yaml. Sin días: no hay una medida honesta de cuánto tarda cada tarea."""
    from collections import Counter
    if not tareas:
        return ["No queda ninguna tarea abierta."]
    por = {}
    for t in sorted(tareas, key=lambda t: t["orden"]):
        por.setdefault(t["bloque"], Counter())["en_curso" if t["estado"] == "en_curso" else "pendiente"] += 1
    n = sum(sum(c.values()) for c in por.values())
    L = [f"**{n} tareas abiertas** (la lista entera, por orden, en `docs/tareas.md`). «A medias» = hecha en parte, o hecha y a la espera de verla en una carga o en la web.", "",
         "| Bloque | Sin empezar | A medias |", "|---|---:|---:|"]
    return L + [f"| {b} | {c['pendiente']} | {c['en_curso']} |" for b, c in por.items()]


def en_claro(texto: str, palabras: dict[str, str]) -> str:
    """Las palabras técnicas de los títulos de tareas que cita docs/estado.md, dichas en claro (data/respuestas.yaml). Lo que pidió el usuario («- Q0xx») se deja con sus palabras."""
    lineas = texto.split("\n")
    for i, x in enumerate(lineas):
        if x.startswith("- Q"):
            continue
        x = re.sub(r"(?<=\w)\.(json|yaml)\b", "", x)
        for w, claro in palabras.items():
            x = re.sub(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", claro, x, flags=re.I)
        lineas[i] = x
    return "\n".join(lineas)


def texto_estado(val: dict, pipeline: dict | None, tareas: list[dict], fases_orden: list[str], ahora: str, fuentes_artistas: dict | None = None,
                 cuentas: dict | None = None, repaso: tuple[list[str], int] | None = None) -> str:
    t = val.get("totales") or {}
    total = sum(t.values()) or 1
    req = val.get("requisitos") or {}
    pet = val.get("peticiones") or {}
    n_pet = (pet.get("total") or 0) - (pet.get("rechazada") or 0)
    L = ["# Estado del proyecto", "", f"Escrito solo el {ahora} (proceso y validación: `python -m scraper.estado`). "
         f"Última validación: {val.get('fecha', '—')}.", ""]
    en_marcha = pipeline and not pipeline.get("terminada")
    if en_marcha:
        L += ["> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados "
              "hasta que termine.", ""]
    L += ["## Cuánto está hecho", "",
          f"- **Requisitos**: {t.get('ok', 0)} de {total} en verde (**{100 * t.get('ok', 0) / total:.0f} %**) · "
          + " · ".join(f"{ICONO.get(k, '')} {k.replace('_', ' ')} {v}" for k, v in t.items() if k != "ok"),
          f"- **Tus peticiones del chat**: {pet.get('cumplida', 0)} de {n_pet} cumplidas "
          f"(**{100 * (pet.get('cumplida') or 0) / (n_pet or 1):.0f} %**); {pet.get('pendiente', 0)} pendientes, "
          f"{pet.get('sin_comprobar', 0)} sin nada que las compruebe y {pet.get('rechazada', 0)} rechazada por una regla tuya",
          "- **Fases de la web**: " + " · ".join(f"{k} {v['ok']}/{v['total']}" for k, v in sorted(
              (val.get("fases") or {}).items(), key=lambda kv: int(kv[0][1:]))), ""]
    if cuentas:
        c, corto = cuentas, lambda x, n: x if len(x) <= n else x[:n].rsplit(" ", 1)[0].rstrip("…,;:") + "…"
        L[-1:] = [f"- **Tareas cerradas**: {c['hechas']} hechas · {c['con_prueba']} citan una prueba (que esa prueba sea buena está por medir) · **{c['aceptadas']} aceptadas por ti**", "",
                  "## Publicado, a la espera de que digas si vale", "", *([f"- {x['id']} (en la web desde el {x['publicada']}): {corto(x['que'], 160)}" for x in c["esperan"]] or ["- Nada."]), ""]
    if repaso or cuentas:
        L += ["## Fase siguiente: revisarlo todo, uno a uno", ""]
        L += [f"- {cuentas['por_revisar']} de las {cuentas['cerradas']} tareas cerradas, por volver a comprobar (`data/tareas_cerradas.yaml`)."] if cuentas else []
        L += [f"- {len(repaso[0])} de los {repaso[1]} ficheros han cambiado desde que se leyeron enteros (la lista: `python -m scraper.repaso`)."] if repaso else []
        L.append("")
    L += ["## En marcha", ""]
    if en_marcha:
        fases = pipeline.get("fases") or {}
        actual = next((n for n, v in fases.items() if v.get("estado") == "en_curso"), None)
        hechas = [n for n in fases_orden if (fases.get(n) or {}).get("estado") == "hecha"]
        L.append(f"- Proceso de datos ({pipeline.get('modo')}), empezado el {pipeline.get('inicio', '')[:16].replace('T', ' ')} UTC: "
                 f"fase **{actual or '—'}** ({len(hechas) + (1 if actual else 0)} de {len(fases_orden)}). "
                 f"Faltan: {', '.join(n for n in fases_orden if n not in hechas and n != actual) or 'nada'}.")
        fallida = [n for n, v in fases.items() if v.get("estado") == "fallida"]
        if fallida:
            L.append(f"- 🔴 Fase fallida: {', '.join(fallida)} (al relanzar sigue desde ahí).")
    else:
        fin = (pipeline or {}).get("fin", "")
        L.append(f"- Nada. Último proceso de datos terminado el {fin[:16].replace('T', ' ') or '—'} UTC. "
                 "El siguiente, solo, el sábado (cada día se retoma lo que quede a medias).")
    L += ["", "## Qué falta para terminar", ""] + lineas_tareas(tareas) + [""]
    rojos = [(i, r) for i, r in req.items() if r.get("estado") == "fallo"]
    L += ["## Qué está mal ahora mismo", ""]
    L += [f"- 🔴 {i}: {r.get('texto', '')} — {'lo arregla ' + r['tarea'] if r.get('tarea') else '**sin tarea que lo arregle**'}"
          + (f" (lleva {r['rojo_seguidas']} validaciones seguidas en rojo)" if r.get("rojo_seguidas", 0) > 1 else "") for i, r in rojos] or ["- Nada en rojo."]
    L.append("")
    from .artistas_metricas import lineas_fuentes
    L += ["## Fuentes de artistas", "", "Qué aporta cada una y cuánto acierta (🟡 = `aviso_aportacion`: no aporta o casi nunca acierta).", ""]
    L += lineas_fuentes(fuentes_artistas) + [""]
    pend = [x for x in pet.get("lista") or [] if x.get("estado") == "pendiente"]
    L += ["## Tus peticiones pendientes", ""]
    L += [f"- {x['id']} (mensaje {x.get('mensaje') or '—'}): {x['pide']} — falta {', '.join(x.get('faltan') or [])}" for x in pend] or ["- Ninguna."]
    L.append("")
    if cuentas:
        L += ["## Lo que Claude descartó sin preguntarte", "", f"{len(c['sin_preguntar'])} tareas. Si alguna te interesa, dilo y se reabre.", ""]
        L += [f"- {x['id']}: {corto(x['que'], 120)} — *{corto(x['motivo'], 160)}*" for x in c["sin_preguntar"]] + [""]
    return "\n".join(L)


def escribir() -> str:
    from .pipeline import FASES
    val = _json("data/validacion.json", {}) or {}
    pipeline = _json("data/estado_pipeline.json")
    from .repaso import cambiados
    from .tareas import abiertas, cargar, cuentas
    todas = cargar()
    tareas = abiertas(todas)
    ahora = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    from .artistas_metricas import cargar_aportacion
    leer = lambda p, d=None: _json(p, d)
    try:
        with open(ruta("data/config.yaml"), encoding="utf-8") as f:
            rutas = (yaml.safe_load(f) or {}).get("rutas") or {}
        fuentes = cargar_aportacion(leer, rutas)
    except (OSError, ValueError, yaml.YAMLError):
        fuentes = None
    texto = texto_estado(val, pipeline, tareas, [f[0] for f in FASES], ahora, fuentes, cuentas(todas), cambiados())
    with open(ruta("data/respuestas.yaml"), encoding="utf-8") as f:
        texto = en_claro(texto, ((yaml.safe_load(f) or {}).get("sin_jerga") or {}).get("en_claro") or {})
    with escribir_fichero(ruta("docs/estado.md")) as f:
        f.write(texto)
    return texto


def escribir_sin_fallar() -> None:
    """Para el proceso y la validación: si algo falla aquí, no para el trabajo."""
    try:
        escribir()
    except Exception as e:                      # noqa: BLE001
        print(f"(docs/estado.md no se pudo escribir: {e})", flush=True)


if __name__ == "__main__":
    print(escribir())
    sys.exit(0)
