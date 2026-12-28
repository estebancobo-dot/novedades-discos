"""N9.643: las listas de fin de año, cada una con su medio, su título, su género y su fichero. Reglas en data/listas_fin_de_anio.yaml."""
from __future__ import annotations

import difflib
import json
import os
import re
from collections import Counter, defaultdict

from ..ficheros import escribir
from ..util import LETRAS, clave_nombre, normalizar
from .comun import clave_archivo
from .portadas import con_tono
from .resenas import _clave_disco, listas_por_medio


class DeLaWeb:
    """El disco nuestro que es cada entrada de una lista, aunque la lista lo escriba de otra manera (N9.665): el mismo título con parte del artista («Robert Plant with
    Suzi Dian» y «Robert Plant») o el mismo artista con el título casi igual («Eight» y «Ei8ht»), nunca si cambia un número."""

    def __init__(self, discos: list[dict], parecido: float = 0.8):
        self.parecido, self.exacto, self.titulo, self.artista = parecido, {}, defaultdict(list), defaultdict(list)
        for d in discos:
            artista, titulo = ((d.get(k) or "").translate(LETRAS) for k in ("artista", "titulo"))      # «Hataałii» y «Hataalii», «Yıldırım» y «Yildirim»
            a, t = _clave_disco(artista, titulo)
            self.exacto[a, t] = d
            self.titulo[t].append((self._nombres(artista), d))
            self.artista[clave_nombre(artista)].append((clave_nombre(titulo), d))

    @staticmethod
    def _nombres(artista) -> set:
        return {*re.sub(r"\W", " ", normalizar(artista or "")).split()} - {"the", "and", "with", "feat", "x"}

    def __call__(self, artista: str, titulo: str, anio: str = "") -> dict | None:
        artista, titulo = (artista or "").translate(LETRAS), (titulo or "").translate(LETRAS)
        a, t = _clave_disco(artista, titulo)
        if d := self.exacto.get((a, t)):
            return d
        vale = lambda d: not anio or abs(int((d.get("fecha") or anio)[:4]) - int(anio)) <= 1
        nombres = self._nombres(artista)
        if len(t) > 1 and nombres:
            for suyos, d in self.titulo.get(t, ()):
                if suyos and (suyos <= nombres or nombres <= suyos) and vale(d):
                    return d
        n, numeros = clave_nombre(titulo), re.compile(r"\d+")
        for otro, d in self.artista.get(clave_nombre(artista), ()):
            if min(len(n), len(otro)) >= 4 and vale(d) and difflib.SequenceMatcher(None, n, otro).ratio() >= self.parecido and (numeros.findall(n) == numeros.findall(otro) or not (numeros.search(n) and numeros.search(otro))):
                return d
        return None


def partes(nombre: str, cfg: dict) -> dict:
    """«Carl Wilson: Slate: The Best Music of 2025» → {c: Carl Wilson, m: Slate, t: The Best Music of 2025}."""
    trozos = re.split(r":\s+", nombre)
    critico = ""
    if len(trozos) >= 3 and trozos[0] not in (cfg.get("no_son_criticos") or []):
        critico, trozos = trozos[0], trozos[1:]
    elif trozos[0] in (cfg.get("criticos") or []):
        critico, trozos = trozos[0], ["", *trozos[1:]]
    if len(trozos) > 1:
        medio, titulo = trozos[0], ": ".join(trozos[1:])
    else:
        medio, _, titulo = nombre.partition(" – ")
    for x in cfg.get("quitar_del_titulo") or []:
        titulo = titulo.replace(x, "")
    return {**({"c": critico} if critico else {}), "m": medio.strip(), "t": titulo.strip()}


def genero(p: dict, familias: Counter, n: int, cfg: dict) -> str:
    """Familia de una lista, o "" si es de música en general."""
    de_medio = cfg.get("medios_de_genero") or {}
    for palabra, fam in cfg.get("palabras_de_genero") or []:
        if re.search(rf"\b{re.escape(palabra)}\b", p["t"], re.I) and not (p["m"] in de_medio and palabra == "metal"):
            return fam
    if p["m"] in de_medio:
        return de_medio[p["m"]]
    rep = cfg.get("reparto") or {}
    if n >= int(rep.get("minimo_discos", 8)) and familias:
        fam, k = familias.most_common(1)[0]
        if k / n >= float(rep.get("parte", 0.85)) and fam not in (rep.get("sin") or []):
            return fam
    return ""


