"""N1.1: la rama `datos` (7-dic-2026). Guarda lo que escribe la máquina (data/*.json, site/img, …) para que una
carga larga de datos y un cambio de la web no se estorben: el código vive en `main` y los datos en `datos`.

    python -m scraper.ramas                  # comprueba que `datos` existe y tiene data/*.json (la web no se guarda: la rehace `scraper.web`)
    python -m scraper.ramas sincronizar      # (en la rama `datos`) trae de main TODO lo que no es dato generado (--base=origin/otra-rama para probar otra)
    python -m scraper.ramas superponer       # (en main) pone encima los datos generados de la rama `datos`

«Dato generado» = los patrones de data/config.yaml → publicacion.datos_de_la_rama (una sola lista para todo).
Las cargas de datos trabajan en `datos` (con el código de main) y solo suben a `datos`; la publicación de la web toma el
código de main y los datos de `datos`. Así nada de lo uno espera a lo otro (N1.2).
"""
from __future__ import annotations

import fnmatch
import os
import re
import subprocess
import sys

from .ficheros import escribir
from .config import RAIZ, cargar_config

RAMA_DATOS = "datos"


# Lo que nunca se trae de main a `datos`: los workflows (con el token de una Action no se pueden subir cambios en ellos),
# el .gitignore (en `datos` se guardan justo los datos generados que main ignora) y lo del propio entorno de git.
NO_SINCRONIZAR = [".github/*", ".git/*", ".gitignore"]      # `datos` tiene su propio .gitignore: guarda lo que main ignora


def _git(*args: str, raiz: str | None = None) -> str | None:
    r = subprocess.run(["git", *args], cwd=raiz or RAIZ, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def patrones_generados() -> list[str]:
    return list((cargar_config().get("publicacion") or {}).get("datos_de_la_rama") or [])


def es_generado(ruta: str, patrones: list[str]) -> bool:
    return any(fnmatch.fnmatch(ruta, p) for p in patrones)


def _pathspec(raiz: str, ref: str, rutas: list[str], solo_carpeta: bool = False) -> bool:
    """Trae las rutas de `ref` (sin límite de argumentos: van por la entrada estándar). Con solo_carpeta no toca el
    índice de git (los ficheros quedan sin guardar: así el código no los versiona por error)."""
    if not rutas:
        return True
    orden = (["git", "restore", f"--source={ref}", "--worktree"] if solo_carpeta else ["git", "checkout", ref])
    r = subprocess.run([*orden, "--pathspec-from-file=-", "--pathspec-file-nul"], cwd=raiz,
                       input="\0".join(rutas), capture_output=True, text=True)
    return r.returncode == 0


def sincronizar(raiz: str, patrones: list[str], base: str = "origin/main") -> dict:
    """En la rama actual (`datos`): deja TODO lo que no es dato generado igual que en `base` (main): ficheros nuevos o
    cambiados se copian y los que main ya no tiene se quitan. Lo generado no se toca. Hace un commit si hay cambios."""
    if not _git("ls-tree", "--name-only", base, raiz=raiz):          # una base que no existe se leía como «main está vacío»: borraba todo el código y respondía bien
        return {"ok": False, "error": f"no existe {base}, o está vacía", "traidos": 0, "quitados": 0, "commit": False}
    en_base = [r for r in (_git("ls-tree", "-r", "--name-only", base, raiz=raiz) or "").split("\n") if r]
    aqui = [r for r in (_git("ls-files", raiz=raiz) or "").split("\n") if r]
    propio = lambda r: es_generado(r, patrones) or any(fnmatch.fnmatch(r, p) for p in NO_SINCRONIZAR)
    traer = [r for r in en_base if not propio(r)]
    quitar = [r for r in aqui if r not in set(en_base) and not propio(r)]
    ok = _pathspec(raiz, base, traer)
    for r in quitar:
        subprocess.run(["git", "rm", "-q", "-f", "--", r], cwd=raiz, capture_output=True)
    subprocess.run(["git", "add", "-A", "--", *traer] if traer else ["git", "status", "-s"], cwd=raiz, capture_output=True)
    hay = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=raiz).returncode != 0
    if hay:
        subprocess.run(["git", "commit", "-q", "-m", "Código de main (sincronizado)"], cwd=raiz, capture_output=True)
    return {"ok": ok, "traidos": len(traer), "quitados": len(quitar), "commit": hay}


