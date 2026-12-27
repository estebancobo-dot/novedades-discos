"""Procesos: secretos, pruebas, tareas, peticiones del usuario y trabajo en GitHub."""
from __future__ import annotations

import datetime as dt
import glob
import os
import re
import subprocess


from ..config import RAIZ, leer_yaml, ruta
from .comun import R, _documentado, _leer, _respuestas, _yaml, comprobacion


@comprobacion
def reglas_y_cache_al_dia(c):
    """N9.99: aviso si hay discos clasificados con una versión de reglas (`version_reglas`) distinta de la actual, y si la última
    carga bajó de la red la misma página más de una vez en una fase (`repetidas`, tope `repetidas_max_pct`). Hasta el 27-dic miraba qué parte salía de la caché, y no
    decía nada: 9 de cada 10 peticiones son a servicios que hay que preguntar siempre y lo ya leído ni se pide."""
    from ..clasificar import version_reglas
    actual = version_reglas(c.tax_datos, c.mapeo, c.config.get("reglas"))
    con = [d for d in c.discos if d.get("version_reglas")]
    viejos = [d for d in con if d["version_reglas"] != actual]
    avisos, ej = [], []
    if viejos:
        avisos.append(f"{len(viejos)} de {len(con)} discos con reglas de otra versión (la actual es {actual[:8]})")
        ej += [f"{d.get('artista')} – {d.get('titulo')}: {str(d['version_reglas'])[:8]}" for d in viejos[:5]]
    maximo = float((c.umb.get("reglas_y_cache_al_dia") or {}).get("repetidas_max_pct", 2))
    cont = (_leer(c.rutas.get("estado_pipeline", "data/estado_pipeline.json"), None) or {}).get("contadores") or {}
    red, dobles = (sum(v.get(k, 0) for v in cont.values()) for k in ("red", "repetidas"))
    pct = round(dobles / red * 100, 1) if red >= 50 else None
    if pct is not None and pct > maximo:
        avisos.append(f"{dobles} páginas se bajaron más de una vez ({pct} % de las peticiones; tope {maximo:g} %)")
        ej += [f"{h}: {v['repetidas']} de {v['red']}" for h, v in sorted(cont.items(), key=lambda x: -x[1].get("repetidas", 0))[:5] if v.get("repetidas")]
    if not con and pct is None:
        return R("sin_datos", None, "ningún disco con version_reglas ni peticiones contadas todavía")
    return R("aviso" if avisos else "ok", {"discos_viejos": len(viejos), "repetidas_pct": pct},
             "; ".join(avisos) or f"reglas al día ({actual[:8]})" + (f", páginas bajadas dos veces: {pct} %" if pct is not None else ""), ej)


@comprobacion
def apagados_revisados(c):
    """N9.660: lo que se apagó por un fallo está en data/apagado.yaml con su respuesta, su causa y la fecha de volver a decidir; si pasa, rojo."""
    lista, hoy = _yaml("data/apagado.yaml")["apagado"], dt.date.today()
    dichas = {a.get("fuente") for a in lista}
    faltan = [f["id"] for f in _yaml("data/fuentes.yaml")["fuentes"] if not f.get("activa", True) and f["id"] not in dichas]
    cojas = [a.get("fuente") or a.get("id") or "?" for a in lista if not (a.get("respuesta") and a.get("causa") and a.get("fecha") and a.get("revisar"))]
    pasadas = [f"{a.get('fuente') or a['id']} (tocaba el {a['revisar']}): {a['respuesta']}" for a in lista if a.get("revisar") and a["revisar"] < hoy]
    mal = [f"{x}: apagada sin apuntar por qué" for x in faltan] + [f"{x}: faltan datos" for x in cojas] + pasadas
    return R("fallo" if mal else "ok", len(mal), f"{len(lista)} cosas apagadas, {len(mal)} sin apuntar o sin revisar a tiempo", mal[:10])


