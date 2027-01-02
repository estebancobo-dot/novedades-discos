"""Lo que se llama por su nombre en miles de fichas se guarda una vez (N9.692): data/medios_vistos.json (cada revista o web con críticas) y data/listas_vistas.json (cada lista de lo mejor del año).

En los ficheros, un disco guarda el identificador; al leerlos (`candidatos_io.leer`), cada mención, reseña y lista recupera su nombre y el resto del programa no nota la diferencia.
Solo se quita lo que la tabla devolvería igual, letra por letra: un nombre escrito de otra forma, o que la tabla no conoce, se queda en la ficha. Las tablas están al lado de los
datos, se escriben antes que ellos y nunca pierden una fila."""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from functools import lru_cache

from . import imagenes
from .config import cargar_yaml, ruta
from .ficheros import escribir
from .resenas import cargar_medios, medio_id
from .util import normalizar

MEDIOS, LISTAS = "medios_vistos.json", "listas_vistas.json"


@lru_cache(maxsize=2)
def _fuentes(fichero: str) -> dict[str, dict]:
    try:
        return {f["id"]: f for f in cargar_yaml(fichero)["fuentes"]}
    except FileNotFoundError:
        return {}


@lru_cache(maxsize=4096)
def _medio(nombre: str, _fichero: str) -> str:
    return medio_id(nombre)


def _abrir(p: str) -> dict:
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _lista_de(d: dict, campo: str) -> list:
    return [x for x in d.get(campo) or [] if isinstance(x, dict)] if isinstance(d, dict) and isinstance(d.get(campo), list) else []


def con_medio(fichas: list) -> list[dict]:
    """Las reseñas que dicen de qué medio son, cada una ya con su `medio_id`."""
    reglas, res = ruta("data/medios.yaml"), []
    for r in (r for d in fichas for r in _lista_de(d, "resenas")):
        if isinstance(r.get("nombre"), str) and (i := _medio(r["nombre"], reglas)):
            r["medio_id"] = i
            res.append(r)
    return res


