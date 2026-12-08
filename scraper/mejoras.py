"""data/mejoras.yaml → docs/mejoras-backlog.md. Falla si una fase no existe o una mejora no dice su estado o cómo se midió."""
import sys
from pathlib import Path
import yaml
from .pipeline import FASES

RAIZ = Path(__file__).resolve().parent.parent
ESTADOS = ("hecha", "pendiente", "usuario", "descartada")


def cargar():
    return yaml.safe_load((RAIZ / "data/mejoras.yaml").read_text(encoding="utf-8"))["fases"]


def problemas(f):
    p, ids = [], set()
    nombres = {x[0] if isinstance(x, (tuple, list)) else x for x in FASES}
    for fase in nombres - set(f): p.append(f"fase sin límites ni mejoras: {fase}")
    for fase, v in f.items():
        if fase not in nombres: p.append(f"fase que no existe: {fase}")
        if not v.get("limites"): p.append(f"{fase}: sin límites")
        for m in v.get("mejoras", []):
            if m["id"] in ids: p.append(f"{m['id']}: repetida")
            ids.add(m["id"])
            if m.get("estado") not in ESTADOS: p.append(f"{m['id']}: estado raro")
            if m["estado"] in ("hecha", "descartada") and not m.get("medida"): p.append(f"{m['id']}: {m['estado']} sin medida")
            if m["estado"] == "pendiente" and not m.get("tarea") and not m.get("que"): p.append(f"{m['id']}: sin tarea")
    return p


def escribir():
    f = cargar()
    L = ["# Límites y mejoras por fase", "", "Escrito por `python -m scraper.mejoras` desde `data/mejoras.yaml`. Se aplican una a una; «hecha» exige medida.", ""]
    tot = [m for v in f.values() for m in v.get("mejoras", [])]
    L += [f"**{len(tot)} mejoras** · hechas {sum(m['estado']=='hecha' for m in tot)} · pendientes {sum(m['estado']=='pendiente' for m in tot)} · del usuario {sum(m['estado']=='usuario' for m in tot)} · descartadas {sum(m['estado']=='descartada' for m in tot)}", ""]
    for fase, v in f.items():
        L += [f"## {fase}", "", "**Límites conocidos**", ""] + [f"- {x}" for x in v["limites"]] + ["", "**Mejoras**", ""]
        L += [f"- `{m['id']}` [{m['estado']}] {m['que']}" + (f" — {m['medida']}" if m.get("medida") else "") + (f" (tarea {m['tarea']})" if m.get("tarea") else "") for m in v.get("mejoras", [])] or ["- (ninguna medida todavía)"]
        L.append("")
    (RAIZ / "docs/mejoras-backlog.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    pr = problemas(cargar())
    escribir()
    print(pr or "sin problemas")
    sys.exit(1 if pr else 0)
