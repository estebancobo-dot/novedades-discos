"""Mapeo automático de etiquetas:  python -m scraper.mapear [--max=N] [--sin-llm]

Primero, si hay clave de la API de Anthropic, un LLM (scraper.llm) resuelve las pendientes.
Después, para cada etiqueta que siga "pendiente" en data/mapeo_etiquetas.csv (o todas, sin clave):
  1. busca en Wikidata un elemento que sea un género musical con ese nombre;
  2. sube por "subclase de" (P279) hasta 3 niveles;
  3. el primer antepasado cuyo nombre o alias sea un alias de data/taxonomia.yaml da el
     subgénero (p. ej. "nordicana" → americana; "blackgaze" → black metal / shoegaze).
Si es un género pero no llega a nada de la taxonomía queda "ninguno" (con la cadena en la
nota, para que se pueda proponer como subgénero). Si no es un género (ciudades, personas,
sellos…) queda "ninguno". Si Wikidata no responde, la etiqueta sigue "pendiente".
Nunca se crean subgéneros: solo se apunta a los que ya existen."""
from __future__ import annotations

import datetime as dt
import re
import json
import sys
import urllib.parse

from .clasificar import Taxonomia, cargar_mapeo, guardar_mapeo
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Bloqueado, Navegador
from .llm import MapeadorLLM
from .util import normalizar

API = "https://www.wikidata.org/w/api.php?format=json&"
GENERO_MUSICAL = {"Q188451", "Q105540327"}     # "género musical" y "género de música popular"
PROFUNDIDAD = 3


class Wikidata:
    def __init__(self, nav):
        self.nav = nav
        self.entidades: dict[str, dict] = {}

    def _json(self, params: dict) -> dict | None:
        try:
            r = self.nav.get(API + urllib.parse.urlencode(params), acepta="application/json")
        except (Bloqueado, ConnectionError):
            return None
        if r.estado != 200:
            return None
        try:
            return json.loads(r.texto)
        except ValueError:
            return None

    def buscar(self, texto: str) -> list[dict] | None:
        d = self._json({"action": "wbsearchentities", "search": texto, "language": "en", "type": "item", "limit": 7})
        return None if d is None else d.get("search", [])

    def entidades_de(self, ids: list[str]) -> bool:
        faltan = [i for i in ids if i not in self.entidades]
        for k in range(0, len(faltan), 50):
            d = self._json({"action": "wbgetentities", "ids": "|".join(faltan[k:k + 50]),
                            "props": "labels|aliases|claims|descriptions", "languages": "en"})
            if d is None:
                return False
            self.entidades.update(d.get("entities", {}))
        return True


def _ids(entidad: dict, prop: str) -> list[str]:
    out = []
    for c in entidad.get("claims", {}).get(prop, []):
        v = (((c.get("mainsnak") or {}).get("datavalue") or {}).get("value") or {})
        if isinstance(v, dict) and v.get("id"):
            out.append(v["id"])
    return out


def _nombres(entidad: dict) -> list[str]:
    nombres = [(entidad.get("labels", {}).get("en") or {}).get("value", "")]
    nombres += [a.get("value", "") for a in entidad.get("aliases", {}).get("en", [])]
    return [n for n in nombres if n]


def es_genero(entidad: dict) -> bool:
    if set(_ids(entidad, "P31")) & GENERO_MUSICAL:
        return True
    desc = (entidad.get("descriptions", {}).get("en") or {}).get("value", "").lower()
    return "genre" in desc and ("music" in desc or "rock" in desc or "metal" in desc or "folk" in desc)


def subgeneros_de(entidad: dict, tax: Taxonomia) -> set[str]:
    subs = set()
    for n in _nombres(entidad):
        subs |= tax.alias.get(normalizar(n), set())
    return subs


