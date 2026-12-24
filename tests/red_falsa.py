"""Red simulada para las pruebas del cliente HTTP: contesta justo donde saldría la petición, así que requests, requests-cache y pyrate-limiter trabajan de verdad."""
from __future__ import annotations

import datetime as dt
import io
import json

import requests
from requests.adapters import HTTPAdapter
from urllib3 import HTTPResponse

from scraper.config import cargar_config
from scraper.http import Navegador


def navegador(raiz, **peticiones) -> Navegador:
    cfg = cargar_config()
    cfg["rutas"] = dict(cfg["rutas"], cache_http="http")
    cfg["peticiones"] = {**cfg["peticiones"], "intervalo_por_defecto": 0.0, "intervalos": {}, "respetar_robots_txt": False, **peticiones}
    return Navegador(cfg, str(raiz))


class Red:
    """`guion`: función (petición) → contestación, o lista de contestaciones por orden. Contestación = texto | (estado, texto, cabeceras) | excepción."""
    def __init__(self, nav, guion):
        self.guion, self.enviadas = guion, []
        nav.adaptador.enviar = self

    @property
    def llamadas(self) -> int:
        return len(self.enviadas)

    def __call__(self, peticion, **kw) -> requests.Response:
        self.enviadas.append(peticion)
        x = self.guion(peticion) if callable(self.guion) else self.guion.pop(0)
        if isinstance(x, Exception):
            raise x
        estado, texto, cab = (x + ("", {})[len(x) - 1:]) if isinstance(x, tuple) else (200, x, {})
        cuerpo = texto if isinstance(texto, str) else json.dumps(texto)
        cab = {"Content-Type": "text/html; charset=utf-8", **(cab or {})}
        return HTTPAdapter().build_response(peticion, HTTPResponse(body=io.BytesIO(cuerpo.encode()), status=estado, headers=cab, preload_content=False))


def envejecer(nav, url: str, horas: float) -> None:
    """La página guardada pasa a tener `horas` más: se mueven a la vez su fecha y su caducidad."""
    r = nav._previa(url)
    r.created_at, r.expires = r.created_at - dt.timedelta(hours=horas), r.expires - dt.timedelta(hours=horas)
    nav.guardada.cache.responses[r.cache_key] = r


def sembrar(raiz, url: str, texto: str) -> None:
    """Deja una página ya guardada en la carpeta de siempre, como si la hubiera leído una carga anterior."""
    cfg = cargar_config()
    cfg["peticiones"] = {**cfg["peticiones"], "intervalo_por_defecto": 0.0, "respetar_robots_txt": False}
    nav = Navegador(cfg, str(raiz))
    Red(nav, [texto])
    nav.get(url)
