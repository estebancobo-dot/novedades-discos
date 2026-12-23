"""N9.621: qué ficheros han cambiado desde que se leyeron enteros (data/revision_ficheros.yaml guarda la huella del momento de leerlos).

`python -m scraper.repaso` → la lista de los que hay que volver a leer. `python -m scraper.repaso --leido FICHERO…` → apunta que se acaban de leer enteros."""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys

import yaml

from .config import ruta
from .ficheros import escribir

LISTA = "data/revision_ficheros.yaml"


def huella(datos: bytes) -> str:
    """Los 10 primeros caracteres del identificador que git da al contenido."""
    return hashlib.sha1(b"blob %d\0" % len(datos) + datos).hexdigest()[:10]


def releer(lista: dict, leer) -> tuple[list[str], int]:
    """(ficheros cuyo contenido ya no es el que se leyó, cuántos se leyeron). Los `registros` cambian cada día y no cuentan."""
    fs = {f: x for b in lista["bloques"].values() for f, x in b.items() if x.get("leido") and f not in (lista.get("registros") or [])}
    return sorted(f for f, x in fs.items() if x.get("huella") != huella(leer(f))), len(fs)


def _leer(f: str) -> bytes:
    with open(ruta(f), "rb") as h:
        return h.read()


def cambiados() -> tuple[list[str], int]:
    return releer(yaml.safe_load(_leer(LISTA)), _leer)


def apuntar(texto: str, fichero: str, h: str, fecha: str) -> str:
    """La línea de ese fichero, con la fecha y la huella nuevas; el resto del texto, igual."""
    nuevo, n = re.subn(rf'(?m)^(    {re.escape(fichero)}: \{{leido: )[^,}}]+(?:, huella: "\w+")?', lambda m: f'{m[1]}{fecha}, huella: "{h}"', texto)
    if n != 1:
        raise SystemExit(f"{fichero}: {n} líneas en {LISTA}")
    return nuevo


def main(args: list[str]) -> int:
    if args[:1] == ["--leido"]:
        texto = _leer(LISTA).decode("utf-8")
        for f in args[1:]:
            texto = apuntar(texto, f, huella(_leer(f)), dt.date.today().isoformat())
        with escribir(ruta(LISTA)) as h:
            h.write(texto)
    lista, total = cambiados()
    print("\n".join(lista) + f"\n{len(lista)} de {total} ficheros han cambiado desde que se leyeron")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
