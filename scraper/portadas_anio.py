"""Portadas de un año de discos en su propio repositorio (N9.503):  python -m scraper.portadas_anio --carpeta=../portadas-2025 --discos=discos.json [--limite=20]

GitHub Pages admite 1 GB por sitio: las portadas viven en un repositorio por año («portadas-2025», …) y la web principal las pide allí. Lo lanza la Action de
cada repositorio, que lee sus años en `config.json`. Salen solo de Cover Art Archive (Deezer no deja copiar las suyas): una descarga de 1.200 px por disco y dos
copias en AVIF, `p/<2 letras>/<id>-400.avif` y `-800.avif`. `indice.json` dice cuáles hay ({id: lado de la grande}); `sin.json`, las que allí no existen.
`tonos.json`, el color medio de cada una (lo que se ve en su hueco mientras llega).
La web lee las tres listas de `data/portadas_anio.json` (la escribe la fase `portadas`, con `bajar_listas`). Reanudable: lo hecho no se repite. Un 403, 429 o 503 para la ejecución (no se insiste): sigue en la próxima."""
from __future__ import annotations

import collections
import concurrent.futures
import datetime as dt
import io
import json
import os
import re
import sys
import time

from . import candidatos_io
from .config import RAIZ, cargar_config, ruta
from .http import Bloqueado, EstadoHTTP, Navegador, Prohibido
from .portadas import abrir_srgb, guardar_atomico

LISTAS = "data/portadas_anio.json"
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
    im = abrir_srgb(datos)
    if min(im.size) < 50:
        raise ValueError("imagen vacía")
    salida = []
    for lado in lados:
        n = min(lado, min(im.size))
        b = io.BytesIO()
        ImageOps.fit(im, (n, n), Image.LANCZOS).save(b, "avif", quality=calidad, speed=6)
        salida.append((b.getvalue(), n))
    return salida[0][0], salida[1][0], salida[1][1]


def pesadas(carpeta: str, hechas: dict, lado: int, max_bytes: int) -> set[str]:
    """Las ya copiadas cuya foto pequeña pesa más de lo que puede pesar una bien hecha: se vuelven a copiar encima (mientras, la web sigue con la que hay)."""
    pesa = lambda rg: os.path.getsize(f) if os.path.exists(f := os.path.join(carpeta, "p", rg[:2], f"{rg}-{lado}.avif")) else 0
    return {rg for rg in hechas if pesa(rg) > max_bytes}


def color_medio(fichero: str) -> str:
    from PIL import Image
    with Image.open(fichero) as im:
        return "%02x%02x%02x" % im.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))


def bajar_listas(cfg: dict, nav) -> int:
    """data/portadas_anio.json = {repositorio: {id: color}}: qué portadas puede pedir la web a cada repositorio. Si uno no contesta, se queda su lista anterior."""
    pc, p = cfg.get("portadas_anio") or {}, ruta(LISTAS)
    listas = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    for repo in pc.get("repositorios") or []:
        leer = lambda n: json.loads(nav.get(f"{pc['base']}{repo}/{n}.json", usar_cache=False, guardar=False).texto)
        try:
            indice = leer("indice")
        except (Bloqueado, Prohibido, OSError, ValueError) as e:
            print(f"Portadas de {repo}: sin lista nueva ({e})")
            continue
        try:
            tonos = leer("tonos")
        except (Bloqueado, Prohibido, OSError, ValueError):
            tonos = {}                                   # el color es un adorno: sin él, el hueco sale gris
        listas[repo] = {rg: tonos.get(rg, "") for rg in indice}
    guardar_atomico(p, json.dumps(listas, sort_keys=True, separators=(",", ":")).encode())
    return sum(map(len, listas.values()))


