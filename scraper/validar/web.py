"""La web publicada: tamaño, idiomas, fichas, listas y rendimiento."""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
from collections import Counter

from ..config import RAIZ, codigo_web, ruta
from .comun import R, _leer, comprobacion, sobre_discos


@comprobacion
def tamano_ficheros(c):
    """N9.84/A12, N9.309: ningún fichero de datos se acerca al bloqueo de GitHub (100 MiB): aviso al 85 % (85 MiB), fallo al 95 %. Umbrales en `validacion.tamano_ficheros`."""
    u = {"limite_mib": 100, "aviso_pct": 85, "fallo_pct": 95, **(c.umb.get("tamano_ficheros") or {})}
    limite = float(u["limite_mib"]) * 1024 * 1024
    grandes, fuera = [], {c.rutas.get(k) for k in (c.config.get("persistencia") or {}).get("fuera_de_git") or []}      # lo que no va a git no choca con su tope
    for base in ("data", "site/data", "docs"):
        for dirpath, dirs, ficheros in os.walk(ruta(base)):
            dirs[:] = [d for d in dirs if d not in ("cache", "node_modules", ".git")]      # las cachés no van a git
            for f in ficheros:
                p = os.path.join(dirpath, f)
                if os.path.relpath(p, RAIZ) in fuera:
                    continue
                try:
                    grandes.append((os.path.getsize(p), os.path.relpath(p, RAIZ)))
                except OSError:
                    pass
    grandes.sort(reverse=True)
    if not grandes:
        return R("sin_datos", None, "sin ficheros de datos que medir")
    peor = grandes[0][0] / limite * 100
    ej = [f"{n}: {t / 1024 / 1024:.1f} MiB ({t / limite * 100:.0f} % del aviso de GitHub)" for t, n in grandes[:5]
          if t / limite * 100 >= float(u["aviso_pct"])]
    estado = "fallo" if peor >= float(u["fallo_pct"]) else "aviso" if peor >= float(u["aviso_pct"]) else "ok"
    return R(estado, round(peor, 1), f"el fichero más grande ocupa el {peor:.0f} % de {u['limite_mib']} MiB (aviso {u['aviso_pct']} %, fallo {u['fallo_pct']} %)", ej)


# ---- N9.308 / N9.309 (bloque propio): tamaño del sitio publicado e identificadores únicos
def estado_presupuesto(ocup: list, u: dict) -> tuple[str, float, str, list]:
    """N9.436: cuánto se acerca cada tipo de fichero de la web a su tope (`web.presupuesto_bytes`): avisa antes de llegar."""
    peor, tipo, *_ = ocup[0]
    aviso, fallo = float(u.get("aviso_pct", 70)), float(u.get("fallo_pct", 90))
    return ("fallo" if peor >= fallo else "aviso" if peor >= aviso else "ok", peor,
            f"el que más se acerca a su tope es «{tipo}», al {peor:.0f} % (aviso {aviso:.0f} %, fallo {fallo:.0f} %)",
            [f"{t}: {m / 1e6:.2f} MB de {p / 1e6:.2f} ({pct:.0f} %)" for pct, t, m, p in ocup if pct >= aviso])


@comprobacion
def presupuesto_web(c):
    from ..web.manifiesto import ocupacion
    ocup = ocupacion(ruta("site"), (c.config.get("web") or {}).get("presupuesto_bytes"))
    if not any(t == "anio" for _, t, *_ in ocup):
        return R("sin_datos", None, "la web no está generada")
    return R(*estado_presupuesto(ocup, c.umb.get("presupuesto_web") or {}))


@comprobacion
def tamano_sitio(c):
    """N9.308: GitHub Pages admite un sitio publicado de hasta 1 GB. Mide `site/` y avisa al 70 %, falla al 90 % (umbrales en `validacion.tamano_sitio`)."""
    u = {"limite_mib": 1024, "aviso_pct": 85, "fallo_pct": 95, **(c.umb.get("tamano_sitio") or {})}
    total = 0
    for dirpath, dirs, ficheros in os.walk(ruta("site")):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git")]
        for f in ficheros:
            try:
                total += os.path.getsize(os.path.join(dirpath, f))
            except OSError:
                pass
    if not total:
        return R("sin_datos", None, "no hay site/ que medir")
    pct = total / (float(u["limite_mib"]) * 1024 * 1024) * 100
    estado = "fallo" if pct >= float(u["fallo_pct"]) else "aviso" if pct >= float(u["aviso_pct"]) else "ok"
    return R(estado, round(pct, 1), f"site/ ocupa {total / 1e6:,.0f} MB, el {pct:.0f} % de {u['limite_mib']} MiB de GitHub Pages (aviso {u['aviso_pct']} %, fallo {u['fallo_pct']} %)")


