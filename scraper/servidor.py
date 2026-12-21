"""N9.485: pasa los discos de la web a la base de datos del servidor (Cloudflare D1, `servidor/`).

`python -m scraper.servidor SALIDA.sql [--actual HUELLAS.json]` escribe el SQL. Sin `--actual`, la carga entera; con las huellas de lo que ya hay
(`select n, id, huella from discos`), solo lo nuevo, lo cambiado y lo borrado: el plan gratuito deja escribir 100.000 filas al día."""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os

from .web.buscar import norma


def _sql(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return str(int(v))
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("\x00", "").replace("'", "''") + "'"


def leer_discos(base: str) -> tuple[list[dict], dict]:
    discos: dict[str, dict] = {}
    for ruta in sorted(glob.glob(os.path.join(base, "data", "anio", "*.json"))):
        with open(ruta, encoding="utf-8") as f:
            discos.update((d["id"], d) for d in json.load(f)["discos"])
    with open(os.path.join(base, "data", "base.json"), encoding="utf-8") as f:
        return list(discos.values()), json.load(f)


def filas(d: dict, n: int, cabecera: dict) -> tuple[str, dict[str, list[str]]]:
    """(huella, {tabla: filas en SQL}) de un disco."""
    pond = cabecera.get("ponderacion") or {}
    media, peso = pond.get("media", 7), pond.get("peso", 2)
    nota, notas = d.get("nota"), d.get("n_notas") or 0
    ponderada = None if nota is None else (nota * notas + media * peso) / (notas + peso)
    medios = [cabecera["medios"][i]["id"] for i in d.get("medios") or []]
    # `medios` son posiciones en una lista que cambia en cada generación: la tarjeta del servidor lleva los nombres
    tarjeta = json.dumps({**d, **({"medios": medios} if medios else {})}, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    huella = hashlib.sha1(f"{ponderada}|{tarjeta}".encode()).hexdigest()[:16]
    valores = [n, d["id"], d["fecha"], d.get("sello"), d.get("pais"), nota, ponderada, d.get("puntos"), d.get("fama"), d.get("n_resenas"),
               int(bool(d.get("destacado"))), norma(d["artista"]), huella, tarjeta]
    filtros = sorted({("f", x) for x in d.get("familias") or []} | {("s", x) for x in d.get("subgeneros") or []} | {("m", x) for x in medios}
                     | ({("l", norma(d["sello"]))} if d.get("sello") else set()))
    texto = norma(" ".join([d["artista"], d["titulo"], d.get("sello") or ""]))
    return huella, {"discos": [f"({','.join(map(_sql, valores))})"], "busca(rowid,texto)": [f"({n},{_sql(texto)})"],
                    "filtro": [f"({_sql(t)},{_sql(v)},{n})" for t, v in filtros]}


def juntar(tabla: str, valores: list[str], maximo: int = 60_000) -> list[str]:
    """Pocos `insert` grandes en vez de uno por fila (D1 admite 100 KB por sentencia)."""
    sql, grupo, largo = [], [], 0
    for v in valores:
        x = len(v.encode()) + 1
        if grupo and largo + x > maximo:
            sql.append(f"insert into {tabla} values" + ",".join(grupo) + ";")
            grupo, largo = [], 0
        grupo.append(v)
        largo += x
    if grupo:
        sql.append(f"insert into {tabla} values" + ",".join(grupo) + ";")
    return sql


def borrar(n: int) -> list[str]:
    return [f"delete from filtro where n={n};", f"delete from busca where rowid={n};", f"delete from discos where n={n};"]


def generar(discos: list[dict], cabecera: dict, actual: list[dict] | None = None) -> tuple[list[str], dict]:
    """Sentencias para dejar la base igual que `discos`, y cuántos son nuevos, cambiados, borrados e iguales."""
    hay = {x["id"]: x for x in actual or []}
    siguiente = max((x["n"] for x in hay.values()), default=0) + 1
    sql: list[str] = []
    altas: dict[str, list[str]] = {}
    cuenta = {"nuevos": 0, "cambiados": 0, "borrados": 0, "iguales": 0}
    vistos = set()
    for d in sorted(discos, key=lambda d: (d["fecha"], d["id"])):
        vistos.add(d["id"])
        viejo = hay.get(d["id"])
        n = viejo["n"] if viejo else siguiente
        huella, nuevas = filas(d, n, cabecera)
        if viejo and viejo["huella"] == huella:
            cuenta["iguales"] += 1
            continue
        if viejo:
            sql += borrar(n)
            cuenta["cambiados"] += 1
        else:
            siguiente += 1
            cuenta["nuevos"] += 1
        for tabla, valores in nuevas.items():
            altas.setdefault(tabla, []).extend(valores)
    for i, x in hay.items():
        if i not in vistos:
            sql += borrar(x["n"])
            cuenta["borrados"] += 1
    for tabla, valores in altas.items():           # después de los borrados: un disco cambiado se borra y se vuelve a poner
        sql += juntar(tabla, valores)
    return sql, cuenta


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("salida")
    p.add_argument("--actual")
    p.add_argument("--base", default="site")
    a = p.parse_args(argv)
    actual = None
    if a.actual:
        with open(a.actual, encoding="utf-8") as f:
            actual = json.load(f)
    sql, cuenta = generar(*leer_discos(a.base), actual)
    with open(a.salida, "w", encoding="utf-8") as f:
        f.write("\n".join(sql) + "\n")
    print(json.dumps(cuenta))


if __name__ == "__main__":
    main()
