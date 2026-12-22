"""Portadas de un año de discos en su propio repositorio (N9.503):  python -m scraper.portadas_anio --carpeta=../portadas-2025 --discos=discos.json [--limite=20]

GitHub Pages admite 1 GB por sitio: las portadas viven en un repositorio por año («portadas-2025», …) y la web principal las pide allí. Lo lanza la Action de
cada repositorio, que lee sus años en `config.json`. Salen solo de Cover Art Archive (Deezer no deja copiar las suyas): una descarga de 1.200 px por disco y dos
copias en AVIF, `p/<2 letras>/<id>-400.avif` y `-800.avif`. `indice.json` dice cuáles hay ({id: lado de la grande}); `sin.json`, las que allí no existen.
Reanudable: lo hecho no se repite. Un 403, 429 o 503 para la ejecución (no se insiste): sigue en la próxima."""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from .config import cargar_config
from .portadas import guardar_atomico

RX_CAA = re.compile(r"coverartarchive\.org/release-group/([0-9a-f-]{36})/")


def cola_del_anio(discos: list[dict], anios: list[str], hechas: dict, sin: dict, hoy: dt.date, reintento_dias: int) -> list[str]:
    """Identificadores por copiar: primero los discos con más reseñas y, a igualdad, los más recientes."""
    cola, vistos = [], set()
    for d in sorted((d for d in discos if str(d.get("fecha") or "")[:4] in anios), key=lambda d: (len(d.get("resenas") or []), d["fecha"]), reverse=True):
        m = RX_CAA.search(d.get("portada") or "")
        if not m or m[1] in hechas or m[1] in vistos:
            continue
        if m[1] in sin and (hoy - dt.date.fromisoformat(sin[m[1]])).days < reintento_dias:
            continue
        vistos.add(m[1])
        cola.append(m[1])
    return cola


def copias(datos: bytes, lados: tuple[int, int], calidad: int) -> tuple[bytes, bytes, int]:
    """(pequeña, grande, lado de la grande) en AVIF, cuadradas y sin agrandar nunca la original."""
    from PIL import Image, ImageOps
    im = Image.open(io.BytesIO(datos)).convert("RGB")
    if min(im.size) < 50:
        raise ValueError("imagen vacía")
    salida = []
    for lado in lados:
        n = min(lado, min(im.size))
        b = io.BytesIO()
        ImageOps.fit(im, (n, n), Image.LANCZOS).save(b, "avif", quality=calidad, speed=6)
        salida.append((b.getvalue(), n))
    return salida[0][0], salida[1][0], salida[1][1]


def copiar(carpeta: str, discos: list[dict], anios: list[str], pc: dict, ua: str, hoy: dt.date, limite: int | None = None,
           abrir=urllib.request.urlopen, esperar=time.sleep, reloj=time.monotonic) -> dict:
    """Copia lo que falte. Devuelve {"hechas", "sin", "fallos", "quedan", "parado"}; `parado` es el código con el que el sitio pidió parar."""
    leer = lambda n: json.load(open(p, encoding="utf-8")) if os.path.exists(p := os.path.join(carpeta, n)) else {}
    indice, sin = leer("indice.json"), leer("sin.json")
    cola = cola_del_anio(discos, anios, indice, sin, hoy, int(pc.get("reintento_dias", 60)))
    r = {"hechas": 0, "sin": 0, "fallos": 0, "parado": None}
    lados, calidad = tuple(pc["lados"]), int(pc["calidad"])
    inicio, seguidos = reloj(), 0

    def guardar():
        for nombre, x in (("indice.json", indice), ("sin.json", sin)):
            guardar_atomico(os.path.join(carpeta, nombre), json.dumps(x, sort_keys=True, separators=(",", ":")).encode())

    for i, rg in enumerate(cola[:limite]):
        if reloj() - inicio > float(pc["max_seg"]) or seguidos >= int(pc["fallos_seguidos_max"]):
            break
        if i:
            esperar(float(pc["intervalo"]))
        try:
            with abrir(urllib.request.Request(f"https://coverartarchive.org/release-group/{rg}/front-1200", headers={"User-Agent": ua}), timeout=60) as resp:
                pequena, grande, lado = copias(resp.read(20_000_000), lados, calidad)
            base = os.path.join(carpeta, "p", rg[:2], rg)
            os.makedirs(os.path.dirname(base), exist_ok=True)
            guardar_atomico(f"{base}-{lados[0]}.avif", pequena)
            guardar_atomico(f"{base}-{lados[1]}.avif", grande)
            indice[rg] = lado
            sin.pop(rg, None)
            r["hechas"] += 1
            seguidos = 0
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503):
                r["parado"] = e.code
                break
            if e.code in (400, 404, 410):
                sin[rg] = hoy.isoformat()
                r["sin"] += 1
            else:
                r["fallos"] += 1
                seguidos += 1
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, SyntaxError):      # red cortada o imagen que no se abre: en la próxima
            r["fallos"] += 1
            seguidos += 1
        if (i + 1) % 100 == 0:
            guardar()
            print(f"{i + 1} de {len(cola)} · {r}", flush=True)
    guardar()
    r["quedan"] = len(cola) - r["hechas"] - r["sin"]
    return r


def main() -> int:
    op = dict(a.lstrip("-").split("=", 1) for a in sys.argv[1:] if "=" in a)
    cfg = cargar_config()
    anios = json.load(open(os.path.join(op["carpeta"], "config.json"), encoding="utf-8"))["anios"]
    discos = json.load(open(op["discos"], encoding="utf-8"))
    ua = (cfg.get("peticiones") or {}).get("user_agent") or "music-release-tracker/0.1 ( generic research client )"
    r = copiar(op["carpeta"], discos, [str(a) for a in anios], cfg["portadas_anio"], ua, dt.date.today(), int(op["limite"]) if op.get("limite") else None)
    print(f"Portadas de {', '.join(map(str, anios))}: {r}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"quedan={r['quedan']}\nhechas={r['hechas']}\nparado={r['parado'] or ''}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
