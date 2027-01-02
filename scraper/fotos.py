"""Las fotos de un disco (mensaje 737): todas las que se conocen, y las dos únicas decisiones que se toman con ellas: cuál se enseña y cuál se copia.

Cada disco las guarda en `imagenes`, una fila por foto: `u` (su dirección, abreviada si se puede), `via` (solo si es de una revista: «fuente», venía con la lectura; «resena», se buscó en
la página de la crítica), `pagina`, `vista` (el día que se conoció) y `no` (por qué no es suya). La de Deezer está en su ficha (`deezer`). De qué servicio es y si se deja copiar lo dice la propia dirección (data/imagenes.yaml); el color, la edición, el lado de nuestra copia y
si falló, las listas de los repositorios de fotos, por el identificador de la foto. `portada` es la dirección de la primera por orden (`usos.portada.elegir`): solo la escribe `elegir`."""
from __future__ import annotations

import datetime as dt
import json
import os
from functools import lru_cache

from . import imagenes
from .config import cargar_config, ruta
from .portadas import nombre_propia, url_de_descarga

LISTAS = "data/portadas_anio.json"
FALLOS = "data/portadas_fallos.json"


@lru_cache(maxsize=200_000)
def corta(u: str) -> str:
    return imagenes.corta(imagenes.con_lado(u, "base"))


@lru_cache(maxsize=200_000)
def _sabido(u: str) -> dict:
    """Lo que se sabe de una foto por su dirección: la entera, de qué servicio es, su identificador en los repositorios y de dónde se baja, de más a menos nítida."""
    x = imagenes.expandir(u)
    origen = imagenes.origen(x)
    if origen == "cover_art_archive" and (i := (imagenes.de(x) or {}).get("id")):
        return {"url": x, "origen": origen, "id": i, "bajar": [imagenes.con_lado(x, "nitida")]}
    return {"url": x, "origen": origen, "id": nombre_propia(x), "bajar": list(dict.fromkeys((url_de_descarga(x), x))) if imagenes.se_puede_copiar(x) else []}


def _fila(u: str, **mas) -> dict:
    c = corta(u)
    return {k: v for k, v in {"u": c, "via": "fuente" if _sabido(c)["origen"] == "revista" else None, **mas}.items() if v}


def _filas(d: dict) -> list[dict]:
    """Las guardadas y, si es un disco de antes de guardarlas todas, su portada."""
    filas, u, dz = d.get("imagenes") or [], d.get("portada"), (d.get("deezer") or {}).get("portada")
    if u and corta(u) not in {*(x["u"] for x in filas), dz and corta(dz)}:
        filas = [*filas, _fila(u)]
    return filas


def de_disco(d: dict) -> list[dict]:
    """Las fotos que son suyas, por orden: la de Deezer siempre la última, y de dos del mismo servicio, la de su identificador o su ficha o, si no, la que se conocía antes."""
    orden = imagenes.tabla()["usos"]["portada"]["elegir"]
    filas = [x for x in _filas(d) if not x.get("no")]
    if (dz := (d.get("deezer") or {}).get("portada")) and (dz := corta(dz)) not in {x["u"] for x in filas}:
        filas.append({"u": dz})
    filas = [{**x, **_sabido(x["u"])} for x in filas]
    return sorted(filas, key=lambda x: (orden.index(x["origen"]) if x["origen"] in orden else len(orden), x["id"] != d.get("mbid"), (x["u"] == dz) != (x["origen"] == "deezer")))


def elegir(d: dict) -> None:
    if filas := _filas(d):
        d["imagenes"] = filas
    elegida = next((x["url"] for x in de_disco(d)), None)
    if elegida or "portada" in d:
        d["portada"] = elegida


def anadir(d: dict, u: str | None, **mas) -> None:
    """Apunta una foto del disco, si no estaba, y vuelve a elegir."""
    if u:
        d["imagenes"] = [dict(x) for x in _filas(d)]
        suya = next((x for x in d["imagenes"] if x["u"] == corta(u)), None)
        if suya:
            suya.pop("no", None)
        else:
            d["imagenes"].append(_fila(u, **{"vista": dt.date.today().isoformat(), **mas}))
    elegir(d)


def quitar(d: dict, u: str | None, motivo: str | None = None) -> None:
    """Una foto que no es la del disco: con `motivo` se queda apuntada, para no volver a cogerla; sin él (se fue con la ficha de Deezer de otro), no."""
    if u:
        filas = [{**x, "no": motivo} if x["u"] == corta(u) else x for x in _filas(d) if motivo or x["u"] != corta(u)]
        d.pop("imagenes", None)
        d.update(portada=None, **({"imagenes": filas} if filas else {}))
    elegir(d)


