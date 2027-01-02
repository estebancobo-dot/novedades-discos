"""Pone los discos y candidatos ya guardados en el formato de hoy (N9.692), al empezar cada carga y antes de la primera fase:  python -m scraper.migrar

No lleva marca de «ya hecho»: compara lo guardado con lo que se escribiría hoy y, si es igual, no toca nada; así se puede cortar y repetir. Cada conjunto se cambia entero o nada.
Si no llega a correr, no pasa nada: `candidatos_io.leer` entiende también lo de antes."""
from __future__ import annotations

import contextlib
import json
import os
import sys

from . import candidatos_io, datos_io, fotos, tablas
from .config import cargar_config, ruta
from .sellos import apuntar_discos


def _abrir(config: dict, clave: str) -> dict:
    p = ruta((config.get("rutas") or {}).get(clave) or "")
    return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}


def completar(d: dict, de_bandcamp: dict) -> None:
    """Lo que ya se sabía y no estaba en la ficha: la foto de su página de Bandcamp, si se leyó. Y la portada, por el orden de hoy."""
    pagina = (d.get("enlaces") or {}).get("bandcamp")
    suya = (de_bandcamp.get(pagina) or {}).get("portada")
    if suya and fotos.corta(suya) not in {x["u"] for x in d.get("imagenes") or []}:
        fotos.anadir(d, suya, pagina=pagina, vista=None)
    fotos.elegir(d)


def main(_argv: list[str] | None = None, config: dict | None = None) -> int:
    config = config or cargar_config()
    de_bandcamp = _abrir(config, "cache_bandcamp")
    if p_listas := config["rutas"].get("listas_anuales"):
        if listas := tablas.leer_listas(ruta(p_listas)):
            tablas.escribir_listas(ruta(p_listas), listas)      # las primeras: los discos apuntan a ellas
    for t, clave in ((datos_io.CANDIDATO, "candidatos"), (datos_io.DISCO, "discos")):
        p = ruta(config["rutas"][clave])
        fichas = candidatos_io.leer(p, [])
        for d in fichas:
            with contextlib.suppress(AttributeError, TypeError):      # dañada: la aparta `clasificar`
                completar(d, de_bandcamp)
        if t == datos_io.DISCO:
            apuntar_discos(config, fichas)
        if fichas and not candidatos_io.al_dia_en_disco(p, fichas):
            datos_io.escribir(config, t, fichas)
            print(f"migración: {len(fichas)} fichas ({t}) al formato de hoy")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
