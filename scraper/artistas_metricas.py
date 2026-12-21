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
            red, ms = suma("red"), suma("ms")
            lat = sorted(x for w in webs for x in list((getattr(self.nav, "latencias_ms", {}) or {}).get(w, ())))
            reg = {"segundos": round(seg, 2), "peticiones": suma("red"),
                   "cache": suma("cache") + suma("304") + suma("404_cache"), "errores": suma("errores"),
                   "bytes": suma("bytes"), "por_web": por_web}
            if red and ms:                    # N9.313: latencia real por petición (media y percentil 90) y fallos 5xx; solo si hay medida
                reg.update({"ms_por_peticion": round(ms / red), "ms_p90": lat[int(len(lat) * 0.9)] if lat else 0, "5xx": suma("5xx")})
            with self._candado:
                prev = self.trabajos.get(nombre)
                self.trabajos[nombre] = reg if not prev else self._sumar(prev, reg)

    @staticmethod
    def _sumar(a: dict, b: dict) -> dict:
        """El mismo trabajo medido dos veces en una ejecución (p. ej. dos pasadas) se suma."""
        out = {k: round(a[k] + b[k], 2) if k == "segundos" else a[k] + b[k] for k in ("segundos", "peticiones", "cache", "errores", "bytes")}
        pw = {w: {k: a["por_web"].get(w, {}).get(k, 0) + b["por_web"].get(w, {}).get(k, 0)
                  for k in set(a["por_web"].get(w, {})) | set(b["por_web"].get(w, {}))} for w in set(a["por_web"]) | set(b["por_web"])}
        extra = {k: b[k] for k in ("ms_por_peticion", "ms_p90") if k in b}
        if "5xx" in a or "5xx" in b:
            extra["5xx"] = a.get("5xx", 0) + b.get("5xx", 0)
        return {**out, **extra, "por_web": pw}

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


# ---------------------------------------------------------------- aportación y acierto de cada fuente de artistas
FUENTES = (("musicbrainz", "MusicBrainz", ("musicbrainz.org",), "fichas con país de origen"),
           ("listenbrainz", "ListenBrainz", ("api.listenbrainz.org", "labs.api.listenbrainz.org"), "artistas con oyentes"),
           ("deezer", "Deezer", ("api.deezer.com",), "artistas con seguidores"),
           ("wikidata", "Wikidata", ("wikidata.org", "en.wikipedia.org"), "biografías con texto"),
           ("theaudiodb", "TheAudioDB", ("www.theaudiodb.com",), "artistas con género o estilo"))
TASA_MIN_PCT = 5.0       # por debajo, la fuente consulta pero casi nunca acierta
ERRORES_MAX_PCT = 50.0   # más de la mitad de las peticiones de la última carga dieron error


def aportacion_fuentes(cache_artistas: dict | None, fama: dict | None, bios: dict | None, etiquetas_extra: dict | None,
                       ejecucion: dict | None = None, tasa_min: float = TASA_MIN_PCT) -> dict[str, dict]:
    """Por cada fuente de artistas: `consultas` (artistas preguntados y guardados), `aciertos` (los que trajeron dato), `tasa_pct`,
    `aporta` (qué trae), `peticiones`/`errores` de la última carga medida y `aviso_aportacion` (None si va bien) cuando:
    no se ha preguntado nada, no ha acertado nunca, acierta menos de `tasa_min` % o la última carga dio más de la mitad de errores.
    Todo sale de ficheros ya guardados: sin red."""
    cache_artistas, fama, bios = cache_artistas or {}, fama or {}, bios or {}
    tadb = [e for k, e in (etiquetas_extra or {}).items() if str(k).startswith("tadb:")]
    cuentas = {
        "musicbrainz": (sum(1 for e in cache_artistas.values() if e.get("origen") is not None),
                        sum(1 for e in cache_artistas.values() if (e.get("origen") or {}).get("pais"))),
        "listenbrainz": (len(fama.get("lb") or {}), sum(1 for v in (fama.get("lb") or {}).values() if v)),
        "deezer": (len(fama.get("dz_disco") or {}), sum(1 for v in (fama.get("dz") or {}).values() if (v or {}).get("fans"))),
        "wikidata": (len(bios), sum(1 for e in bios.values() if e.get("t"))),
        "theaudiodb": (len(tadb), sum(1 for e in tadb if isinstance(e, dict) and e.get("v") or isinstance(e, list) and e)),
    }
    out = {}
    for clave, nombre, webs, aporta in FUENTES:
        consultas, aciertos = cuentas[clave]
        pet = err = 0
        for t in ((ejecucion or {}).get("trabajos") or {}).values():
            for w, d in (t.get("por_web") or {}).items():
                if w in webs:
                    pet, err = pet + d.get("red", 0), err + d.get("errores", 0)
        tasa = round(100 * aciertos / consultas, 1) if consultas else None
        aviso = None
        if not consultas:
            aviso = "sin consultas guardadas: la fuente no ha aportado nada"
        elif not aciertos:
            aviso = f"{consultas} consultas y ningún acierto"
        elif tasa < tasa_min:
            aviso = f"acierta solo el {tasa:g} % (mínimo {tasa_min:g} %)"
        elif pet and 100 * err / pet > ERRORES_MAX_PCT:
            aviso = f"{err} errores en {pet} peticiones de la última carga"
        out[clave] = {"nombre": nombre, "consultas": consultas, "aciertos": aciertos, "tasa_pct": tasa, "aporta": aporta,
                      "peticiones": pet, "errores": err, "aviso_aportacion": aviso}
    return out


def cargar_aportacion(leer, rutas: dict, tasa_min: float = TASA_MIN_PCT) -> dict | None:
    """`leer(ruta_relativa, defecto)` lee un JSON; None si aún no hay caché de artistas (fase sin ejecutar)."""
    cache = leer(rutas.get("cache_artistas", "data/cache/artistas.json"), None)
    if cache is None:
        return None
    hist = (leer(rutas.get("metricas_artistas", "data/metricas_artistas.json"), {}) or {}).get("ejecuciones") or []
    return aportacion_fuentes(cache, leer(rutas.get("fama_artistas", "data/fama_artistas.json"), {}),
                              leer(rutas.get("cache_bio_artistas", "data/cache/bio_artistas.json"), {}),
                              leer(rutas.get("cache_etiquetas_extra", "data/cache/etiquetas_extra.json"), {}),
                              hist[-1] if hist else None, tasa_min)


def lineas_fuentes(fuentes: dict | None) -> list[str]:
    """Líneas de `docs/estado.md`: «MusicBrainz: 120 de 150 fichas con país de origen (80 %)» y 🟡 si hay `aviso_aportacion`."""
    if not fuentes:
        return ["- Aún no se ha ejecutado la fase artistas."]
    out = []
    for f in fuentes.values():
        tasa = "—" if f["tasa_pct"] is None else f"{str(f['tasa_pct']).replace('.', ',')} %"
        linea = f"- {'🟡' if f['aviso_aportacion'] else '🟢'} **{f['nombre']}**: {f['aciertos']} de {f['consultas']} {f['aporta']} ({tasa})"
        if f["peticiones"]:
            linea += f" · última carga: {f['peticiones']} peticiones, {f['errores']} errores"
        if f["aviso_aportacion"]:
            linea += f" — ⚠ {f['aviso_aportacion']}"
        out.append(linea)
    return out
