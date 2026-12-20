"""Vigilante diario independiente (N9.103-7.1):  python -m scraper.vigilante --datos <carpeta data> [--ejecucion f.json] [--previo f.json] [--salida f.json]

No depende de que la carga esté viva: mira lo que dejó en la rama `datos` y avisa de cinco cosas, cada una con su umbral en
data/config.yaml → vigilante:
  1. datos viejos            (estado_fuentes.fecha de hace más de `datos_max_dias`);
  2. ejecución a medias      (estado_pipeline sin terminar y más vieja que `ejecucion_a_medias_horas`);
  3. caché sin guardar       (un paso «caché» fallido en la última ejecución de la carga);
  4. volcado sin construir   (la caché del índice de MusicBrainz no existe o tiene más de `volcado_max_dias`);
  5. rojo nuevo              (comprobaciones de validacion.json en `fallo` que no lo estaban en la pasada anterior).
Con una carga en curso (la Action `semanal.yml` en marcha o en cola, o un estado_pipeline sin terminar y reciente) NO se avisa de
comprobaciones que dependen de los datos (hoy: 5): validacion.json se midió contra la web y los datos de antes de la carga y
saldría en rojo lo que la carga está arreglando (p. ej. `paginas_de_disco`). Esa pasada deja intactos los rojos de la anterior para
que, al terminar la carga, se compare contra una base limpia. Las otras cuatro vigilan cosas independientes y siguen avisando.
`evaluar` es pura (recibe ya leído lo que hay); el workflow reúne los datos con `gh` y deja el aviso con `--comentario`.
Salida: 0 sin alertas, 1 con alertas (el workflow las comenta en la petición #30 y falla a la vista)."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys


def _fecha(txt: str | None) -> dt.datetime | None:
    try:
        d = dt.datetime.fromisoformat(str(txt).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def rojos(validacion: dict | None) -> list[str]:
    return sorted(k for k, v in ((validacion or {}).get("comprobaciones") or {}).items() if (v or {}).get("estado") == "fallo")


def en_curso(snap: dict, cfg: dict, ahora: dt.datetime) -> bool:
    """¿Hay una carga viva ahora? Sí si el workflow lo dice (`carga_en_curso`: ejecución in_progress/queued de semanal.yml, reunida con gh)
    o si estado_pipeline no terminó y su último latido es más reciente que `ejecucion_a_medias_horas` (si es más viejo, es una carga
    muerta: eso lo avisa `ejecucion_a_medias`, no se esconde nada)."""
    if snap.get("carga_en_curso"):
        return True
    ep = snap.get("estado_pipeline") or {}
    if ep and not ep.get("terminada"):
        ini = _fecha(ep.get("parada") or ep.get("inicio"))
        return ini is not None and (ahora - ini).total_seconds() / 3600 <= float(cfg.get("ejecucion_a_medias_horas", 36))
    return False


def evaluar(snap: dict, cfg: dict, ahora: dt.datetime) -> list[dict]:
    """`snap`: estado_fuentes, estado_pipeline, validacion (dicts o None), rojos_previos (lista o None si no hay pasada anterior),
    pasos_fallidos (nombres de pasos fallidos de la última carga), volcado_cache_dias (edad en días de la caché del índice, o None),
    carga_en_curso (bool, opcional: la Action de carga está en marcha o en cola)."""
    out: list[dict] = []
    ef = snap.get("estado_fuentes") or {}
    f = _fecha(ef.get("fecha"))
    dmax = float(cfg.get("datos_max_dias", 8))
    if f is None:
        out.append({"id": "datos_viejos", "texto": "no hay fecha de la última recogida en estado_fuentes.json"})
    elif (ahora - f).total_seconds() / 86400 > dmax:
        out.append({"id": "datos_viejos", "texto": f"los datos son de hace {(ahora - f).days} días (la última recogida es del {f.date()}; máximo {dmax:g})"})
    ep = snap.get("estado_pipeline") or {}
    if ep and not ep.get("terminada"):
        ini = _fecha(ep.get("parada") or ep.get("inicio"))
        hmax = float(cfg.get("ejecucion_a_medias_horas", 36))
        if ini is not None and (ahora - ini).total_seconds() / 3600 > hmax:
            pend = [k for k, v in (ep.get("fases") or {}).items() if v.get("estado") != "hecha"]
            out.append({"id": "ejecucion_a_medias", "texto": f"la ejecución {ep.get('modo', '?')} del {ini.date()} sigue sin terminar tras {hmax:g} h (fases pendientes: {', '.join(pend) or 'ninguna anotada'})"})
    claves = [str(c).lower() for c in (cfg.get("pasos_cache") or ["caché"])]
    mal = [p for p in (snap.get("pasos_fallidos") or []) if any(c in str(p).lower() for c in claves)]
    if mal:
        out.append({"id": "cache_sin_guardar", "texto": f"la última carga falló al guardar la caché: {'; '.join(mal)}"})
    dv = snap.get("volcado_cache_dias")
    vmax = float(cfg.get("volcado_max_dias", 14))
    if dv is None:
        out.append({"id": "volcado_sin_construir", "texto": "no hay caché del índice de MusicBrainz (volcados.yml no ha construido ninguno)"})
    elif dv > vmax:
        out.append({"id": "volcado_sin_construir", "texto": f"el índice de MusicBrainz tiene {dv:g} días (máximo {vmax:g}): volcados.yml no ha vuelto a construirlo"})
    previos = snap.get("rojos_previos")
    if en_curso(snap, cfg, ahora):
        return out
    nuevos = sorted(set(rojos(snap.get("validacion"))) - set(previos or []))
    if previos is not None and nuevos:
        out.append({"id": "rojo_nuevo", "texto": f"comprobaciones nuevas en rojo desde la pasada anterior: {', '.join(nuevos)}"})
    return out


def texto_aviso(alertas: list[dict]) -> str:
    return "Vigilante diario: " + "; ".join(f"**{a['id']}** — {a['texto']}" for a in alertas)


def _json(p: str | None):
    if not p or not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default="data", help="carpeta con estado_fuentes.json, estado_pipeline.json y validacion.json")
    ap.add_argument("--ejecucion", help="JSON {pasos_fallidos: [...], volcado_cache_dias: n|null} reunido con gh")
    ap.add_argument("--previo", help="JSON de la pasada anterior (guarda los rojos para detectar los nuevos)")
    ap.add_argument("--salida", help="dónde dejar el estado de esta pasada (para --previo de la siguiente)")
    ap.add_argument("--aviso", help="dónde dejar el texto del aviso si hay alertas")
    a = ap.parse_args(argv)
    from .config import cargar_config
    cfg = cargar_config().get("vigilante") or {}
    ej = _json(a.ejecucion) or {}
    previo = _json(a.previo)
    snap = {"estado_fuentes": _json(os.path.join(a.datos, "estado_fuentes.json")), "estado_pipeline": _json(os.path.join(a.datos, "estado_pipeline.json")),
            "validacion": _json(os.path.join(a.datos, "validacion.json")), "rojos_previos": (previo or {}).get("rojos") if previo else None,
            "pasos_fallidos": ej.get("pasos_fallidos") or [], "volcado_cache_dias": ej.get("volcado_cache_dias"),
            "carga_en_curso": bool(ej.get("carga_en_curso"))}
    ahora = dt.datetime.now(dt.timezone.utc)
    alertas = evaluar(snap, cfg, ahora)
    if a.salida:
        pausada = en_curso(snap, cfg, ahora) and previo is not None       # carga viva: no se mueve la base de «rojos nuevos»
        with open(a.salida, "w", encoding="utf-8") as f:
            json.dump({"fecha": ahora.isoformat(timespec="seconds"), "rojos": (previo or {}).get("rojos") if pausada else rojos(snap["validacion"]), "alertas": [x["id"] for x in alertas]}, f)
    for x in alertas:
        print(f"!! {x['id']}: {x['texto']}")
    if alertas:
        if a.aviso:
            open(a.aviso, "w", encoding="utf-8").write(texto_aviso(alertas))
        return 1
    print("vigilante: sin alertas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
