"""Vigilante diario independiente (N9.103-7.1):  python -m scraper.vigilante --datos <carpeta data> [--ejecucion f.json] [--previo f.json] [--salida f.json]

No depende de que la carga esté viva: mira lo que dejó en la rama `datos` y avisa de cinco cosas, cada una con su umbral en
data/config.yaml → vigilante:
  1. datos viejos            (estado_fuentes.fecha de hace más de `datos_max_dias`);
  2. ejecución a medias      (estado_pipeline sin terminar y más vieja que `ejecucion_a_medias_horas`);
  3. caché sin guardar       (un paso «caché» fallido en la última ejecución de la carga);
  4. volcado sin construir   (la caché del índice de MusicBrainz no existe o tiene más de `volcado_max_dias`);
  5. rojo nuevo              (comprobaciones de validacion.json en `fallo` que no lo estaban en la pasada anterior).
  6. caché de Actions llena (N9.106-A11: `actions/cache/usage` por encima de `cache_actions_aviso_pct` % de `cache_actions_max_gb` GB;
     si la API no respondió, no hay dato y no se avisa ni se falla).
Con una carga en curso (la Action `semanal.yml` en marcha o en cola, o un estado_pipeline sin terminar y reciente) NO se avisa de
comprobaciones que dependen de los datos (hoy: 5): validacion.json se midió contra la web y los datos de antes de la carga y
saldría en rojo lo que la carga está arreglando (p. ej. `paginas_de_disco`). Esa pasada deja intactos los rojos de la anterior para
que, al terminar la carga, se compare contra una base limpia. Las otras vigilan cosas independientes y siguen avisando.
`evaluar` es pura (recibe ya leído lo que hay); el workflow reúne los datos con `gh` y deja el aviso con `--comentario`.
Salida: 0 sin alertas, 1 con alertas (el workflow las comenta en la petición #30 y falla a la vista)."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from .ficheros import escribir


def _fecha(txt: str | None) -> dt.datetime | None:
    try:
        d = dt.datetime.fromisoformat(str(txt).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def _latido(ep: dict) -> dt.datetime | None:
    """La última vez que la carga dio señales: una empezada hace 60 h y que avanzó hace 1 h salía como «sin terminar»."""
    return max((f for k in ("inicio", "renovada", "parada") if (f := _fecha(ep.get(k)))), default=None)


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
        ini = _latido(ep)
        return ini is not None and (ahora - ini).total_seconds() / 3600 <= float(cfg.get("ejecucion_a_medias_horas", 36))
    return False


def uso_cache(resp) -> int | None:
    """Bytes de caché activa de Actions a partir de la respuesta de `gh api repos/R/actions/cache/usage` (dict, o texto JSON); None si no sirve."""
    if isinstance(resp, (str, bytes)):
        try:
            resp = json.loads(resp)
        except ValueError:
            return None
    n = resp.get("active_caches_size_in_bytes") if isinstance(resp, dict) else None
    return int(n) if isinstance(n, (int, float)) and not isinstance(n, bool) and n >= 0 else None


def evaluar(snap: dict, cfg: dict, ahora: dt.datetime) -> list[dict]:
    """`snap`: estado_fuentes, estado_pipeline, validacion (dicts o None), rojos_previos (lista o None si no hay pasada anterior),
    pasos_fallidos (nombres de pasos fallidos de la última carga), volcado_cache_dias (edad en días de la caché del índice, o None),
    carga_en_curso (bool, opcional: la Action de carga está en marcha o en cola), cache_actions_bytes (opcional: uso de la caché de Actions, None si la API no respondió)."""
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
        ini = _latido(ep)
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
    ub = snap.get("cache_actions_bytes")
    gmax = float(cfg.get("cache_actions_max_gb", 10))
    pmax = float(cfg.get("cache_actions_aviso_pct", 70))
    if ub is not None and gmax > 0 and ub / (gmax * 1024 ** 3) * 100 > pmax:
        out.append({"id": "cache_actions_llena", "texto": f"la caché de Actions ocupa {ub / 1024 ** 3:.1f} GB de {gmax:g} GB ({ub / (gmax * 1024 ** 3) * 100:.0f} %; aviso desde {pmax:g} %): GitHub borra las más viejas al llegar al tope"})
    tope = float(cfg.get("repositorio_max_gb", 10)) * 1024
    for nombre, mb in (snap.get("repositorios_mb") or {}).items():      # N9.675: con todas sus versiones anteriores; nadie lo miraba
        if mb > tope * float(cfg.get("repositorio_aviso_pct", 50)) / 100:
            out.append({"id": "repositorio_grande", "texto": f"«{nombre}» ocupa {mb / 1024:.1f} GB con su historia (GitHub aconseja no pasar de {tope / 1024:g} GB)"})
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


def caches_por_familia(lista: list[dict]) -> list[dict]:
    """N9.466: qué ocupa la caché de Actions, agrupado por familia de clave (sin el número o la fecha del final). Solo mide: no borra nada."""
    grupos: dict[str, dict] = {}
    for c in lista:
        clave = str(c.get("key", ""))
        familia = re.split(r"\d{6,}|[0-9a-f]{40,}", clave)[0].rstrip("-") or clave
        g = grupos.setdefault(familia, {"familia": familia, "n": 0, "bytes": 0, "ultimo_uso": ""})
        g["n"] += 1
        g["bytes"] += int(c.get("size_in_bytes") or 0)
        g["ultimo_uso"] = max(g["ultimo_uso"], str(c.get("last_accessed_at") or ""))
    return sorted(grupos.values(), key=lambda g: -g["bytes"])


def copias_sobrantes(lista: list[dict], conservar: int = 2, minimo_pct: float = 80) -> list[dict]:
    """N9.466 (autorizado por el usuario el 22-dic): copias de `cache-datos-<ejecución>` que ya no lee nadie (cada carga solo restaura la última).
    Conserva las `conservar` más nuevas; si la última es mucho más pequeña que la anterior puede estar a medias y no sobra ninguna."""
    c = sorted((x for x in lista if re.fullmatch(r"cache-datos-\d+", str(x.get("key", ""))) and x.get("created_at") and x.get("id")), key=lambda x: x["created_at"], reverse=True)
    conservar = max(2, int(conservar))
    if len(c) <= conservar or int(c[0].get("size_in_bytes") or 0) < int(c[1].get("size_in_bytes") or 0) * minimo_pct / 100:
        return []
    return c[conservar:]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default="data", help="carpeta con estado_fuentes.json, estado_pipeline.json y validacion.json")
    ap.add_argument("--sobrantes", help="JSON con la lista de cachés de Actions: escribe el id de las copias viejas que se pueden borrar y termina")
    ap.add_argument("--ejecucion", help="JSON {pasos_fallidos: [...], volcado_cache_dias: n|null} reunido con gh")
    ap.add_argument("--repositorios", help="JSON {nombre: MB} con lo que ocupa cada repositorio")
    ap.add_argument("--previo", help="JSON de la pasada anterior (guarda los rojos para detectar los nuevos)")
    ap.add_argument("--salida", help="dónde dejar el estado de esta pasada (para --previo de la siguiente)")
    ap.add_argument("--aviso", help="dónde dejar el texto del aviso si hay alertas")
    a = ap.parse_args(argv)
    from .config import cargar_config
    cfg = cargar_config().get("vigilante") or {}
    if a.sobrantes:
        for c in copias_sobrantes(_json(a.sobrantes) or [], cfg.get("copias_conservar", 2), cfg.get("copias_minimo_pct", 80)):
            print(c["id"], c["key"], round(int(c.get("size_in_bytes") or 0) / 1e6))
        return 0
    ej = _json(a.ejecucion) or {}
    previo = _json(a.previo)
    snap = {"estado_fuentes": _json(os.path.join(a.datos, "estado_fuentes.json")), "estado_pipeline": _json(os.path.join(a.datos, "estado_pipeline.json")),
            "validacion": _json(os.path.join(a.datos, "validacion.json")), "rojos_previos": (previo or {}).get("rojos") if previo else None,
            "pasos_fallidos": ej.get("pasos_fallidos") or [], "volcado_cache_dias": ej.get("volcado_cache_dias"),
            "carga_en_curso": bool(ej.get("carga_en_curso")), "cache_actions_bytes": uso_cache({"active_caches_size_in_bytes": ej.get("cache_actions_bytes")}),
            "repositorios_mb": _json(a.repositorios) or {}}
    ahora = dt.datetime.now(dt.timezone.utc)
    alertas = evaluar(snap, cfg, ahora)
    if a.salida:
        pausada = en_curso(snap, cfg, ahora) and previo is not None       # carga viva: no se mueve la base de «rojos nuevos»
        with escribir(a.salida) as f:
            f.write(json.dumps({"fecha": ahora.isoformat(timespec="seconds"), "rojos": (previo or {}).get("rojos") if pausada else rojos(snap["validacion"]), "alertas": [x["id"] for x in alertas]}))
    for x in alertas:
        print(f"!! {x['id']}: {x['texto']}")
    if alertas:
        if a.aviso:
            with escribir(a.aviso) as f:
                f.write(texto_aviso(alertas))
        return 1
    print("vigilante: sin alertas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
