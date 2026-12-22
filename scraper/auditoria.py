"""Auditoría de mensajes: para cada petición del usuario, qué requisitos la cubren y con qué evidencia real.

Escribe docs/auditoria-mensajes.md y data/auditoria_mensajes.json. No inventa nada: cruza data/peticiones.yaml,
data/requisitos.yaml, data/validacion.json (comprobaciones de datos) y data/validacion_web.json (prueba en navegador).

Niveles de evidencia de cada petición (el peor de sus requisitos manda):
  navegador  · todos sus requisitos de web tienen su prueba en navegador y esa prueba se ejecutó y pasó
  datos      · se comprueba con los datos (no se mira la web)
  sin_prueba · algún requisito no tiene ninguna comprobación, o su prueba no se ejecutó
  fallo      · alguna comprobación falla o avisa
"""
import json
import sys
from pathlib import Path

import yaml

from .informe import escribir_atomico

RAIZ = Path(__file__).resolve().parent.parent


def _ruta(clave: str, defecto: str) -> Path:
    """Ruta de config.yaml → rutas (D.6.1), bajo RAIZ."""
    try:
        from .config import cargar_config
        rel = (cargar_config().get("rutas") or {}).get(clave) or defecto
    except Exception:
        rel = defecto
    return RAIZ / rel


def _json_o_vacio(p: Path) -> dict:
    """Los datos de validación viven en la rama `datos`: en `main` pueden faltar y no es un error."""
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def cargar():
    peticiones = yaml.safe_load(_ruta("peticiones", "data/peticiones.yaml").read_text(encoding="utf-8"))
    reqs = {r["id"]: r for r in yaml.safe_load(_ruta("requisitos", "data/requisitos.yaml").read_text(encoding="utf-8"))["requisitos"]}
    val = _json_o_vacio(_ruta("validacion", "data/validacion.json"))
    val.setdefault("comprobaciones", {})
    pw = _ruta("validacion_web", "data/validacion_web.json")
    web = _json_o_vacio(pw) if pw.exists() else None          # None = la rama datos no está superpuesta
    return peticiones, reqs, val, web


def _definidas():
    from . import validar
    return validar.COMPROBACIONES


def evidencia_requisito(r, val, web):
    """Devuelve (nivel, [detalles]) de un requisito."""
    comp = r.get("comprobaciones") or []
    if not comp:
        if r.get("tarea"):
            return "pendiente", [f"lo hace la tarea {r['tarea']}"]
        return "sin_prueba", ["sin ninguna comprobación"]
    nivel, det = "datos", []
    hay_nav = False
    for c in comp:
        if c.startswith("web:"):
            k = c[4:]
            if web is None:
                det.append(f"{c}: aún no hay validacion_web.json (vive en la rama datos)")
            elif k not in web:
                nivel = "sin_prueba"; det.append(f"{c}: la prueba en navegador NO se ejecutó")
            elif web[k] is not True and not (isinstance(web[k], dict) and web[k].get("ok")):
                nivel = "fallo"; det.append(f"{c}: falla")
            else:
                hay_nav = True; det.append(f"{c}: pasa en el navegador")
        elif c.startswith("prueba:"):
            from .tareas import prueba_existe
            if prueba_existe(c[7:]):
                det.append(f"{c}: la ejecutan las Pruebas en cada subida")
            else:
                nivel = "fallo"; det.append(f"{c}: esa prueba no existe")
        else:
            e = (val["comprobaciones"].get(c) or {}).get("estado")
            if e is None and c in _definidas():
                det.append(f"{c}: comprobación nueva; saldrá en la próxima validación")
            elif e is None:
                nivel = "sin_prueba"; det.append(f"{c}: no existe en la última validación")
            elif e != "ok":
                nivel = "fallo"; det.append(f"{c}: {e}")
            else:
                det.append(f"{c}: ok (datos)")
    if nivel == "datos" and hay_nav:
        nivel = "navegador"
    return nivel, det


ORDEN = {"fallo": 0, "pendiente": 0.5, "sin_prueba": 1, "datos": 2, "navegador": 3}
ETIQ = {"general": "⚪ sin comprobar: solo cita un requisito general", "pendiente": "⏳ pendiente de una tarea", "fallo": "🔴 falla", "sin_prueba": "🟠 sin prueba", "datos": "🟡 solo datos", "navegador": "🟢 navegador"}


