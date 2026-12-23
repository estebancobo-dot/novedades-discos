"""N9.626: ¿se dan cuenta las pruebas si el código se rompe? mutmut cambia el código a propósito, un cambio cada vez, y ejecuta las pruebas de ese fichero.

`python scripts/mutacion.py --reparto 12 [FICHERO…]` → los ficheros de scraper/ en 12 montones parecidos (lista JSON, para la matriz de GitHub).
`python scripts/mutacion.py --minutos 90 scraper/fusion.py …` → `mutacion.json` con las roturas cazadas y escapadas de cada fichero.
`python scripts/mutacion.py --tabla a.json b.json …` → el resumen de todos.
No toca las funciones con decorador (las comprobaciones de scraper/validar/). Solo cuentan las pruebas que nombran el fichero o su carpeta: otra podría cazar algo más, así que el porcentaje es un mínimo. Se ejecuta en una copia (`mutants/`)."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
COPIAR = ("data", "docs", "site", "scraper", "scripts", ".github", "CLAUDE.md", "README.md", "requirements.txt", "requirements-dev.txt", "pytest.ini", "ruff.toml", "sitecustomize.py")
PROCESOS = ["--max-children", os.environ["PROCESOS"]] if os.environ.get("PROCESOS") else []       # en una máquina compartida: PROCESOS=1


def ficheros():
    return sorted(str(p.relative_to(RAIZ)) for p in (RAIZ / "scraper").rglob("*.py") if p.name not in ("__init__.py", "__main__.py"))


def pruebas_de(fichero):
    """Las pruebas de Python que importan ese módulo (`from scraper.web.sellos import`, `from scraper import fusion`, `scraper.fusion.`)."""
    partes = fichero[:-3].split("/")
    modulo, paquete, nombre = ".".join(partes), ".".join(partes[:-1]), partes[-1]
    rx = re.compile(rf"\b{re.escape(modulo)}\b|from {re.escape(paquete)} import [^\n]*\b{nombre}\b|from {re.escape(paquete)} import \([^)]*\b{nombre}\b")
    textos = {str(p.relative_to(RAIZ)): p.read_text(encoding="utf-8") for p in sorted((RAIZ / "tests").glob("test_*.py"))}
    suyas = [f for f, t in textos.items() if rx.search(t)]
    if paquete != "scraper":          # lo de una carpeta también se prueba entrando por ella (`from scraper.validar import …`)
        carpeta = partes[-2]
        suyas += [f for f, t in textos.items() if re.search(rf"\bscraper\.{carpeta}\b|from scraper import [^\n]*\b{carpeta}\b", t)]
        fachadas = [p.stem for p in (RAIZ / "scraper").glob("*.py") if f"from .{carpeta}.{nombre} import" in p.read_text(encoding="utf-8")]      # recoger → recogida/disco
        suyas += [f for f, t in textos.items() if any(re.search(rf"\bscraper\.{x}\b|from scraper import [^\n]*\b{x}\b", t) for x in fachadas)]
    return sorted(set(suyas))


def reparto(n, solo=()):
    """Montones de tamaño parecido: el fichero más largo que queda va al montón más ligero."""
    montones = [[0, []] for _ in range(n)]
    for f in sorted((f for f in ficheros() if pruebas_de(f) and (not solo or f in solo)), key=lambda f: -(RAIZ / f).stat().st_size):
        m = min(montones, key=lambda m: m[0])
        m[0] += (RAIZ / f).stat().st_size
        m[1].append(f)
    return [" ".join(m[1]) for m in montones if m[1]]


def medir(fichero, segundos):
    pruebas = pruebas_de(fichero)
    if not pruebas:
        return {"fichero": fichero, "sin_pruebas": True}
    fin, fuera, fallo = time.time() + segundos, [], ""
    subprocess.run(["rm", "-rf", str(RAIZ / "mutants")], check=True)
    (RAIZ / "sitecustomize.py").write_bytes((RAIZ / "tests/mutado.py").read_bytes())
    try:
        for intento in range(8):
            lista = lambda xs: "".join(f"\n    {x}" for x in xs)
            (RAIZ / "setup.cfg").write_text(f"[mutmut]\nsource_paths={fichero}\nalso_copy={lista(COPIAR)}\npytest_add_cli_args_test_selection={lista(pruebas)}\n"
                                            + (f"pytest_add_cli_args={lista(f'--deselect={x}' for x in fuera)}\n" if fuera else ""), encoding="utf-8")
            r = subprocess.run(["mutmut", "run", *PROCESOS], cwd=RAIZ, capture_output=True, text=True, timeout=max(1, fin - time.time()))
            fallo = "" if r.returncode == 0 else (r.stdout + r.stderr)[-1500:]
            if not fallo:
                break
            # mutmut lanza las pruebas varias veces en el mismo proceso y para en la primera que falla: la que no aguanta repetirse también se aparta
            otra = set(re.findall(r"^FAILED (\S+)", r.stdout + r.stderr, re.M))
            if not intento:       # y las que necesitan el repositorio de verdad (git, rutas): fallan en la copia sin romper nada
                r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=no", "-rfE", *pruebas], cwd=RAIZ / "mutants", capture_output=True, text=True,
                                   env={**os.environ, "MUTANT_UNDER_TEST": "", "PYTHONPATH": str(RAIZ / "mutants")}, timeout=max(1, fin - time.time()))
                otra |= set(re.findall(r"^(?:FAILED|ERROR) (\S+)", r.stdout, re.M))
            if not otra - set(fuera):
                break
            fuera = sorted(otra | set(fuera))
    except subprocess.TimeoutExpired:
        fallo = "sin tiempo"
    subprocess.run(["mutmut", "export-cicd-stats"], cwd=RAIZ, capture_output=True, text=True)
    p = RAIZ / "mutants/mutmut-cicd-stats.json"
    c = json.loads(p.read_text()) if p.exists() else {}
    cazadas, escapadas = c.get("killed", 0) + c.get("timeout", 0) + c.get("segfault", 0), c.get("survived", 0) + c.get("no_tests", 0) + c.get("suspicious", 0)
    if not c.get("total") and fallo != "sin tiempo":
        fallo = "solo tiene funciones con decorador"
    if "Unable to force test failures" in fallo:         # con todo roto a la vez, las pruebas siguen pasando: no lo miran, o el error queda tapado
        escapadas, fallo = c.get("total", 0) - cazadas, "ninguna prueba pasa por sus funciones"
    res = subprocess.run(["mutmut", "results"], cwd=RAIZ, capture_output=True, text=True).stdout
    por_funcion = {}
    for f in re.findall(r"\.x_?(\S+?)__mutmut_\d+: (?:survived|no tests)", res):
        por_funcion[f] = por_funcion.get(f, 0) + 1
    return {"fichero": fichero, "pruebas": len(pruebas), "apartadas": fuera, "cazadas": cazadas, "escapadas": escapadas, "total": c.get("total", 0), "sin_probar": c.get("total", 0) - cazadas - escapadas,
            "funciones": dict(sorted(por_funcion.items(), key=lambda x: -x[1])), **({"fallo": fallo} if fallo else {})}


def tabla(filas):
    filas = sorted(filas, key=lambda x: (x.get("cazadas", 0) / max(1, x.get("cazadas", 0) + x.get("escapadas", 0)), x["fichero"]))
    ca, es = sum(x.get("cazadas", 0) for x in filas), sum(x.get("escapadas", 0) for x in filas)
    L = [f"**{100 * ca / max(1, ca + es):.0f} % de las roturas las caza alguna prueba** ({ca} de {ca + es}; {sum(x.get('sin_probar', 0) for x in filas)} sin probar por tiempo o fallo).", "",
         "Sin medir: las funciones con decorador (casi todas las comprobaciones de scraper/validar/), que la herramienta no toca.", "", "| Fichero | Cazadas | Se escapan | % | Donde más se escapan |", "|---|---:|---:|---:|---|"]
    for x in filas:
        n = x.get("cazadas", 0) + x.get("escapadas", 0)
        L.append(f"| {x['fichero']} | {x.get('cazadas', 0)} | {x.get('escapadas', 0)} | {f'{100 * x["cazadas"] / n:.0f}' if n else '—'} | "
                 + (", ".join(f"{f} {k}" for f, k in list(x.get("funciones", {}).items())[:3]) or (x.get("fallo") or "sin pruebas propias").strip().splitlines()[-1][:120]) + " |")
    fuera = {}
    for x in filas:
        for t in x.get("apartadas") or []:
            fuera.setdefault(t, []).append(x["fichero"])
    if fuera:      # sin ellas el porcentaje sale peor de lo que es: 23-dic, enriquecer.py «1 %» porque faltaban las de punta a punta
        L += ["", "Pruebas apartadas por no funcionar en la copia (y a cuántos ficheros les faltan):", *(f"- {t}: {len(f)}" for t, f in sorted(fuera.items(), key=lambda x: -len(x[1])))]
    return "\n".join(L)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--reparto":
        print(json.dumps(reparto(int(a[1]), a[2:])))
    elif a[0] == "--tabla":
        print(tabla([x for p in a[1:] for x in json.loads(Path(p).read_text(encoding="utf-8"))]))
        print("\nSin ninguna prueba que los nombre: " + (", ".join(f for f in ficheros() if not pruebas_de(f)) or "ninguno"))
    else:
        fin, filas = time.time() + 60 * int(a[1]), []
        for f in a[2:]:
            filas.append(medir(f, max(1, fin - time.time())))
            (RAIZ / "mutacion.json").write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
            print(json.dumps({k: v for k, v in filas[-1].items() if k != "funciones"}, ensure_ascii=False), flush=True)
