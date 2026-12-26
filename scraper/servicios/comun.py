"""Lo que comparten los servicios de enriquecer: la caché, los contadores, las peticiones y los «no existe» recordados."""
from __future__ import annotations

import datetime as dt
import json
import os
import threading
import time
from collections import Counter

from ..http import Bloqueado, Navegador, Prohibido, guardar_json


class Servicio:
    """Una petición, contada y con su caché. Cada servicio añade sus preguntas (los otros ficheros de este paquete)."""

    def __init__(self, nav: Navegador, cfg: dict, ruta_cache: str):
        self.nav, self.cfg, self.ruta = nav, cfg, ruta_cache
        self.cache = json.load(open(ruta_cache, encoding="utf-8")) if os.path.exists(ruta_cache) else {}
        self.parecido = float(cfg.get("similitud_minima", 0.86))      # nombre y título que devuelve una búsqueda por texto: lo que se tienen que parecer
        self.guardado = time.monotonic()
        self.bloqueos: dict[str, str] = {}
        self.consultas = Counter()   # peticiones que llegaron a la capa HTTP (con caché incluida): las usan los topes
        self.reales = Counter()      # las que salieron a la red (R10/E1: contadores honestos, por servicio)
        self.de_cache = Counter()    # las contestadas con la caché HTTP
        self.consultas_omitidas = Counter()   # E2: preguntas que no hizo falta hacer (ya resuelto con otras fuentes)
        self.fallos = Counter()      # E6: sin respuesta útil (estado ≠ 200, corte de red o JSON roto), por servicio
        self.sin_respuesta = Counter()      # las que ni contestaron: no gastan tope, pero cuentan para avisar (con el servicio caído del todo no salía ningún aviso)
        self.vacias = Counter()      # E6: respondió 200 con un JSON vacío ({} o []): señal de formato cambiado o servicio caído
        self.estado_ultimo = threading.local()   # E7: estado HTTP de la última petición de ESTE hilo (404 ≠ error)

    def guardar_a_ratos(self) -> bool:
        """N9.103-2.15: escribir el fichero entero cuesta 1,4 s (25 MB) y se hacía cada 100 discos: unos 4 min por carga completa. Ahora, como mucho una
        vez cada `guardar_cada_seg`; al parar o al terminar se guarda siempre."""
        if time.monotonic() - self.guardado < float(self.cfg.get("guardar_cada_seg", 60)):
            return False
        self.guardar()
        return True

    def guardar(self):
        self.guardado = time.monotonic()
        for _ in range(5):          # otro hilo puede estar añadiendo una entrada justo ahora
            try:
                guardar_json(self.ruta, dict(self.cache), ensure_ascii=False, indent=0, sort_keys=True)
                return
            except RuntimeError:
                continue

    def _contar(self, servicio: str, r) -> None:
        self.consultas[servicio] += 1
        if not hasattr(self, "reales"):
            self.reales, self.de_cache = Counter(), Counter()
        (self.de_cache if getattr(r, "desde_cache", False) else self.reales)[servicio] += 1

    def _json(self, servicio: str, url: str, cab: dict | None = None):
        self.estado_ultimo.v = None
        if servicio in self.bloqueos:
            return None
        try:
            r = self.nav.get(url, acepta="application/json")
        except Bloqueado as e:
            self.bloqueos[servicio] = str(e)
            return None
        except (Prohibido, ConnectionError):
            self.fallos[servicio] += 1
            self.sin_respuesta[servicio] += 1
            return None
        self._contar(servicio, r)
        self.estado_ultimo.v = r.estado
        if r.estado != 200:
            self.fallos[servicio] += 1
            return None
        try:
            d = json.loads(r.texto)
        except ValueError:
            self.fallos[servicio] += 1
            return None
        if not d:
            self.vacias[servicio] += 1
        return d

    def avisos(self) -> list[str]:
        """E6: servicios que contestaron sin nada útil en más de `aviso_vacio_pct` % de sus llamadas (con un mínimo de llamadas):
        suele ser un formato cambiado o un servicio caído; se anota en estado_fuentes.json y se imprime."""
        pct, minimo = float(self.cfg.get("aviso_vacio_pct", 80)), int(self.cfg.get("aviso_vacio_min_llamadas", 30))
        out = []
        for sv, n in sorted((self.consultas + self.sin_respuesta).items()):
            malas = self.fallos[sv] + self.vacias[sv]
            if n >= minimo and malas * 100 / max(n, 1) > pct:
                out.append(f"{sv}: {malas} de {n} respuestas sin datos ({round(malas * 100 / n)} %)")
        return out + [f"{sv}: ha dejado de contestar a propósito ({motivo})" for sv, motivo in sorted(self.bloqueos.items())]

    # E7: «no existe» (404) también se recuerda, con caducidad, para no repetir la pregunta cada día
    def _no_existe(self, clave: str) -> bool:
        f = self.cache.get(f"no404:{clave}")
        dias = int((self.cfg.get("discogs") or {}).get("reintento_404_dias", 60))
        try:
            return bool(f) and (dt.date.today() - dt.date.fromisoformat(f)).days < dias
        except ValueError:
            return False

    def _recordar_404(self, clave: str) -> None:
        if getattr(self.estado_ultimo, "v", None) == 404:
            self.cache[f"no404:{clave}"] = dt.date.today().isoformat()

    def _guardada(self, url: str) -> dict | None:
        """La respuesta de una petición anterior guardada en data/cache/http (sin mirar su edad)."""
        r = self.nav.registro_guardado(url)
        try:
            return json.loads(r["texto"]) if r and r.get("estado") == 200 else None
        except (ValueError, KeyError, TypeError):
            return None
