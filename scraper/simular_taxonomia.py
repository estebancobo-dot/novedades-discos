"""Simula una taxonomía propuesta con los discos reales:  python -m scraper.simular_taxonomia

Lee data/taxonomia_propuesta.yaml (familias → grupos → subgéneros con los ids actuales que absorbe en «antes» y
etiquetas de las fuentes en «etiquetas») y data/discos.json, y escribe docs/taxonomia-propuesta.md: cuántos discos
caerían en cada familia y subgénero, cuántos subgéneros quedan con menos de `principios.min_discos_anio` discos,
qué familia pasa de `principios.max_pct_familia` y cuántos discos se quedan sin subgénero, comparado con la
taxonomía actual. Es una estimación: los números de verdad salen al clasificar con la lista nueva (scraper.clasificar),
pero los subgéneros actuales se trasladan uno a uno, así que la diferencia es pequeña."""
from __future__ import annotations

import json
import os
import sys
from collections import Counter

import yaml

from .config import ruta
from .util import normalizar

RUTA_PROPUESTA = "data/taxonomia_propuesta.yaml"
RUTA_INFORME = "docs/taxonomia-propuesta.md"


def _subgeneros_actuales(tax: dict) -> dict:
    """id → familia, de data/taxonomia.yaml."""
    res = {}
    for fk, f in tax["familias"].items():
        grupos = f["grupos"]
        for g in (grupos.values() if isinstance(grupos, dict) else grupos):
            for s in g:
                res.setdefault(s, fk)
    return res


def genericas(prop: dict) -> dict:
    """Etiqueta general normalizada («country», «metal»…) → familia: da la familia aunque no haya subgénero."""
    return {normalizar(e): fk for fk, f in prop["familias"].items() for e in f.get("genericas") or []}


def indice_propuesta(prop: dict) -> tuple[dict, dict, dict]:
    """(antes → subgénero nuevo, etiqueta normalizada → subgénero nuevo, subgénero nuevo → familia)."""
    antes, etiquetas, familia = {}, {}, {}
    for fk, f in prop["familias"].items():
        for g in f["grupos"].values():
            for s, info in g.items():
                familia[s] = fk
                for a in info.get("antes") or []:
                    antes[a] = s
                for e in info.get("etiquetas") or []:
                    etiquetas[normalizar(e)] = s
    return antes, etiquetas, familia


def _etiquetas(d: dict) -> set[str]:
    res = set()
    for e in d.get("etiquetas_originales") or []:
        if isinstance(e, dict):
            e = e.get("e") or e.get("etiqueta") or ""
        n = normalizar(str(e)).strip()
        if n:
            res.add(n)
    return res


# familia nueva de un disco sin subgénero, según su familia actual (y si la fuente lo llama metal o country)
def _familia_sin_subgenero(d: dict, etiquetas: set[str]) -> str | None:
    fams = d.get("familias") or []
    if not fams:
        return None
    f = fams[0]
    if f == "rockmetal":
        return "metal" if any("metal" in e for e in etiquetas) else "rock"
    if f == "country":
        return "folk" if "folk" in etiquetas and "country" not in etiquetas else "country"
    return {"hardrock": "hardrock", "punkgarage": "punk", "indiepop": "indie", "blues": "blues", "synthdark": "synth",
            "cantautores": "folk"}.get(f, f)


def asignar(discos: list[dict], prop: dict, max_sub: int = 4) -> list[dict]:
    """Para cada disco, sus subgéneros y familias con la propuesta."""
    antes, por_etiqueta, familia = indice_propuesta(prop)
    gen = genericas(prop)
    res = []
    for d in discos:
        tags = _etiquetas(d)
        subs = []
        for s in (d.get("subgeneros") or []) + (d.get("subgeneros_frontera") or []):
            n = antes.get(s)
            if n and n not in subs:
                subs.append(n)
        for e in sorted(tags):
            n = por_etiqueta.get(e)
            if n and n not in subs and len(subs) < max_sub:
                subs.append(n)
        fams = sorted({familia[s] for s in subs} | {gen[e] for e in tags if e in gen})
        if not fams:
            f = _familia_sin_subgenero(d, tags)
            fams = [f] if f else []
        res.append({"id": d["id"], "subgeneros": subs[:max_sub], "familias": fams})
    return res


def metricas(asignados: list[dict], sub_familia: dict, min_discos: int, max_pct: float) -> dict:
    n = len(asignados) or 1
    fam = Counter(f for x in asignados for f in x["familias"])
    sub = Counter(s for x in asignados for s in x["subgeneros"])
    pocos = sorted(s for s in sub_familia if sub[s] < min_discos)
    return {"discos": len(asignados), "familias": fam, "subgeneros": sub, "n_subgeneros": len(sub_familia),
            "pocos": pocos, "grandes": sorted(f for f, v in fam.items() if 100 * v / n > max_pct),
            "sin_subgenero": sum(1 for x in asignados if not x["subgeneros"])}