def copiar(carpeta: str, discos: list[dict], anios: list[str], pc: dict, nav, hoy: dt.date, limite: int | None = None, reloj=time.monotonic) -> dict:
    """Copia lo que falte. Devuelve {"hechas", "sin", "fallos", "quedan", "parado"}; `parado` dice por qué pidió parar el sitio.
    El ritmo y robots.txt los cumple `nav` (scraper/http.py): entre dos peticiones pasa siempre el intervalo, con cualquier número de hilos."""
    leer = lambda n: json.load(open(p, encoding="utf-8")) if os.path.exists(p := os.path.join(carpeta, n)) else {}
    indice, sin = leer("indice.json"), leer("sin.json")
    rehacer = pesadas(carpeta, indice, int(pc["lados"][0]), int(pc["pequena_max_bytes"]))
    cola = cola_del_anio(discos, anios, {k: v for k, v in indice.items() if k not in rehacer}, sin, hoy, int(pc.get("reintento_dias", 60)))
    cola += sorted(rehacer - set(cola) - set(sin))             # las de discos que ya no están en la lista: la ficha del artista las sigue enseñando
    r = {"hechas": 0, "sin": 0, "fallos": 0, "parado": None}
    motivos: collections.Counter = collections.Counter()      # mensaje 513: el registro decía «88 fallos» sin decir de qué
    lados, calidad = tuple(pc["lados"]), int(pc["calidad"])
    inicio, seguidos = reloj(), 0

    def guardar():
        for nombre, x in (("indice.json", indice), ("sin.json", sin)):
            guardar_atomico(os.path.join(carpeta, nombre), json.dumps(x, sort_keys=True, separators=(",", ":")).encode())

    def bajar(rg):
        resp = nav.flujo(f"https://coverartarchive.org/release-group/{rg}/front-1200")
        try:
            return copias(resp.content, lados, calidad)
        finally:
            resp.close()

    def fallo(rg, motivo):
        nonlocal seguidos
        r["fallos"] += 1
        seguidos += 1
        motivos[motivo] += 1
        if motivos[motivo] <= 5:
            print(f"  no se pudo copiar {rg}: {motivo}", flush=True)

    def recoger(rg, futuro):
        nonlocal seguidos
        try:
            pequena, grande, lado = futuro.result()
            base = os.path.join(carpeta, "p", rg[:2], rg)
            os.makedirs(os.path.dirname(base), exist_ok=True)
            guardar_atomico(f"{base}-{lados[0]}.avif", pequena)
            guardar_atomico(f"{base}-{lados[1]}.avif", grande)
            indice[rg] = lado
            sin.pop(rg, None)
            r["hechas"] += 1
            seguidos = 0
        except (Bloqueado, Prohibido) as e:
            r["parado"] = str(e)
        except EstadoHTTP as e:
            if e.estado == 503:
                r["parado"] = str(e)
            elif e.estado in (400, 404, 410):
                sin[rg] = hoy.isoformat()
                r["sin"] += 1
            else:
                fallo(rg, f"HTTP {e.estado}")
        except (OSError, ValueError, SyntaxError) as e:      # red cortada o imagen que no se abre: en la próxima
            fallo(rg, f"{type(e).__name__}: {str(e)[:120]}" if isinstance(e, ValueError) else type(e).__name__)

    # Varias sin contestar porque cada una tarda 6-7 s desde GitHub; el ritmo no cambia: lo marca `nav`
    en_vuelo: list = []
    with concurrent.futures.ThreadPoolExecutor(int(pc["a_la_vez"])) as pool:
        for i, rg in enumerate(cola[:limite]):
            while en_vuelo and (en_vuelo[0][1].done() or len(en_vuelo) >= int(pc["a_la_vez"])):
                recoger(*en_vuelo.pop(0))
            if r["parado"] or reloj() - inicio > float(pc["max_seg"]) or seguidos >= int(pc["fallos_seguidos_max"]):
                break
            en_vuelo.append((rg, pool.submit(bajar, rg)))
            if (i + 1) % 100 == 0:
                guardar()
                print(f"{i + 1} de {len(cola)} · {r}", flush=True)
        for x in en_vuelo:
            recoger(*x)
    guardar()
    tonos = leer("tonos.json")
    for rg in indice:
        if rg not in tonos and os.path.exists(f := os.path.join(carpeta, "p", rg[:2], f"{rg}-{lados[0]}.avif")):
            tonos[rg] = color_medio(f)
    guardar_atomico(os.path.join(carpeta, "tonos.json"), json.dumps(tonos, sort_keys=True, separators=(",", ":")).encode())
    r["quedan"] = len(cola) - r["hechas"] - r["sin"]
    r["motivos"] = dict(motivos.most_common(8))
    return r


def navegador(cfg: dict) -> Navegador:
    """El de siempre, con el intervalo de esta copia y sin repetir tras un 429: a la primera se para."""
    pc, p = cfg["portadas_anio"], cfg["peticiones"]
    return Navegador({**cfg, "peticiones": {**p, "reintentos_429": 0, "intervalos": {**p["intervalos"], "coverartarchive.org": pc["intervalo"]}}}, RAIZ)


def main() -> int:
    op = dict(a.lstrip("-").split("=", 1) for a in sys.argv[1:] if "=" in a)
    cfg = cargar_config()
    anios = json.load(open(os.path.join(op["carpeta"], "config.json"), encoding="utf-8"))["anios"]
    discos = candidatos_io.leer(op["discos"])
    r = copiar(op["carpeta"], discos, [str(a) for a in anios], cfg["portadas_anio"], navegador(cfg), dt.date.today(), int(op["limite"]) if op.get("limite") else None)
    print(f"Portadas de {', '.join(map(str, anios))}: {r}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"quedan={r['quedan']}\nhechas={r['hechas']}\nparado={r['parado'] or ''}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
