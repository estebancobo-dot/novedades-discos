"""Portadas de un año de discos en su propio repositorio (N9.503):  python -m scraper.portadas_anio --carpeta=../portadas-2025 --discos=discos.json [--limite=20]

GitHub Pages admite 1 GB por sitio: las portadas viven en un repositorio por año («portadas-2025», …) y la web principal las pide allí. Lo lanza la Action de
cada repositorio, que lee sus años en `config.json`. Salen de Cover Art Archive (<id> = el del disco en MusicBrainz) y, desde N9.681, también de Bandcamp y de la reseña
(<id> = huella de su dirección); las de Deezer no, que no deja copiarlas. Una descarga de 1.200 px por disco y dos copias en AVIF, enteras aunque no sean cuadradas:
`p/<2 letras>/<id>-400.avif` y `-800.avif`; las que no son de Cover Art Archive, también `-500.jpg` (WhatsApp y los lectores de RSS no abren AVIF).
`indice.json` dice cuáles hay ({id: lado de la grande}); `sin.json`, las que ya no existen; `enteras.json`, las que se sabe que no están recortadas.
`ediciones.json`, de qué edición digital es la copia de los discos que también tienen foto del CD o del vinilo;
`tonos.json`, el color medio de cada una (lo que se ve en su hueco mientras llega).
La web lee las tres listas de `data/portadas_anio.json` (la escribe la fase `portadas`, con `bajar_listas`). Reanudable: lo hecho no se repite. Un 403, 429 o 503 para la ejecución (no se insiste): sigue en la próxima."""
from __future__ import annotations

import collections
import concurrent.futures
import datetime as dt
import functools
import io
import json
import os
import sys
import time
import urllib.parse

from . import candidatos_io, imagenes
from .config import RAIZ, cargar_config, cargar_yaml, ruta
from .http import Bloqueado, EstadoHTTP, Navegador, Prohibido
from .portadas import abrir_srgb, fuente_pequena, guardar_atomico, nombre_propia, url_de_descarga

LISTAS = "data/portadas_anio.json"
DIGITALES = "data/discos_portada_digital.json"      # «discos…»: los repositorios de portadas bajan de la rama `datos` solo data/discos*
_caa = functools.partial(imagenes.url, "cover_art_archive")


def original(i: str, lado: str = "nitida") -> str:
    """La portada «del disco» en Cover Art Archive."""
    return _caa(i, imagenes.tabla()["origenes"]["cover_art_archive"][lado])


def original_edicion(i: str) -> str:
    return _caa(i, imagenes.tabla()["origenes"]["cover_art_archive"]["nitida"], plantilla="edicion")


def es_caa(i: str) -> bool:
    return len(i) == 36


def origen(d: dict) -> tuple[str, list[str]] | None:
    """(identificador, direcciones de más a menos nítida) de la portada de un disco, o None si no tiene o no se puede copiar."""
    if (x := imagenes.de(d.get("portada"))) and x["origen"] == "cover_art_archive":
        return x["id"], [original(x["id"])]
    f = fuente_pequena(d.get("portada"), d.get("deezer"))
    return (nombre_propia(f), list(dict.fromkeys((url_de_descarga(f), f)))) if imagenes.se_puede_copiar(f) else None


def apuntar_digitales(cfg: dict) -> int:
    """data/discos_portada_digital.json = {disco: edición digital}: de qué edición coger la portada cuando Cover Art Archive guarda también la foto del CD o del vinilo
    (la suya «del disco» es una cualquiera). Lo dice la copia de MusicBrainz ya bajada, sin preguntar a nadie. Sin copia, se queda la lista anterior."""
    from .detalles_mb import Detalles
    d = Detalles.abrir(ruta((cfg.get("rutas") or {}).get("indice_detalles_mb") or "") or None)
    x = d.portadas_digitales() if d else {}
    if x:
        # N9.596: si la copia ha salido pequeña, todas sus ediciones con foto: se queda la mayor. Lo ya elegido así no vuelve atrás
        antes = json.load(open(ruta(DIGITALES), encoding="utf-8")) if os.path.exists(ruta(DIGITALES)) else {}
        lista = json.load(open(ruta(LISTAS), encoding="utf-8")) if os.path.exists(ruta(LISTAS)) else {}
        pequenas = {i for indice in lista.values() for i, c in indice.items() if es_caa(i) and c.count("|") == 2}
        x |= {i: v for i, v in d.portadas_varias().items() if i in pequenas} | {i: v for i, v in antes.items() if " " in v}
        guardar_atomico(ruta(DIGITALES), json.dumps(x, sort_keys=True, separators=(",", ":")).encode())
    return len(x)