@comprobacion
def portadas_de_casa(c):
    """N9.527: qué parte de las portadas sale de nuestras copias (`pa:` = repositorio del año) y no de una web ajena, que es de donde venía la espera."""
    portadas = [(d, d.get("portada") or "") for d in c.web.get("discos") or []]
    con = [(d, p) for d, p in portadas if p]
    if not con:
        return R("sin_datos", None, "no hay portadas que medir")
    fuera = [(d, p) for d, p in con if not p.startswith("pa:")]
    ajenas = [(d, p) for d, p in fuera if not p.startswith("dz:")]      # Deezer prohíbe guardar copia: las suyas se enseñan desde su sitio a propósito (N9.503)
    pct = 100 * (1 - len(ajenas) / len(con))
    de = Counter("Deezer" if p.startswith("dz:") else "Cover Art Archive" if p.startswith("caa:") else "otras webs" for _, p in fuera)
    detalle = f"{pct:.1f} % de {len(con)} portadas son copia nuestra o de Deezer, que no deja copiarlas; fuera: {', '.join(f'{k} {v}' for k, v in de.most_common()) or 'ninguna'}; {len(portadas) - len(con)} discos sin portada"
    return R("ok" if pct >= float(c.umb.get("portadas_de_casa_pct_min", 98)) else "aviso", round(pct, 1), detalle, [f"{d.get('artista')} – {d.get('titulo')}" for d, _ in ajenas])


@comprobacion
def mejores_del_anio(c):
    m = (c.web.get("mejores") or {}).get(str(c.hoy.year))
    return R("ok" if m else "fallo", m.get("tipo") if m else None, f"'lo mejor de {c.hoy.year}' en la web")


def ranking_orden_bayesiano(peso: float, media_global: float = 7.0) -> tuple[bool, float, float]:
    """N9.103-7.3: ejecuta `puntuacion` (la de «Lo mejor») con el peso de la taxonomía: cinco notas de 8,5 deben ir por delante de una
    sola de 10 (la razón de ser de la media bayesiana). Devuelve (cumple, puntos de 5×8,5, puntos de 1×10)."""
    from ..web.resenas import puntuacion
    cinco = puntuacion([8.5] * 5, 0, 2, 1, False, media_global, peso)      # mismas reseñas y fuentes: solo cuenta la nota
    una = puntuacion([10.0], 0, 2, 1, False, media_global, peso)
    return cinco > una, cinco, una


@comprobacion
def ranking_ponderado(c):
    """F5: la media bayesiana de «Lo mejor» se EJECUTA (no basta con que el peso sea > 0): con el peso de la taxonomía, cinco notas
    de 8,5 ganan a una de 10."""
    peso = float((c.tax_datos.get("reglas") or {}).get("peso_media_global", 0))
    cumple, cinco, una = ranking_orden_bayesiano(peso)
    return R("ok" if cumple else "fallo", peso, f"media bayesiana: 5 notas de 8,5 → {cinco} puntos; 1 nota de 10 → {una}")


@comprobacion
def rendimiento_movil(c):
    """R39 / U10 / K5: nota de rendimiento de Lighthouse en móvil de la web publicada (data/lighthouse.json, que
    escribe la Action cada semana con `python -m scraper.validar --lighthouse informe.json`). Mínimo en config."""
    lh = _leer("data/lighthouse.json")
    if not lh:
        return R("sin_datos", detalle="aún no hay medición de Lighthouse")
    minimo = int(c.umb.get("lighthouse_min", 90))
    return R("ok" if lh["puntuacion"] >= minimo else "fallo", lh["puntuacion"],
             f"Lighthouse móvil {lh['puntuacion']} (mínimo {minimo}) · {lh['fecha']} · LCP {lh.get('lcp')} · bloqueo {lh.get('tbt')} · "
             f"{lh.get('elementos')} elementos", [f"{k}: {v}" for k, v in lh.items() if k not in ("puntuacion",)])


def resumir_lighthouse(origen: str) -> dict:
    """Lo que interesa del informe completo de Lighthouse (que no se guarda: pesa mucho)."""
    with open(origen, encoding="utf-8") as f:
        r = json.load(f)
    pedidos = {"lcp": ("largest-contentful-paint", "displayValue"), "tbt": ("total-blocking-time", "displayValue"), "cls": ("cumulative-layout-shift", "displayValue"),
               "fcp": ("first-contentful-paint", "displayValue"), "elementos": ("dom-size-insight", "numericValue"), "peso": ("total-byte-weight", "displayValue")}
    faltan = [m for m, _ in pedidos.values() if m not in r["audits"]]
    if faltan:      # 26-dic: Lighthouse 13 cambió el nombre de «dom-size» y por ese dato dos cargas acabaron sin subir la validación ni publicar la web
        print(f"::warning title=Lighthouse::el informe ya no trae {', '.join(faltan)}: ¿ha cambiado de nombre?", flush=True)
    return {"fecha": r.get("fetchTime", "")[:10], "url": r.get("finalDisplayedUrl") or r.get("finalUrl"),
            "puntuacion": round(100 * (r["categories"]["performance"]["score"] or 0)),
            **{k: (r["audits"].get(m) or {}).get(campo) for k, (m, campo) in pedidos.items()}}


