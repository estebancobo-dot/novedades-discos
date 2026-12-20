"""N9.103-3.8: qué medio ganaría cuántos de los discos publicados sin reseña, SIN red:  python -m scraper.medios_rendimiento

Solo usa lo que ya hay en local (data/discos.json: las reseñas que cada medio ya tiene). Para cada medio y familia:
  p(medio | familia) = discos de la familia con reseña de ese medio / discos de la familia con alguna reseña
  ganancia esperada  = p × discos sin reseña de la familia  (suma por las familias del disco; un disco cuenta una vez por medio)
Es una ESTIMACIÓN, no una medida: los discos sin reseña son justo los que no cubrió ningún medio actual (más oscuros), así que
p los sobrevalora; sirve para ORDENAR qué lector merece la pena escribir (N9.103-3.9), no para prometer una cifra.
La suma de todas las ganancias NO es alcanzable (la unión daba un 93 % absurdo): solo vale el orden y la comparación entre medios.
Un medio con `tiene_lector` = True ya se lee: su ganancia es lo que le falta por la ventana de fechas, no un lector por escribir."""
from __future__ import annotations

import json
import sys
from collections import defaultdict

from .config import cargar_yaml, ruta
from .resenas import cargar_medios, medio_id


def tabla(discos: list[dict], lectores: set[str] | None = None, medios: dict | None = None) -> dict:
    """→ {sin_resena, con_resena, filas:[{medio_id, nombre, discos_con, ganancia_esperada, tiene_lector}]}.
    `lectores`: medio_id de las fuentes que ya se leen (data/fuentes.yaml); el resto es un lector por escribir."""
    medios = medios or cargar_medios()
    pub = [d for d in discos if d.get("estado", "publicado") == "publicado"]
    sin = [d for d in pub if not d.get("resenas")]
    con = [d for d in pub if d.get("resenas")]
    fam_con: dict[str, int] = defaultdict(int)
    fam_sin: dict[str, int] = defaultdict(int)
    for d in con:
        for f in d.get("familias") or []:
            fam_con[f] += 1
    for d in sin:
        for f in d.get("familias") or []:
            fam_sin[f] += 1
    cuenta: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))     # medio → familia → discos
    nombres: dict[str, str] = {}
    for d in con:
        vistos = {}
        for r in d["resenas"]:
            mid = r.get("medio_id") or medio_id(r.get("nombre"), medios)
            vistos.setdefault(mid, r.get("nombre"))
        for mid, nom in vistos.items():
            nombres.setdefault(mid, (medios["medios"].get(mid) or {}).get("nombre") or nom)
            for f in d.get("familias") or []:
                cuenta[mid][f] += 1
    filas = []
    for mid, por_fam in cuenta.items():
        gan = sum(n / fam_con[f] * fam_sin.get(f, 0) for f, n in por_fam.items() if fam_con[f])
        filas.append({"medio_id": mid, "nombre": nombres[mid], "discos_con": sum(1 for d in con if any((r.get("medio_id") or medio_id(r.get("nombre"), medios)) == mid for r in d["resenas"])),
                      "ganancia_esperada": round(gan), "tiene_lector": (mid in lectores) if lectores is not None else None})
    filas.sort(key=lambda x: -x["ganancia_esperada"])
    total = len(sin)
    return {"sin_resena": total, "con_resena": len(con), "filas": filas}


def markdown(t: dict, top: int = 25) -> str:
    out = [f"Discos publicados sin reseña: {t['sin_resena']} (con reseña: {t['con_resena']}). Estimación sin red (ver scraper/medios_rendimiento.py).", "",
           "| Medio | Discos con su reseña | Ganancia esperada (orden, no cifra) | Lector |", "|---|---:|---:|---|"]
    for f in t["filas"][:top]:
        out.append(f"| {f['nombre']} | {f['discos_con']} | {f['ganancia_esperada']} | {'sí' if f['tiene_lector'] else 'no' if f['tiene_lector'] is not None else '—'} |")
    return "\n".join(out)


def lectores_actuales() -> set[str]:
    """medio_id de cada fuente activa de data/fuentes.yaml (por su nombre)."""
    fs = (cargar_yaml(ruta("data/fuentes.yaml")) or {}).get("fuentes") or []
    return {medio_id(f.get("nombre")) for f in fs if f.get("activa", f.get("activo")) is not False and f.get("nombre")}


def main() -> int:
    p = sys.argv[1] if len(sys.argv) > 1 else ruta("data/discos.json")
    t = tabla(json.load(open(p, encoding="utf-8")), lectores_actuales())
    print(markdown(t))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
