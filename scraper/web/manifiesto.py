"""N9.103-6.10: `esquema` en los JSON de datos, `site/data/manifiesto.json` (qué ficheros hay, cuántos y cuánto pesan por tipo) y presupuesto de bytes por tipo."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from ..ficheros import escribir

ESQUEMA = 1          # sube cuando cambia la forma de un JSON de datos (la web puede rechazar o adaptar un esquema que no conoce)

# tipo → (carpeta o fichero relativo a site/, extensión); un tipo con carpeta suma todos sus ficheros, uno con fichero es uno solo
TIPOS = {
    "discos": ("data/discos.json", None), "inicio": ("data/inicio.json", None), "inicio_resto": ("data/inicio_resto.json", None), "base": ("data/base.json", None),
    "anio": ("data/anio", ".json"), "mes": ("data/mes", ".json"), "semanas": ("data/semanas", ".json"), "fichas": ("data/d", ".json"), "listas": ("data/listas", ".json"), "top": ("data/top", ".json"), "buscar": ("data/buscar", ".json"), "canciones": ("data/canciones", ".json"), "nombres": ("data/nombres.json", None), "titulos": ("data/titulos.json", None), "genero": ("data/genero", ".json"),
    "artistas": ("data/artistas", ".json"), "paginas_disco": ("d", ".html"), "paginas_artista": ("a", ".html"), "rss": ("rss", ".xml"), "cal": ("cal", ".ics"),
}

# Si config.yaml no dice otra cosa (web.presupuesto_bytes: tipo → bytes del fichero MÁS GRANDE de ese tipo). Holgados a propósito: cazan una explosión, no un 10 %.
PRESUPUESTO_DEFECTO = {"inicio": 1_500_000, "inicio_resto": 3_000_000, "base": 100_000, "anio": 2_500_000, "mes": 600_000, "semanas": 400_000, "fichas": 400_000, "top": 200_000, "buscar": 3_000_000, "canciones": 120_000, "nombres": 700_000, "titulos": 700_000, "genero": 1_200_000,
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


def ocupacion(base: str, presupuesto: dict | None = None) -> list[tuple[float, str, int, int]]:
    """(% del tope, tipo, bytes del mayor, tope), de más a menos lleno."""
    pres = {**PRESUPUESTO_DEFECTO, **(presupuesto or {})}
    return sorted(((round(100 * m["mayor"] / int(pres[t]), 1), t, m["mayor"], int(pres[t])) for t, m in medir(base).items() if t in pres), reverse=True)


def cuentas(discos: list[dict]) -> dict:
    """Lo que hay publicado, en total y por año: con esto la siguiente publicación sabe si ha perdido algo."""
    out = {"discos": len(discos), "resenas": sum(len(d.get("resenas") or []) for d in discos)}
    for d in discos:
        for k, n in (("discos", 1), ("resenas", len(d.get("resenas") or []))):
            out[f"{k} {d['fecha'][:4]}"] = out.get(f"{k} {d['fecha'][:4]}", 0) + n
    return out


def perdidas(viva: dict, nueva: dict, caida_max_pct: float, minimo: int = 200) -> list[str]:
    """N9.106-B4: qué cuentas bajan más de `caida_max_pct` % de la web publicada a la nueva. Las de menos de `minimo` no cuentan (bailan solas)."""
    return [f"{k}: {a} → {nueva.get(k, 0)}" for k, a in sorted(viva.items())
            if a >= minimo and 100 * (a - nueva.get(k, 0)) / a > caida_max_pct]


def comparar_con_publicada(base: str, url: str, caida_max_pct: float, presupuesto: dict | None = None, hoy: dt.date | None = None) -> int:
    """La usa publicar.yml justo antes de subir la web: 1 = se ha perdido demasiado, no publicar. Si la publicada no contesta, se sigue."""
    import urllib.request
    with open(os.path.join(base, "data/manifiesto.json"), encoding="utf-8") as f:
        nueva = json.load(f).get("cuentas") or {}
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/data/manifiesto.json", timeout=30) as r:
            viva = json.load(r).get("cuentas") or {}
    except (OSError, ValueError) as e:
        print(f"::warning::no se ha podido leer la web publicada ({e}); se publica sin comparar")
        viva = {}
    mal = perdidas(viva, nueva, caida_max_pct)
    # Mensaje 505: en un año que aún no ha llegado las fechas se mueven y los rumores caen: se avisa, pero no para. El total y los demás años, sí
    futuros = [m for m in mal if (a := re.search(r" (\d{4}):", m)) and int(a.group(1)) > (hoy or dt.date.today()).year]
    mal = [m for m in mal if m not in futuros]
    if futuros:
        print("::warning title=Bajan discos de un año futuro (no impide publicar)::" + " · ".join(futuros))
    print(f"Publicada: {viva or 'sin cuentas'}\nNueva: {nueva}")
    if not nueva.get("discos"):
        mal.append("la web nueva no tiene discos")
    gordos = [f"{t} pesa {m:,} bytes y el tope es {p:,}" for pct, t, m, p in ocupacion(base, presupuesto) if pct > 100]
    if gordos:
        print("::error title=No se publica: ficheros demasiado grandes::" + " · ".join(gordos))
        return 1
    if mal:
        print("::error title=No se publica: se han perdido datos::" + " · ".join(mal) + ". La web sigue como estaba. Si es a propósito, lanzar «Publicar la web» con «aceptar_menos».")
    return 1 if mal else 0


def escribir_manifiesto(base: str, actualizado: str, presupuesto: dict | None = None, discos: list[dict] | None = None) -> dict:
    """Escribe site/data/manifiesto.json y avisa si un tipo se pasa de su presupuesto. Aquí no se para (N9.436): una
    carga de horas se quedaba sin web por esto; lo para la puerta (`validar.presupuesto_web`) y, al publicar, `comparar_con_publicada`."""
    pres = {**PRESUPUESTO_DEFECTO, **(presupuesto or {})}
    medidas = medir(base)
    for t, m in medidas.items():
        if t in pres:
            m["presupuesto"] = int(pres[t])
    with escribir(os.path.join(base, "data/manifiesto.json")) as f:
        f.write(json.dumps({"esquema": ESQUEMA, "actualizado": actualizado, **({"cuentas": cuentas(discos)} if discos is not None else {}), "tipos": medidas}, ensure_ascii=False, indent=1, sort_keys=True))
    fallos = comprobar_presupuesto(medidas, pres)
    if fallos:
        print("::warning title=Presupuesto de bytes superado::" + " · ".join(fallos) + " (web.presupuesto_bytes en data/config.yaml)", flush=True)
    return medidas


if __name__ == "__main__":       # python -m scraper.web.manifiesto <dirección de la web publicada>
    import sys
    from ..config import cargar_config
    from .comun import ruta
    web = cargar_config().get("web") or {}
    sys.exit(comparar_con_publicada(ruta("site"), sys.argv[1], float(web.get("caida_maxima_pct", 10)), web.get("presupuesto_bytes")))