def cola_del_anio(discos: list[dict], anios: list[str], hechas: dict, sin: dict, hoy: dt.date, reintento_dias: int) -> dict[str, list[str]]:
    """{identificador: direcciones} de las portadas por copiar: primero los discos con más reseñas y, a igualdad, los más recientes."""
    cola: dict[str, list[str]] = {}
    for d in sorted((d for d in discos if str(d.get("fecha") or "")[:4] in anios), key=lambda d: (len(d.get("resenas") or []), d["fecha"]), reverse=True):
        i, urls = origen(d) or ("", [])
        if i and i not in hechas and not (i in sin and (hoy - dt.date.fromisoformat(sin[i])).days < reintento_dias):
            cola.setdefault(i, urls)
    return cola


def copias(datos: bytes, lados: tuple[int, int], calidad: int) -> tuple[bytes, bytes, int]:
    """(pequeña, grande, lado corto de la grande) en AVIF, enteras y sin agrandar nunca la original. Hasta N9.681 se recortaban a un cuadrado: a una de cada doce le
    faltaba un trozo, a veces con el nombre del artista. La web enseña entera la que no es cuadrada (`verEntera`, 01-base.js)."""
    from PIL import Image
    im = abrir_srgb(datos)
    if min(im.size) < 50:
        raise ValueError("imagen vacía")
    salida = []
    for lado in lados:
        x, b = im.copy(), io.BytesIO()
        x.thumbnail((lado, lado), Image.Resampling.LANCZOS)
        x.save(b, "avif", quality=calidad, speed=6)
        salida.append((b.getvalue(), min(x.size)))      # el corto (N9.691): una foto del grupo de 900×618 no es una portada de 800
    return salida[0][0], salida[1][0], salida[1][1]


def para_compartir(datos: bytes) -> bytes:
    im, b = abrir_srgb(datos), io.BytesIO()
    im.thumbnail((500, 500))
    im.save(b, "jpeg", quality=80, optimize=True)
    return b.getvalue()


def no_es_cuadrada(datos: bytes, margen: float) -> bool:
    from PIL import Image
    with Image.open(io.BytesIO(datos)) as im:
        return max(im.size) > margen * min(im.size)


def webs_apagadas() -> set[str]:
    """Las revistas que ya no se leen (activa: false en data/fuentes.yaml: verificación, 403…): a su web tampoco se le pide la foto."""
    return {urllib.parse.urlparse(f.get("web") or "").netloc.removeprefix("www.") for f in cargar_yaml("data/fuentes.yaml")["fuentes"] if f.get("activa") is False} - {""}


def pesadas(carpeta: str, hechas: dict, lado: int, max_bytes: int) -> set[str]:
    """Las ya copiadas cuya foto pequeña pesa más de lo que puede pesar una bien hecha: se vuelven a copiar encima (mientras, la web sigue con la que hay)."""
    pesa = lambda rg: os.path.getsize(f) if os.path.exists(f := os.path.join(carpeta, "p", rg[:2], f"{rg}-{lado}.avif")) else 0
    return {rg for rg in hechas if pesa(rg) > max_bytes}


def lado_corto(fichero: str) -> int:
    from PIL import Image
    with Image.open(fichero) as im:
        return min(im.size)


def color_medio(fichero: str) -> str:
    from PIL import Image
    with Image.open(fichero) as im:
        return "%02x%02x%02x" % im.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))