def juntar(d: dict, *fichas: dict) -> None:
    """`d` con las fotos de todas sus fichas, también la de Deezer de la que se queda sin la suya. Lo que una descartó sigue descartado."""
    filas: dict[str, dict] = {}
    for f in fichas:
        dz = (f.get("deezer") or {}).get("portada")
        suya = [_fila(dz)] if dz and dz != (d.get("deezer") or {}).get("portada") else []
        for x in [*_filas(f), *suya]:
            filas[x["u"]] = {**x, **filas.get(x["u"], {})}
    d["portada"] = None
    if filas:
        d["imagenes"] = list(filas.values())
    elegir(d)


def sus_fotos(sello: dict) -> list[dict]:
    return sello.get("imagenes") or ([sello["logo"]] if sello.get("logo") else [])


def de_sello(sello: dict, nueva: dict | None = None) -> None:
    """Apunta una foto de un sello y deja en `logo` la primera por orden (`usos.logo_sello.elegir`). `c`: su fichero en Commons; `p`: la misma, más pequeña."""
    filas, orden = sus_fotos(sello), imagenes.tabla()["usos"]["logo_sello"]["elegir"]
    if nueva:
        filas = [nueva, *(x for x in filas if x["u"] != nueva["u"])]
    if filas:
        sello["imagenes"], sello["logo"] = filas, min(filas, key=lambda x: orden.index("commons" if x.get("c") else imagenes.origen(x["u"])))


def de_antes(d: dict) -> None:
    """Un disco guardado antes del 2-ene-2027: su portada pasa a ser la primera de sus fotos. De qué página salió la de una reseña no se apuntaba: no se sabe."""
    d.setdefault("portada", None)
    elegir(d)
    buscada = d.pop("portada_origen", None) == "resena"
    d["imagenes"] = [{**x, "via": "resena"} if buscada and x.get("via") else x for x in d.get("imagenes") or []]


def es_caa(i: str) -> bool:
    return len(i) == 36


def es_pequena(i: str, lado: int | str | None, pc: dict) -> bool:
    """Una copia de la que no se apuntó el lado es de las grandes: hasta el 2-ene solo se decía el de las pequeñas."""
    return bool(lado) and int(lado) < int(pc.get("lado_borroso" if es_caa(i) else "lado_min") or 0)


class Copias:
    """Qué hay en nuestros repositorios: {identificador: (repositorio, color medio, edición de la que se copió, lado corto)}, y lo que no se pudo copiar porque ya no está."""

    def __init__(self, listas: dict, fallos: dict | None = None, pc: dict | None = None):
        self.pc = pc if pc is not None else cargar_config().get("portadas_anio") or {}
        self.ids = {i: (repo, *(x.split("|") + ["", ""])[:3]) for repo, suyas in listas.items() for i, x in suyas.items()}
        self.fallos = {i for suyas in (fallos or {}).values() for i in suyas}

    def pequena(self, i: str) -> bool:
        return es_pequena(i, self.ids[i][3], self.pc)


_ABIERTAS: dict = {}


def copias(abrir=ruta) -> Copias:
    """Las de data/, leídas una vez mientras no cambien. Las baja la fase `portadas` (`portadas_anio.bajar_listas`)."""
    clave = tuple((p, os.path.getmtime(p) if os.path.exists(p) else 0) for p in (abrir(LISTAS), abrir(FALLOS)))
    if _ABIERTAS.get("clave") != clave:
        _ABIERTAS.update(clave=clave, copias=Copias(*(json.load(open(p, encoding="utf-8")) if t else {} for p, t in clave)))
    return _ABIERTAS["copias"]


def para_ensenar(d: dict, c: Copias) -> list[dict]:
    """LA regla de qué foto se ve (mensajes 686, 693, 737 y 739), de la primera a la última opción: una copia nuestra, por el orden de `elegir`; si aún no hay
    ninguna, la del sitio que antes llegue (`ensenar`: Cover Art Archive directa tarda 1-2 s y son los discos recién llegados, los primeros de la portada); y una copia nuestra tan pequeña que
    se vería borrosa. `copia`: dónde está la nuestra, o None."""
    sitios = imagenes.tabla()["usos"]["portada"]["ensenar"]

    def grupo(x):
        if x["copia"]:
            return 1 if not c.pequena(x["id"]) else 3
        return 2 if x["origen"] in sitios and x["id"] not in c.fallos else 0
    fotos = [{**x, "copia": c.ids.get(x["id"]) if x["bajar"] else None} for x in de_disco(d)]      # de Deezer no se guarda copia: la que hubiera es vieja
    return sorted((x for x in fotos if grupo(x)), key=lambda x: (grupo(x), sitios.index(x["origen"]) if grupo(x) == 2 else 0))


def por_copiar(d: dict, hechas: dict, sin, pc: dict) -> tuple[str, list[str]] | None:
    """(identificador, direcciones) de la foto que toca copiar de un disco: la primera por orden que se deje y no haya fallado; si la que hay salió pequeña, la siguiente."""
    for x in de_disco(d):
        if x["bajar"] and x["id"] not in sin:
            if x["id"] not in hechas:
                return x["id"], x["bajar"]
            if not es_pequena(x["id"], hechas[x["id"]], pc):
                return None
    return None
