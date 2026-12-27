"""Las fotos de la web como un dato más (data/imagenes.yaml): de qué servicio es una dirección, qué tamaños tiene y si se puede copiar.
Lo mismo hace site/js/00b-imagenes.js en el navegador; la tabla se la escribe este módulo:  python -m scraper.imagenes"""
from __future__ import annotations

import functools
import json
import os
import re
import urllib.parse

from .config import leer_yaml, ruta
from .ficheros import escribir

JS = "site/js/00b-imagenes.js"
_HUECOS = {"id": r"[\w-]+", "lado": r"\d+", "ext": r"jpg|png|webp", "repo": r"\d{4}", "dos": r"[0-9a-f]{2}", "servidor": r"\d", "clase": r"cover|artist"}


@functools.cache
def tabla() -> dict:
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/imagenes.yaml"), encoding="utf-8") as f:      # va con el código, no con los datos
        return leer_yaml(f)


def _patron(plantilla: str) -> str:
    """La plantilla como expresión regular: cada hueco, con su nombre (el segundo {lado} de Deezer repite el primero)."""
    vistos: set[str] = set()

    def hueco(m):
        n = m[1]
        if n in vistos:
            return rf"\k<{n}>"
        vistos.add(n)
        return f"(?<{n}>{_HUECOS[n]})"
    return "^" + "".join(re.sub(r"\{(\w+)\}", hueco, x) if x.startswith("{") else re.sub(r"([.?])", r"\\\1", x) for x in re.split(r"(\{\w+\})", plantilla)) + "$"


@functools.cache
def _origenes() -> dict:
    """La tabla con el patrón de cada dirección, escrito como lo entiende el navegador (es lo que viaja al JS)."""
    return {o: {**x, **({"patron": _patron(x["direccion"])} if x.get("direccion") and o != "commons" else {})} for o, x in tabla()["origenes"].items()}


@functools.cache
def _patrones() -> list[tuple[str, re.Pattern]]:
    return [(o, re.compile(x["patron"].replace("(?<", "(?P<").replace(r"\k<lado>", "(?P=lado)"))) for o, x in _origenes().items() if x.get("patron")]


def de(url: str | None) -> dict | None:
    """{"origen", "id", "lado"…} de una dirección; None si no es de un servicio de la tabla."""
    for o, rx in _patrones() if url else ():
        if m := rx.match(url):
            return {"origen": o, **m.groupdict()}
    return None


def url(origen: str, id: str, lado: int | str | None = None, *, plantilla: str = "direccion", **x) -> str:
    o = _origenes()[origen]
    lado = lado or o["base"]
    d = {"clase": "cover", "dos": id[:2], "ext": o.get("ext", ""), **x, "id": id, "lado": lado}
    return re.sub(r"\{(\w+)\}", lambda m: str(d[m[1]]), o[plantilla])


def con_lado(u: str, lado: int | str, ext: str | None = None) -> str:
    """La misma foto a otro tamaño (`lado`: un número o «base», «grande», «nitida»). La que no se conoce, tal cual."""
    if not (x := de(u)):
        return u
    o = x.pop("origen")
    return url(o, x.pop("id"), _origenes()[o].get(lado, x["lado"]) if isinstance(lado, str) else lado, **{k: v for k, v in x.items() if k not in ("lado", "ext")}, ext=ext or x.get("ext", ""))


def corta(u: str | None) -> str | None:
    """«pa:2026/<id>», «caa:<id>» o «dz:<id>» en lugar de la dirección entera; expandir() hace lo contrario."""
    x = de(u)
    c = x and _origenes()[x["origen"]].get("corta")
    if not c or u != url(x["origen"], x["id"], **({"repo": x["repo"]} if "repo" in x else {})):      # otro tamaño, u otra clase de foto: no se sabría volver a la dirección
        return u
    return f"{c}:{x['repo']}/{x['id']}" if x["origen"] == "propia" else f"{c}:{x['id']}"


def expandir(c: str | None) -> str | None:
    for o, x in _origenes().items():
        if c and x.get("corta") and c.startswith(x["corta"] + ":"):
            resto = c[len(x["corta"]) + 1:]
            return url(o, resto[5:], repo=resto[:4]) if o == "propia" else url(o, resto)
    return c


def juego(u: str | None, grande: bool = False) -> str | None:
    """Los tamaños de una foto con su ancho («srcset»), para que el navegador pida el que necesita su pantalla."""
    x = de(u)
    if not x:
        return None
    o = _origenes()[x["origen"]]
    lados = {**o["juego"], **({k: v for k, v in o.get("juego_grande", {}).items() if k <= 800} if grande else {})}
    return ", ".join(f"{con_lado(u, k, o.get('ext_juego'))} {ancho}w" for k, ancho in lados.items())


def repositorio(repo: str) -> str:
    """La web de fotos de un año (sus listas están en la raíz)."""
    return url("propia", "", repo=repo).partition("/p/")[0]


def hosts(uso: str = "portada") -> list[str]:
    """Los servidores de los que la web acepta una foto de ese uso."""
    t = _origenes()
    return [h for o in tabla()["usos"][uso]["ensenar"] for h in (t.get(o) or {}).get("hosts", [])]


def es_de(u: str | None, origen: str) -> bool:
    h = (urllib.parse.urlparse(u or "").hostname or "").lower()
    return any(h.endswith(x) if x.startswith(".") else h == x for x in _origenes()[origen].get("hosts", []))


def origen(u: str | None) -> str | None:
    """De qué servicio de la tabla es una foto; la de cualquier otra web es la de una revista."""
    if not u or not re.match(r"https?://", u):
        return "propia" if u else None
    return next((o for o in _origenes() if es_de(u, o)), "revista")


def se_puede_copiar(u: str | None) -> bool:
    return bool(u) and _origenes()[origen(u)]["copiar"]


def linea_js() -> str:
    """La tabla que usa el navegador: sin lo que solo interesa al programa que copia."""
    quitar = ("nombre", "copiar", "licencia", "foto_sello", "edicion")
    t = {o: {k: v for k, v in x.items() if k not in quitar} for o, x in _origenes().items() if x.get("direccion")}
    return f"const IMAGENES = {json.dumps(t, ensure_ascii=False, separators=(',', ':'))}, HOSTS_IMAGEN = {json.dumps(hosts())};      // de data/imagenes.yaml: python -m scraper.imagenes\n"


def main() -> int:
    with open(ruta(JS), encoding="utf-8") as f:
        lineas = f.readlines()
    i = next(n for n, x in enumerate(lineas) if x.startswith("const IMAGENES = "))
    lineas[i] = linea_js()
    with escribir(ruta(JS)) as f:
        f.write("".join(lineas))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
