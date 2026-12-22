"""Tareas detalladas (data/tareas.yaml) → docs/tareas.md. Falla si una tarea no dice cómo se comprueba o apunta a un paso que no existe."""
import subprocess
import sys
from pathlib import Path
import yaml

RAIZ = Path(__file__).resolve().parent.parent


BLOQUES_AHORA = 6          # los bloques 1 a 6 de data/tareas.yaml son los que se hacen ahora; los demás esperan


def cargar():
    t = yaml.safe_load((RAIZ / "data/tareas.yaml").read_text(encoding="utf-8"))["tareas"]
    pasos = {p["id"] for p in yaml.safe_load((RAIZ / "data/plan_cierre.yaml").read_text(encoding="utf-8"))["pasos"]}
    return t, pasos


def sin_prueba_tolerada():
    """Ids de tareas ya hechas que no tienen `prueba:` (lista explícita en data/tareas_sin_prueba.yaml; no debe crecer)."""
    f = RAIZ / "data/tareas_sin_prueba.yaml"
    return set(yaml.safe_load(f.read_text(encoding="utf-8")).get("ids") or []) if f.exists() else set()


def prueba_de(x):
    """`prueba:` de una tarea: nodo de pytest (`tests/test_x.py` o `tests/test_x.py::test_y`) o lista de ellos."""
    pr = x.get("prueba")
    return [pr] if isinstance(pr, str) else list(pr or [])


def sin_evidencia(tareas):
    """Tareas hechas sin `prueba:` (N9.318). La auditoría las lista; la comprobación solo falla con las que no están en la lista tolerada."""
    return [x["id"] for x in tareas if x.get("estado") == "hecha" and not prueba_de(x)]


def auditar(tareas, ejecutar=False):
    """Devuelve (sin_prueba, rotas, fallan): hechas sin prueba, pruebas cuyo fichero no existe y (solo con `ejecutar`) pruebas que no pasan."""
    sin, rotas, fallan = sin_evidencia(tareas), [], []
    for x in tareas:
        for n in prueba_de(x):
            if not (RAIZ / n.split("::", 1)[0]).exists():
                rotas.append(f"{x['id']}: {n}")
            elif ejecutar and x.get("estado") == "hecha":
                if subprocess.run([sys.executable, "-m", "pytest", "-q", n], cwd=str(RAIZ), capture_output=True).returncode:
                    fallan.append(f"{x['id']}: {n}")
    return sin, rotas, fallan


def problemas(tareas, pasos):
    p, ids = [], set()
    tolerada = sin_prueba_tolerada()
    for i in sin_evidencia(tareas):
        if i not in tolerada: p.append(f"{i}: hecha sin `prueba:` (una tarea hecha exige una prueba que pase)")
    p += [f"prueba que no existe: {r}" for r in auditar(tareas)[1]]
    for x in tareas:
        if x["id"] in ids: p.append(f"{x['id']}: repetida")
        ids.add(x["id"])
        if not x.get("valida"): p.append(f"{x['id']}: sin forma de comprobarla")
        if not x.get("cambios"): p.append(f"{x['id']}: sin ficheros/cambios")
        if x["paso"] not in pasos | {"N7"}: p.append(f"{x['id']}: paso {x['paso']} no existe")
        if x.get("estado") not in ("pendiente", "en_curso", "hecha"): p.append(f"{x['id']}: estado raro")
        if x.get("estado") != "hecha" and not isinstance(x.get("orden"), int): p.append(f"{x['id']}: sin número de orden")
    ord_de = {x["id"]: x.get("orden") for x in tareas if x.get("estado") != "hecha"}
    for x in tareas:
        if x.get("estado") == "hecha": continue
        for d in x.get("depende", []):
            if d not in ids: p.append(f"{x['id']}: depende de {d}, que no existe")
            elif d in ord_de and isinstance(ord_de[d], int) and isinstance(x.get("orden"), int) and ord_de[d] > x["orden"]:
                p.append(f"{x['id']}: depende de {d} pero está antes en el orden")
        if not x.get("bloque"): p.append(f"{x['id']}: abierta sin `bloque`")
        if x.get("cubierta_por") and x["cubierta_por"] not in ids: p.append(f"{x['id']}: cubierta por {x['cubierta_por']}, que no existe")
        if x.get("pasos") is not None and not isinstance(x["pasos"], list): p.append(f"{x['id']}: pasos debe ser una lista")
    ordenes = [x["orden"] for x in tareas if x.get("estado") != "hecha" and isinstance(x.get("orden"), int)]
    if len(ordenes) != len(set(ordenes)): p.append("hay números de orden repetidos")
    if sorted(ordenes) != list(range(1, len(ordenes) + 1)): p.append("los números de orden deben ser 1..n sin huecos")
    return p


