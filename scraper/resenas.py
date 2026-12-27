"""Reseñas completas desde agregadores de crítica (hoy AnyDecentMusic): cada página de disco del agregador
lista todas sus reseñas con medio, nota, una frase y el enlace a la reseña original. Cómo leerla está en
data/config.yaml → enriquecimiento.resenas_agregadores (selectores), no en el código."""
from __future__ import annotations

import csv
import datetime as dt
import html
import json
import os
import re
import urllib.parse
from functools import lru_cache

from bs4 import BeautifulSoup

from .config import cargar_yaml, ruta
from .http import Bloqueado, Navegador, Prohibido
from .util import normalizar

RUTA_MEDIOS = "data/medios.yaml"


def cargar_medios(p: str = RUTA_MEDIOS) -> dict:
    """data/medios.yaml con un índice alias → medio_id ya construido (clave «_indice»)."""
    return _leer_medios(ruta(p))


@lru_cache(maxsize=4)
def _leer_medios(fichero: str) -> dict:      # se recuerda por fichero: `ruta` cambia con la carpeta de trabajo
    try:
        m = dict(cargar_yaml(fichero) or {})
    except FileNotFoundError:      # una carpeta de trabajo sin data/medios.yaml (pruebas, humo): valores por defecto
        m = {}
    indice = {}
    for mid, v in (m.get("medios") or {}).items():
        for a in [mid.replace("-", " "), v.get("nombre", "")] + list(v.get("alias") or []):
            indice.setdefault(normalizar(a), mid)
    m["_indice"] = indice
    return m


def _limpiar_nombre(nombre: str, medios: dict) -> str:
    t = (nombre or "").strip()
    for rx in medios.get("sufijos_quitar") or []:
        t = re.sub(rx, "", t, flags=re.I).strip()
    n = normalizar(t)
    for pre in medios.get("prefijos_quitar") or []:
        pre = normalizar(pre)
        if pre and n.startswith(pre + " "):
            n = n[len(pre) + 1:]
            break
    return n


def medio_id(nombre: str | None, medios: dict | None = None) -> str:
    """Identificador único del medio: quita «(vía …)», «– reseñas» y «the», y resuelve alias (data/medios.yaml)."""
    medios = medios or cargar_medios()
    n = _limpiar_nombre(nombre or "", medios)
    return medios["_indice"].get(n) or n.replace(" ", "-")


def nota_10(texto: str | None, medios: dict | None = None) -> float | None:
    """Una sola conversión de la nota a 0-10: «7.5/10», «4/5», «85%», letras («B+»), dobles («1.5/5 4.0/5» → media).
    Sin escala conocida o sin sentido («9», «Positive») → None: no se inventa."""
    if not texto:
        return None
    cfg = (medios or cargar_medios()).get("notas") or {}
    escalas = {float(e) for e in cfg.get("escalas") or [5, 10, 100]}
    t = str(texto).replace(",", ".")
    valores = []
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:/|out of)\s*(\d+)", t):
        v, esc = float(m.group(1)), float(m.group(2))
        if esc in escalas and v <= esc:
            valores.append(v * 10 / esc)
    if not valores and cfg.get("porcentaje", True):
        m = re.search(r"(\d{1,3}(?:\.\d+)?)\s*%", t)
        if m and float(m.group(1)) <= 100:
            valores.append(float(m.group(1)) / 10)
    if not valores:
        letra = re.sub(r"\s*\(\s*\)\s*$", "", re.sub(r"[–−—]", "-", t.strip())).strip().upper()   # «B+ ()» → «B+»
        v = (cfg.get("letras") or {}).get(letra)
        if v is not None:
            valores.append(float(v))
    if not valores:
        return None
    modo = cfg.get("dobles", "media")
    if len(valores) > 1:
        if modo == "ninguna":
            return None
        if modo == "primera":
            valores = valores[:1]
    return round(sum(valores) / len(valores), 1)


_RX_NOTA = re.compile(r"(?i)(?P<rotulo>\b(?:verdict|score|rating)\s*:?\s*)?(?<![\d./])(?P<v>\d{1,3}(?:\.\d{1,2})?)\s?/\s?(?P<de>5|10|100)(?:\.0)?(?![\d/]|\.\d)")


