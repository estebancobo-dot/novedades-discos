"""N9.103-5.12: medidas por trabajo de la fase artistas (peticiones, segundos, caché, errores) en un fichero propio.

`data/metricas_artistas.json` (ruta `rutas.metricas_artistas`; dato generado: va a la rama `datos`, nunca a `main`):
    {"ejecuciones": [{"inicio": ISO, "trabajos": {"fichas": {"segundos": 12.3, "peticiones": 40, "cache": 7, "errores": 0,
                                                           "bytes": 1234, "por_web": {"musicbrainz.org": {"red": 40, ...}}}}}]}
Cada trabajo declara SUS webs: la fase corre tres hilos a la vez sobre un mismo `Navegador` y sus contadores son por web, así que
solo se atribuye a cada trabajo lo que cambió en las webs que él usa (un trabajo no se lleva las peticiones de otro).
Sin red ni efectos en la fase: medir nunca la para (los errores al guardar se tragan y se avisa).

Uso:
    m = Medidor(nav)
    with m.trabajo("fichas", ["musicbrainz.org"]):
        ...
    m.guardar(ruta)
`resumen()` devuelve las líneas para `docs/estado.md` (lo escribe el coordinador desde `scraper/estado.py`)."""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import threading
import time

CLAVES = ("red", "cache", "304", "404_cache", "errores", "bytes")
MAX_EJECUCIONES = 52


def _copia(contadores: dict, webs: list[str]) -> dict[str, dict[str, int]]:
    return {w: {k: int(v) for k, v in (contadores.get(w) or {}).items() if isinstance(v, (int, float))} for w in webs}


class Medidor:
    def __init__(self, nav, ahora=time.monotonic):
        self.nav = nav
        self._ahora = ahora
        self.inicio = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        self.trabajos: dict[str, dict] = {}
        self._candado = threading.Lock()

    @contextlib.contextmanager
    def trabajo(self, nombre: str, webs: list[str]):
        """Mide el bloque: segundos, peticiones a la red, respuestas de caché (incluye 304 y 404 recordados), errores y bytes."""
        antes, t0 = _copia(getattr(self.nav, "contadores", {}), webs), self._ahora()
        try:
            yield
        finally:
            seg = self._ahora() - t0
            despues = _copia(getattr(self.nav, "contadores", {}), webs)
            por_web = {}
            for w in webs:
                d = {k: despues[w].get(k, 0) - antes[w].get(k, 0) for k in set(despues[w]) | set(antes[w])}
                d = {k: v for k, v in d.items() if v}
                if d:
                    por_web[w] = d
            suma = lambda k: sum(x.get(k, 0) for x in por_web.values())
            reg = {"segundos": round(seg, 2), "peticiones": suma("red"),
                   "cache": suma("cache") + suma("304") + suma("404_cache"), "errores": suma("errores"),
                   "bytes": suma("bytes"), "por_web": por_web}
            with self._candado:
                prev = self.trabajos.get(nombre)
                self.trabajos[nombre] = reg if not prev else self._sumar(prev, reg)

    @staticmethod
    def _sumar(a: dict, b: dict) -> dict:
        """El mismo trabajo medido dos veces en una ejecución (p. ej. dos pasadas) se suma."""
        out = {k: round(a[k] + b[k], 2) if k == "segundos" else a[k] + b[k] for k in ("segundos", "peticiones", "cache", "errores", "bytes")}
        pw = {w: {k: a["por_web"].get(w, {}).get(k, 0) + b["por_web"].get(w, {}).get(k, 0)
                  for k in set(a["por_web"].get(w, {})) | set(b["por_web"].get(w, {}))} for w in set(a["por_web"]) | set(b["por_web"])}
        return {**out, "por_web": pw}

    def registro(self) -> dict:
        with self._candado:
            return {"inicio": self.inicio, "trabajos": json.loads(json.dumps(self.trabajos))}

    def guardar(self, ruta: str, maximo: int = MAX_EJECUCIONES) -> dict:
        """Añade esta ejecución al histórico (la misma `inicio` se reemplaza: guardar dos veces no duplica). Escritura atómica."""
        reg = self.registro()
        try:
            hist = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {}
        except (OSError, ValueError):
            hist = {}
        ej = hist.get("ejecuciones") if isinstance(hist, dict) else None
        ej = [e for e in (ej if isinstance(ej, list) else []) if e.get("inicio") != reg["inicio"]] + [reg]
        try:
            os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
            from .http import guardar_json
            guardar_json(ruta, {"ejecuciones": ej[-maximo:]}, ensure_ascii=False, indent=1)
        except OSError as e:                        # una métrica nunca para la carga
            print(f"  ⚠ no se pudieron guardar las métricas de artistas: {e}")
        return reg


def resumen(reg: dict) -> list[str]:
    """Una línea por trabajo, más lentos primero: «fichas: 12,3 s · 40 peticiones · 7 en caché · 0 errores»."""
    t = sorted((reg.get("trabajos") or {}).items(), key=lambda kv: -kv[1].get("segundos", 0))
    return [f"{n}: {str(v['segundos']).replace('.', ',')} s · {v['peticiones']} peticiones · {v['cache']} en caché · {v['errores']} errores" for n, v in t]
