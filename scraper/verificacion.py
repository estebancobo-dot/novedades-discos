"""N9.43: ¿está de verdad en la web publicada lo que digo que está hecho? Lee data/verificacion.yaml, mira cada «marca»
en los archivos de la web en vivo y escribe docs/verificacion.md. Uso: python -m scraper.verificacion [--local]"""
import sys
import urllib.request
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
URL = "https://estebancobo-dot.github.io/novedades-discos/"


def cargar() -> list[dict]:
    return yaml.safe_load((RAIZ / "data/verificacion.yaml").read_text(encoding="utf-8"))["cambios"]


def texto(archivo: str, local: bool) -> str:
    if local:
        return (RAIZ / "site" / archivo).read_text(encoding="utf-8")
    req = urllib.request.Request(URL + archivo, headers={"User-Agent": "novedades-discos/verificacion"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def comprobar(local: bool = False) -> list[dict]:
    cache, res = {}, []
    for c in cargar():
        try:
            t = cache.setdefault(c["archivo"], texto(c["archivo"], local))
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