def listas(t):
    """Tareas abiertas sin bloqueo cuyas dependencias están hechas, por orden."""
    hechas = {x["id"] for x in t if x["estado"] == "hecha"}
    ab = sorted((y for y in t if y["estado"] != "hecha"), key=lambda y: y["orden"])
    return [x for x in ab if all(d in hechas for d in x.get("depende", [])) and not x.get("bloqueo")], ab


def siguiente():
    t, _ = cargar()
    ok, _ab = listas(t)
    for x in ok[:3]:
        print(f"{x['id']} [{x['estado']}] {'(bloque ' + x['bloque'] + ') ' if x.get('bloque') else ''}{x['que']}")
        for i, s in enumerate(x.get("pasos", []), 1): print(f"   {i}. {s}")
    if not ok: print("Nada listo: todo lo abierto espera algo (mira «Bloqueo» en docs/tareas.md).")


def escribir():
    t, pasos = cargar()
    L = ["# Tareas detalladas", "", "Escrito solo por `python -m scraper.tareas` desde `data/tareas.yaml`. Una tarea está hecha cuando **su comprobación pasa**.", "",
         f"**{len(t)} tareas** · pendientes {sum(x['estado']=='pendiente' for x in t)} · en curso {sum(x['estado']=='en_curso' for x in t)} · hechas {sum(x['estado']=='hecha' for x in t)}", ""]
    # N9.487: lo que se hace ahora, en bloques y en orden; lo demás espera detrás
    ab, bloques = sorted((x for x in t if x['estado'] != 'hecha'), key=lambda x: x['orden']), {}
    for x in ab:
        if x.get("bloque"): bloques.setdefault(x["bloque"], []).append(x)
    ahora = {b: xs for b, xs in sorted(bloques.items(), key=lambda p: int(p[0].split(".")[0])) if int(b.split(".")[0]) <= BLOQUES_AHORA}
    L += [f"## Ahora: {sum(map(len, ahora.values()))} tareas en {len(ahora)} bloques", "", "Se hacen en este orden. Detrás esperan: "
          + " · ".join(f"{b} ({len(xs)})" for b, xs in sorted(bloques.items(), key=lambda p: int(p[0].split(".")[0])) if b not in ahora) + ".", ""]
    for b, xs in ahora.items(): L += [f"**{b}**", ""] + [f"- {x['id']} ({x['estado']}): {x['que']}" for x in xs] + [""]
    L += ["", "## Orden de trabajo (lo que falta, en el orden en que se hace)", "", "| Nº | Tarea | Qué | Estado | Depende de | Listo | Bloqueo / espera | Para cerrar |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {x['orden']} | {x['id']} | {x['que']} | {x['estado']} | {', '.join(x.get('depende', [])) or '—'} | {'**sí**' if x in listas(t)[0] else 'no'} | {x.get('bloqueo', '')} | {'**sí**' if x.get('cierre') else 'después'} |" for x in sorted((y for y in t if y['estado'] != 'hecha'), key=lambda y: y['orden'])]
    L += ["", "## Pasos de bajo nivel de lo abierto", ""]
    for x in sorted((y for y in t if y['estado'] != 'hecha' and y.get('pasos')), key=lambda y: y['orden']):
        L += [f"**{x['id']}** — {x['que']}", ""] + [f"{i}. {s}" for i, s in enumerate(x['pasos'], 1)] + [""]
    L += ["", "# Todas las tareas, por grupo", ""]
    grupo = None
    for x in t:
        g = x["id"].split(".")[0]
        if g != grupo:
            grupo = g; L += ["", f"## {g}", "", "| Tarea | Qué | Dónde | Cómo se comprueba solo | Estado |", "|---|---|---|---|---|"]
        L.append(f"| {x['id']} | {x['que']} | {', '.join(x['cambios'])} | {x['valida']} | {x['estado']} |")
    (RAIZ / "docs/tareas.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return len(t)


def mostrar_auditoria(ejecutar=False):
    t, _ = cargar()
    sin, rotas, fallan = auditar(t, ejecutar)
    tol = sin_prueba_tolerada()
    print(f"Hechas: {sum(x['estado'] == 'hecha' for x in t)} · sin prueba: {len(sin)} (toleradas {len(tol & set(sin))}, nuevas {len(set(sin) - tol)})")
    for i in sin: print("  sin prueba:", i, "" if i in tol else "← NUEVA")
    for r in rotas: print("  prueba inexistente:", r)
    for r in fallan: print("  prueba que falla:", r)
    return 1 if (set(sin) - tol) or rotas or fallan else 0


if __name__ == "__main__":
    if "--auditar" in sys.argv:
        sys.exit(mostrar_auditoria("--ejecutar" in sys.argv))
    if "--siguiente" in sys.argv:
        siguiente(); sys.exit(0)
    t, pasos = cargar()
    pr = problemas(t, pasos)
    print(escribir(), "tareas", pr or "sin problemas")
    sys.exit(1 if pr else 0)
