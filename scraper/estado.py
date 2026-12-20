"""Estado del proyecto para el usuario, sin tener que preguntar a la sesión:  python -m scraper.estado → docs/estado.md

Lo escriben solos el orquestador (al empezar y al acabar cada fase) y la validación. Junta:
- cuánto está hecho: requisitos en verde (data/validacion.json) y peticiones del chat cumplidas (data/peticiones.yaml);
- qué está en marcha: la ejecución de data/estado_pipeline.json (fase actual y cuántas van);
- qué falta y cuántos días: data/plan_cierre.yaml (cada paso está hecho cuando sus requisitos están en verde; los días
  son la estimación escrita en ese archivo);
- cada petición pendiente con los requisitos que le faltan."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

import yaml

from .config import ruta

ICONO = {"ok": "🟢", "aviso": "🟡", "fallo": "🔴", "sin_datos": "⚪", "sin_comprobar": "⚫"}


def _json(p, defecto=None):
    p = ruta(p)
    if not os.path.exists(p):
        return defecto
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def texto_estado(val: dict, pipeline: dict | None, plan: dict, fases_orden: list[str], ahora: str, fuentes_artistas: dict | None = None) -> str:
    t = val.get("totales") or {}
    total = sum(t.values()) or 1
    req = val.get("requisitos") or {}
    pet = val.get("peticiones") or {}
    n_pet = (pet.get("total") or 0) - (pet.get("rechazada") or 0)
    L = [f"# Estado del proyecto", "", f"Escrito solo el {ahora} (proceso y validación: `python -m scraper.estado`). "
         f"Última validación: {val.get('fecha', '—')}.", ""]
    en_marcha = pipeline and not pipeline.get("terminada")
    if en_marcha:
        L += ["> Hay un proceso en marcha: los números de abajo son de la última validación y pueden estar desfasados "
              "hasta que termine.", ""]
    L += ["## Cuánto está hecho", "",
          f"- **Requisitos**: {t.get('ok', 0)} de {total} en verde (**{100 * t.get('ok', 0) / total:.0f} %**) · "
          + " · ".join(f"{ICONO.get(k, '')} {k.replace('_', ' ')} {v}" for k, v in t.items() if k != "ok"),
          f"- **Tus peticiones del chat**: {pet.get('cumplida', 0)} de {n_pet} cumplidas "
          f"(**{100 * (pet.get('cumplida') or 0) / (n_pet or 1):.0f} %**); {pet.get('rechazada', 0)} rechazada por una regla tuya",
          "- **Fases de la web**: " + " · ".join(f"{k} {v['ok']}/{v['total']}" for k, v in sorted(
              (val.get("fases") or {}).items(), key=lambda kv: int(kv[0][1:]))), ""]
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
                 "El siguiente, solo: el sábado (y cada día de madrugada se retoma lo que quede a medias).")
    L += ["", "## Qué falta para terminar", "",
          "Un paso está hecho cuando todos sus requisitos están en verde. Los días son estimación.", "",
          "| Paso | Qué | Estado | Requisitos que faltan | Días |", "|---|---|---|---|---:|"]
    quedan = quedan_opc = 0.0
    for p in plan.get("pasos") or []:
        faltan = [r for r in p.get("requisitos") or [] if (req.get(r) or {}).get("estado") != "ok"]
        dias = float(p.get("dias") or 0)
        tipo = " (opcional)" if p.get("opcional") else (" (continuo)" if p.get("continuo") else "")
        if faltan:
            if p.get("opcional") or p.get("continuo"):
                quedan_opc += dias
            else:
                quedan += dias
        L.append(f"| {p['id']} | {p['que']}{tipo} | {'🟢 hecho' if not faltan else '🔴 falta'} | "
                 f"{', '.join(faltan) or '—'} | {dias:g} |")
    L += ["", f"**Quedan unos {quedan:g} días de trabajo** para lo necesario, más {quedan_opc:g} de lo opcional o continuo.", ""]
    from .artistas_metricas import lineas_fuentes
    L += ["## Fuentes de artistas", "", "Qué aporta cada una y cuánto acierta (🟡 = `aviso_aportacion`: no aporta o casi nunca acierta).", ""]
    L += lineas_fuentes(fuentes_artistas) + [""]
    pend = [x for x in pet.get("lista") or [] if x.get("estado") == "pendiente"]
    L += ["## Tus peticiones pendientes", ""]
    L += [f"- {x['id']} (mensaje {x.get('mensaje') or '—'}): {x['pide']} — falta {', '.join(x.get('faltan') or [])}" for x in pend] or ["- Ninguna."]
    L.append("")
    return "\n".join(L)


def escribir() -> str:
    from .pipeline import FASES
    val = _json("data/validacion.json", {}) or {}
    pipeline = _json("data/estado_pipeline.json")
    with open(ruta("data/plan_cierre.yaml"), encoding="utf-8") as f:
        plan = yaml.safe_load(f) or {}
    ahora = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    from .artistas_metricas import cargar_aportacion
    leer = lambda p, d=None: _json(p, d)
    try:
        with open(ruta("data/config.yaml"), encoding="utf-8") as f:
            rutas = (yaml.safe_load(f) or {}).get("rutas") or {}
        fuentes = cargar_aportacion(leer, rutas)
    except (OSError, ValueError, yaml.YAMLError):
        fuentes = None
    texto = texto_estado(val, pipeline, plan, [f[0] for f in FASES], ahora, fuentes)
    with open(ruta("docs/estado.md"), "w", encoding="utf-8") as f:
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
