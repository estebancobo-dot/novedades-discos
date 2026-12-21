"""N9.43: ¿está de verdad en la web publicada lo que digo que está hecho? Lee data/verificacion.yaml, mira cada «marca»
en los archivos de la web en vivo y escribe docs/verificacion.md. Uso: python -m scraper.verificacion [--local]"""
import sys
from pathlib import Path

import yaml

from .config import cargar_config
from .http import Navegador

RAIZ = Path(__file__).resolve().parent.parent
_nav = None
URL = "https://estebancobo-dot.github.io/novedades-discos/"


def cargar() -> list[dict]:
    return yaml.safe_load((RAIZ / "data/verificacion.yaml").read_text(encoding="utf-8"))["cambios"]


def _descargar(archivo: str) -> str:
    global _nav
    if _nav is None:                       # N9.81-A8: por la capa común (ritmo, robots, reintentos); sin caché: se mira la web de ahora
        _nav = Navegador(cargar_config(), str(RAIZ))
    r = _nav.get(URL + archivo, usar_cache=False)
    if r.estado != 200:
        raise ConnectionError(f"HTTP {r.estado}")
    return r.texto


def texto(archivo: str, local: bool) -> str:
    """«app.js» es el código de la web: desde N9.110 son los scripts site/js/*.js que carga index.html (antes un solo app.js)."""
    if archivo == "app.js":
        if local:
            import glob
            fs = sorted(glob.glob(str(RAIZ / "site/js/*.js")))
            if fs:
                return "\n".join(open(x, encoding="utf-8").read() for x in fs)
        else:
            import re
            rutas = re.findall(r'<script src="(js/[\w.-]+\.js)', _descargar("index.html"))
            if rutas:
                return "\n".join(_descargar(x) for x in rutas)
    if local:
        return (RAIZ / "site" / archivo).read_text(encoding="utf-8")
    global _nav
    if _nav is None:                       # N9.81-A8: por la capa común (ritmo, robots, reintentos); sin caché: se mira la web de ahora
        _nav = Navegador(cargar_config(), str(RAIZ))
    r = _nav.get(URL + archivo, usar_cache=False)
    if r.estado != 200:
        raise ConnectionError(f"HTTP {r.estado}")
    return r.texto


def comprobar(local: bool = False) -> list[dict]:
    cache, res = {}, []
    for c in cargar():
        try:
            if c["archivo"] not in cache:         # no `setdefault(clave, texto(...))`: descargaba la web entera en cada comprobación y no acababa nunca
                cache[c["archivo"]] = texto(c["archivo"], local)
            t = cache[c["archivo"]]
            ok = c["marca"] in t
        except Exception as e:                      # sin red: se dice, no se da por bueno
            ok, c = None, {**c, "error": str(e)[:60]}
        res.append({**c, "ok": ok})
    return res


def main(argv: list[str]) -> int:
    local = "--local" in argv
    res = comprobar(local)
    donde = "la rama (site/ local)" if local else "la web publicada"
    l = [f"# Qué comprobar tú mismo\n", f"Comprobado contra **{donde}**. ✓ = el cambio está ahí; ✗ = todavía no; ? = no se pudo comprobar.\n",
         "| Tarea | Estado | Qué ver |", "|---|---|---|"]
    for c in res:
        l.append(f"| {c['tarea']} | {'✓' if c['ok'] else '?' if c['ok'] is None else '✗'} | {c['ver']} |")
    (RAIZ / "docs/verificacion.md").write_text("\n".join(l) + "\n", encoding="utf-8")
    print("\n".join(l))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
