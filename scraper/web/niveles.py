"""N9.327: nivel de detalle por antigüedad (`web.niveles` en data/config.yaml).

Cada nivel dice, para los discos de hasta N meses de antigüedad, qué se publica de ellos:
`portada_propia` (copia de la portada en img/p), `pagina_d` (página para compartir d/<id>.html) y `ficha_json` (data/d/<id>.json).
El último nivel (`hasta_meses: null`) vale para todo lo más antiguo. Los discos siguen estando todos en el índice (enlace directo y datos mínimos);
solo se recorta lo que pesa por disco. Sin configurar, un único nivel lo publica todo (comportamiento de siempre)."""
from __future__ import annotations

import datetime as dt

TODO = {"hasta_meses": None, "portada_propia": True, "pagina_d": True, "ficha_json": True}
CLAVES = ("portada_propia", "pagina_d", "ficha_json")


def normalizar(niveles: list[dict] | None) -> list[dict]:
    """Ordena por antigüedad (el de `hasta_meses: null` va el último) y rellena lo que falte con «sí». Sin niveles: uno que lo publica todo."""
    if not niveles:
        return [dict(TODO)]
    out = [{"hasta_meses": (None if n.get("hasta_meses") is None else int(n["hasta_meses"])),
            **{k: bool(n.get(k, True)) for k in CLAVES}} for n in niveles]
    out.sort(key=lambda n: (n["hasta_meses"] is None, n["hasta_meses"] or 0))
    if out[-1]["hasta_meses"] is not None:          # nada cubre lo más antiguo: se publica entero, como hasta ahora
        out.append(dict(TODO))
    return out


def _meses(fecha: str, hoy: dt.date) -> int:
    f = dt.date.fromisoformat(fecha[:10])
    return (hoy.year - f.year) * 12 + hoy.month - f.month - (1 if hoy.day < f.day else 0)


def nivel_de(fecha: str, hoy: dt.date, niveles: list[dict]) -> dict:
    """El nivel que toca a un disco por su fecha (los de fecha futura cuentan como recientes)."""
    m = _meses(fecha, hoy)
    for n in niveles:
        if n["hasta_meses"] is None or m <= n["hasta_meses"]:
            return n
    return niveles[-1]


def ids_con(discos: list[dict], hoy: dt.date, niveles: list[dict], clave: str) -> set[str]:
    """Ids de los discos a los que su nivel les da `clave` (portada_propia, pagina_d o ficha_json)."""
    return {d["id"] for d in discos if nivel_de(d["fecha"], hoy, niveles)[clave]}


def proyectar_tamano(discos_por_anio: dict, hoy: dt.date, niveles: list[dict], coste: dict) -> dict:
    """Proyección de `site/` (no es una medida): `discos_por_anio` {año: nº de discos}, repartidos por igual entre sus meses; `coste` {base, portada_propia,
    pagina_d, ficha_json} en bytes por disco (web.niveles_coste_bytes). Devuelve {bytes, ficheros}."""
    niv = normalizar(niveles)
    total = ficheros = 0
    for anio, n in discos_por_anio.items():
        for mes in range(1, 13):
            por_mes = n / 12
            nv = nivel_de(f"{int(anio):04d}-{mes:02d}-15", hoy, niv)
            sub = coste.get("base", 0) + sum(coste.get(k, 0) for k in CLAVES if nv[k])
            total += por_mes * sub
            ficheros += por_mes * sum(1 for k in CLAVES if nv[k])
    return {"bytes": int(total), "ficheros": int(ficheros)}


def alarma_tamano(medida: dict, tope_bytes: int = 1073741824, tope_ficheros: int = 100000, aviso_pct: float = 80) -> list[str]:
    """Avisos si el tamaño (o los ficheros) pasa del `aviso_pct` % del tope de Pages."""
    out = []
    for k, tope in (("bytes", tope_bytes), ("ficheros", tope_ficheros)):
        pct = 100.0 * medida.get(k, 0) / tope
        if pct >= aviso_pct:
            out.append(f"{k}: {pct:.0f} % del tope ({medida[k]} de {tope})")
    return out
