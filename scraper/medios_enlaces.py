"""N9.103-3.14: recomprobar los enlaces de las reseñas, SOLO la lógica (selección, estado y decisión), sin red.

Una reseña enlaza a la web del medio; con los meses el enlace puede morir (404/410). Este módulo decide QUÉ enlaces merece la pena volver
a mirar y qué hacer con el resultado, con topes para no gastar peticiones ni ritmo de nadie:
- cada enlace se mira como mucho cada `cada_dias` (los que fallaron, cada `cada_dias_fallo`); uno ya dado por muerto, solo cada
  `cada_dias_muerto` (0 = nunca más);
- tope total por ejecución (`max_enlaces`) y por web (`max_por_web`): el ritmo entre peticiones lo sigue poniendo `Navegador`;
- nunca se mira un enlace de una web vetada (robots.txt lo prohíbe o dio bloqueo/captcha): regla del usuario, no se insiste ni se salta;
- un enlace repetido en varios discos se mira una sola vez; los que no son http(s) y los de Wikipedia/agregadores (ya los refresca otra fase) no.
Configuración: data/config.yaml → enlaces_resenas. El estado (url → {fecha, codigo, fallos}) lo guarda quien lo ejecute; aquí es un dict."""
from __future__ import annotations

import datetime as dt
import re
from collections import defaultdict
from urllib.parse import urlsplit

MUERTOS = {404, 410}                  # el enlace ya no existe
BLOQUEO = {401, 403, 429, 451}        # la web nos frena: no es un enlace roto y esa web se aparta; no se reintenta en esta ejecución


def _web(url: str | None) -> str:
    return (urlsplit(url or "").hostname or "").lower().removeprefix("www.")


def _dias(fecha: str | None, hoy: dt.date) -> int | None:
    try:
        return (hoy - dt.date.fromisoformat(fecha)).days
    except (TypeError, ValueError):
        return None


def toca(est: dict | None, hoy: dt.date, cada: int, cada_fallo: int, cada_muerto: int, fallos_muerto: int) -> bool:
    """¿Se vuelve a mirar este enlace? `est` = lo guardado de la última vez (None si nunca se miró)."""
    if not est:
        return True
    dias = _dias(est.get("fecha"), hoy)
    if dias is None:
        return True
    if (est.get("fallos") or 0) >= fallos_muerto:
        return bool(cada_muerto) and dias >= cada_muerto
    return dias >= (cada_fallo if est.get("fallos") or est.get("pasajero") else cada)


def enlaces_a_recomprobar(discos: list[dict], estado: dict, hoy: dt.date, cfg: dict | None = None, vetadas=()) -> list[dict]:
    """→ [{url, web, disco}] en el orden en que conviene mirarlos: primero los que fallaron, luego los nunca mirados, luego los más viejos.
    Respeta los topes de `cfg` y las webs `vetadas` (hosts normalizados sin «www.»). Sin red y sin tocar `estado`."""
    cfg = cfg or {}
    cada, cada_f = int(cfg.get("cada_dias", 90)), int(cfg.get("cada_dias_fallo", 7))
    cada_m, fallos_m = int(cfg.get("cada_dias_muerto", 0)), int(cfg.get("fallos_para_muerto", 2))
    maximo, por_web = int(cfg.get("max_enlaces", 200)), int(cfg.get("max_por_web", 15))
    ignorar = [re.compile(x, re.I) for x in cfg.get("ignorar") or []]
    veto = {_web(v) or v.lower().removeprefix("www.") for v in vetadas}
    vistos, cand = set(), []
    for d in discos:
        for r in d.get("resenas") or []:
            u = (r.get("url") or "").strip()
            if not re.match(r"https?://", u) or u in vistos or _web(u) in veto or any(rx.search(u) for rx in ignorar):
                continue
            vistos.add(u)
            est = estado.get(u)
            if toca(est, hoy, cada, cada_f, cada_m, fallos_m):
                prioridad = 0 if est and (est.get("fallos") or est.get("pasajero")) else 1 if not est else 2
                cand.append((prioridad, (est or {}).get("fecha") or "", u, d.get("id")))
    cand.sort()
    out, n_web = [], defaultdict(int)
    for _, _, u, did in cand:
        w = _web(u)
        if len(out) >= maximo or n_web[w] >= por_web:
            continue
        n_web[w] += 1
        out.append({"url": u, "web": w, "disco": did})
    return out


def anotar(estado: dict, url: str, codigo: int | None, hoy: dt.date, fallos_muerto: int = 2) -> str:
    """Registra el resultado de mirar un enlace y devuelve su veredicto: «ok», «roto» (404/410 pero aún no concluyente), «muerto»
    (≥ `fallos_muerto` veces seguidas), «bloqueo» (la web frena: no cuenta como fallo) o «pasajero» (red o 5xx: se reintenta pronto, no cuenta)."""
    previo = estado.get(url) or {}
    if codigo in BLOQUEO:
        return "bloqueo"                                    # no se guarda nada: ni ok ni fallo
    if codigo is None or codigo >= 500 or codigo == 408:
        estado[url] = {**previo, "fecha": hoy.isoformat(), "codigo": codigo, "pasajero": True}   # se reintenta pronto, sin sumar fallos
        return "pasajero"
    if codigo in MUERTOS:
        f = (previo.get("fallos") or 0) + 1
        estado[url] = {"fecha": hoy.isoformat(), "codigo": codigo, "fallos": f}
        return "muerto" if f >= fallos_muerto else "roto"
    estado[url] = {"fecha": hoy.isoformat(), "codigo": codigo, "fallos": 0}
    return "ok"


def webs_a_vetar(resultados: dict[str, int | None]) -> set[str]:
    """Webs que respondieron con bloqueo en esta ejecución: no se les pide nada más (`resultados`: url → código)."""
    return {_web(u) for u, c in resultados.items() if c in BLOQUEO}


def muertos(estado: dict, fallos_muerto: int = 2) -> set[str]:
    """Enlaces que ya se pueden dar por muertos (para que la web enseñe la reseña sin enlace o el informe los cuente)."""
    return {u for u, e in estado.items() if (e.get("fallos") or 0) >= fallos_muerto}