def repetidas(entradas: dict, cfg: dict) -> dict[str, str]:
    """{nombre que sobra: nombre que se queda}: la misma lista del mismo medio, leída en su web y en la recopilación. Se queda la que trae los puestos y, si no, la más larga."""
    por = {}
    for li in listas_por_medio(entradas):
        p = partes(li["n"], cfg)
        if not p.get("c"):
            por.setdefault(re.sub(r"^the | magazine$|\W", "", p["m"].lower()), []).append((li["n"], bool(li.get("o")), {_clave_disco(*d[:2]) for d in li["d"]}))
    fuera = {}
    for ls in por.values():
        ls.sort(key=lambda x: (not x[1], -len(x[2]), x[0]))
        for i, (n, _, ds) in enumerate(ls):
            for queda, _, suyos in ls[:i]:
                if queda not in fuera and ds and len(ds & suyos) >= float(cfg.get("repetida", 0.6)) * min(len(ds), len(suyos)):
                    fuera[n] = queda
                    break
    return fuera


def titulos_propios(listas: dict, discos: list[dict], cfg: dict) -> int:
    """«Mason Via – Self-Titled» es «Mason Via – Mason Via»: con su título de verdad se une a la entrada que ya hubiera y se reconoce como disco de la web. Devuelve cuántas cambió."""
    asi, n = {x.lower() for x in cfg.get("se_llama_como_el_artista") or []}, 0
    nuestros = {(_clave_disco(d.get("artista"), d.get("titulo")), (d.get("fecha") or "")[:4]): d for d in discos}
    for anio, entradas in listas.items():
        for k in [k for k, e in entradas.items() if e["titulo"].strip().lower() in asi]:
            e = entradas[k]
            e["titulo"], clave = e["artista"], _clave_disco(e["artista"], e["artista"])
            otra = next((x for x in entradas.values() if x is not e and _clave_disco(x["artista"], x["titulo"]) == clave), None)
            if otra:
                otra["listas"] = list(dict.fromkeys([*otra.get("listas", []), *e.get("listas", [])]))
                otra["puestos"] = {**(e.get("puestos") or {}), **(otra.get("puestos") or {})}
                del entradas[k]
            if d := nuestros.get((clave, anio)):
                d["listas_anuales"] = list(dict.fromkeys([*(d.get("listas_anuales") or []), *e["listas"]]))
            n += 1
    return n


def quitar_repetidas(listas: dict, discos: list[dict], cfg: dict) -> int:
    """Una lista leída por dos sitios cuenta una vez, en las listas del año y en cada disco («en 70 listas»)."""
    todas = {}
    for anio, entradas in listas.items():
        fuera = todas[anio] = repetidas(entradas, cfg)
        for e in entradas.values() if fuera else ():
            for viejo, queda in fuera.items():
                if (pu := e.get("puestos") or {}).get(viejo) is not None:
                    pu.setdefault(queda, pu[viejo])
            e["listas"] = list(dict.fromkeys(fuera.get(n, n) for n in e.get("listas") or []))
    for d in discos:
        if d.get("listas_anuales") and (fuera := todas.get((d.get("fecha") or "")[:4])):
            d["listas_anuales"] = list(dict.fromkeys(fuera.get(n, n) for n in d["listas_anuales"]))
    return sum(map(len, todas.values()))


def apuntar_en_discos(listas: dict, discos: list[dict]) -> int:
    """N9.665: cada disco lleva todas las listas en las que sale, también las que lo escriben de otra manera. Devuelve cuántos discos ganan alguna."""
    nuestros, ganan = DeLaWeb(discos), set()
    for anio, entradas in listas.items():
        for e in entradas.values():
            d = nuestros(e["artista"], e["titulo"], anio)
            if d and (faltan := [n for n in e.get("listas") or [] if n not in (d.get("listas_anuales") or [])]) and abs(int((d.get("fecha") or anio)[:4]) - int(anio)) <= 1:
                d["listas_anuales"] = [*(d.get("listas_anuales") or []), *faltan]
                ganan.add(d["id"])
    return len(ganan)


def listas_de_otro_anio(listas: dict, indice: list[dict]) -> dict[str, dict[str, str]]:
    """{disco: {posición en sus `listas`: año}}: los de fines de 2025 salen en listas de 2026, y sin el año de la lista su enlace llevaba a una que no existe (63 de 10.563, 28-dic).
    `indice`: discos con sus listas por su nombre."""
    anios: dict[str, set[str]] = {}
    for anio, entradas in listas.items():
        for e in entradas.values():
            for n in e.get("listas") or []:
                anios.setdefault(n, set()).add(anio)
    otras = {}
    for d in indice:
        suyo = d["fecha"][:4]
        if fuera := {str(i): min(a, key=lambda x: (abs(int(x) - int(suyo)), x)) for i, n in enumerate(d["listas"]) if (a := anios.get(n)) and suyo not in a}:
            otras[d["id"]] = fuera
    return otras