@comprobacion
def cache_fuera_de_git(c):
    """N9.84/A1: las cachés de páginas y lecturas (127.000 ficheros) no están en git: viajan en la caché de Actions como un solo fichero."""
    from ..pipeline import rutas_fuera_de_git
    fuera = rutas_fuera_de_git(c.config)
    obligadas = {"data/cache/http", "data/cache/lecturas"}
    if not obligadas <= set(fuera):
        return R("fallo", fuera, "persistencia.fuera_de_git debe incluir cache_http y cache_lecturas")
    try:
        r = subprocess.run(["git", "ls-files", "--", *fuera], cwd=RAIZ, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return R("sin_datos", None, "git no disponible")
    if r.returncode != 0:
        return R("sin_datos", None, "no es un repositorio git")
    n = len([x for x in r.stdout.split("\n") if x])
    return R("ok" if n == 0 else "fallo", n, "ficheros de caché versionados en git (deben ser 0; el siguiente guardado de la carga los saca con `git rm --cached`)", r.stdout.split("\n")[:3] if n else [])


@comprobacion
def ejecucion_sin_parar(c):
    """N9.84/A4: una carga parada por tiempo (estado `parcial`) o fallida se ve en la validación y no se deja caducar sin continuar."""
    e = _leer(c.rutas.get("estado_pipeline", "data/estado_pipeline.json"), None)
    if not e:
        return R("sin_datos", None, "todavía no hay ninguna ejecución registrada")
    malas = [f"{k}: {v.get('estado')}" for k, v in (e.get("fases") or {}).items() if v.get("estado") in ("fallida", "parcial", "en_curso")]
    if e.get("terminada") and malas:           # terminar no es salir bien: una fase fallida o parcial en una carga «terminada» se ve
        return R("aviso", "terminada con fases sin cerrar", "la última ejecución terminó pero con fases fallidas, parciales o abiertas", malas)
    if e.get("terminada"):
        return R("ok", "terminada", "la última ejecución terminó")
    return R("aviso", "parcial" if e.get("parcial") else "a medias",
             f"la ejecución del {str(e.get('inicio'))[:16]} sigue a medias ({e.get('motivo_parcial') or 'sin terminar'}); la diaria la continúa", malas)


@comprobacion
def llm_sin_pago(c):
    """R12: ni la configuración ni ningún workflow usan una clave de API de pago (solo el plan Pro, CLAUDE_CODE_OAUTH_TOKEN)."""
    llm = (c.config.get("enriquecimiento") or {}).get("llm") or {}
    malos = ["data/config.yaml: enriquecimiento.llm.activo"] if llm.get("activo") else []
    for f in sorted(glob.glob(ruta(".github/workflows/*.yml"))):
        if "ANTHROPIC_API_KEY" in open(f, encoding="utf-8").read():
            malos.append(os.path.relpath(f, RAIZ) + ": usa ANTHROPIC_API_KEY")
    return R("fallo" if malos else "ok", len(malos), "API de pago desactivada en la configuración y sin clave en los workflows", malos)


@comprobacion
def pruebas_web_que_faltan(c):
    """N9.103-7.11: requisitos con `web:NOMBRE` en data/requisitos.yaml cuyo NOMBRE no aparece como texto en ninguna prueba de tests/e2e
    (sin esa prueba el requisito se queda en «sin comprobar» para siempre). Excluye los requisitos `descartado`. Es estático: no ejecuta
    el navegador ni mira data/validacion_web.json. Aviso (nunca fallo) con el recuento; el motivo para retirar un requisito va en
    `descartado:`, no se quita en silencio. No inventa pruebas: solo dice cuántas faltan."""
    datos = leer_yaml(open(ruta("data/requisitos.yaml"), encoding="utf-8"))
    pedidas = {}
    for r in datos.get("requisitos") or []:
        if r.get("descartado"):
            continue
        for n in r.get("comprobaciones") or []:
            if n.startswith("web:"):
                pedidas.setdefault(n[4:], []).append(r["id"])
    fuentes = glob.glob(ruta("tests/e2e/*.mjs")) + glob.glob(ruta("tests/e2e/*.cjs"))
    if not fuentes:
        return R("sin_datos", None, "no hay tests/e2e en este checkout")
    texto = "\n".join(open(f, encoding="utf-8").read() for f in fuentes)
    faltan = sorted(n for n in pedidas if not re.search(r"""['"`]""" + re.escape(n) + r"""['"`]""", texto))
    return R("ok" if not faltan else "aviso", len(faltan),
             f"{len(faltan)} de {len(pedidas)} nombres web: sin prueba en tests/e2e (escribir la prueba o retirar el requisito con `descartado:` y motivo)",
             [f"{n} ({', '.join(pedidas[n])})" for n in faltan])


@comprobacion
def modulos_con_prueba(c):
    """R38: cada módulo de `scraper/` aparece en alguna prueba de `tests/` (se importa o se nombra). Mide cobertura de módulos,
    no cuántas pruebas hay; los módulos sin ninguna son el aviso."""
    pruebas = "\n".join(open(f, encoding="utf-8").read() for f in glob.glob(ruta("tests/*.py")) + glob.glob(ruta("tests/*/*.py")))
    sin = sorted(os.path.basename(f)[:-3] for f in glob.glob(ruta("scraper/*.py"))
                 if not os.path.basename(f).startswith("_") and not re.search(r"\b" + os.path.basename(f)[:-3] + r"\b", pruebas))
    return R("ok" if not sin else "aviso", len(sin), "módulos de scraper/ que ninguna prueba nombra", sin)


@comprobacion
def sin_secretos(c):
    try:
        archivos = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True).stdout.split()
    except OSError:
        return R("sin_datos")
    rx = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|xox[bp]-[0-9A-Za-z-]{20,}")
    malos = []
    for a in archivos:
        p = os.path.join(RAIZ, a)
        if not os.path.isfile(p):
            continue                                  # listado en git pero ya no está en disco
        if os.path.getsize(p) > 2_000_000 or a.endswith((".jpg", ".png")):
            continue
        try:
            if rx.search(open(p, encoding="utf-8", errors="ignore").read()):
                malos.append(a)
        except OSError:
            pass
    return R("fallo" if malos else "ok", len(malos), "claves o tokens escritos en el repositorio", malos)


