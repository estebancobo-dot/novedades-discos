"""N0.20/N0.23: el universo de discos del mundo: cuántos álbumes (tipo «Album», sin tipo secundario) hay publicados cada mes desde `universo.desde` y cuáles
llevan etiquetas de NUESTROS géneros. Sale del índice de la copia semanal de MusicBrainz (scraper/volcado_mb.py), que la carga ya tiene: no baja nada (hasta el
27-dic, una vez al mes, los 8 GB de la copia completa para contar lo mismo). Escribe data/universo_mb.json, con el que se mide cuántos de esos discos tiene la
web (validar: cobertura_universo). Lo llama la fase `referencias`."""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
from collections import Counter
from collections.abc import Iterable

from .clasificar import Taxonomia
from .config import cargar_yaml, ruta
from .ficheros import escribir
from .util import normalizar
from .volcado_mb import nombre_credito


def resumen(discos_mb: Iterable[dict], desde: str, es_nuestra) -> dict:
    meses, con, discos = Counter(), Counter(), []
    for d in discos_mb:
        f = d.get("first-release-date") or ""
        if d.get("primary-type") != "Album" or d.get("secondary-types") or f[:4] < desde[:4]:
            continue
        mes = f[:7] if len(f) >= 7 else f[:4] + "-00"
        meses[mes] += 1
        if nuestras := [e for e in d.get("tags") or [] if es_nuestra(e)]:
            con[mes] += 1
            discos.append({"mbid": d["id"], "artista": nombre_credito(d), "titulo": d.get("title"), "fecha": f if len(f) == 10 else mes, "etiquetas": nuestras[:6]})
    return {"generado": dt.date.today().isoformat(),
            "meses": {k: {"albumes": meses[k], "con_etiquetas_nuestras": con[k]} for k in sorted(meses)},
            "discos": sorted(discos, key=lambda x: (x["fecha"], x["mbid"]))}


def actualizar(config: dict) -> bool:
    """Rehace el recuento con el índice de esta carga; sin él se queda el que había."""
    indice, u = ruta((config.get("rutas") or {}).get("indice_volcado_mb", "data/cache/volcado_mb.jsonl.gz")), config.get("universo") or {}
    if not os.path.exists(indice):
        print("universo: no está el índice de MusicBrainz; se queda el recuento anterior")
        return False
    tax = Taxonomia(cargar_yaml(config["rutas"]["taxonomia"]))
    with gzip.open(indice, "rt", encoding="utf-8") as f:
        datos = resumen(map(json.loads, f), str(u.get("desde", "2025-01-01")), lambda e: normalizar(e) in tax.alias or normalizar(e) in tax.genericas)
    with escribir(ruta(u.get("salida", "data/universo_mb.json"))) as f:
        f.write(json.dumps(datos, ensure_ascii=False, indent=1))
    print("universo:", sum(m["albumes"] for m in datos["meses"].values()), "álbumes,", len(datos["discos"]), "con etiquetas de nuestros géneros")
    return True
