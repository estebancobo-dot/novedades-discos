"""Tareas detalladas (data/tareas.yaml) → docs/tareas.md. Falla si una tarea no dice cómo se comprueba o apunta a un paso que no existe."""
import sys
from pathlib import Path
import yaml

RAIZ = Path(__file__).resolve().parent.parent


def cargar():
    t = yaml.safe_load((RAIZ / "data/tareas.yaml").read_text(encoding="utf-8"))["tareas"]
    pasos = {p["id"] for p in yaml.safe_load((RAIZ / "data/plan_cierre.yaml").read_text(encoding="utf-8"))["pasos"]}
    return t, pasos


def problemas(tareas, pasos):
    p, ids = [], set()
    for x in tareas:
        if x["id"] in ids: p.append(f"{x['id']}: repetida")
        ids.add(x["id"])
        if not x.get("valida"): p.append(f"{x['id']}: sin forma de comprobarla")
        if not x.get("cambios"): p.append(f"{x['id']}: sin ficheros/cambios")
        if x["paso"] not in pasos | {"N7"}: p.append(f"{x['id']}: paso {x['paso']} no existe")
        if x.get("estado") not in ("pendiente", "en_curso", "hecha"): p.append(f"{x['id']}: estado raro")
    return p


def escribir():
    t, pasos = cargar()
    L = ["# Tareas detalladas", "", "Escrito solo por `python -m scraper.tareas` desde `data/tareas.yaml`. Una tarea está hecha cuando **su comprobación pasa**.", "",
         f"**{len(t)} tareas** · pendientes {sum(x['estado']=='pendiente' for x in t)} · en curso {sum(x['estado']=='en_curso' for x in t)} · hechas {sum(x['estado']=='hecha' for x in t)}", ""]
    grupo = None
    for x in t:
        g = x["id"].split(".")[0]
        if g != grupo:
            grupo = g; L += ["", f"## {g}", "", "| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |", "|---|---|---|---|---|"]
        L.append(f"| {x['id']} | {x['que']} | {', '.join(x['cambios'])} | {x['valida']} | {x['estado']} |")
    (RAIZ / "docs/tareas.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return len(t)


if __name__ == "__main__":
    t, pasos = cargar()
    pr = problemas(t, pasos)
    print(escribir(), "tareas", pr or "sin problemas")
    sys.exit(1 if pr else 0)