@comprobacion
def estudio_repetible(c):
    cap = _leer("docs/estado-del-arte/capturas.json", {}) or {}
    ok = os.path.exists(ruta("estudio/capturar.mjs")) and os.path.exists(ruta("estudio/referencias.yaml")) and cap
    if not ok:
        return R("fallo", detalle="falta el estudio repetible o sus capturas")
    dias = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(cap["fecha"].replace("Z", "+00:00"))).days
    maximo = int(c.umb.get("estudio_max_dias", 120))
    return R("ok" if dias <= maximo else "aviso", dias, f"días desde el último estudio (máximo {maximo})")


@comprobacion
def peticiones_registradas(c):
    """Cada petición del chat (data/peticiones.yaml) nombra requisitos que existen, y todos los mensajes del
    usuario están apuntados (en una petición, como repetición o como «sin petición»)."""
    pet = _yaml("data/peticiones.yaml")
    if not pet:
        return R("fallo", 0, "falta data/peticiones.yaml")
    ids = {r["id"] for r in leer_yaml(open(ruta("data/requisitos.yaml"), encoding="utf-8"))["requisitos"]}
    malas = [f"{p['id']}: sin requisitos" for p in pet["peticiones"] if not p.get("requisitos")]
    malas += [f"{p['id']}: requisito desconocido {r}" for p in pet["peticiones"] for r in p.get("requisitos", []) if r not in ids]
    from .. import tareas
    hay = {x["id"] for x in tareas.cargar()}
    malas += [f"{p['id']}: la tarea {t} no existe" for p in pet["peticiones"] for t in tareas.tareas_de(p) if t not in hay]
    vistos = {p["mensaje"] for p in pet["peticiones"]} | {m for p in pet["peticiones"] for m in p.get("tambien", [])} \
        | set(pet.get("mensajes_sin_peticion") or [])
    ultimo = max(vistos - {0}) if vistos - {0} else 0
    huecos = sorted(set(range(1, ultimo + 1)) - vistos)
    malas += [f"mensaje {m} sin apuntar" for m in huecos]
    return R("fallo" if malas else "ok", len(pet["peticiones"]),
             f"{len(pet['peticiones'])} peticiones de {ultimo} mensajes; todas con requisito", malas)


