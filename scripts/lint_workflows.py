"""Linter de workflows con línea base (N9.303): actionlint y zizmor.

Lee la salida de las dos herramientas, la reduce a «claves» (herramienta|fichero|aviso, con su número de veces, sin números de línea
para que mover un paso no cuente como aviso nuevo) y la compara con `data/lint_workflows_base.txt`. Falla solo si hay MÁS avisos que en
la línea base. Mientras la línea base lleve la marca `# SIN_LINEA_BASE`, no falla: imprime la línea base que se debe copiar al fichero.

Uso (lo ejecuta .github/workflows/pruebas.yml):
    python scripts/lint_workflows.py actionlint.jsonl zizmor.json [--base data/lint_workflows_base.txt]
"""
import argparse
import collections
import json
import re
import sys

MARCA = "# SIN_LINEA_BASE"


def sin_posicion(clave: str) -> str:
    """shellcheck escribe «SC2012:info:7:78:» (línea y columna del script): se quitan, o añadir una línea encima cuenta como aviso nuevo (N9.516)."""
    return re.sub(r"(SC\d+:\w+):\d+:\d+:", r"\1:", clave)


def claves_actionlint(texto: str) -> list[str]:
    """Una línea JSON por aviso (`-format '{{range $e := .}}{{json $e}}{{"\\n"}}{{end}}'`)."""
    out = []
    t = texto.strip()
    if t.startswith("[") or t == "null":                         # `-format '{{json .}}'`: una lista (o null si no hay avisos)
        avisos = json.loads(t) or []
    else:                                                          # una línea JSON por aviso
        avisos = [json.loads(l) for l in (x.strip() for x in texto.splitlines()) if l]
    for e in avisos:
        out.append(sin_posicion(f"actionlint|{e.get('filepath', '?')}|{' '.join(str(e.get('message', '?')).split())}"))
    return out


def claves_zizmor(texto: str) -> list[str]:
    """`zizmor --format=json`: lista plana de hallazgos; clave = fichero + identificador de la auditoría."""
    if not texto.strip():
        return []
    out = []
    for h in json.loads(texto):
        loc = (h.get("locations") or [{}])[0]
        clave = ((loc.get("symbolic") or {}).get("key") or {})
        ruta = (clave.get("Local") or {}).get("verbatim_path") or str(clave) or "?"
        out.append(f"zizmor|{ruta}|{h.get('ident', '?')}")
    return out


def leer_base(texto: str) -> tuple[collections.Counter, bool]:
    """(avisos conocidos, ¿falta la línea base?). Formato de cada línea: `N<TAB>clave`."""
    base: collections.Counter = collections.Counter()
    sin = MARCA in texto
    for linea in texto.splitlines():
        if not linea.strip() or linea.startswith("#"):
            continue
        n, clave = linea.split("\t", 1)
        base[sin_posicion(clave)] += int(n)
    return base, sin


def comparar(claves: list[str], base: collections.Counter) -> list[str]:
    """Avisos que sobran respecto a la línea base (cada clave cuenta las veces que excede)."""
    hoy = collections.Counter(claves)
    return sorted(f"{hoy[k] - base.get(k, 0)} más: {k}" for k in hoy if hoy[k] > base.get(k, 0))


def escribir_base(claves: list[str]) -> str:
    return "".join(f"{n}\t{k}\n" for k, n in sorted(collections.Counter(claves).items()))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("actionlint")
    ap.add_argument("zizmor")
    ap.add_argument("--base", default="data/lint_workflows_base.txt")
    a = ap.parse_args(argv)
    claves = claves_actionlint(open(a.actionlint, encoding="utf-8").read()) + claves_zizmor(open(a.zizmor, encoding="utf-8").read())
    base, sin_base = leer_base(open(a.base, encoding="utf-8").read())
    if sin_base:
        print(f"::warning title=Sin línea base de workflows::{len(claves)} avisos; copia lo de abajo a {a.base} (quitando la marca {MARCA}).")
        print(escribir_base(claves) or "(sin avisos)")
        return 0
    nuevos = comparar(claves, base)
    for n in nuevos:
        print(f"::error title=Aviso nuevo en los workflows::{n}")
    sobran = comparar([k for k, n in base.items() for _ in range(n)], collections.Counter(claves))
    if sobran:             # la lista admitía 85 avisos y ya solo quedaban 36: cabían 50 nuevos sin que nada fallara
        print("::error title=Lista de avisos admitidos caducada::admite avisos que ya no salen; sustituye sus líneas por estas:")
        print(escribir_base(claves))
    print(f"{len(claves)} avisos, {sum(base.values())} en la línea base, {len(nuevos)} claves con avisos nuevos, {len(sobran)} que ya no salen")
    return 1 if nuevos or sobran else 0


if __name__ == "__main__":
    sys.exit(main())