def resolver(etiqueta: str, wd: Wikidata, tax: Taxonomia) -> tuple[str, str] | None:
    """(subgéneros separados por '|' o 'ninguno', nota) — None si Wikidata no responde."""
    cand = wd.buscar(etiqueta)
    if cand is None:
        return None
    n_et = normalizar(etiqueta)
    # solo elementos cuyo nombre o alias coincide con la etiqueta (evita "Heart" el grupo, etc.)
    ids = [c["id"] for c in cand if normalizar(c.get("label", "")) == n_et
           or any(normalizar(a) == n_et for a in c.get("aliases", []) or [])
           or normalizar((c.get("match") or {}).get("text", "")) == n_et]
    if not ids:
        return "ninguno", "automático: Wikidata no tiene un elemento con ese nombre"
    if not wd.entidades_de(ids):
        return None
    generos = [wd.entidades[i] for i in ids if i in wd.entidades and es_genero(wd.entidades[i])]
    if not generos:
        return "ninguno", "automático: en Wikidata no es un género musical (lugar, persona, sello, tema…)"
    g = generos[0]
    nombre_g = _nombres(g)[0] if _nombres(g) else g.get("id", "")
    nivel, vistos, camino = [g], {g.get("id")}, {g.get("id"): nombre_g}
    for _ in range(PROFUNDIDAD + 1):
        encontrados: set[str] = set()
        via = []
        for e in nivel:
            s = subgeneros_de(e, tax)
            if s:
                encontrados |= s
                via.append(camino.get(e.get("id"), ""))
        if encontrados:
            return "|".join(sorted(encontrados)), f"automático (Wikidata {g.get('id')}): {nombre_g} → {', '.join(via)}"
        padres = [p for e in nivel for p in _ids(e, "P279") if p not in vistos]
        if not padres:
            break
        if not wd.entidades_de(padres):
            return None
        siguiente = []
        for p in padres:
            vistos.add(p)
            if p in wd.entidades:
                siguiente.append(wd.entidades[p])
                camino[p] = (_nombres(wd.entidades[p]) or [p])[0]
        nivel = siguiente
    cadena = " → ".join(list(camino.values())[:5])
    return "ninguno", f"automático: género fuera de la taxonomía (Wikidata {g.get('id')}: {cadena})"


def tiene_palabra_de_genero(etiqueta: str, tax: Taxonomia, extra: list[str]) -> bool:
    """¿Contiene alguna palabra que nombre un género? (las de los alias y genéricas de la
    taxonomía + 'palabras_de_genero' de taxonomia.yaml, también como trozo: "deathcore", "noisegaze").
    Sin ninguna, la etiqueta es casi siempre un nombre de músico, grupo, disco, sello o lugar."""
    n = normalizar(etiqueta).replace("#", " ")
    palabras = set(re.findall(r"[a-z0-9&'\-]+", n))
    voc = {w for a in list(tax.alias) + list(tax.genericas) for w in a.split() if len(w) >= 3} | set(extra)
    voc -= {"the", "and", "new", "music", "band", "style", "sound", "old", "school", "modern", "contemporary", "time", "way"}
    if palabras & voc:
        return True
    pegado = n.replace(" ", "")
    return any(r in pegado for r in ("core", "wave", "gaze", "grass", "metal", "rock", "punk", "folk", "blues",
                                     "pop", "jazz", "soul", "funk", "tronic", "psych", "goth", "doom", "thrash", "grind"))


def auditar_regla_ninguno(mapeo: dict, tax: Taxonomia, extra: list[str]) -> list[str]:
    """T-M1: etiquetas que la regla «sin palabra de género» dejó en «ninguno» (origen `regla`) y que hoy SÍ llevan una palabra de género
    (porque el vocabulario creció) o que la regla de palabras resuelve: son los falsos «ninguno» que se pierden en silencio."""
    return sorted(k for k, v in mapeo.items() if v.get("origen") == "regla" and v.get("subgenero") == "ninguno"
                  and (tiene_palabra_de_genero(v["etiqueta"], tax, extra) or por_palabras(v["etiqueta"], tax)))


