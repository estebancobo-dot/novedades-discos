"""Reseñas completas desde agregadores de crítica (hoy AnyDecentMusic): cada página de disco del agregador
lista todas sus reseñas con medio, nota, una frase y el enlace a la reseña original. Cómo leerla está en
data/config.yaml → enriquecimiento.resenas_agregadores (selectores), no en el código."""
from __future__ import annotations

import re
from functools import lru_cache

from bs4 import BeautifulSoup

from .config import cargar_yaml, ruta
from .http import Bloqueado, Navegador, Prohibido
from .util import normalizar

RUTA_MEDIOS = "data/medios.yaml"


@lru_cache(maxsize=4)
def cargar_medios(p: str = RUTA_MEDIOS) -> dict:
    """data/medios.yaml con un índice alias → medio_id ya construido (clave «_indice»)."""
    m = dict(cargar_yaml(ruta(p)) or {})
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
        letra = re.sub(r"[–−—]", "-", t.strip()).upper()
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


def normalizar_resenas(d: dict, medios: dict | None = None) -> None:
    """Pone en cada reseña del disco `medio_id` y `nota_10` (idempotente; el resto de campos no se toca)."""
    for r in d.get("resenas") or []:
        r["medio_id"] = medio_id(r.get("nombre"), medios)
        r["nota_10"] = nota_10(r.get("nota"), medios)


def leer_agregador(nav: Navegador, url: str, cfg: dict) -> list[dict] | None:
    """→ [{medio, nota, frase, url}] o None si no se pudo leer (bloqueo, robots, error)."""
    try:
        r = nav.get(url)
    except (Bloqueado, Prohibido):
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
            if x.get("nota") and not r.get("nota"):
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
