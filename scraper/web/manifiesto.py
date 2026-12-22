"""N9.103-6.10: `esquema` en los JSON de datos, `site/data/manifiesto.json` (qué ficheros hay, cuántos y cuánto pesan por tipo) y presupuesto de bytes por tipo."""
from __future__ import annotations

import json
import os

ESQUEMA = 1          # sube cuando cambia la forma de un JSON de datos (la web puede rechazar o adaptar un esquema que no conoce)

# tipo → (carpeta o fichero relativo a site/, extensión); un tipo con carpeta suma todos sus ficheros, uno con fichero es uno solo
TIPOS = {
    "discos": ("data/discos.json", None), "inicio": ("data/inicio.json", None), "inicio_resto": ("data/inicio_resto.json", None), "base": ("data/base.json", None),
    "anio": ("data/anio", ".json"), "mes": ("data/mes", ".json"), "fichas": ("data/fichas", ".json"), "mejores": ("data/mejores", ".json"), "listas": ("data/listas", ".json"), "top": ("data/top", ".json"), "buscar": ("data/buscar", ".json"), "canciones": ("data/canciones", ".json"), "nombres": ("data/nombres.json", None), "titulos": ("data/titulos.json", None), "genero": ("data/genero", ".json"),
    "artistas": ("data/artistas", ".json"), "paginas_disco": ("d", ".html"), "paginas_artista": ("a", ".html"), "rss": ("rss", ".xml"), "cal": ("cal", ".ics"),
}

# Si config.yaml no dice otra cosa (web.presupuesto_bytes: tipo → bytes del fichero MÁS GRANDE de ese tipo). Holgados a propósito: cazan una explosión, no un 10 %.
PRESUPUESTO_DEFECTO = {"inicio": 1_500_000, "inicio_resto": 3_000_000, "base": 100_000, "anio": 2_500_000, "mes": 600_000, "fichas": 400_000, "mejores": 400_000, "top": 200_000, "buscar": 3_000_000, "canciones": 120_000, "nombres": 700_000, "titulos": 700_000, "genero": 1_200_000,
                       "listas": 1_500_000, "artistas": 400_000, "paginas_disco": 60_000, "paginas_artista": 400_000, "rss": 120_000, "cal": 400_000}


def con_esquema(obj: dict) -> dict:
    """Pone `esquema` el primero de un JSON de datos que es un objeto (los que son listas o mapas por id no lo llevan: ahí un campo extra se leería como un disco)."""
    return {"esquema": ESQUEMA, **{k: v for k, v in obj.items() if k != "esquema"}}


def medir(base: str) -> dict:
    """Por tipo: nº de ficheros, bytes totales y bytes del mayor."""
    res = {}
    for tipo, (rel, ext) in TIPOS.items():
        ruta = os.path.join(base, rel)
        if ext is None:
            tams = [os.path.getsize(ruta)] if os.path.isfile(ruta) else []
        elif os.path.isdir(ruta):
            tams = [os.path.getsize(os.path.join(ruta, f)) for f in os.listdir(ruta) if f.endswith(ext)]
        else:
            tams = []
        if tams:
            res[tipo] = {"ficheros": len(tams), "bytes": sum(tams), "mayor": max(tams)}
    return res


def comprobar_presupuesto(medidas: dict, presupuesto: dict) -> list[str]:
    return [f"{t}: el fichero mayor pesa {m['mayor']:,} bytes y el presupuesto es {presupuesto[t]:,}" for t, m in medidas.items()
            if t in presupuesto and m["mayor"] > int(presupuesto[t])]


def escribir_manifiesto(base: str, actualizado: str, presupuesto: dict | None = None) -> dict:
    """Escribe site/data/manifiesto.json y falla (SystemExit) si un tipo se pasa de su presupuesto: no se publica una web que se ha hinchado sin avisar."""
    pres = {**PRESUPUESTO_DEFECTO, **(presupuesto or {})}
    medidas = medir(base)
    for t, m in medidas.items():
        if t in pres:
            m["presupuesto"] = int(pres[t])
    with open(os.path.join(base, "data/manifiesto.json"), "w", encoding="utf-8") as f:
        json.dump({"esquema": ESQUEMA, "actualizado": actualizado, "tipos": medidas}, f, ensure_ascii=False, indent=1, sort_keys=True)
    fallos = comprobar_presupuesto(medidas, pres)
    if fallos:
        raise SystemExit("Presupuesto de bytes superado (web.presupuesto_bytes en data/config.yaml):\n  " + "\n  ".join(fallos))
    return medidas