def por_palabras(etiqueta: str, tax: Taxonomia) -> str | None:
    """Subgénero cuando la etiqueta contiene, como palabras enteras, un alias único de la taxonomía
    («Finnish Death Metal» → death-metal; «female fronted punk» → punk). Gana el alias más largo; si
    dos subgéneros empatan o el alias es ambiguo, no responde. Medida (8-dic-2026) contra las 3.021
    respuestas que dio Claude: acierta 329, falla 43 (88 %) y responde al 56 %; ver tests/test_mapear_palabras.py."""
    tk = normalizar(etiqueta).replace("#", " ").split()
    if not tk or len(tk) > 6:
        return None
    for largo in range(len(tk), 0, -1):
        hallados = {next(iter(tax.alias[a])) for i in range(len(tk) - largo + 1)
                    for a in [" ".join(tk[i:i + largo])] if a in tax.alias and len(tax.alias[a]) == 1}
        if hallados:
            return next(iter(hallados)) if len(hallados) == 1 else None
    return None


def generica_de(etiqueta: str, nota: str, tax: Taxonomia, por_cadena: bool = True) -> str | None:
    """N9.102-2.1: familia si la etiqueta es una GENÉRICA de familia aunque se marcara «ninguno» (el mapeo la marcó antes de que
    la taxonomía la conociera o Wikidata la dejó «fuera de la taxonomía»). Tres vías, todas con datos que ya tenemos:
      1. la propia etiqueta es una genérica de la taxonomía («blues», «metal», «indie»);
      2. lo es sin el sufijo «music» («country music», «alternative music»);
      3. (Wikidata) su primer antepasado en la cadena es una genérica: «American metal → metal music → …» → metal."""
    n = normalizar(etiqueta)
    if n in tax.genericas:
        return tax.genericas[n]
    if n.endswith(" music") and n[:-6].strip() in tax.genericas:
        return tax.genericas[n[:-6].strip()]
    if por_cadena and nota.startswith("automático: género fuera de la taxonomía") and "→" in nota:
        cadena = [c.strip() for c in nota.split(":", 2)[-1].split("→")]
        if len(cadena) > 1 and normalizar(cadena[1]) in tax.genericas:
            return tax.genericas[normalizar(cadena[1])]
    return None


def tipo_de(fila: dict, tax: Taxonomia, por_cadena: bool = True) -> tuple[str, str]:
    """(tipo, familia) de una fila del mapeo. tipo ∈ subgenero | generica | ajeno | entidad | ruido | ninguno | pendiente
    (data/clasificacion.yaml → mapeo.tipos). «familia» solo para «generica»."""
    sub = fila.get("subgenero") or "pendiente"
    if sub == "pendiente":
        return "pendiente", ""
    if sub != "ninguno":
        return "subgenero", ""
    nota = fila.get("nota") or ""
    fam = generica_de(fila.get("etiqueta", ""), nota, tax, por_cadena)
    if fam:
        return "generica", fam
    if nota.startswith("automático: género fuera de la taxonomía"):
        return "ajeno", ""
    if "no es un género musical" in nota:
        return "entidad", ""
    if fila.get("origen") == "regla":
        return "ruido", ""
    return "ninguno", ""


def completar_mapeo(mapeo: dict, tax: Taxonomia) -> int:
    """Rellena tipo, familia y confianza de las filas (idempotente; las de origen «manual» no se tocan). → filas cambiadas.
    La confianza solo se escribe donde está medida (clasificacion.yaml → mapeo.confianza_por_origen); si no, queda vacía."""
    cfg = tax.politica.get("mapeo") or {}
    por_cadena = bool(cfg.get("generica_por_cadena_wikidata", True))
    conf = cfg.get("confianza_por_origen") or {}
    cambios = 0
    for n, f in mapeo.items():
        if f.get("origen") == "manual" and f.get("tipo"):
            continue
        tipo, fam = tipo_de(f, tax, por_cadena)
        nueva = f.get("confianza", "")
        if not nueva:
            if tipo == "generica" and normalizar(f.get("etiqueta", "")) in tax.genericas:
                nueva = conf.get("taxonomia", "")
            elif tipo in ("subgenero", "ajeno", "entidad", "ruido", "ninguno") and f.get("origen") in conf:
                nueva = conf[f["origen"]]
        try:
            nueva = "" if nueva == "" else f"{float(nueva):g}"
        except ValueError:
            nueva = ""
        if (f.get("tipo"), f.get("familia", ""), f.get("confianza", "")) != (tipo, fam, nueva):
            f["tipo"], f["familia"], f["confianza"] = tipo, fam, nueva
            cambios += 1
    return cambios


