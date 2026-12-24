"""Lista única de trabajo: data/tareas.yaml (lo que falta, por orden) y data/tareas_cerradas.yaml (hecho, unido o descartado) → docs/tareas.md.

`python -m scraper.tareas` comprueba y escribe el documento; `--siguiente` enseña qué toca y qué leer; `--auditar [--ejecutar]` mira las pruebas de lo hecho."""
import subprocess
import re
import sys
from pathlib import Path

import yaml

from .ficheros import escribir as escribir_fichero

RAIZ = Path(__file__).resolve().parent.parent
ABIERTAS, CERRADAS = "data/tareas.yaml", "data/tareas_cerradas.yaml"
ESTADOS_ABIERTOS, ESTADOS_CERRADOS = ("pendiente", "en_curso"), ("hecha", "unida", "descartada")


def _leer(ruta):
    return yaml.load((RAIZ / ruta).read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))


def cargar():
    """Todas las tareas: primero las abiertas, después las cerradas."""
    return _leer(ABIERTAS)["tareas"] + _leer(CERRADAS)["tareas"]


def abiertas(t):
    return sorted((x for x in t if x["estado"] in ESTADOS_ABIERTOS), key=lambda x: x["orden"])


def prueba_de(x):
    """`prueba:` de una tarea: nodo de pytest o fichero de prueba, o lista de ellos."""
    pr = x.get("prueba")
    return [pr] if isinstance(pr, str) else list(pr or [])


def sin_prueba(tareas):
    """Hechas sin `prueba:`. Las antiguas llevan `sin_prueba` (dónde se ve o por qué) y su número no puede crecer (N9.546)."""
    return [x["id"] for x in tareas if x["estado"] == "hecha" and not prueba_de(x)]


def prueba_existe(nodo):
    """`tests/fichero.py::funcion` o solo el fichero."""
    return not pruebas_rotas([{"id": "", "prueba": nodo}])


def pruebas_rotas(tareas):
    """Pruebas citadas que ya no existen: ni el fichero ni el caso. En Python el caso es la función; en las del navegador y en requisitos.yaml, un texto suyo."""
    rotas, textos = [], {}
    for x in tareas:
        for n in prueba_de(x):
            f, _, caso = n.partition("::")
            if f not in textos:
                textos[f] = (RAIZ / f).read_text(encoding="utf-8") if (RAIZ / f).exists() else None
            busca = f"def {caso.split('[')[0]}(" if f.endswith(".py") else caso
            if textos[f] is None or (caso and not re.search(re.escape(busca) + (r"\b" if busca[-1:].isalnum() else ""), textos[f])): rotas.append(f"{x['id']}: {n}")
    return rotas


def mensajes():
    """Números de los mensajes del usuario que constan en data/peticiones.yaml."""
    p = _leer("data/peticiones.yaml")
    return {m for x in p["peticiones"] for m in [x.get("mensaje"), *(x.get("tambien") or [])] if m} | set(p["mensajes_sin_peticion"])


def cuentas(t):
    """N9.622 (mensaje 526): «hecha» no es «comprobada» ni «aceptada». Aceptada, solo con el número del mensaje en que el usuario lo dice (`aceptada: 530`);
    `publicada` (fecha) en una tarea abierta: está en la web y espera su visto bueno. `sin_preguntar`: descartadas cuyo motivo no nombra al usuario.
    `revisada` (fecha) en una cerrada: vuelta a comprobar una a una en la fase siguiente (N9.627)."""
    hechas = [x for x in t if x["estado"] == "hecha"]
    return {"hechas": len(hechas), "con_prueba": sum(bool(prueba_de(x)) for x in hechas), "aceptadas": sum(bool(x.get("aceptada")) for x in t),
            "cerradas": sum(x["estado"] in ESTADOS_CERRADOS for x in t), "por_revisar": sum(x["estado"] in ESTADOS_CERRADOS and not x.get("revisada") for x in t),
            "esperan": [x for x in t if x.get("publicada") and not x.get("aceptada")],
            "sin_preguntar": [x for x in t if x["estado"] == "descartada" and not re.search(r"usuario|mensaje \d", x["motivo"], re.I)]}


