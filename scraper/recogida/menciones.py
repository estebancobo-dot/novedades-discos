"""Emparejar un titular («Marcus King … ‘Darling Blue’») con el disco del que habla."""
from __future__ import annotations

import datetime as dt
import re
from collections import defaultdict

from ..util import normalizar


def indexar_discos(discos: list[dict], corto: str | None = None) -> dict:
    """Índice por primera palabra del artista normalizado: {palabra: [(artista, título, disco, posición)]}.
    Se normaliza cada disco una sola vez (antes, dos `normalizar` por disco y por mención: 1,3 millones de llamadas).
    Con `corto` (reglas.artista_corto) añade otro por la primera palabra del título, con el artista entero y sin lo que sobra: «Jesse Sykes», «Marcus King»."""
    indice: dict[str, list[tuple]] = defaultdict(list)
    for pos, d in enumerate(discos):
        na, nt = normalizar(d["artista"]), normalizar(d["titulo"])
        if len(na) >= 3 and len(nt) >= 3:
            indice[na.split(" ")[0]].append((na, nt, d, pos))
            if corto:
                nc = normalizar(re.sub(corto, "", d["artista"]))
                indice["titulo", nt.split(" ")[0]].append((na, nc if " " in nc else na, nt, d))
    return indice


_RX_COMILLAS = re.compile(r"[‘'“\"](.+?)(?:[,.]?[’'”\"](?=\W|$)|$)")


def _por_titulo_entre_comillas(texto: str, ta: str, indice: dict, fecha: str | None) -> dict | None:
    """N9.81-F2-17: el titular dice el título entre comillas y al artista por su nombre corto («Marcus King … ‘Darling Blue’», firmado The Marcus King Band),
    o el artista entero y el título abreviado («Murry Hammond … ‘Trail Songs’»: Trail Songs of the Deep). Solo con la reseña cerca de la salida."""
    for q in _RX_COMILLAS.findall(texto) if fecha else ():
        nq = normalizar(q)
        for na, nc, nt, d in indice.get(("titulo", nq.split(" ")[0]), ()):
            if len(d.get("fecha") or "") != 10:
                continue
            dias = abs((dt.date.fromisoformat(fecha) - dt.date.fromisoformat(d["fecha"])).days)
            breve, largo = sorted((nq, nt), key=len)
            abreviado = " " in breve and largo.startswith(breve + " ") and not re.search(r"\d{4}", largo[len(breve):])      # con un año detrás es otro disco (un concierto)
            if (nq == nt and dias <= 120 and f" {nc} " in ta) or (abreviado and dias <= 60 and f" {na} " in ta):
                return d
    return None


def _nombra_al_homonimo(t: str, nombre: str, disco: dict, fecha: str | None, dias: int = 60) -> bool:
    """N9.594: un disco que se llama como su grupo («TEN», «Nite», «The Rose») necesita más que el nombre suelto en el titular («Celebrates Ten Years»):
    que salga dos veces, que diga «self-titled» o que acabe en «on NOMBRE (album review)»; y la reseña, cerca de la salida."""
    if fecha and disco.get("fecha") and disco.get("fecha_exacta", True) \
            and abs((dt.date.fromisoformat(fecha) - dt.date.fromisoformat(disco["fecha"])).days) > dias:
        return False
    n = re.escape(nombre)
    return len(re.findall(rf"(?<= ){n}(?= )", t)) > 1 or re.search(rf" (self titled|eponymous) | on {n} (album review )?$", t) is not None


def emparejar_mencion(texto: str | None, indice: dict[str, list[tuple]], fecha: str | None = None) -> dict | None:
    """Disco cuyo artista y título normalizados aparecen enteros (como palabras) en el titular. Si encajan varios,
    el de nombre más largo (el más específico) y, a igualdad, el primero de la lista. El artista también vale en posesivo («Ghost Wolf’s Iron Gold»)."""
    t = f" {normalizar(texto)} "
    ta = t + normalizar(re.sub(r"['’`]s\b", "", texto or "")) + " "
    mejor = None
    for palabra in set(ta.split()):
        for na, nt, d, pos in indice.get(palabra, ()):
            if f" {na} " in ta and f" {nt} " in t and (na != nt or _nombra_al_homonimo(t, na, d, fecha)):
                clave = (-(len(na) + len(nt)), pos)
                if mejor is None or clave < mejor[0]:
                    mejor = (clave, d)
    return mejor[1] if mejor else _por_titulo_entre_comillas(texto or "", ta, indice, fecha)
