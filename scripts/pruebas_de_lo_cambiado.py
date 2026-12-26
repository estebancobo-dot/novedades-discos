"""Las pruebas que importan los módulos de `scraper/` cambiados respecto a `main` (y las pruebas cambiadas), una por línea. Lo usa `subir.sh`.
26-dic: dos subidas seguidas salieron en rojo en GitHub, 10 minutos después, por una prueba de un módulo recién cambiado que no se había pasado antes de subir.
Un módulo que importan más de `TOPE` pruebas (config, util…) no cuenta: serían casi todas, y esas las pasa GitHub."""
import glob
import re
import subprocess

TOPE = 25


def elegir(cambiados: list[str], pruebas: dict[str, str]) -> list[str]:
    salida = {f for f in cambiados if f in pruebas}
    for f in cambiados:
        if f.startswith("scraper/") and f.endswith(".py"):
            nombre = re.split(r"[/.]", f)[-3 if f.endswith("__init__.py") else -2]
            usan = {p for p, texto in pruebas.items() if re.search(rf"^\s*(?:from|import) scraper.*\b{nombre}\b", texto, re.M)}
            salida |= usan if len(usan) <= TOPE else set()
    return sorted(salida)


if __name__ == "__main__":
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout.split()
    print(*elegir(git("diff", "--name-only", "@{upstream}") + git("ls-files", "--others", "--exclude-standard"),
                  {p: open(p, encoding="utf-8").read() for p in glob.glob("tests/test_*.py")}), sep="\n")
