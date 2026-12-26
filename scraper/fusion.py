"""Suma lo recién leído de un disco a lo que ya se sabía de él (N9.586). Lo usa la recogida incremental.

Regla: una lectura parcial nunca quita ni empeora. En una puesta al día un disco puede reaparecer solo por una lista de fin de año, y con eso se
rehacía su ficha entera: el 22-dic, 707 discos dejaron de contar como «de una fuente de género», 350 perdieron la descripción, 46 su
identificador y 73 cambiaron de fecha. Para empezar de cero está la carga completa sin `--fusionar`."""
from __future__ import annotations

import datetime as dt
import gzip
import json
import subprocess

from . import datos_io
from .config import cargar_config, ruta
from .http import guardar_json

FECHA = ("fecha", "fecha_exacta", "fecha_origen")
IDENTIDAD = ("mbid", "mbid_artistas", "artista", "titulo", "tipo", "tipo_verificado")      # van juntas: son de un mismo disco de MusicBrainz
PROPIAS = {*FECHA, *IDENTIDAD, "id", "estado", "requiere_subgenero", "fuentes", "resenas", "descripciones", "primera_mencion", "enlaces", "artista_por_nombre",
           "familias", "etiquetas_originales", "etiquetas_musicbrainz_bandcamp"}             # con regla propia abajo; el resto: si hoy viene vacío, lo de antes


def de_relleno(d: dict) -> bool:
    """N9.593: MusicBrainz y Deezer ponen el 1 de enero cuando solo saben el año."""
    return (d.get("fecha") or "")[5:] == "01-01" and d.get("fecha_origen") in ("musicbrainz", "deezer", "lista")


def dia_de_la_lista(d: dict) -> bool:
    """N9.665: un disco que solo sale en listas de fin de año llevaba como fecha el día en que se publicó la lista (diciembre): no dice cuándo salió."""
    return d.get("fecha_origen") == "reseña" and not d.get("resenas") and bool(d.get("fuentes")) and all(x.get("rol") == "lista_anual" for x in d["fuentes"])


def seguridad_fecha(d: dict) -> int:
    """3: día exacto de MusicBrainz · 2: día exacto de una fuente o de Deezer · 1: aproximada (la fecha de una reseña) · 0: solo el año."""
    if de_relleno(d):
        return 1 if d.get("fecha_exacta") else 0
    return 1 if not d.get("fecha_exacta") else 3 if d.get("fecha_origen") == "musicbrainz" else 2


def conviene_fecha_nueva(nuevo: dict, viejo: dict, hoy: dt.date) -> bool:
    if dia_de_la_lista(viejo):
        return bool(nuevo.get("fecha"))
    n, v = seguridad_fecha(nuevo), seguridad_fecha(viejo)
    if n != v:
        return n > v
    if n == 1:
        return (nuevo.get("fecha") or "9999") < (viejo.get("fecha") or "9999")        # una reseña o lista posterior no retrasa el disco
    if n == 3 and nuevo.get("mbid") == viejo.get("mbid"):
        return True                                                                   # MusicBrainz corrigió su propia fecha
    return (viejo.get("fecha") or "") > hoy.isoformat()                               # un aplazamiento solo cabe en un disco que aún no ha salido


def sin_repetir(lista: list[dict]) -> list[dict]:
    """Cada reseña y cada fuente, una vez: es la misma reseña si es del mismo medio y de la misma página (144 discos la tenían dos veces, una con nota y otra sin ella), y la
    misma fuente si es la misma web. Vale la primera; lo que le falte lo pone la repetida (de otra página de la misma web, solo el día de salida)."""
    vistos: dict = {}
    for x in lista:
        k = (x["fuente"], x.get("nombre"), x.get("url")) if x.get("fuente") else x.get("id")
        q = vistos.setdefault(k, x)
        if q is not x:
            falta = {c: v for c, v in x.items() if v and not q.get(c) and (c == "salida" or x.get("url") == q.get("url"))}
            vistos[k] = {**q, **falta}
    return list(vistos.values())


def _sumar(a: list, b: list) -> list:
    return a + [x for x in b if x not in a]