def auditar():
    pet, reqs, val, web = cargar()
    from . import tareas
    generales, acaba, filas = {r["id"] for r in reqs.values() if r.get("general")}, tareas.como_acaba(tareas.cargar()), []
    for p in pet["peticiones"]:
        niveles, det = [], []
        for rid in p.get("requisitos") or []:
            r = reqs.get(rid)
            if not r:
                niveles.append("sin_prueba"); det.append(f"{rid}: no existe"); continue
            n, d = evidencia_requisito(r, val, web)
            det += [f"{rid} · {x}" for x in d]
            if rid not in generales:                 # un requisito general mira cómo se trabaja, no lo pedido (la misma regla que tareas.estado_peticion)
                niveles.append(n)
        if p.get("rechazada"):
            nivel = "rechazada"
        else:
            nivel = min(niveles, key=lambda n: ORDEN[n]) if niveles else "datos" if p.get("requisitos") else "sin_prueba"
            estado, faltan = tareas.estado_peticion(p, set(), generales, acaba)          # N9.544: un requisito general no comprueba lo pedido
            if nivel in ("datos", "navegador") and estado != "cumplida":
                nivel = "general" if estado == "sin_comprobar" else "pendiente"
                det.append("solo cita un requisito general y ninguna tarea hecha" if nivel == "general" else f"faltan {', '.join(faltan)}")
        filas.append({"id": p["id"], "mensaje": p["mensaje"], "tambien": p.get("tambien", []), "pide": p["pide"],
                      "requisitos": p.get("requisitos") or [], "nivel": nivel, "detalle": det})
    return filas, pet


def escribir(filas, pet):
    cuenta = {}
    for f in filas:
        cuenta[f["nivel"]] = cuenta.get(f["nivel"], 0) + 1
    L = ["# Auditoría de mensajes", "",
         "Escrita sola por `python -m scraper.auditoria`. Cruza cada petición de `data/peticiones.yaml` con sus requisitos y con "
         "la evidencia real de la última validación (comprobaciones de datos y prueba en navegador). "
         "**Verde = alguna prueba en navegador la comprueba; amarillo = solo se comprueba con datos (no se mira la web); "
         "naranja = falta la prueba; rojo = falla.**", "",
         f"**{cuenta.get('navegador', 0) + cuenta.get('datos', 0)} de {len(filas)} cumplidas**: la misma cifra que `docs/validacion.md` (N9.103-7.10); aquí se ve con qué se comprueba cada una.", "",
         "| Evidencia | Peticiones |", "|---|---:|"]
    for k in ("navegador", "datos", "general", "sin_prueba", "pendiente", "fallo", "rechazada"):
        L.append(f"| {ETIQ.get(k, '⛔ rechazada por una regla tuya')} | {cuenta.get(k, 0)} |")
    L += ["", "## Peticiones por revisar (naranja y rojo)", ""]
    malas = [f for f in filas if f["nivel"] in ("sin_prueba", "fallo")]
    if not malas:
        L.append("Ninguna.")
    for f in malas:
        L.append(f"- **{f['id']}** (mensaje {f['mensaje']}): {f['pide']}")
        for d in f["detalle"]:
            if "pasa" not in d and "(datos)" not in d:
                L.append(f"  - {d}")
    L += ["", "## Todas las peticiones", "", "| Petición | Msj | Qué pediste | Evidencia | Requisitos |", "|---|---:|---|---|---|"]
    for f in filas:
        m = f"{f['mensaje']}" + (f" (+{','.join(map(str, f['tambien']))})" if f["tambien"] else "")
        L.append(f"| {f['id']} | {m} | {f['pide'][:110].replace('|', '/')} | {ETIQ.get(f['nivel'], '⛔')} | {', '.join(f['requisitos'])} |")
    sin = pet.get("mensajes_sin_peticion") or []
    L += ["", f"## Mensajes que no piden nada ({len(sin)})", "", ", ".join(map(str, sin)), ""]
    escribir_atomico(str(RAIZ / "docs/auditoria-mensajes.md"), "\n".join(L))
    escribir_atomico(str(RAIZ / "data/auditoria_mensajes.json"),
                     json.dumps({"cuenta": cuenta, "peticiones": filas}, ensure_ascii=False, indent=1))
    return cuenta


if __name__ == "__main__":
    f, p = auditar()
    print(escribir(f, p))
    sys.exit(0)