def _bajar_juntos(raiz: str, ref: str, rutas: list[str]) -> int:
    """En una copia parcial (la de las sesiones), pide de una vez los ficheros que faltan: `git restore` los bajaba de uno en uno (22-dic: 14.000 en 5 minutos)."""
    if (_git("config", "remote.origin.promisor", raiz=raiz) or "").strip() != "true":
        return 0
    quiero = set(rutas)
    faltan = {campos.split()[2] for campos, _, r in (linea.partition("\t") for linea in (_git("ls-tree", "-r", ref, raiz=raiz) or "").split("\n")) if r in quiero}
    faltan -= set((_git("cat-file", "--batch-all-objects", "--unordered", "--batch-check=%(objectname)", raiz=raiz) or "").split())
    if faltan:
        subprocess.run(["git", "-c", "fetch.negotiationAlgorithm=noop", "fetch", "origin", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin"],
                       cwd=raiz, input="\n".join(sorted(faltan)), capture_output=True, text=True)
    return len(faltan)


def superponer(raiz: str, patrones: list[str], origen: str = "origin/datos", excluir: tuple[str, ...] = ()) -> dict:
    """En la copia de main que se va a publicar: los datos generados salen de `datos` (los de main, si hay, quedan
    sustituidos). No hace commit: solo prepara la carpeta que se publica."""
    en_origen = [r for r in (_git("ls-tree", "-r", "--name-only", origen, raiz=raiz) or "").split("\n") if r]
    # `excluir`: prefijos que no hacen falta (en las pruebas, `data/cache/http/` son 127.000 de 147.000 ficheros y nadie los lee)
    generados = [r for r in en_origen if es_generado(r, patrones) and not r.startswith(excluir)]
    _bajar_juntos(raiz, origen, generados)
    ok = _pathspec(raiz, origen, generados, solo_carpeta=True)
    return {"ok": ok, "ficheros": len(generados), "index": _regiones_de_index(raiz, origen)}


# site/index.html es código (lo edita la sesión) pero `scraper.web` escribe en él trozos que dependen de los datos:
# la previa de las primeras tarjetas y la precarga de portadas. Se toman de `datos`; el resto del archivo es el de main.
_REGIONES_INDEX = ("previa", "precarga")


def _regiones_de_index(raiz: str, origen: str) -> bool:
    ruta = os.path.join(raiz, "site", "index.html")
    de_datos = _git("show", f"{origen}:site/index.html", raiz=raiz)
    if de_datos is None or not os.path.exists(ruta):
        return False
    with open(ruta, encoding="utf-8") as f:
        html = f.read()
    nuevo = html
    for r in _REGIONES_INDEX:
        rx = re.compile(rf"<!-- {r}:inicio -->.*?<!-- {r}:fin -->", re.S)
        m = rx.search(de_datos)
        if m and rx.search(nuevo):
            nuevo = rx.sub(lambda _: m.group(0), nuevo, count=1)
    if nuevo != html:
        with escribir(ruta) as f:
            f.write(nuevo)
    return nuevo != html


def ficheros_de_datos(rama: str = RAMA_DATOS) -> list[str] | None:
    """Rutas de la rama `datos` (la local o la remota); None si no existe o no está descargada."""
    for ref in (f"origin/{rama}", rama):
        salida = _git("ls-tree", "-r", "--name-only", ref)
        if salida is not None:
            return salida.split("\n")
    return None


def problemas_de_datos(rutas: list[str] | None) -> list[str]:
    if rutas is None:
        return ["la rama `datos` no existe (o no está descargada)"]
    p = []
    if not any(re.fullmatch(r"data/[^/]+\.json", r) for r in rutas):
        p.append("`datos` no tiene data/*.json")
    return p


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("sincronizar", "superponer"):
        if sys.argv[1] == "superponer":
            excluir = tuple(a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("--excluir="))
            r = superponer(RAIZ, patrones_generados(), excluir=excluir)
        else:
            base = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("--base=")), "origin/main")
            if not re.fullmatch(r"[A-Za-z0-9_./-]+", base):
                print(f"--base no válido: {base!r}")
                return 2
            r = sincronizar(RAIZ, patrones_generados(), base=base)      # N9.81-H: la prueba de humo puede traer el código de la rama que se prueba
        print(sys.argv[1], r)
        return 0 if r["ok"] else 1
    if len(sys.argv) > 1 and sys.argv[1] not in ("comprobar", "--git"):
        print(f"No conozco «{sys.argv[1]}»: sincronizar, superponer o comprobar")
        return 2
    p = problemas_de_datos(ficheros_de_datos())
    print("rama datos: " + ("correcta" if not p else "; ".join(p)))
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