def nota_del_texto(texto: str) -> str | None:
    """La nota escrita en una reseña («Final verdict: 8/10», «7.5 / 10»). Manda la que lleva rótulo; si hay varias distintas no se sabe cuál es y no se da ninguna."""
    halladas = [(bool(m["rotulo"]), f"{m['v']}/{m['de']}") for m in _RX_NOTA.finditer(texto) if float(m["v"]) <= float(m["de"])]
    con_rotulo = {n for r, n in halladas if r}
    notas = con_rotulo or {n for _, n in halladas}
    return notas.pop() if len(notas) == 1 else None


def nota_de_pagina(fuente: str) -> str | None:
    """La nota de una página de reseña: la que declara para los buscadores (schema.org) o, si no hay, la del texto. Holler declara como máximo la propia nota («8» de «8»):
    ahí manda el texto. Si declara varias distintas, ninguna."""
    pagina, dadas = BeautifulSoup(fuente, "lxml"), set()
    for guion in pagina.find_all("script", type="application/ld+json"):
        texto = guion.string or ""
        for m in re.finditer(r'"reviewRating"\s*:\s*(?={)', texto):          # solo ese trozo: a Punknews le falta una coma y el resto no se puede leer
            try:
                n = json.JSONDecoder(strict=False).raw_decode(texto, m.end())[0]
            except ValueError:
                continue
            v, de = str(n.get("ratingValue") or "").strip(), str(n.get("bestRating") or "").strip()
            dadas.add(v if v.endswith("%") else f"{v}/{de}")
    for x in pagina(["script", "style"]):
        x.extract()
    escrita = nota_del_texto(" ".join(pagina.get_text(" ").split()))
    if len(dadas) == 1 and nota_10(dada := dadas.pop()) is not None and not (escrita and len(set(dada.split("/"))) == 1):
        return dada
    return escrita


def _completitud(r: dict) -> tuple:
    """N9.103-3.4: cuál de dos reseñas del mismo medio se queda como base: la que tiene nota, luego enlace propio (no el del agregador),
    frase y fecha; a igualdad, la que no llegó por un agregador."""
    return (bool(r.get("nota")), bool(r.get("url")) and not r.get("via"), bool(r.get("frase")), bool(r.get("fecha")), not r.get("via"))


def deduplicar_medios(d: dict, medios: dict | None = None) -> int:
    """N9.103-3.4: una sola reseña por (disco, medio). La más completa manda; los campos que le faltan se toman de las repetidas.
    Conserva el orden de primera aparición. → nº de reseñas repetidas eliminadas."""
    rs = d.get("resenas") or []
    grupos: dict[str, list[dict]] = {}
    for r in rs:
        grupos.setdefault(medio_id(r.get("nombre"), medios), []).append(r)
    if len(grupos) == len(rs):
        return 0
    salida = []
    for mid, g in grupos.items():
        base = max(g, key=_completitud)
        for x in g:
            if x is not base:
                for k in ("nota", "frase", "fecha", "url", "autor"):
                    if x.get(k) and not base.get(k):
                        base[k] = x[k]
        salida.append(base)
    d["resenas"] = salida
    return len(rs) - len(salida)


def es_resena_por_url(fuente: dict, url: str | None) -> bool:
    """N9.81-F2-05: una revista leída como noticias puede publicar también reseñas; se conocen por su dirección (`resena_si_url` en fuentes.yaml)."""
    rx = fuente.get("resena_si_url")
    return bool(rx and url and re.search(rx, url))


def es_anuncio_por_url(fuente: dict, url: str | None) -> bool:
    """N9.594: una revista de reseñas puede publicar también anuncios de discos (`no_resena_si_url`): dan el disco, pero no son su crítica."""
    rx = fuente.get("no_resena_si_url")
    return bool(rx and url and re.search(rx, url))


def quitar_fecha_imposible(d: dict, dias: int = 120) -> None:
    """N9.594: las fechas de las críticas que se leen de Wikipedia las escribe un editor: «2022» por «2026», o solo el año (1 de enero). Una crítica
    sin fecha es mejor que una de cuatro años antes del disco."""
    for r in d.get("resenas") or []:
        f = r.get("fecha") or ""
        if ":" in (r.get("fuente") or "") and f and (f.endswith("-01-01") or (d.get("fecha_exacta") and d.get("fecha")
                                                     and (dt.date.fromisoformat(d["fecha"]) - dt.date.fromisoformat(f)).days > dias)):
            r["fecha"] = None