def _escribir_lista(dir_listas: str, nombre: str, ficha: dict, discos: list, suyos: list) -> None:
    """`d`: sus discos ([artista, título, id si está en la web, en cuántas listas (solo en la suma)]); `x`: los que están, como en el índice, para pintar sus tarjetas sin pedir nada más."""
    d = [[a, t, x["id"] if x else "", *resto] if x or resto else [a, t] for (a, t, *resto), x in zip(discos, suyos)]
    with escribir(os.path.join(dir_listas, f"{nombre}.json")) as f:
        f.write(json.dumps({**ficha, "n": len(d), "h": sum(map(bool, suyos)), "d": d, "x": con_tono([x for x in suyos if x])}, ensure_ascii=False, separators=(",", ":")))


def _sumas(dir_listas: str, anio: str, entradas: dict, nuestros: DeLaWeb, cfg: dict) -> list[str]:
    """Los discos que salen en más listas: de todas (<año>-suma.json) y de cada familia, de los que se sabe (<año>-suma-<familia>.json). Devuelve las familias que tienen."""
    tope, minimo, de = int(cfg.get("suma", 100)), int(cfg.get("suma_minimo", 8)), {"todas": []}
    for e in sorted((e for e in entradas.values() if len(e.get("listas") or []) > 1), key=lambda e: (-len(e["listas"]), e["artista"].lower(), e["titulo"].lower())):
        x = nuestros(e["artista"], e["titulo"], anio)
        for f in dict.fromkeys(["todas", *((x or e).get("familias") or [])]):
            de.setdefault(f, []).append(((e["artista"], e["titulo"], len(e["listas"])), x))
    hay = [f for f, l in de.items() if l and (f == "todas" or len(l) >= minimo)]
    for f in hay:
        l = de[f][:tope]
        _escribir_lista(dir_listas, f"{anio}-suma" + ("" if f == "todas" else f"-{f}"), {"g": f} if f != "todas" else {}, [d for d, _ in l], [x for _, x in l])
    return hay


def ficheros_listas(dir_listas: str, listas: dict, indice: list[dict], cfg: dict) -> dict[str, int]:
    """data/listas/<año>.json (el índice: cada lista con cuatro portadas) y data/listas/<año>-<lista>.json (sus discos). Devuelve {año: nº de listas}."""
    nuestros = DeLaWeb(indice)
    cuantas = {}
    for anio, entradas in listas.items():
        ls, vistos, usadas = [], set(), Counter()
        for li in listas_por_medio(entradas):
            p = partes(li["n"], cfg)
            suyos = [nuestros(*d[:2], anio) for d in li["d"]]
            hay = [x for x in suyos if x]
            fam = genero(p, Counter(f for x in hay for f in x.get("familias") or []), len(hay), cfg)
            k = base = clave_archivo(li["n"])[:80]      # la misma cuenta hace la web para ir de un disco a la lista (claveLista)
            i = 2
            while k in vistos:
                k, i = f"{base}-{i}", i + 1
            vistos.add(k)
            premio = p["m"] in (cfg.get("premios") or [])
            # las portadas de la tarjeta: las que menos han salido en las de antes (los mismos cuatro discos encabezan muchas) y, de esas, los más conocidos
            caras = sorted((x for x in hay if x.get("portada")), key=lambda x: (usadas[x["id"]], -(x.get("fama") or 0)))[:4]
            usadas.update(x["id"] for x in caras)
            ficha = {"k": k, **p, **({"g": fam} if fam else {}), **({"p": 1} if premio else {})}
            ls.append({**ficha, "n": len(li["d"]), "h": len(hay), "f": [x["portada"] for x in caras]})
            _escribir_lista(dir_listas, f"{anio}-{k}", {**ficha, **({"o": 1} if li.get("o") else {})}, [d[:2] for d in li["d"]], suyos)
        if not ls:
            continue
        with escribir(os.path.join(dir_listas, f"{anio}.json")) as f:
            f.write(json.dumps({"l": sorted(ls, key=lambda x: (-x["h"], -x["n"], x["k"])), "s": _sumas(dir_listas, anio, entradas, nuestros, cfg)}, ensure_ascii=False, separators=(",", ":")))
        cuantas[anio] = len(ls)
    return cuantas