def problemas(tareas, max_sin_prueba=None):
    p, ids = [], [x["id"] for x in tareas]
    estado = {x["id"]: x["estado"] for x in tareas}
    p += [f"{i}: repetida" for i in sorted({i for i in ids if ids.count(i) > 1})] if len(ids) != len(set(ids)) else []
    p += [f"{x['id']}: estado raro ({x['estado']})" for x in tareas if x["estado"] not in ESTADOS_ABIERTOS + ESTADOS_CERRADOS]
    ab = [x for x in tareas if x["estado"] in ESTADOS_ABIERTOS]
    orden = {x["id"]: x.get("orden") for x in ab}
    for x in ab:
        for campo, texto in (("que", "sin decir qué"), ("valida", "sin forma de comprobarla"), ("cambios", "sin ficheros"), ("bloque", "sin bloque")):
            if not x.get(campo): p.append(f"{x['id']}: {texto}")
        for d in x.get("depende", []):
            if d not in estado: p.append(f"{x['id']}: depende de {d}, que no existe")
            elif d in orden and (orden[d] or 0) > (x.get("orden") or 0): p.append(f"{x['id']}: depende de {d} pero está antes en el orden")
    if sorted(o or 0 for o in orden.values()) != list(range(1, len(ab) + 1)): p.append("los números de orden deben ser 1..n, sin huecos ni repetidos")
    for x in tareas:
        if x["estado"] == "unida" and estado.get(x.get("une_con")) not in ESTADOS_ABIERTOS + ("hecha",): p.append(f"{x['id']}: unida a {x.get('une_con')}, que no existe o no se hace")
        if x["estado"] == "descartada" and not x.get("motivo"): p.append(f"{x['id']}: descartada sin motivo")
        if x["estado"] == "hecha" and not prueba_de(x) and not x.get("sin_prueba"): p.append(f"{x['id']}: hecha sin `prueba:`")
    if max_sin_prueba is not None and len(sin_prueba(tareas)) > max_sin_prueba: p.append(f"{len(sin_prueba(tareas))} hechas sin prueba; el máximo es {max_sin_prueba}")
    consta = mensajes() if any("aceptada" in x for x in tareas) else set()
    p += [f"{x['id']}: aceptada sin un mensaje del usuario que lo diga ({x['aceptada']})" for x in tareas if "aceptada" in x and x["aceptada"] not in consta]
    return p + [f"prueba que no existe: {r}" for r in pruebas_rotas(tareas)]


def comprobar():
    return problemas(cargar(), _leer(CERRADAS)["max_sin_prueba"])


def como_acaba(t):
    """{id: "abierta" | "hecha" | "descartada"}: una tarea unida a otra acaba como esa otra."""
    por_id = {x["id"]: x for x in t}

    def fin(i, vistas=()):
        x = por_id.get(i)
        if not x or i in vistas:
            return "descartada"
        return "abierta" if x["estado"] in ESTADOS_ABIERTOS else fin(x.get("une_con"), (*vistas, i)) if x["estado"] == "unida" else x["estado"]
    return {i: fin(i) for i in por_id}


def tareas_de(peticion):
    x = peticion.get("tarea") or []
    return x if isinstance(x, list) else [x]


def estado_peticion(peticion, req_mal, generales, acaba):
    """(estado, qué falta) de una petición del usuario (N9.544). Cumplida: sus requisitos en verde y sus tareas hechas. Si solo cita requisitos generales
    (`general: true` en data/requisitos.yaml: miran cómo se trabaja, no lo pedido) y ninguna tarea hecha, no hay nada que lo compruebe y se dice."""
    if peticion.get("rechazada"):
        return "rechazada", []
    propias = [r for r in peticion.get("requisitos") or [] if r not in generales]
    fines = {i: acaba.get(i, "descartada") for i in tareas_de(peticion)}
    faltan = [r for r in propias if r in req_mal] + [i for i, f in fines.items() if f == "abierta"]
    if faltan:
        return "pendiente", faltan
    return ("cumplida" if propias or "hecha" in fines.values() else "sin_comprobar"), []


