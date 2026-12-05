"""Aplica una taxonomía aprobada por el usuario:  python -m scraper.migrar_taxonomia [--probar]

Lee data/taxonomia_propuesta.yaml (familias → grupos → subgéneros, con los ids que absorbe cada uno en «antes») y la
taxonomía en uso (data/taxonomia.yaml), y:
1. escribe data/taxonomia.yaml: la cabecera, `reglas` e `ignorar` de la actual; las familias de la propuesta, y en cada
   subgénero nuevo los alias de los antiguos que junta, sus nombres e ids antiguos como alias y las etiquetas nuevas
   (una etiqueta de la propuesta manda sobre un alias antiguo de otro subgénero);
2. traslada data/mapeo_etiquetas.csv (subgénero antiguo → nuevo; los estilos fuera de foco pasan a «ninguno»);
3. data/revision_clasificacion.csv (subgéneros y familias esperados de la muestra revisada a mano);
4. data/fuentes.yaml (familia de cada fuente, sin tocar comentarios) y data/estado_fuentes.json;
5. data/listas_anuales.json (familias de cada disco de las listas de fin de año).

Una familia antigua que pasa a dos (`principios.familias_antes`) se decide por los subgéneros del disco; en una fuente,
por `principios.fuentes_familia` o, si no está, la primera de la lista. Con --probar solo cuenta lo que cambiaría.
Después hay que volver a clasificar: `python -m scraper.pipeline --desde=enriquecer`."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import sys

import yaml

from .config import ruta
from .util import normalizar

RUTA_PROPUESTA = "data/taxonomia_propuesta.yaml"
RUTA_TAX = "data/taxonomia.yaml"


def _cargar(p):
    with open(ruta(p), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _subs(tax: dict):
    """(familia, grupo, id, datos) de cada subgénero."""
    for fk, f in tax["familias"].items():
        for g, subs in f["grupos"].items():
            for sid, sd in subs.items():
                yield fk, g, sid, sd or {}


def mapa_ids(prop: dict) -> dict[str, str]:
    """id antiguo → id nuevo."""
    return {a: sid for _, _, sid, sd in _subs(prop) for a in sd.get("antes") or []}


def familia_nueva(prop: dict) -> dict[str, str]:
    return {sid: fk for fk, _, sid, _ in _subs(prop)}


def construir_familias(prop: dict, tax: dict) -> tuple[dict, list[str]]:
    """Familias de la taxonomía nueva con todos sus alias; y avisos (alias que caen en dos subgéneros nuevos)."""
    viejos = {sid: sd for _, _, sid, sd in _subs(tax)}
    fams_viejas = {fk: f for fk, f in tax["familias"].items()}
    pr = prop.get("principios") or {}
    antes_fam = pr.get("familias_antes") or {}
    # etiquetas de la propuesta: mandan sobre los alias antiguos de otros subgéneros
    dueno = {normalizar(e): sid for _, _, sid, sd in _subs(prop) for e in sd.get("etiquetas") or []}
    genericas_nuevas = {normalizar(g) for f in prop["familias"].values() for g in f.get("genericas") or []}
    alias_de = {}
    for _, _, sid, sd in _subs(prop):
        cand = list(sd.get("etiquetas") or [])
        for a in sd.get("antes") or []:
            v = viejos.get(a) or {}
            cand += [a.replace("-", " "), v.get("nombre") or ""] + [str(x) for x in v.get("alias") or []]
        vistos, res = {normalizar(sid.replace("-", " "))}, []
        for c in cand:
            n = normalizar(str(c))
            if not n or n in vistos or (n in dueno and dueno[n] != sid):
                continue
            vistos.add(n)
            res.append(str(c))
        alias_de[sid] = res
    todos = {}
    for sid, al in alias_de.items():
        for a in [sid.replace("-", " ")] + al:
            todos.setdefault(normalizar(a), set()).add(sid)
    avisos = [f"«{a}» lleva a {', '.join(sorted(s))}" for a, s in sorted(todos.items()) if len(s) > 1]
    familias = {}
    for fk, f in prop["familias"].items():
        # genéricas: las de la propuesta y las de la familia antigua que solo pasa a esta (si no son ya alias)
        gen = [str(g) for g in f.get("genericas") or []]
        for fv, nuevas in antes_fam.items():
            if nuevas == [fk]:
                for g in (fams_viejas.get(fv) or {}).get("genericas") or []:
                    n = normalizar(str(g))
                    if n not in todos and n not in genericas_nuevas and n not in {normalizar(x) for x in gen}:
                        gen.append(str(g))
        gen = [g for g in gen if normalizar(g) not in todos]
        fd = {k: f[k] for k in ("nombre", "nombre_corto", "nombre_en", "nombre_corto_en", "grupos_en") if k in f}
        if gen:
            fd["genericas"] = gen
        fd["grupos"] = {}
        for g, subs in f["grupos"].items():
            fd["grupos"][g] = {}
            for sid, sd in subs.items():
                nuevo = {k: sd[k] for k in ("nombre", "nombre_en", "descripcion", "descripcion_en") if sd.get(k)}
                nuevo["antes"] = list(sd.get("antes") or [])
                nuevo["alias"] = alias_de[sid]
                fd["grupos"][g][sid] = nuevo
        familias[fk] = fd
    return familias, avisos


def texto_taxonomia(original: str, familias: dict) -> str:
    """El archivo nuevo: lo de antes de `familias:` y lo de después del bloque (ignorar…) se conserva tal cual."""
    lineas = original.splitlines(keepends=True)
    i = next(n for n, l in enumerate(lineas) if l.rstrip() == "familias:")
    j = next(n for n in range(i + 1, len(lineas)) if re.match(r"^[a-z_]+:", lineas[n]))
    bloque = yaml.safe_dump({"familias": familias}, allow_unicode=True, sort_keys=False, width=140, default_flow_style=None)
    return "".join(lineas[:i]) + bloque + "\n" + "".join(lineas[j:])


def _nuevas_familias(viejas: list[str], subs_nuevos: list[str], prop: dict, si_dudas: str = "primera") -> list[str]:
    """Familias nuevas de una lista de antiguas. Si una antigua pasa a dos, mandan los subgéneros del disco; sin
    coincidencia, `si_dudas`: «primera», «todas» (para lo que no debe tener) o «ninguna» (venía de otro subgénero)."""
    antes_fam = (prop.get("principios") or {}).get("familias_antes") or {}
    fam_de = familia_nueva(prop)
    de_subs = {fam_de[s] for s in subs_nuevos if s in fam_de}
    res = []
    for f in viejas:
        cands = antes_fam.get(f, [f])
        if len(cands) == 1:
            elegidas = cands
        else:
            elegidas = [c for c in cands if c in de_subs] or {"todas": cands, "ninguna": []}.get(si_dudas, cands[:1])
        res += [c for c in elegidas if c not in res]
    return res


def _trasladar_subs(valor: str, ids: dict, fuera: set) -> list[str]:
    res = []
    for s in filter(None, (valor or "").split("|")):
        n = ids.get(s) or (None if s in fuera else s)
        if n and n not in res:
            res.append(n)
    return res


def migrar_mapeo(filas: list[dict], ids: dict, fuera: set) -> int:
    cambios = 0
    for r in filas:
        v = r.get("subgenero") or ""
        if v in ("", "ninguno", "pendiente"):
            continue
        nuevo = "|".join(_trasladar_subs(v, ids, fuera)) or "ninguno"
        if nuevo != v:
            if nuevo == "ninguno":
                r["nota"] = ((r.get("nota") or "") + " · estilo fuera de foco desde el 5-dic-2026").strip(" ·")
            r["subgenero"] = nuevo
            cambios += 1
    return cambios


def migrar_revision(filas: list[dict], ids: dict, fuera: set, prop: dict) -> int:
    cambios = 0
    for r in filas:
        antes = dict(r)
        for k in ("subgeneros", "esperado", "no_esperado"):
            r[k] = "|".join(_trasladar_subs(r.get(k), ids, fuera))
        subs = r["subgeneros"].split("|") if r["subgeneros"] else []
        esp = r["esperado"].split("|") if r["esperado"] else []
        r["familias"] = "|".join(_nuevas_familias([f for f in (r.get("familias") or "").split("|") if f], subs, prop,
                                                  "ninguna" if subs else "primera"))
        r["familia_esperada"] = "|".join(_nuevas_familias([f for f in (r.get("familia_esperada") or "").split("|") if f], esp or subs, prop))
        r["familia_no_esperada"] = "|".join(_nuevas_familias([f for f in (r.get("familia_no_esperada") or "").split("|") if f], [], prop, "todas"))
        cambios += r != antes
    return cambios


def familia_fuente(fid: str, vieja: str, prop: dict) -> str:
    pr = prop.get("principios") or {}
    if fid in (pr.get("fuentes_familia") or {}):
        return pr["fuentes_familia"][fid]
    cands = (pr.get("familias_antes") or {}).get(vieja)
    return cands[0] if cands else vieja


def migrar_fuentes_texto(texto: str, prop: dict) -> tuple[str, int]:
    """Cambia `familia:` y `familia_sin_subgenero:` de cada fuente sin tocar comentarios ni formato."""
    fid, cambios, salida = None, 0, []
    for l in texto.splitlines(keepends=True):
        m = re.match(r"^\s*-\s*id:\s*([\w-]+)", l)
        if m:
            fid = m.group(1)
        m = re.match(r"^(\s*(?:-\s*)?familia(?:_sin_subgenero)?:\s*)([\w-]+)(.*)$", l, re.S)
        if m and fid and m.group(2) not in ("todas", "ninguna"):
            nueva = familia_fuente(fid, m.group(2), prop)
            if nueva != m.group(2):
                l = m.group(1) + nueva + m.group(3)
                cambios += 1
        salida.append(l)
    return "".join(salida), cambios


def main(argv: list[str] | None = None) -> int:
    argv = argv or []
    probar = "--probar" in argv
    prop, tax = _cargar(RUTA_PROPUESTA), _cargar(RUTA_TAX)
    ids = mapa_ids(prop)
    fuera = set((prop.get("principios") or {}).get("fuera_de_foco") or [])
    viejos = {sid for _, _, sid, _ in _subs(tax)}
    ya_aplicada = viejos <= set(familia_nueva(prop)) and not viejos & (set(ids) - set(familia_nueva(prop)))
    if ya_aplicada:
        # la taxonomía ya es la nueva: no se reconstruye (se perderían los alias antiguos); el resto sí se traslada,
        # por si una recogida escribió familias antiguas en las listas o en el estado de las fuentes
        print("La taxonomía ya está aplicada: solo se trasladan datos")
    sin_sitio = sorted(viejos - set(ids) - fuera - set(familia_nueva(prop)))
    if sin_sitio:
        print("Subgéneros actuales sin sitio en la propuesta:", ", ".join(sin_sitio))
        return 1
    with open(ruta(RUTA_TAX), encoding="utf-8") as f:
        original = f.read()
    if ya_aplicada:
        familias, nuevo_tax = tax["familias"], original
    else:
        familias, avisos = construir_familias(prop, tax)
        for a in avisos:
            print("aviso:", a)
        nuevo_tax = texto_taxonomia(original, familias)
        yaml.safe_load(nuevo_tax)            # que sea YAML válido

    p_map = ruta("data/mapeo_etiquetas.csv")
    with open(p_map, encoding="utf-8", newline="") as f:
        lector = csv.DictReader(f)
        campos_map, mapeo = lector.fieldnames, list(lector)
    n_map = migrar_mapeo(mapeo, ids, fuera)

    p_rev = ruta("data/revision_clasificacion.csv")
    with open(p_rev, encoding="utf-8", newline="") as f:
        lector = csv.DictReader(f)
        campos_rev, revision = lector.fieldnames, list(lector)
    n_rev = migrar_revision(revision, ids, fuera, prop)

    p_fu = ruta("data/fuentes.yaml")
    with open(p_fu, encoding="utf-8") as f:
        fuentes_txt, n_fu = migrar_fuentes_texto(f.read(), prop)

    p_li = ruta("data/listas_anuales.json")
    listas = json.load(open(p_li, encoding="utf-8")) if os.path.exists(p_li) else {}
    n_li = 0
    for anio in listas.values():
        for d in anio.values():
            nuevas = _nuevas_familias(d.get("familias") or [], [], prop)
            if nuevas != (d.get("familias") or []):
                d["familias"], n_li = nuevas, n_li + 1

    p_es = ruta("data/estado_fuentes.json")
    estado = json.load(open(p_es, encoding="utf-8")) if os.path.exists(p_es) else {}
    n_es = 0
    for fid, x in (estado.get("fuentes") or {}).items():
        if x.get("familia") and x["familia"] not in ("todas", "ninguna"):
            nueva = familia_fuente(fid, x["familia"], prop)
            if nueva != x["familia"]:
                x["familia"], n_es = nueva, n_es + 1

    n_subs = sum(len(g) for f in familias.values() for g in f["grupos"].values())
    print(f"taxonomía: {len(familias)} familias, {n_subs} subgéneros (antes {len(tax['familias'])} y {len(viejos)}); "
          f"etiquetas trasladadas {n_map}; muestra revisada {n_rev} filas; fuentes {n_fu}; listas {n_li}; estado {n_es}")
    if probar:
        return 0
    with open(ruta(RUTA_TAX), "w", encoding="utf-8") as f:
        f.write(nuevo_tax)
    for p, campos, filas in ((p_map, campos_map, mapeo), (p_rev, campos_rev, revision)):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=campos)            # como los escribe clasificar (fin de línea \r\n)
        w.writeheader()
        w.writerows(filas)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(buf.getvalue())
    with open(p_fu, "w", encoding="utf-8") as f:
        f.write(fuentes_txt)
    if listas:
        with open(p_li, "w", encoding="utf-8") as f:
            json.dump(listas, f, ensure_ascii=False, indent=1)
    if estado:
        with open(p_es, "w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=1)
    print("escrito. Ahora: python -m scraper.pipeline --desde=enriquecer")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