@comprobacion
@sobre_discos
def web_publicada(c):
    n_web = len(c.web.get("discos", []))
    ok = os.path.exists(ruta("site/index.html")) and n_web == len(c.discos)
    return R("ok" if ok else "fallo", n_web, f"la web tiene {n_web} discos y los datos {len(c.discos)}")


@comprobacion
def rss_y_calendarios(c):
    rss, ics = glob.glob(ruta("site/rss/*.xml")), glob.glob(ruta("site/cal/*.ics"))
    return R("ok" if rss and ics else "fallo", {"rss": len(rss), "calendarios": len(ics)})


@comprobacion
def sin_rastreo(c):
    html = _leer("site/index.html", "") or ""
    malos = re.findall(r"google-analytics|googletagmanager|gtag\(|facebook\.net|hotjar|doubleclick", html)
    return R("fallo" if malos else "ok", len(malos), "scripts de rastreo o publicidad en la web", malos)


@comprobacion
def capturas_al_dia(c):
    """Capturas de portada, ficha y lo mejor (móvil y escritorio, y móvil en inglés) de la última prueba en navegador."""
    nombres = [f"{p}-{d}.jpg" for p in ("portada", "ficha", "lo-mejor") for d in ("movil", "escritorio")]
    nombres += ["portada-movil-en.jpg", "ficha-movil-en.jpg"]
    faltan = [n for n in nombres if not os.path.exists(ruta(f"docs/capturas/{n}"))]
    if faltan:
        return R("aviso", len(faltan), "capturas que faltan en docs/capturas (se hacen con CAPTURAS=1 en la Action)", faltan)
    hecha = _leer("docs/capturas/fecha.json", {}).get("fecha")         # N9.521: la escribe la propia prueba; la del fichero en GitHub es la de la descarga
    if not hecha:
        return R("aviso", None, "no consta cuándo se hicieron las capturas (falta docs/capturas/fecha.json)")
    dias, tope = (c.hoy - dt.date.fromisoformat(hecha[:10])).days, int(c.umb.get("capturas_dias", 8))
    return R("ok" if dias <= tope else "aviso", dias, f"días desde las capturas (máximo {tope})")


def _textos_idioma(l):
    t = _leer(f"site/i18n/{l}.json")
    return t if isinstance(t, dict) else None


def _marcas(texto):
    return sorted(set(re.findall(r"\{(\w+)\}", texto)))


@comprobacion
def idiomas_completos(c):
    """Cada idioma de web.idiomas tiene su archivo con las mismas claves, plurales y huecos ({n}…) que el
    principal, sin textos vacíos; y toda clave que usan app.js e index.html existe."""
    idiomas = (c.config.get("web") or {}).get("idiomas") or ["es"]
    textos = {l: _textos_idioma(l) for l in idiomas}
    faltan_archivos = [l for l, t in textos.items() if t is None]
    if faltan_archivos:
        return R("fallo", detalle="faltan archivos de idioma", ejemplos=[f"site/i18n/{l}.json" for l in faltan_archivos])
    base, problemas = textos[idiomas[0]], []
    for l in idiomas[1:]:
        t = textos[l]
        problemas += [f"{l}: falta «{k}»" for k in base if k not in t]
        problemas += [f"{l}: sobra «{k}»" for k in t if k not in base]
        for k, v in base.items():
            if k not in t:
                continue
            w = t[k]
            if isinstance(v, dict) != isinstance(w, dict):
                problemas.append(f"{l}: «{k}» con y sin plural")
                continue
            formas = v.keys() if isinstance(v, dict) else [None]
            for fo in formas:
                a, b = (v[fo], w.get(fo)) if fo else (v, w)
                if not b or not str(b).strip():
                    problemas.append(f"{l}: «{k}»{'/' + fo if fo else ''} vacío")
                elif _marcas(str(a)) != _marcas(str(b)):
                    problemas.append(f"{l}: «{k}» con huecos distintos {_marcas(str(a))} / {_marcas(str(b))}")
    app = codigo_web()
    html = _leer("site/index.html", "") or ""
    # claves pedidas: t("clave"…) en app.js, data-i18n y data-i18n-attr en index.html
    pedidas = set(re.findall(r'\bt\(\s*"([^"]+)"', app)) | set(re.findall(r'data-i18n="([^"]+)"', html))
    pedidas |= {k for attrs in re.findall(r'data-i18n-attr="([^"]+)"', html) for k in re.findall(r"=([\w.]+)", attrs)}
    prefijos = tuple({k for k in pedidas if k.endswith((".", "_"))} | set(re.findall(r'"([a-z_]+\.)"\s*\+', app)))      # t("lista." + estado): claves por prefijo
    problemas += [f"clave usada en la web y sin texto: «{k}»" for k in sorted(pedidas) if k not in base and k not in prefijos]
    # textos que salen de los datos: el tipo de disco ("álbum (directo)") tiene su texto en cada idioma
    tipos = {d.get("tipo") for d in c.web.get("discos", []) if d.get("tipo") and d.get("tipo") != "álbum"}
    problemas += [f"tipo de disco sin texto: «ficha.tipo.{x}»" for x in sorted(tipos) if f"ficha.tipo.{x}" not in base]
    # sin usar: ni pedidas ni escritas como texto en app.js (p. ej. t(n >= 8 ? "nota.a" : "nota.b"))
    literales = set(re.findall(r'"([a-z_]+\.[\w.]+)"', app))
    sin_usar = [k for k in base if not k.startswith("_") and k not in pedidas | literales and not k.startswith(prefijos)]
    if problemas:
        return R("fallo", len(problemas), "textos de la web incompletos entre idiomas", problemas)
    return R("aviso" if sin_usar else "ok", len(base),
             f"textos en {', '.join(idiomas)} completos y con los mismos huecos"
             + (f"; {len(sin_usar)} sin usar" if sin_usar else ""), sin_usar)