def bajar_listas(cfg: dict, nav) -> int:
    """data/portadas_anio.json = {repositorio: {id: color}} (o «color|edición» si la copia es de una edición digital, y «color||lado» si es de Bandcamp o de una reseña y mide menos de `lado_min`, o de Cover Art Archive y menos de `lado_borroso`): qué portadas puede pedir la web a cada repositorio. Si uno no contesta, se queda su lista anterior."""
    pc, p = cfg.get("portadas_anio") or {}, ruta(LISTAS)
    listas = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    for repo in pc.get("repositorios") or []:
        leer = lambda n: json.loads(nav.get(f"{imagenes.repositorio(repo)}/{n}.json", usar_cache=False, guardar=False).texto)
        try:
            indice = leer("indice")
        except (Bloqueado, Prohibido, OSError, ValueError) as e:
            print(f"Portadas de {repo}: sin lista nueva ({e})")
            continue
        try:
            tonos = leer("tonos")
        except (Bloqueado, Prohibido, OSError, ValueError):
            tonos = {}                                   # el color es un adorno: sin él, el hueco sale gris
        try:
            ediciones = leer("ediciones")
        except (Bloqueado, Prohibido, OSError, ValueError):
            ediciones = {}
        pequena = lambda rg, lado: lado < int(pc.get("lado_borroso" if es_caa(rg) else "lado_min") or 0)
        listas[repo] = {rg: "|".join((tonos.get(rg, ""), ediciones.get(rg) or "", str(lado) if pequena(rg, lado) else "")).rstrip("|") for rg, lado in indice.items()}
    guardar_atomico(p, json.dumps(listas, sort_keys=True, separators=(",", ":")).encode())
    return sum(map(len, listas.values()))