def _pct(a, b):
    return f"{100 * a / b:.0f} %" if b else "—"


def informe(prop: dict, tax: dict, discos: list[dict]) -> str:
    pr = prop.get("principios") or {}
    min_d, max_p = int(pr.get("min_discos_anio", 10)), float(pr.get("max_pct_familia", 30))
    actuales = _subgeneros_actuales(tax)
    m_act = metricas([{"subgeneros": d.get("subgeneros") or [], "familias": d.get("familias") or []} for d in discos],
                     actuales, min_d, max_p)
    asignados = asignar(discos, prop)
    _, _, familia = indice_propuesta(prop)
    m_new = metricas(asignados, familia, min_d, max_p)
    n = len(discos)
    L = ["# Propuesta de géneros pensada para discos (estimación con los discos reales)", "",
         f"Generado por `python -m scraper.simular_taxonomia` con `{RUTA_PROPUESTA}` y los {n} discos de `data/discos.json`.",
         "La lista en uso sigue siendo `data/taxonomia.yaml`: esta es una **propuesta** para que la decida el usuario.", "",
         "## Comparación", "",
         "| | Actual | Propuesta |", "|---|---|---|",
         f"| Familias | {len(tax['familias'])} | {len(prop['familias'])} |",
         f"| Subgéneros | {m_act['n_subgeneros']} | {m_new['n_subgeneros']} |",
         f"| Subgéneros con menos de {min_d} discos | {len(m_act['pocos'])} | {len(m_new['pocos'])} |",
         f"| Familia más grande | {_mayor(m_act, n, tax)} | {_mayor(m_new, n, prop)} |",
         f"| Familias con más del {max_p:.0f} % de los discos | {', '.join(m_act['grandes']) or 'ninguna'} | {', '.join(m_new['grandes']) or 'ninguna'} |",
         f"| Discos sin subgénero | {m_act['sin_subgenero']} ({_pct(m_act['sin_subgenero'], n)}) | {m_new['sin_subgenero']} ({_pct(m_new['sin_subgenero'], n)}) |",
         "", "## La propuesta, con los discos que tendría cada parte", ""]
    for fk, f in prop["familias"].items():
        L.append(f"### {f['nombre']} — {m_new['familias'][fk]} discos ({_pct(m_new['familias'][fk], n)})")
        L.append("")
        for gn, g in f["grupos"].items():
            partes = []
            for s, info in sorted(g.items(), key=lambda kv: -m_new["subgeneros"][kv[0]]):
                aviso = " ⚠" if m_new["subgeneros"][s] < min_d else ""
                partes.append(f"**{info['nombre']}** {m_new['subgeneros'][s]}{aviso}")
            L.append(f"- *{gn}*: " + " · ".join(partes))
        L.append("")
    L += ["## De dónde viene cada subgénero nuevo", "",
          "Cada subgénero actual pasa a uno nuevo (ninguno se pierde: su nombre queda como forma de reconocerlo).", "",
          "| Nuevo | Junta los actuales | Y las etiquetas de las fuentes |", "|---|---|---|"]
    for f in prop["familias"].values():
        for g in f["grupos"].values():
            for s, info in g.items():
                L.append(f"| {info['nombre']} | {', '.join(info.get('antes') or []) or '—'} | {', '.join(info.get('etiquetas') or []) or '—'} |")
    fuera = pr.get("fuera_de_foco") or []
    if fuera:
        L += ["", f"Fuera de foco (estilos de Discogs sin discos nuevos en inglés en 2026): {', '.join(fuera)}."]
    L += ["", f"⚠ = menos de {min_d} discos en 2026: se puede juntar con otro o dejar si se espera que crezca.", ""]
    return "\n".join(L)


def _mayor(m: dict, n: int, tax: dict) -> str:
    if not m["familias"]:
        return "—"
    f, v = m["familias"].most_common(1)[0]
    return f"{tax['familias'].get(f, {}).get('nombre', f)} ({_pct(v, n)})"


def main(argv: list[str] | None = None) -> int:
    with open(ruta(RUTA_PROPUESTA), encoding="utf-8") as fp:
        prop = yaml.safe_load(fp)
    with open(ruta("data/taxonomia.yaml"), encoding="utf-8") as ft:
        tax = yaml.safe_load(ft)
    with open(ruta("data/discos.json"), encoding="utf-8") as fd:
        discos = json.load(fd)
    discos = discos["discos"] if isinstance(discos, dict) else discos
    discos = [d for d in discos if d.get("familias")]
    texto = informe(prop, tax, discos)
    with open(ruta(RUTA_INFORME), "w", encoding="utf-8") as f:
        f.write(texto)
    print(f"{RUTA_INFORME}: escrito ({len(discos)} discos)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