def sumar(nuevo: dict, viejo: dict, hoy: dt.date, max_descripciones: int = 5) -> dict:
    """`nuevo` con todo lo que ya se sabía en `viejo` y hoy no ha venido. Cambia `nuevo` y lo devuelve."""
    vacio = (None, "", [], {}, False)
    otro = bool(nuevo.get("mbid") and viejo.get("mbid") and nuevo["mbid"] != viejo["mbid"])       # hoy se ha confundido con otro disco: vale el de antes
    if otro or not conviene_fecha_nueva(nuevo, viejo, hoy):
        nuevo.update({k: viejo.get(k) for k in FECHA})
    nuevo["estado"] = "proximamente" if (nuevo.get("fecha") or "") > hoy.isoformat() else "publicado"
    if viejo.get("mbid") and nuevo.get("mbid") != viejo["mbid"]:
        nuevo.update({k: viejo[k] for k in IDENTIDAD if k in viejo})
    for k in viejo:
        if k not in PROPIAS and viejo[k] not in vacio and (otro or nuevo.get(k) in vacio):
            nuevo[k] = viejo[k]
    ids = {x["id"] for x in nuevo["fuentes"]}
    salidas = {x.get("id"): x["salida"] for x in viejo.get("fuentes") or [] if x.get("salida")}
    for x in nuevo["fuentes"]:
        if not x.get("salida") and salidas.get(x["id"]):
            x["salida"] = salidas[x["id"]]
    nuevo["fuentes"] += [x for x in viejo.get("fuentes") or [] if x.get("id") not in ids]
    de_hoy = {r["fuente"]: r for r in nuevo["resenas"]}
    for r in viejo.get("resenas") or []:
        if r.get("fuente") not in de_hoy:
            nuevo["resenas"].append(r)
        else:
            de_hoy[r["fuente"]].update({k: v for k, v in r.items() if v and not de_hoy[r["fuente"]].get(k)})
    nuevo["fuentes"], nuevo["resenas"] = sin_repetir(nuevo["fuentes"]), sin_repetir(nuevo["resenas"])
    de_listas = {x["nombre"] for x in nuevo["fuentes"] if x.get("rol") == "lista_anual"} | set(nuevo.get("listas_anuales") or [])
    nuevo["descripciones"] = sorted(_sumar(viejo.get("descripciones") or [], nuevo.get("descripciones") or []),
                                    key=lambda x: x in de_listas)[:max_descripciones]
    nuevo["etiquetas_originales"] = _sumar(nuevo.get("etiquetas_originales") or [], viejo.get("etiquetas_originales") or [])
    k = "etiquetas_musicbrainz_bandcamp"
    nuevo[k] = _sumar([] if otro else nuevo.get(k) or [], viejo.get(k) or [])
    nuevo["familias"] = sorted({*(nuevo.get("familias") or []), *(viejo.get("familias") or [])})
    de_hoy_e = {} if otro else {k: v for k, v in (nuevo.get("enlaces") or {}).items() if v}
    nuevo["enlaces"] = {**(viejo.get("enlaces") or {}), **de_hoy_e}
    # «solo entra con un género nuestro»: no hace falta si antes o ahora lo trae una fuente de género
    nuevo["requiere_subgenero"] = bool(nuevo.get("requiere_subgenero") and viejo.get("requiere_subgenero", True))
    menciones = [m for m in (nuevo.get("primera_mencion"), viejo.get("primera_mencion")) if m]
    nuevo["primera_mencion"] = min(menciones, default=None)
    return nuevo


def candidatos_de(commit: str) -> dict[str, dict]:
    """{id: candidato} tal como estaban en ese commit de la rama `datos`. Error claro si no se puede leer."""
    def git(*a) -> bytes:
        return subprocess.run(["git", *a], cwd=ruta("."), capture_output=True, check=True, timeout=300).stdout
    ficheros = [f for f in git("ls-tree", "--name-only", commit, "data/candidatos/").decode().split() if f.endswith(".jsonl.gz")]
    filas = (json.loads(ln) for f in ficheros for ln in gzip.decompress(git("show", f"{commit}:{f}")).decode("utf-8").splitlines())
    return {d["id"]: d for d in filas}


def reparar(actuales: list[dict], buenos: dict[str, dict], hoy: dt.date) -> int:
    """Suma a cada candidato de ahora lo que tenía en `buenos` (una copia anterior). No añade ni quita discos. Devuelve cuántos cambian."""
    n = 0
    for d in actuales:
        if d.get("id") in buenos:
            antes = json.dumps(d, sort_keys=True, ensure_ascii=False)
            sumar(d, buenos[d["id"]], hoy)
            n += antes != json.dumps(d, sort_keys=True, ensure_ascii=False)
    return n


def main() -> int:
    """`python -m scraper.fusion`: si la configuración nombra una copia buena (`recogida.reparar_desde`) y aún no se ha usado, repara con ella los candidatos."""
    config = cargar_config()
    copia, p_estado = (config.get("recogida") or {}).get("reparar_desde"), ruta(config["rutas"]["estado_fuentes"])
    if not copia:
        return 0
    with open(p_estado, encoding="utf-8") as f:
        estado = json.load(f)
    if estado.get("reparado_desde") == copia:
        print(f"Candidatos: ya se repararon con la copia {copia[:10]}.")
        return 0
    actuales = datos_io.leer(config, "candidato")
    n = reparar(actuales, candidatos_de(copia), dt.date.today())
    datos_io.escribir(config, "candidato", actuales)
    guardar_json(p_estado, {**estado, "reparado_desde": copia}, ensure_ascii=False, indent=1)
    print(f"Candidatos reparados con la copia {copia[:10]}: {n} de {len(actuales)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