def no_son_resenas() -> frozenset[str]:
    """N9.550: direcciones revisadas a mano que no son una reseña (data/revision_resenas.csv): noticias, vídeos, conciertos, entrevistas o la de otro disco."""
    return _leer_no_son(ruta("data/revision_resenas.csv"))


@lru_cache(maxsize=4)
def _leer_no_son(p: str) -> frozenset[str]:
    if not os.path.exists(p):
        return frozenset()
    with open(p, encoding="utf-8", newline="") as f:
        return frozenset(r["url"] for r in csv.DictReader(f) if r["veredicto"] in ("no es reseña", "otro disco"))


def frase_limpia(frase: str, quitar: str | None = None) -> str | None:
    """N9.588: la frase sin los datos de ficha del principio (`frase_quitar` de la revista) ni una comilla que se abre y no se cierra.
    Si no quedaba más que la ficha («Alligator Records http://… 12 Tracks»), None: la próxima lectura trae la frase."""
    frase = html.unescape(frase)                       # «Reviews &#124; AllMusic» se veía tal cual
    f = re.sub(quitar, "", frase, count=1).strip() if quitar else frase
    if f[:1] == '"' and f.count('"') % 2 == 1 or f[:1] == "“" and f.count("“") > f.count("”"):
        f = f[1:].lstrip()
    return f if len(f) >= 30 or f == frase else None


def _palabras_url(url: str | None) -> str:
    """El titular que lleva la dirección: su trozo con más palabras."""
    trozos = urllib.parse.unquote(urllib.parse.urlparse(url or "").path).split("/")
    return re.sub(r"[-_]+", " ", max(trozos, key=lambda x: len(re.split(r"[-_]+", x))))


def habla_de_otro(d: dict, url: str | None, fecha: str | None, palabras_min: int = 6, dias: int = 60, dias_despues: int = 120) -> bool:
    """N9.675: un disco que se llama como su grupo guardaba para siempre reseñas ajenas de antes de la regla de `menciones._nombra_al_homonimo` («…celebrates Ten
    Years» en «TEN»; Rose Cousins en «The Rose»). Se mira el titular de la dirección, si es largo: no lo nombra, lo nombra suelto por el medio, o es de un disco posterior."""
    from .recogida.menciones import _nombra_al_homonimo
    sin_y = lambda x: re.sub(r" and(?= )", "", f" {normalizar(x)} ")
    nombre, titular = sin_y(d.get("artista")).strip(), re.sub(r"^ (album )?review(?= )", "", sin_y(_palabras_url(url)))
    if not nombre or nombre != sin_y(d.get("titulo")).strip():
        return False
    if re.search(rf"^(?! {re.escape(nombre)} ).* {re.escape(nombre)} {re.escape(nombre)} {re.escape(nombre)} $", titular):      # «Tomoko Omura – Run Run Run» no es «Rún»
        return True
    if len(titular.split()) < palabras_min or _nombra_al_homonimo(titular, nombre, d, None):
        return False
    pasados = (dt.date.fromisoformat(fecha[:10]) - dt.date.fromisoformat(d["fecha"])).days if fecha and d.get("fecha") else None
    if titular.startswith(f" {nombre} "):
        return pasados is not None and pasados > dias_despues
    return f" {nombre} " not in titular or " " not in nombre or pasados is None or abs(pasados) > dias