def reabrir_baja_confianza(mapeo: dict, minimo: float) -> int:
    """N9.102-2.2: lo que respondió el LLM con confianza menor que `minimo` vuelve a «pendiente» para rehacerse."""
    n = 0
    for f in mapeo.values():
        try:
            c = float(f.get("confianza") or "")
        except ValueError:
            continue
        if f.get("origen") == "llm" and f["subgenero"] != "pendiente" and c < minimo:
            f.update({"subgenero": "pendiente", "tipo": "pendiente", "familia": "", "confianza": "", "origen": "",
                      "nota": "rehacer: confianza del LLM menor de %g" % minimo})
            n += 1
    return n


def reabrir_ninguno_wikidata(mapeo: dict, cfg: dict, hoy: dt.date) -> int:
    """T-M3: una respuesta negativa de Wikidata no es definitiva: pasados `reintento_ninguno_wikidata_dias` vuelve a
    «pendiente», como mucho `reintento_ninguno_maximo` por ejecución (las más viejas primero). Las de origen «regla» no."""
    dias, tope = int(cfg.get("reintento_ninguno_wikidata_dias", 180)), int(cfg.get("reintento_ninguno_maximo", 200))
    if dias <= 0 or tope <= 0:
        return 0
    limite = (hoy - dt.timedelta(days=dias)).isoformat()
    viejas = sorted((k for k, v in mapeo.items() if v["subgenero"] == "ninguno" and v.get("origen") == "wikidata"
                     and v.get("fecha") and v["fecha"] < limite), key=lambda k: mapeo[k]["fecha"])[:tope]
    for k in viejas:
        mapeo[k]["subgenero"] = "pendiente"
    return len(viejas)


