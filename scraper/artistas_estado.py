"""N9.313: estado por subpaso de la fase artistas (`data/estado_artistas.json`) y presupuesto de tiempo de cada subpaso.

Para qué: una reanudación no debe repetir un subpaso que ya terminó hoy con los mismos datos, y un subpaso lento (parecidos, fichas)
no debe bloquear al resto de la carga: cuando se le acaban los minutos guarda lo hecho, apunta cuántos le quedan y la fase sigue
(la ejecución diaria siguiente continúa donde se quedó, porque cada elemento ya lleva su propia fecha).

    {subpaso: {"hecho": "2026-12-21", "huella": sha1, "peticiones": 120, "pendientes": 0, "minutos": 3.2}}

Un subpaso se SALTA entero solo si: `hecho` es hoy, la `huella` es la misma (mismos identificadores y misma configuración) y
`pendientes` es 0. Si quedaron pendientes, se ejecuta de nuevo y retoma por la fecha de cada elemento.
Presupuestos y claves de configuración de cada subpaso: `data/config.yaml → artistas.subpasos`."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import threading
import time

from .http import guardar_json


def huella(*partes) -> str:
    """Huella estable de lo que decide si un subpaso hay que repetirlo (listas de identificadores y trozos de configuración)."""
    h = hashlib.sha1()
    for p in partes:
        h.update(json.dumps(sorted(p) if isinstance(p, (set, frozenset)) else p, sort_keys=True, ensure_ascii=False, default=str).encode())
        h.update(b"\x1f")
    return h.hexdigest()


class Plazo:
    """Presupuesto de minutos de un subpaso. `minutos` = 0 o None → sin tope. El subpaso cuenta lo que le queda en `pendientes`."""

    def __init__(self, minutos: float | None = None, ahora=time.monotonic):
        self._ahora = ahora
        self.limite = self._ahora() + float(minutos) * 60 if minutos else None
        self.inicio = self._ahora()
        self.pendientes: int | None = None       # lo rellena el subpaso al terminar (None = no lo dijo)
        self.cortado = False                     # se quedó sin minutos

    def agotado(self) -> bool:
        if self.limite is not None and self._ahora() >= self.limite:
            self.cortado = True
        return self.cortado

    def minutos(self) -> float:
        return (self._ahora() - self.inicio) / 60


def agotado(plazo: "Plazo | None") -> bool:
    return bool(plazo) and plazo.agotado()


class Estado:
    def __init__(self, ruta: str, hoy: dt.date | None = None):
        self.ruta, self.hoy = ruta, (hoy or dt.date.today()).isoformat()
        self._candado = threading.Lock()
        try:
            with open(ruta, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        self.datos: dict[str, dict] = d if isinstance(d, dict) else {}

    def hecho_hoy(self, subpaso: str, huella_: str) -> bool:
        e = self.datos.get(subpaso) or {}
        return e.get("hecho") == self.hoy and e.get("huella") == huella_ and e.get("pendientes") == 0

    def anotar(self, subpaso: str, huella_: str, plazo: Plazo, peticiones: int = 0) -> dict:
        """Apunta cómo terminó el subpaso y guarda el fichero (atómico). Sin `pendientes` declarado se cuenta como «queda algo»."""
        reg = {"hecho": self.hoy, "huella": huella_, "peticiones": int(peticiones),
               "pendientes": plazo.pendientes if plazo.pendientes is not None else 1, "minutos": round(plazo.minutos(), 2),
               **({"cortado_por_plazo": True} if plazo.cortado else {})}
        with self._candado:
            self.datos[subpaso] = reg
            self.guardar()
        return reg

    def guardar(self) -> None:
        os.makedirs(os.path.dirname(self.ruta) or ".", exist_ok=True)
        guardar_json(self.ruta, self.datos, ensure_ascii=False, indent=1, sort_keys=True)

    def pendientes(self) -> dict[str, int]:
        return {k: v.get("pendientes", 0) for k, v in self.datos.items() if v.get("pendientes")}