def completar_resenas(d: dict, fuentes: dict[str, dict]) -> None:
    """Lo que ya se leyó y no llegaba a la ficha (idempotente; se aplica al publicar, sin esperar a otra carga): la reseña de una revista de noticias
    (`resena_si_url`) y la nota que la revista pone como etiqueta de la entrada (`nota_etiqueta`: Angry Metal Guy, «3.5» sobre 5).
    Si el disco lleva dos etiquetas de nota distintas no se sabe cuál es la suya y no se pone ninguna."""
    if d.get("resenas"):
        d["resenas"] = [r for r in d["resenas"] if (r.get("url") or r.get("nota") or r.get("frase"))          # sin nada que leer no es una reseña (9 el 23-dic)
                        and r.get("url") not in no_son_resenas() and not es_anuncio_por_url(fuentes.get(r["fuente"]) or {}, r.get("url"))
                        and (":" in r["fuente"] or not habla_de_otro(d, r.get("url"), r.get("fecha")))]
        quitar_fecha_imposible(d)
    if de_otro := [f for f in d.get("fuentes") or [] if f.get("rol") == "resena" and habla_de_otro(d, f.get("url"), f.get("fecha"))]:
        d["fuentes"] = [f for f in d["fuentes"] if f not in de_otro] or d["fuentes"]
    for f in d.get("fuentes") or []:
        cfg = fuentes.get(f["id"]) or {}
        if es_resena_por_url(cfg, f.get("url")) and not any(r.get("url") == f["url"] or r["fuente"] == f["id"] for r in d.get("resenas") or []):
            d.setdefault("resenas", []).append({"fuente": f["id"], "nombre": f["nombre"], "url": f["url"], "nota": None, "fecha": f.get("fecha")})
    for r in d.get("resenas") or []:
        if r.get("frase"):
            frase = frase_limpia(r.pop("frase"), (fuentes.get(r["fuente"]) or {}).get("frase_quitar"))
            r.update({"frase": frase} if frase else {})
        regla = (fuentes.get(r["fuente"]) or {}).get("nota_etiqueta")
        if regla and not r.get("nota"):
            notas = {e.strip() for e in d.get("etiquetas_originales") or [] if re.fullmatch(regla["patron"], e.strip())}
            if len(notas) == 1:
                r["nota"] = f"{notas.pop()}/{regla['sobre']}"


_RX_URL = re.compile(r"https?://[^\s<>{}|\[\]]+")
_RX_ALLMUSIC = re.compile(r"\{\{\s*AllMusic\b.*?\bid\s*=\s*(m[wn]\d+)", re.I)


def url_limpia(url: str | None) -> str | None:
    """La dirección que hay en lo que escribió el editor de Wikipedia: con la fecha pegada («…/=24 July 2026»), una plantilla de AllMusic o un comentario
    sin dirección (None). Son 11 casos de 14.000 el 22-dic."""
    if m := _RX_ALLMUSIC.search(url or ""):
        return f"https://www.allmusic.com/album/{m[1].lower()}"
    if not (m := _RX_URL.search(url or "")):
        return None
    return re.sub(r"=\d{1,2}$", "", m[0]) if m[0] != url else url


def normalizar_resenas(d: dict, medios: dict | None = None) -> None:
    """Pone en cada reseña del disco `medio_id` y `nota_10` (idempotente; el resto de campos no se toca) y deja una por medio."""
    if any(r.get("nombre") and not re.search(r"\w", r["nombre"]) for r in d.get("resenas") or []):      # «'»: un medio que no se supo leer (27-dic)
        d["resenas"] = [r for r in d["resenas"] if not r.get("nombre") or re.search(r"\w", r["nombre"])]
    deduplicar_medios(d, medios)
    for r in d.get("resenas") or []:
        if r.get("url"):
            r["url"] = url_limpia(r["url"])
        r["medio_id"] = medio_id(r.get("nombre"), medios)
        r["nota_10"] = nota_10(r.get("nota"), medios)


def nota_agregada(resenas: list[dict], medios: dict | None = None) -> float | None:
    """N9.103-3.13: nota media (0-10) ponderada por el peso de cada medio (data/medios.yaml), SOLO si hay notas de al menos
    `notas.minimo_medios` medios distintos (3 por defecto); con menos, None: dos notas no son un consenso. Un medio cuenta una vez."""
    medios = medios or cargar_medios()
    minimo = int((medios.get("notas") or {}).get("minimo_medios", 3))
    pesos = {mid: float(v.get("peso", 1.0)) for mid, v in (medios.get("medios") or {}).items()}
    por_medio: dict[str, float] = {}
    for r in resenas or []:
        n = r.get("nota_10") if "nota_10" in r else nota_10(r.get("nota"), medios)
        if n is not None:
            por_medio.setdefault(r.get("medio_id") or medio_id(r.get("nombre"), medios), n)
    if len(por_medio) < minimo:
        return None
    w = {m: pesos.get(m, 1.0) for m in por_medio}
    tot = sum(w.values())
    return round(sum(n * w[m] for m, n in por_medio.items()) / tot, 1) if tot else None