def main(args: list[str] | None = None) -> int:
    args = sys.argv[1:] if args is None else args
    config = cargar_config()
    maximo = int(next((a.split("=", 1)[1] for a in args if a.startswith("--max=")), 1000))
    tax = Taxonomia(cargar_yaml(config["rutas"]["taxonomia"]))
    p = ruta(config["rutas"]["mapeo_etiquetas"])
    mapeo = cargar_mapeo(p)
    hoy = dt.date.today().isoformat()
    rebajadas = reabrir_baja_confianza(mapeo, float((tax.politica.get("mapeo") or {}).get("rehacer_bajo", 0)))
    if rebajadas:
        print(f"Confianza baja del LLM: {rebajadas} respuestas vuelven a pendiente para rehacerse")
    reabiertas = reabrir_ninguno_wikidata(mapeo, (config.get("mapear") or {}), dt.date.today())
    if reabiertas:
        print(f"Reintento escalonado: {reabiertas} «ninguno» de Wikidata con respuesta vieja vuelven a pendiente")
    pend = sorted((k for k, v in mapeo.items() if v["subgenero"] == "pendiente"),
                  key=lambda k: -int(mapeo[k].get("veces") or 0))[:maximo]
    # 0) Regla sin coste: sin ninguna palabra de género → "ninguno" (nombres, títulos, sellos, lugares).
    #    Revisada a mano en una muestra (28-nov-2026): 3202 de 3776 etiquetas, sin errores en la muestra.
    reglas = cargar_yaml(config["rutas"]["taxonomia"]).get("reglas") or {}
    extra = [str(x) for x in reglas.get("palabras_de_genero", [])] + [str(x) for x in (config.get("reglas") or {}).get("palabras_de_genero_extra", [])]
    if "--auditar" in args:      # T-M1: devuelve a «pendiente» los falsos «ninguno» (solo lecturas; no llama a ningún servicio)
        malos = auditar_regla_ninguno(mapeo, tax, extra)
        for k in malos:
            mapeo[k].update({"subgenero": "pendiente", "origen": "", "nota": "auditoría: la regla «sin palabra de género» se equivocó"})
        if malos:
            guardar_mapeo(p, mapeo)
        print(f"Auditoría de la regla «sin palabra de género»: {len(malos)} falsos «ninguno» devueltos a pendiente: {', '.join(malos[:20])}")
        return 0
    if reglas.get("ninguno_sin_palabra_de_genero", True):
        por_regla = [k for k in pend if not tiene_palabra_de_genero(mapeo[k]["etiqueta"], tax, extra)]
        for k in por_regla:
            mapeo[k].update({"subgenero": "ninguno", "origen": "regla", "fecha": hoy,
                             "nota": "sin palabra de género: nombre, título, lugar o sello (regla automática)"})
        if por_regla:
            guardar_mapeo(p, mapeo)
        print(f"Regla sin palabra de género: {len(por_regla)} etiquetas → ninguno")
        pend = [k for k in pend if mapeo[k]["subgenero"] == "pendiente"]
    # 0b) Alias de la taxonomía como palabras enteras dentro de la etiqueta (sin coste, sin red)
    por_pal = {k: por_palabras(mapeo[k]["etiqueta"], tax) for k in pend}
    por_pal = {k: v for k, v in por_pal.items() if v}
    for k, sub in por_pal.items():
        mapeo[k].update({"subgenero": sub, "origen": "palabras", "fecha": hoy,
                         "nota": "alias de la taxonomía dentro de la etiqueta (regla automática)"})
    if por_pal:
        guardar_mapeo(p, mapeo)
    print(f"Regla de palabras: {len(por_pal)} etiquetas → subgénero")
    pend = [k for k in pend if mapeo[k]["subgenero"] == "pendiente"]
    # 1) LLM (Claude), solo si hay clave: entiende jerga y variantes que Wikidata no tiene
    cfg_llm = (config.get("enriquecimiento") or {}).get("llm") or {}
    if MapeadorLLM.disponible(cfg_llm) and "--sin-llm" not in args:
        llm = MapeadorLLM(cfg_llm, tax, cargar_yaml(config["rutas"]["taxonomia"]))
        maximo_llm = int(cfg_llm.get("max_etiquetas_por_ejecucion", 600))
        por_etiqueta = {mapeo[k]["etiqueta"]: k for k in pend[:maximo_llm]}
        respuestas = llm.mapear(list(por_etiqueta))
        for et, (sub, nota) in respuestas.items():
            mapeo[por_etiqueta[et]].update({"subgenero": sub, "origen": "llm", "fecha": hoy,
                                            "nota": (nota + " · " if nota else "") + f"automático ({llm.modelo})"})
        guardar_mapeo(p, mapeo)
        print(f"LLM ({llm.modelo}): {len(respuestas)} etiquetas · {llm.uso}" + (f" · error: {llm.error}" if llm.error else ""))
        pend = [k for k in pend if mapeo[k]["subgenero"] == "pendiente"]
    else:
        print("LLM: apagado en la configuración o sin clave (Claude entra por el workflow); se usa solo Wikidata"
              if not (cfg_llm.get("activo", True)) else "LLM: sin clave configurada (Claude entra por el workflow); se usa solo Wikidata")
    # 2) Wikidata para lo que quede
    wd = Wikidata(Navegador(config, RAIZ))
    hechas = sin_respuesta = con_sub = 0
    for k in pend:
        r = resolver(mapeo[k]["etiqueta"], wd, tax)
        if r is None:
            sin_respuesta += 1
            if sin_respuesta >= 5 and hechas == 0:
                break                 # Wikidata no responde: se deja para la próxima vez
            continue
        sub, nota = r
        mapeo[k].update({"subgenero": sub, "origen": "wikidata", "fecha": hoy, "nota": nota})
        hechas += 1
        con_sub += sub != "ninguno"
        if hechas % 50 == 0:
            guardar_mapeo(p, mapeo)
            print(f"  {hechas}/{len(pend)} etiquetas", flush=True)
    completar_mapeo(mapeo, tax)          # tipo / familia / confianza de lo recién resuelto
    guardar_mapeo(p, mapeo)
    quedan = sum(1 for v in mapeo.values() if v["subgenero"] == "pendiente")
    print(f"Etiquetas resueltas: {hechas} ({con_sub} a un subgénero) · sin respuesta: {sin_respuesta} · pendientes: {quedan}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