class Tablas:
    """Las tablas que hay en la carpeta de unos datos."""

    def __init__(self, carpeta: str):
        self.carpeta = carpeta
        self.medios, self.listas = (_abrir(os.path.join(carpeta, t)) for t in (MEDIOS, LISTAS))
        suyas = os.path.join(os.path.abspath(carpeta), "fuentes.yaml")
        self.fuentes = _fuentes(suyas if os.path.exists(suyas) else ruta("data/fuentes.yaml"))
        self.por_nombre, self.cambian = defaultdict(dict), set()
        for i, x in self.listas.items():
            self.por_nombre[x["nombre"]][x["anio"]] = i

    def guardar(self) -> None:
        for t, filas in ((MEDIOS, self.medios), (LISTAS, self.listas)):
            if t in self.cambian:
                with escribir(os.path.join(self.carpeta, t)) as f:
                    f.write(json.dumps(filas, ensure_ascii=False, indent=0, sort_keys=True))
        self.cambian.clear()

    # ------------------------------------------------------------ medios
    def conocer(self, fichas: list) -> None:
        """Una fila por cada medio de estas reseñas: el nombre que se eligió a mano (data/medios.yaml), el que ya tenía o, si es nuevo, el que más se repite; y todas las formas vistas."""
        vistas: dict[str, Counter] = defaultdict(Counter)
        for r in con_medio(fichas):
            vistas[r["medio_id"]][r.get("fuente") not in self.fuentes, r["nombre"]] += 1
        cfg = cargar_medios()
        for i, formas in vistas.items():
            x = self.medios.get(i) or {}
            (_, nombre), _ = min(formas.items(), key=lambda f: (not f[0][0], -f[1], f[0][1]))      # el de nuestras fuentes lleva una nota nuestra («– reseñas»): solo si no hay otro
            if not any(ajena for ajena, _ in formas):
                for rx in cfg.get("sufijos_quitar") or []:
                    nombre = re.sub(rx, "", nombre, flags=re.I).strip()
            fila = {"nombre": ((cfg.get("medios") or {}).get(i) or {}).get("nombre") or x.get("nombre") or nombre, "formas": sorted({*(x.get("formas") or []), *(n for _, n in formas)})}
            if fila != x:
                self.medios[i] = fila
                self.cambian.add(MEDIOS)

    def _de_la_resena(self, fuente, medio) -> str | None:
        return (self.fuentes.get(fuente) or self.medios.get(medio) or {}).get("nombre")

    # ------------------------------------------------------------ listas del año
    def id_lista(self, nombre: str, anio: str, nueva: bool = False) -> str:
        """El identificador de una lista; si hay una de cada año con el mismo nombre, la del año más cercano. El nombre mismo, si la tabla no la conoce y no es `nueva`."""
        suyas = self.por_nombre.get(nombre) or {}
        if nueva and anio not in suyas:
            huella, n = hashlib.sha1(nombre.encode()).hexdigest(), 4
            base = f"{anio}-{normalizar(nombre)[:24].strip().replace(' ', '-')}-"
            while (i := base + huella[:n]) in self.listas:
                n += 1
            self.listas[i] = {"anio": anio, "nombre": nombre}
            self.por_nombre[nombre][anio] = i
            self.cambian.add(LISTAS)
            return i
        cerca = lambda a: (abs(int(a) - int(anio)) if anio.isdigit() else 0, a)
        return suyas[min(suyas, key=cerca)] if suyas else nombre

    def nombre_lista(self, i: str) -> str:
        return (self.listas.get(i) or {}).get("nombre") or i

    # ------------------------------------------------------------ una ficha
    def plegar(self, d):
        """La ficha tal como se guarda (la que se recibe no cambia)."""
        if not isinstance(d, dict):
            return d
        d = dict(d)
        for campo, hacer in (("fuentes", self._mencion), ("resenas", self._resena)):
            if isinstance(d.get(campo), list):
                d[campo] = [hacer(x) if isinstance(x, dict) else x for x in d[campo]]
        if isinstance(d.get("listas_anuales"), list):
            d["listas_anuales"] = [self.id_lista(n, str(d.get("fecha") or "")[:4]) for n in d["listas_anuales"]]
        dz = d.get("deezer")
        if isinstance(dz, dict) and "portada_grande" in dz and dz["portada_grande"] in (None, dz.get("portada") and imagenes.con_lado(dz["portada"], "grande")):
            d["deezer"] = {k: v for k, v in dz.items() if k != "portada_grande"}      # la misma foto a otro tamaño: la dirección se calcula
        return d

    def _mencion(self, x: dict) -> dict:
        f = self.fuentes.get(x.get("id"))
        igual = f and "rol" in x and x.get("nombre") and (x["nombre"], x["rol"]) == (f.get("nombre"), f.get("rol"))
        return {k: v for k, v in x.items() if k not in ("nombre", "rol")} if igual else x

    def _resena(self, r: dict) -> dict:
        igual = r.get("medio_id") and r.get("nombre") and self._de_la_resena(r.get("fuente"), r["medio_id"]) == r["nombre"]
        return {k: v for k, v in r.items() if k != "nombre"} if igual else r

    def desplegar(self, d):
        """La ficha con los nombres en su sitio. Si faltara la tabla, el identificador hace de nombre."""
        for x in _lista_de(d, "fuentes"):
            if "nombre" not in x and x.get("id"):
                f, resto = self.fuentes.get(x["id"]) or {}, dict(x)
                x.clear()
                x.update({"id": resto.pop("id"), "nombre": f.get("nombre") or resto.get("id"), "rol": f.get("rol"), **resto})
        for r in _lista_de(d, "resenas"):
            if "nombre" not in r and r.get("medio_id"):
                fuente, medio, resto = r.pop("fuente", None), r["medio_id"], dict(r)
                r.clear()
                r.update({"fuente": fuente, "nombre": self._de_la_resena(fuente, medio) or medio, **resto})
        if isinstance(d, dict) and isinstance(d.get("listas_anuales"), list):
            d["listas_anuales"] = [self.nombre_lista(i) for i in d["listas_anuales"]]
        return d


# ---------------------------------------------------------------- data/listas_anuales.json: qué discos salen en cada lista y en qué puesto
def leer_listas(p: str) -> dict:
    """{año: {disco: {listas, puestos…}}}, con el nombre de cada lista."""
    datos, t = _abrir(p), Tablas(os.path.dirname(p))
    for e in (e for entradas in datos.values() if isinstance(entradas, dict) for e in entradas.values() if isinstance(e, dict)):
        e["listas"] = [t.nombre_lista(i) for i in e.get("listas") or []]
        if e.get("puestos"):
            e["puestos"] = {t.nombre_lista(i): n for i, n in e["puestos"].items()}
    return datos


def escribir_listas(p: str, datos: dict) -> None:
    """Solo si cambia algo."""
    t, nuevos = Tablas(os.path.dirname(p)), {}
    for anio, entradas in datos.items():
        nuevos[anio] = {}
        for k, e in entradas.items():
            i = lambda n: t.id_lista(n, str(anio), nueva=True)      # noqa: B023 (se usa aquí mismo)
            nuevos[anio][k] = {**e, "listas": [i(n) for n in e.get("listas") or []], **({"puestos": {i(n): x for n, x in e["puestos"].items()}} if e.get("puestos") else {})}
    t.guardar()
    if nuevos != _abrir(p):
        with escribir(p) as f:
            f.write(json.dumps(nuevos, ensure_ascii=False, indent=1))