@comprobacion
def datos_al_dia(c):
    """Los discos de cada semana entran solos: la última recogida de todas las fuentes (la semanal o una completa)
    no tiene más de `datos_max_dias` días. Una lectura parcial de unas pocas fuentes no cuenta (va aparte)."""
    f = (c.estado_fuentes or {}).get("fecha")
    if not f:
        return R("sin_datos")
    dias = (c.hoy - dt.date.fromisoformat(f[:10])).days
    tope = int(c.umb.get("datos_max_dias", 8))
    return R("ok" if dias <= tope else "fallo", dias, f"última recogida de todas las fuentes el {f[:10]} (hace {dias} días; máximo {tope})")


for _k in ("R25", "M10", "M7", "M8"):
    _documentado(_k)


@comprobacion
def sin_jerga(c):
    """M5: los textos escritos para el usuario no llevan jerga técnica (data/respuestas.yaml, sin_jerga)."""
    r = _respuestas(c).get("sin_jerga")
    if not r:
        return R("sin_datos")
    malos = []
    for d in r["docs"]:
        # las líneas «- Q0xx» citan lo que pidió el usuario con sus propias palabras: no se tocan
        t = "\n".join(l for l in (_leer(d, "") or "").lower().splitlines() if not l.startswith("- q")).lower()
        for w in r["prohibidas"]:
            if re.search(r"(?<![\w-])" + re.escape(w.lower()) + r"(?![\w-])", t):
                malos.append(f"{d}: «{w}»")
    return R("fallo" if malos else "ok", len(malos), "textos para el usuario sin jerga técnica", malos)


@comprobacion
def trabajo_largo_en_github(c):
    """P10 (5-dic): las tareas largas no dependen de la sesión. La Action se puede lanzar a mano (también en la rama de
    trabajo, con modo completa o incremental) y solo publica la web desde main."""
    p = ruta(".github/workflows/semanal.yml")
    if not os.path.exists(p):
        return R("fallo", None, "falta .github/workflows/semanal.yml")
    with open(p, encoding="utf-8") as f:
        wf = leer_yaml(f)
    disparadores = wf.get("on") or wf.get(True) or {}
    malos = []
    if "workflow_dispatch" not in disparadores:
        malos.append("no se puede lanzar a mano (workflow_dispatch)")
    pub = ruta(".github/workflows/publicar.yml")           # desde 7-dic la publicación vive en su propio workflow
    if not os.path.exists(pub):
        malos.append("falta .github/workflows/publicar.yml (la publicación de la web)")
    else:
        with open(pub, encoding="utf-8") as f:
            texto = f.read()
        if "deploy-pages" not in texto or "ref: main" not in texto:
            malos.append("publicar.yml no despliega desde main")
    if "publicar" in (wf.get("jobs") or {}):
        malos.append("semanal.yml vuelve a publicar la web: debe hacerlo solo publicar.yml")
    return R("fallo" if malos else "ok", len(malos), "la Action hace lo largo en cualquier rama y la web se publica solo desde main (publicar.yml)", malos)