def copiar(carpeta: str, discos: list[dict], anios: list[str], pc: dict, nav, hoy: dt.date, limite: int | None = None, reloj=time.monotonic, apagadas=frozenset(), digitales: dict | None = None) -> dict:
    """Copia lo que falte y, con el tiempo que sobre, mira las copias antiguas y rehace las recortadas. Devuelve {"hechas", "sin", "fallos", "quedan", "parado", "miradas"}.
    `parado` = por qué pidió parar Cover Art Archive (se sigue otro día); si lo pide otra web, solo se deja esa.
    El ritmo y robots.txt los cumple `nav` (scraper/http.py): entre dos peticiones a la misma web pasa siempre su intervalo, con cualquier número de hilos."""
    leer = lambda n, vacio=dict: json.load(open(p, encoding="utf-8")) if os.path.exists(p := os.path.join(carpeta, n)) else vacio()
    indice, sin, enteras, ediciones, digitales = leer("indice.json"), leer("sin.json"), set(leer("enteras.json", list)), leer("ediciones.json"), digitales or {}
    comparadas = set(leer("comparadas.json", list))      # N9.596: de las que ya se han mirado todas sus ediciones
    lados, calidad = tuple(pc["lados"]), int(pc["calidad"])
    # las que no son de Cover Art Archive se copiaron apuntando el lado largo: se mide la copia (abrirla no descodifica la foto)
    indice |= {i: lado_corto(f) for i in indice if not es_caa(i) and os.path.exists(f := os.path.join(carpeta, "p", i[:2], f"{i}-{lados[1]}.avif"))}
    rehacer = pesadas(carpeta, indice, int(lados[0]), int(pc["pequena_max_bytes"]))
    cola = cola_del_anio(discos, anios, {k: v for k, v in indice.items() if k not in rehacer}, sin, hoy, int(pc.get("reintento_dias", 60)))
    cola |= {i: [original(i)] for i in sorted(rehacer - set(cola) - set(sin)) if es_caa(i)}      # las de discos que ya no están en la lista: la ficha del artista las sigue enseñando
    # la edición digital, primero; si no contesta con una foto, la del disco. `ediciones` apunta de cuál es cada copia («» = la digital no estaba: no se repite)
    otra = {i for i, e in digitales.items() if (i in indice and i not in comparadas if " " in e else i in indice and i not in ediciones or ediciones.get(i) and ediciones[i] != e)}
    cola = {i: [original_edicion(digitales[i].split()[0]), *u] if i in digitales else u for i, u in {**cola, **{i: [original(i)] for i in sorted(otra - set(cola))}}.items()}
    r = {"hechas": 0, "sin": 0, "fallos": 0, "parado": None, "miradas": 0}
    tonos = leer("tonos.json")
    motivos: collections.Counter = collections.Counter()      # mensaje 513: el registro decía «88 fallos» sin decir de qué
    inicio, seguidos, dejadas = reloj(), 0, set(apagadas)

    def guardar():
        for nombre, x in (("indice.json", indice), ("sin.json", sin), ("enteras.json", sorted(enteras)), ("ediciones.json", ediciones), ("comparadas.json", sorted(comparadas))):
            guardar_atomico(os.path.join(carpeta, nombre), json.dumps(x, sort_keys=True, separators=(",", ":")).encode())

    def pedir(url: str) -> bytes:
        resp = nav.flujo(url)
        try:
            return resp.content
        finally:
            resp.close()

    def mayor(ids: list[str]) -> tuple[bytes, str]:
        """La foto con el lado corto más largo de todas las ediciones, y de cuál es; a igualdad, la primera."""
        fotos = []
        for x in ids:
            try:
                fotos.append((pedir(original_edicion(x)), x))
            except EstadoHTTP as e:
                if e.estado not in (400, 404, 410):
                    raise
        if not fotos:
            raise EstadoHTTP(urllib.parse.urlsplit(original_edicion("")).hostname, 404)
        return max(fotos, key=lambda f: min(abrir_srgb(f[0]).size))

    def bajar(i: str, urls: list[str]) -> dict | None:
        """Los ficheros de una portada ({final del nombre: contenido} y su lado); None si la copia antigua ya estaba entera."""
        if i in por_mirar and not no_es_cuadrada(pedir(original(i, "base")), float(pc["margen_cuadrada"])):
            return None
        web = urllib.parse.urlparse(urls[0]).netloc.removeprefix("www.")
        q, edicion = calidad, digitales.get(i)
        try:
            if web in dejadas:
                raise Bloqueado(f"{web}: no se le pide")
            try:
                datos, edicion = mayor(edicion.split()) if " " in (edicion or "") else (pedir(urls[0]), edicion)
            except EstadoHTTP as e:
                if len(urls) == 1 or e.estado not in (400, 404, 410):
                    raise
                datos = pedir(urls[1])                   # la original ya no está: la que enlaza la revista, o la del disco si no está la de la edición digital
                edicion = edicion and ""
        except (Bloqueado, Prohibido, EstadoHTTP) as e:
            if es_caa(i):
                raise
            if isinstance(e, Bloqueado):
                dejadas.add(web)
            try:                                         # la copia de 600 px que hizo la vía anterior y sigue publicada
                datos, q = pedir(f"{pc['copias_antiguas']}{i}.webp"), int(pc["calidad_de_copia"])
            except (Bloqueado, Prohibido, EstadoHTTP):
                raise e from None
        pequena, grande, lado = copias(datos, lados, q)
        return {"lado": lado, "edicion": edicion, f"-{lados[0]}.avif": pequena, f"-{lados[1]}.avif": grande, **({} if es_caa(i) else {"-500.jpg": para_compartir(datos)})}

    def fallo(i, motivo):
        nonlocal seguidos
        r["fallos"] += 1
        seguidos += 1
        motivos[motivo] += 1
        if motivos[motivo] <= 5:
            print(f"  no se pudo copiar {i}: {motivo}", flush=True)

    def recoger(i, futuro):
        nonlocal seguidos
        try:
            x = futuro.result()
            if x:
                base = os.path.join(carpeta, "p", i[:2], i)
                os.makedirs(os.path.dirname(base), exist_ok=True)
                indice[i], edicion = x.pop("lado"), x.pop("edicion")
                if edicion is not None:
                    ediciones[i] = edicion
                tonos.pop(i, None)
                for final, datos in x.items():
                    guardar_atomico(base + final, datos)
                sin.pop(i, None)
                r["hechas"] += 1
            else:
                r["miradas"] += 1
            enteras.add(i)
            if " " in digitales.get(i, ""):
                comparadas.add(i)
            seguidos = 0
        except (Bloqueado, Prohibido) as e:
            if es_caa(i):
                r["parado"] = str(e)
            elif isinstance(e, Prohibido):               # robots.txt lo veta
                sin[i] = hoy.isoformat()
                r["sin"] += 1
            else:
                fallo(i, str(e))
                seguidos = 0                             # una revista que no quiere no es una red caída
        except EstadoHTTP as e:
            if e.estado == 503 and es_caa(i):
                r["parado"] = str(e)
            elif e.estado in (400, 404, 410) and i in indice:
                if i in (digitales or {}):
                    ediciones[i] = ""
                enteras.add(i)                           # ya no está en su sitio: la copia que hay se queda como está
            elif e.estado in (400, 404, 410):
                sin[i] = hoy.isoformat()
                r["sin"] += 1
            else:
                fallo(i, f"HTTP {e.estado}")
        except (OSError, ValueError, SyntaxError) as e:      # red cortada o imagen que no se abre: en la próxima
            fallo(i, f"{type(e).__name__}: {str(e)[:120]}" if isinstance(e, ValueError) else type(e).__name__)

    por_mirar = {i: [original(i)] for i in sorted(indice) if es_caa(i) and i not in enteras and i not in cola}
    todo = list({**cola, **por_mirar}.items())[:limite]
    # Varias sin contestar porque cada una tarda 6-7 s desde GitHub; el ritmo no cambia: lo marca `nav`
    en_vuelo: list = []
    with concurrent.futures.ThreadPoolExecutor(int(pc["a_la_vez"])) as pool:
        for n, (i, urls) in enumerate(todo, 1):
            while en_vuelo and (en_vuelo[0][1].done() or len(en_vuelo) >= int(pc["a_la_vez"])):
                recoger(*en_vuelo.pop(0))
            if r["parado"] or reloj() - inicio > float(pc["max_seg"]) or seguidos >= int(pc["fallos_seguidos_max"]):
                break
            en_vuelo.append((i, pool.submit(bajar, i, urls)))
            if n % 100 == 0:
                guardar()
                print(f"{n} de {len(todo)} · {r}", flush=True)
        for x in en_vuelo:
            recoger(*x)
    guardar()
    for i in indice:
        if i not in tonos and os.path.exists(f := os.path.join(carpeta, "p", i[:2], f"{i}-{lados[0]}.avif")):
            tonos[i] = color_medio(f)
    guardar_atomico(os.path.join(carpeta, "tonos.json"), json.dumps(tonos, sort_keys=True, separators=(",", ":")).encode())
    r["quedan"] = sum(1 for i in cola if i not in enteras and i not in sin or i in digitales and i not in (comparadas if " " in digitales[i] else ediciones))
    r["por_mirar"] = sum(1 for i in por_mirar if i not in enteras)
    r["motivos"] = dict(motivos.most_common(8))
    return r