def leer_agregador(nav: Navegador, url: str, cfg: dict) -> list[dict] | None:
    """→ [{medio, nota, frase, url}] o None si no se pudo leer (bloqueo, robots, error)."""
    try:
        r = nav.get(url)
    except (Bloqueado, Prohibido, ConnectionError):      # si el agregador no contesta, el disco sigue con lo demás (Deezer, portada, géneros)
        return None
    if r.estado != 200:
        return None
    sopa = BeautifulSoup(r.texto, "lxml")
    out = []
    for li in sopa.select(cfg["item"]):
        medio = li.select_one(cfg["medio"])
        nota = li.select_one(cfg["nota"])
        parrafo = li.select_one(cfg["frase"])
        enlace = li.select_one(cfg["enlace"])
        href = enlace.get("href") if enlace else None          # antes de quitar los enlaces del párrafo
        if not medio:
            continue
        frase = ""
        if parrafo:
            for a in parrafo.select("a"):
                a.decompose()
            frase = re.sub(r"\s+", " ", parrafo.get_text(" ")).strip()
        try:
            valor = float(nota.get_text().strip()) if nota else None
        except ValueError:
            valor = None
        out.append({"medio": medio.get_text().strip(), "nota": f"{valor:g}/10" if valor is not None else None,
                    "frase": frase[: int(cfg.get("frase_max", 300))], "url": href})
    return out


def fusionar_resenas(d: dict, resenas: list[dict], agregador: str) -> int:
    """Añade al disco las reseñas del agregador; si ya había una del mismo medio, la completa con la frase,
    la nota y el enlace original. → nº de reseñas nuevas."""
    actuales = d.setdefault("resenas", [])
    por_medio = {medio_id(r.get("nombre")): r for r in actuales}
    nuevas = 0
    for x in resenas:
        r = por_medio.get(medio_id(x["medio"]))
        if r:
            if x.get("frase") and not r.get("frase"):
                r["frase"] = x["frase"]
            suya = str(r.get("fuente") or "").startswith(f"{agregador}:")      # la trajo él: si hoy se lee otra nota, vale la de hoy («9.1/108.0/10» seguía puesta tras corregir la lectura)
            if x.get("nota") and (suya or not r.get("nota")):
                r["nota"] = x["nota"]
            if x.get("fecha") and not r.get("fecha"):
                r["fecha"] = x["fecha"]
            if x.get("url") and agregador in (r.get("url") or ""):
                r["url"] = x["url"]
            r["nombre"] = re.sub(r"\s*\(vía [^)]*\)\s*$", "", r["nombre"])
        else:
            nueva = {"fuente": f"{agregador}:{normalizar(x['medio'])}", "nombre": x["medio"], "url": x.get("url"),
                     "nota": x.get("nota"), "frase": x.get("frase"), "fecha": x.get("fecha"), "via": agregador}
            if x.get("autor"):
                nueva["autor"] = x["autor"]
            actuales.append(nueva)
            por_medio[medio_id(x["medio"])] = actuales[-1]
            nuevas += 1
    normalizar_resenas(d)
    return nuevas


def cobertura_resenas(publicados: list[dict]) -> dict:
    """N9.103-3.11: LA cifra de cobertura de reseñas (la usan `validar` e `informe`): % de discos publicados con alguna reseña,
    con desglose por familia y de los que tienen tres o más. Un disco con varias familias cuenta en cada una."""
    n = len(publicados)
    con = sum(1 for d in publicados if d.get("resenas"))
    tres = sum(1 for d in publicados if len(d.get("resenas") or []) >= 3)
    fam: dict[str, list[int]] = {}
    for d in publicados:
        for f in d.get("familias") or []:
            c = fam.setdefault(f, [0, 0])
            c[0] += 1
            c[1] += 1 if d.get("resenas") else 0
    pc = lambda a, b: round(100 * a / b, 1) if b else 0.0
    return {"total": n, "con_resena": con, "con_resena_pct": pc(con, n), "con_3_o_mas": tres, "con_3_o_mas_pct": pc(tres, n),
            "por_familia": {f: {"discos": t, "con_resena": k, "pct": pc(k, t)} for f, (t, k) in sorted(fam.items())}}