def listas(t):
    """Abiertas que se pueden empezar ya: sin bloqueo y con lo que necesitan hecho."""
    vivas = {x["id"] for x in t if x["estado"] in ESTADOS_ABIERTOS}
    return [x for x in abiertas(t) if not x.get("bloqueo") and not vivas & set(x.get("depende", []))]


def leer_antes(x, documentos):
    """Documentos que explican lo que toca la tarea (mapa `documentos` de data/tareas.yaml)."""
    rutas = [c.split(":", 1)[-1] for c in x["cambios"]]
    return sorted({next((d for pre, d in documentos.items() if r.startswith(pre)), "docs/arquitectura.md") for r in rutas})


def siguiente(n=3):
    docs = _leer(ABIERTAS)["documentos"]
    for x in listas(cargar())[:n]:
        print(f"{x['id']} [{x['estado']}] (bloque {x['bloque']}) {x['que']}")
        for i, s in enumerate(x.get("pasos", []), 1): print(f"   {i}. {s}")
        if x.get("nota"): print("   Encontrado:", x["nota"])
        print("   Se comprueba:", x["valida"], "\n   Toca:", ", ".join(x["cambios"]), "\n   Leer antes:", ", ".join(leer_antes(x, docs)))


def escribir():
    t = cargar(); ab, listo = abiertas(t), {x["id"] for x in listas(t)}
    cuenta = {e: sum(x["estado"] == e for x in t) for e in ESTADOS_CERRADOS}
    bloques = {}
    for x in ab: bloques.setdefault(x["bloque"], []).append(x)
    L = ["# Lo que falta por hacer", "", "Lo escribe `python -m scraper.tareas` desde `data/tareas.yaml`. Se hace de arriba abajo. Una tarea se cierra cuando su comprobación pasa y se ha visto en la web publicada.", "",
         f"**{len(ab)} abiertas** en {len(bloques)} bloques. Cerradas (con su motivo, en `data/tareas_cerradas.yaml`): {cuenta['hecha']} hechas, {cuenta['unida']} unidas a otra y {cuenta['descartada']} descartadas.", ""]
    for b, xs in bloques.items():
        L += [f"## {b} ({len(xs)})", ""]
        for x in xs:
            espera = x.get("bloqueo") or ("" if x["id"] in listo else "espera a " + ", ".join(d for d in x["depende"]))
            L += [f"{x['orden']}. **{x['id']}**{' · en curso' if x['estado'] == 'en_curso' else ''}{' · ' + espera if espera else ''} — {x['que']}", f"   - Se comprueba: {x['valida']}"]
            if x.get("nota"): L.append(f"   - Encontrado: {x['nota']}")
            L += [f"   - {s}" for s in x.get("pasos", [])]
        L.append("")
    with escribir_fichero(RAIZ / "docs/tareas.md") as f:
        f.write("\n".join(L).rstrip() + "\n")
    return len(ab)


def auditar(ejecutar=False):
    t = cargar(); sin, rotas = sin_prueba(t), pruebas_rotas(t)
    print(f"Hechas: {sum(x['estado'] == 'hecha' for x in t)} · sin prueba: {len(sin)}")
    for i in sin: print("  sin prueba:", i)
    for r in rotas: print("  prueba inexistente:", r)
    fallan = 0
    if ejecutar:
        nodos = sorted({n for x in t if x["estado"] == "hecha" for n in prueba_de(x) if n.partition("::")[0].endswith(".py")})
        fallan = subprocess.run([sys.executable, "-m", "pytest", "-q", *nodos], cwd=str(RAIZ)).returncode
    return 1 if rotas or fallan else 0


if __name__ == "__main__":
    if "--auditar" in sys.argv: sys.exit(auditar("--ejecutar" in sys.argv))
    if "--siguiente" in sys.argv: siguiente(); sys.exit(0)
    pr = comprobar()
    print(escribir(), "tareas abiertas ·", pr or "sin problemas")
    sys.exit(1 if pr else 0)
