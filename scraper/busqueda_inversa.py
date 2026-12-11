"""Búsqueda inversa de reseñas (N0.30, 11-dic-2026):  python -m scraper.busqueda_inversa

El flujo normal va de la revista al disco (se lee el feed y se busca el disco). Este va al revés: para un disco que
aún no tiene reseña, se pregunta al buscador de cada revista conocida de su género si lo reseñó
(`/wp-json/wp/v2/posts?search=…`, la interfaz pública de lectura de WordPress). Solo se aceptan resultados cuyo título
contiene el artista y el título del disco enteros. Respeta robots.txt y el ritmo por web de `scraper.http.Navegador`
(si una web lo prohíbe, se anota y no se vuelve a pedir). Caché de lo ya preguntado en `busqueda_inversa.cache`.
Todo configurable en data/config.yaml → busqueda_inversa. Sin datos inventados: la reseña es el enlace y el titular
tal cual; la nota no se rellena."""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.parse

from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Bloqueado, Navegador, Prohibido, guardar_json
from .util import normalizar


def coincide(titular: str, artista: str, titulo: str) -> bool:
    """El titular de la reseña nombra al artista y al disco enteros (comparación normalizada, por palabras)."""
    t = f" {normalizar(titular)} "
    a, d = normalizar(artista), normalizar(titulo)
    return bool(a and d) and f" {a} " in t and f" {d} " in t


def elegir_discos(discos: list[dict], hoy: dt.date, dias_atras: int, dias_adelante: int, maximo: int, familias: set[str]) -> list[dict]:
    """Discos sin reseña, de las familias de las revistas, en la ventana de fechas; antes los que más fuentes mencionan."""
    out = []
    for d in discos:
        if d.get("resenas") or not (set(d.get("familias") or []) & familias):
            continue
        try:
            dias = (dt.date.fromisoformat(d["fecha"]) - hoy).days
        except (KeyError, TypeError, ValueError):
            continue
        if -dias_atras <= dias <= dias_adelante:
            out.append(d)
    out.sort(key=lambda d: (-len(d.get("fuentes") or []), d.get("fecha") or ""))
    return out[:maximo]


def buscar(nav, host: str, artista: str, titulo: str) -> list[dict]:
    q = urllib.parse.quote(f"{artista} {titulo}")
    r = nav.get(f"{host}/wp-json/wp/v2/posts?search={q}&per_page=5&_fields=link,title,date")
    if r.estado != 200 or not r.texto.lstrip().startswith("["):
        raise ValueError(f"http {r.estado}")
    return [{"url": p["link"], "titular": html.unescape(re.sub(r"<[^>]+>", "", (p.get("title") or {}).get("rendered", ""))),
             "fecha": (p.get("date") or "")[:10] or None} for p in json.loads(r.texto)]


def _poner(d: dict, f: dict, url: str, fecha: str | None) -> int:
    if any(r.get("url") == url for r in d.get("resenas") or []):
        return 0
    d.setdefault("resenas", []).append({"fuente": f["id"], "nombre": f["nombre"], "url": url, "nota": None,
                                        "fecha": fecha, "via": "busqueda_inversa"})
    return 1


def main() -> int:
    config = cargar_config()
    cfg = config.get("busqueda_inversa") or {}
    if not cfg.get("activo", True):
        print("búsqueda inversa: desactivada")
        return 0
    R = config["rutas"]
    hoy = dt.date.today()
    fuentes = [f for f in cargar_yaml("data/fuentes.yaml")["fuentes"]
               if f["id"] in (cfg.get("fuentes") or []) and f.get("activa", f.get("activo")) is not False]
    familias = {f["familia"] for f in fuentes if f.get("familia")}
    p_cand = ruta(R["candidatos"])
    cand = json.load(open(p_cand, encoding="utf-8"))
    discos = cand["discos"] if isinstance(cand, dict) else cand
    p_cache = ruta(cfg.get("cache", "data/cache/busqueda_inversa.json"))
    cache = json.load(open(p_cache, encoding="utf-8")) if os.path.exists(p_cache) else {}
    reintento = int(cfg.get("reintento_dias", 30))
    elegidos = elegir_discos(discos, hoy, int(cfg.get("dias_atras", 150)), int(cfg.get("dias_adelante", 0)),
                             int(cfg.get("max_discos", 250)), familias)
    nav = Navegador(config, RAIZ)
    prohibidos: set[str] = set()
    nuevas = consultas = 0
    maximo = int(cfg.get("max_consultas", 1500))
    for d in elegidos:
        for f in fuentes:
            if consultas >= maximo:
                break
            if f.get("familia") not in (d.get("familias") or []) or f["id"] in prohibidos:
                continue
            clave = f"{d['id']}|{f['id']}"
            visto = cache.get(clave)
            if visto and visto.get("url"):                     # ya hallada: se vuelve a poner (recoger reconstruye las reseñas)
                nuevas += _poner(d, f, visto["url"], visto.get("fecha_resena"))
                continue
            if visto and (hoy - dt.date.fromisoformat(visto["fecha"])).days < reintento:
                continue
            host = re.match(r"https?://[^/]+", f["web"]).group(0)
            consultas += 1
            try:
                res = buscar(nav, host, d["artista"], d["titulo"])
            except (Prohibido, Bloqueado):
                prohibidos.add(f["id"])
                print(f"  {f['id']}: no se pregunta más (robots o bloqueo)")
                continue
            except Exception:
                cache[clave] = {"fecha": hoy.isoformat(), "url": None, "error": True}
                continue
            hallada = next((x for x in res if coincide(x["titular"], d["artista"], d["titulo"])), None)
            cache[clave] = {"fecha": hoy.isoformat(), "url": hallada["url"] if hallada else None,
                            "fecha_resena": hallada["fecha"] if hallada else None}
            if hallada:
                nuevas += _poner(d, f, hallada["url"], hallada["fecha"])
    guardar_json(p_cache, cache, ensure_ascii=False, indent=0, sort_keys=True)
    if nuevas:
        guardar_json(p_cand, cand, ensure_ascii=False)
    print(f"búsqueda inversa: {len(elegidos)} discos sin reseña, {consultas} consultas, {nuevas} reseñas nuevas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