def navegador(cfg: dict) -> Navegador:
    """El de siempre, con el intervalo de esta copia y sin repetir tras un 429: a la primera se para."""
    pc, p = cfg["portadas_anio"], cfg["peticiones"]
    return Navegador({**cfg, "peticiones": {**p, "reintentos_429": 0, "intervalos": {**p["intervalos"], **dict.fromkeys(imagenes.tabla()["origenes"]["cover_art_archive"]["hosts"], pc["intervalo"])}}}, RAIZ)


def main() -> int:
    """Con `--listas`, solo baja las listas: lo hacen los procesos que montan la web, para que enseñe lo copiado desde la última carga."""
    op = dict(a.lstrip("-").split("=", 1) for a in sys.argv[1:] if "=" in a)
    cfg = cargar_config()
    if "--listas" in sys.argv:
        print(f"Portadas en los repositorios de cada año: {bajar_listas(cfg, navegador(cfg))}")
        return 0
    anios = json.load(open(os.path.join(op["carpeta"], "config.json"), encoding="utf-8"))["anios"]
    discos = candidatos_io.leer(op["discos"])
    r = copiar(op["carpeta"], discos, [str(a) for a in anios], cfg["portadas_anio"], navegador(cfg), dt.date.today(), int(op["limite"]) if op.get("limite") else None, apagadas=webs_apagadas(),
               digitales=json.load(open(p, encoding="utf-8")) if os.path.exists(p := os.path.join(os.path.dirname(op["discos"]), os.path.basename(DIGITALES))) else None)
    print(f"Portadas de {', '.join(map(str, anios))}: {r}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"quedan={r['quedan']}\nhechas={r['hechas']}\nparado={r['parado'] or ''}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