@comprobacion
def paginas_de_disco(c):
    """C1: cada disco publicado tiene su página propia (site/d/<id>.html) con la vista previa para compartir."""
    ids = [d["id"] for d in c.web.get("discos", [])]
    if not ids:
        return R("sin_datos", detalle="la web aún no está generada")
    if (_leer("site/data/generado.json", {}) or {}).get("modo") == "previa" or not os.path.isdir(ruta("site/d")):
        return R("sin_datos", detalle="la web se generó solo en modo previa: no escribe las páginas de disco, no hay nada que comprobar")
    faltan, sin_vista = [], []
    for i in ids:
        p = ruta(f"site/d/{i}.html")
        if not os.path.exists(p):
            faltan.append(i)
        elif i == ids[0] or len(sin_vista) < 10:
            with open(p, encoding="utf-8") as f:
                txt = f.read()
            if 'property="og:title"' not in txt or f"#disco={i}" not in txt:
                sin_vista.append(i)
    sobran = len(glob.glob(ruta("site/d/*.html"))) - (len(ids) - len(faltan))
    malos = faltan + sin_vista
    return R("fallo" if malos else "ok", len(ids) - len(faltan),
             f"páginas de disco de {len(ids)} (faltan {len(faltan)}, sin vista previa {len(sin_vista)}, sobran {sobran})", malos)


@comprobacion
def resumen_corto(c):
    """C19: el resumen de la ficha tiene 1 o 2 frases y ninguna es una cita de reseña ni datos de tienda."""
    cfg = c.config.get("web") or {}
    maximo = int(cfg.get("resumen_max", 2))
    total = con = 0
    largos = []
    for i, d in c.fichas.items():
        total += 1
        if d.get("dicen"):
            con += 1
            if len(d["dicen"]) > maximo:
                largos.append(f"{i}: {len(d['dicen'])} frases")
            if set(d["dicen"]) & set(d.get("listas") or []):
                largos.append(f"{i}: el nombre de una lista de fin de año sale como resumen")
    if not total:
        return R("sin_datos", detalle="la web aún no está generada")
    return R("fallo" if largos else "ok", round(100 * con / total, 1),
             f"% de fichas con resumen ({con} de {total}); todas con 1–{maximo} frases", largos)


@comprobacion
def nombres_de_medios(c):
    """Los medios y fuentes de la ficha publicada salen con su nombre, sin la descripción interna de
    data/fuentes.yaml en español ("– reseñas", "(punk)"): se verían igual en la web en inglés."""
    malos = {}
    for d in c.fichas.values():
        for x in d.get("resenas", []) + d.get("fuentes", []):
            if re.search(r"\s[–—]\s|\(", x.get("nombre") or ""):
                malos[x["nombre"]] = malos.get(x["nombre"], 0) + 1
    if not c.fichas:
        return R("sin_datos", detalle="la web aún no está generada")
    return R("fallo" if malos else "ok", len(malos), "nombres de medios con descripción interna en la web",
             [f"{n} ({k} fichas)" for n, k in sorted(malos.items(), key=lambda x: -x[1])])
