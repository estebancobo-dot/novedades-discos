"""Prototipo (N9.85, A6/R5): índice local de los release-group del volcado JSON de MusicBrainz.

El volcado (`data.metabrainz.org/pub/musicbrainz/data/json-dumps/<fecha>/release-group.tar.xz`, ~1 GB) es de descarga
libre y trae una línea JSON por release-group. Aquí solo se lee (en streaming, sin guardar el descomprimido) y se indexa por
(título, artista) normalizados; el emparejado definitivo seguiría usando `MusicBrainz._elegir`. No se usa todavía en `recoger`:
la tarea precisa está en docs/arquitectura.md (N9.85). Se puede probar con un trozo: `curl -r 0-25000000 … -o parte.xz`."""
from __future__ import annotations

import gzip
import json
import lzma
import datetime as dt
import os
import sys
from collections import defaultdict
from collections.abc import Iterator

from .util import normalizar


BASE = "https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/"


def lineas_flujo(f, trozo: int = 1 << 20, exigir_fin: bool = False) -> Iterator[dict]:
    """Release-groups de un `release-group.tar.xz` leído de cualquier objeto con `.read(n)` (un fichero o la respuesta de `Navegador.flujo().raw`).
    La última línea cortada de un trozo inicial se ignora; con `exigir_fin` un flujo que acaba antes del final del xz es un error (descarga cortada)."""
    dec = lzma.LZMADecompressor()
    resto = b""
    fin = False
    while True:
        datos = f.read(trozo)
        if not datos:
            break
        try:
            bloque = dec.decompress(datos)
        except lzma.LZMAError:
            if exigir_fin:
                raise
            break
        resto += bloque
        *completas, resto = resto.split(b"\n")
        for linea in completas:
            i = linea.find(b"{")           # la primera línea lleva la cabecera del tar delante
            if i >= 0:
                try:
                    yield json.loads(linea[i:])
                except ValueError:
                    continue
        if dec.eof:
            fin = True
            break
    if exigir_fin and not fin:
        raise ConnectionError("el volcado se cortó antes de terminar (flujo xz incompleto)")


def lineas_volcado(ruta: str, trozo: int = 1 << 20) -> Iterator[dict]:
    """Release-groups de un `release-group.tar.xz` (o de un trozo inicial de él: la última línea cortada se ignora)."""
    with open(ruta, "rb") as f:
        yield from lineas_flujo(f, trozo)


def nombre_credito(rg: dict) -> str:
    return "".join((a.get("name") or "") + (a.get("joinphrase") or "") for a in rg.get("artist-credit", []))


FORMATO_INDICE = 2      # N9.310: 2 = con etiquetas (`tags`), géneros (`genres`) y país/géneros del artista en el crédito


def _nombres(lista) -> list[str]:
    """['rock', {'name': 'rock', 'count': 3}] → ['rock']: solo los nombres (las cuentas no se usan y el índice pesaría el doble)."""
    return [x["name"] if isinstance(x, dict) else x for x in (lista or []) if (x.get("name") if isinstance(x, dict) else x)]


def _credito_corto(rg: dict) -> list[dict]:
    """El crédito sin lo que no se usa (alias, fechas del artista…): nombre, unión e id (lo que leen `_elegir` y `buscar_local`) y,
    si el volcado los trae (N9.310), el país y los géneros del artista."""
    res = []
    for a in rg.get("artist-credit", []):
        art = a.get("artist") or {}
        corto = {"id": art.get("id")}
        if art.get("country"):
            corto["country"] = art["country"]
        if _nombres(art.get("genres")):
            corto["genres"] = _nombres(art.get("genres"))
        res.append({"name": a.get("name"), "joinphrase": a.get("joinphrase"), "artist": corto})
    return res


def _fila(rg: dict) -> dict:
    """La fila reducida de un release-group (la misma en `indexar`, `escribir_reducido` y `Indice.cargar`)."""
    fila = {"id": rg["id"], "title": rg.get("title"), "artist-credit": _credito_corto(rg), "primary-type": rg.get("primary-type"),
            "secondary-types": rg.get("secondary-types", []), "first-release-date": rg.get("first-release-date")}
    if _nombres(rg.get("tags")):
        fila["tags"] = _nombres(rg.get("tags"))          # N9.310: lo que usa el radar (`etiquetas_disco`) sin llamar a la API
    if _nombres(rg.get("genres")):
        fila["genres"] = _nombres(rg.get("genres"))
    return fila


def indexar(rgs) -> dict[tuple[str, str], list[dict]]:
    """{(título normalizado, artista normalizado): [release-group…]} con solo lo que usa `MusicBrainz`."""
    idx: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rgs:
        idx[(normalizar(r.get("title")), normalizar(nombre_credito(r)))].append(_fila(r))
    return idx


# ---------------------------------------------------------------- índice reducido (A6/R5): guardar, cargar y emparejar
def guardar_indice(idx: dict, ruta: str) -> int:
    """Escribe el índice reducido como JSONL.gz (una línea por release-group; solo lo que usa `MusicBrainz._elegir`), de forma atómica."""
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    tmp = ruta + ".tmp"
    n = 0
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        for filas in idx.values():
            for r in filas:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
                n += 1
    os.replace(tmp, ruta)
    return n


def cargar_indice(ruta: str) -> dict[tuple[str, str], list[dict]]:
    with gzip.open(ruta, "rt", encoding="utf-8") as f:
        return indexar(json.loads(linea) for linea in f if linea.strip())


def buscar_local(idx: dict, artista: str, titulo: str, elegir) -> dict | None:
    """Empareja un (artista, título) con el índice local sin llamar a la API: candidatos con título y artista normalizados exactos y
    `elegir` (el `MusicBrainz._elegir` de siempre, para que la regla de decisión sea la misma). Devuelve el mismo diccionario que
    `MusicBrainz._buscar`, o None si no hay pareja exacta (entonces se llama a la API: el índice nunca da un «no encontrado»)."""
    grupos = idx.get((normalizar(titulo), normalizar(artista)), [])
    if not grupos:
        return None
    mejor, puntos = elegir(grupos, artista, titulo)
    if not mejor:
        return None
    return {"rg": mejor["id"], "titulo": mejor.get("title"), "artista": nombre_credito(mejor),
            "artistas_id": [a["artist"]["id"] for a in mejor.get("artist-credit", []) if (a.get("artist") or {}).get("id")],
            "tipo": mejor.get("primary-type"), "tipos_secundarios": mejor.get("secondary-types", []),
            "primera_fecha": mejor.get("first-release-date"), "puntuacion": round(puntos, 3)}


# ---------------------------------------------------------------- descarga en streaming y construcción del índice (workflow volcados.yml)
def _cfg() -> dict:
    from .config import cargar_config
    c = cargar_config()
    return {"volcados": c.get("volcados") or {}, "ruta": (c.get("rutas") or {}).get("indice_volcado_mb", "data/cache/volcado_mb.jsonl.gz"), "config": c}


def pasa_filtro(rg: dict, desde_anio: int, tipos: set[str]) -> bool:
    """Álbumes/EP de `desde_anio` en adelante (o sin fecha: puede ser un disco anunciado). Singles, directos aparte, etc. fuera por tipo."""
    if tipos and (rg.get("primary-type") or "") not in tipos:
        return False
    f = (rg.get("first-release-date") or "")[:4]
    return not f.isdigit() or int(f) >= desde_anio


def escribir_reducido(rgs, ruta_salida: str, desde_anio: int = 0, tipos: set[str] | None = None) -> tuple[int, int]:
    """Escribe el índice reducido SIN guardarlo entero en memoria (el volcado completo tiene millones de filas): una línea por
    release-group que pasa el filtro, con el mismo formato que `guardar_indice` (se lee con `cargar_indice`). Atómico. Devuelve (leídos, guardados)."""
    os.makedirs(os.path.dirname(ruta_salida) or ".", exist_ok=True)
    tmp = ruta_salida + ".tmp"
    leidos = guardados = 0
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as f:
        for r in rgs:
            leidos += 1
            if not r.get("id") or not pasa_filtro(r, desde_anio, tipos or set()):
                continue
            f.write(json.dumps(_fila(r), ensure_ascii=False, separators=(",", ":")) + "\n")
            guardados += 1
    os.replace(tmp, ruta_salida)
    return leidos, guardados


def ultimo_volcado(nav) -> str:
    return nav.get(BASE + "LATEST", usar_cache=False).texto.strip()


def descargar(forzar: bool = False) -> int:
    """Baja el último `release-group.tar.xz`, construye el índice y deja `<índice>.meta.json` con el volcado usado.
    No sustituye un índice bueno por uno cortado: si la descarga se corta o salen menos filas que `volcados.minimo_guardados`, falla."""
    from .config import RAIZ, ruta
    from .http import Navegador, guardar_json
    c = _cfg()
    v = c["volcados"]
    destino = ruta(c["ruta"])
    nav = Navegador(c["config"], RAIZ)
    ultimo = ultimo_volcado(nav)
    meta_p = destino + ".meta.json"
    if not forzar and os.path.exists(destino) and os.path.exists(meta_p):
        try:
            if json.load(open(meta_p, encoding="utf-8")).get("volcado") == ultimo:
                print(f"El índice ya es del volcado {ultimo}: nada que hacer.", flush=True)
                return 0
        except (ValueError, OSError):
            pass
    desde_anio = int(v.get("desde_anio", 2023))
    tipos = set(v.get("tipos") or ["Album", "EP"])
    url = f"{BASE}{ultimo}/{v.get('fichero', 'release-group.tar.xz')}"
    print(f"Descargando {url} (streaming; índice: {desde_anio}+ · {sorted(tipos)})", flush=True)
    r = nav.flujo(url)
    try:
        leidos, guardados = escribir_reducido(lineas_flujo(r.raw, exigir_fin=True), destino + ".nuevo", desde_anio, tipos)
    finally:
        r.close()
    minimo = int(v.get("minimo_guardados", 100000))
    if guardados < minimo:
        os.remove(destino + ".nuevo")
        print(f"!! Solo {guardados} release-groups guardados (mínimo {minimo}): no se sustituye el índice.", flush=True)
        return 1
    os.replace(destino + ".nuevo", destino)
    guardar_json(meta_p, {"volcado": ultimo, "formato": FORMATO_INDICE, "fecha": dt.date.today().isoformat(), "leidos": leidos, "guardados": guardados,
                          "desde_anio": desde_anio, "tipos": sorted(tipos), "bytes": os.path.getsize(destino)}, ensure_ascii=False, indent=1)
    print(f"Índice listo: {guardados} de {leidos} release-groups ({os.path.getsize(destino) / 1e6:.0f} MB) · volcado {ultimo}", flush=True)
    return 0


def ids_y_nombres(config: dict) -> tuple[set[str], set[str]]:
    """N9.312: los MBID de artistas que nos interesan (discos publicados + resueltos por búsqueda + ya con ficha) y los nombres normalizados
    de los discos sin ningún MBID (para el índice de nombre y alias)."""
    from .config import ruta
    R = config["rutas"]

    def leer(clave, defecto):
        try:
            return json.load(open(ruta(R[clave]), encoding="utf-8"))
        except (KeyError, OSError, ValueError):
            return defecto
    discos = leer("discos", [])
    discos = discos["discos"] if isinstance(discos, dict) else discos
    ids = {m for d in discos for m in d.get("mbid_artistas") or []}
    ids |= {v["m"] for v in leer("cache_artistas_busqueda", {}).values() if isinstance(v, dict) and v.get("m")}
    ids |= {k for k in leer("cache_artistas", {}) if len(k) == 36}
    nombres = {normalizar(d["artista"]) for d in discos if d.get("artista") and not d.get("mbid_artistas")}
    nombres.discard("")
    return ids, nombres


def descargar_artistas(forzar: bool = False) -> int:
    """`artistas [--forzar]` (N9.312): baja `artist.tar.xz` y `release-group.tar.xz` del último volcado en streaming (nunca enteros en disco),
    se queda con nuestros artistas (data/volcados.yaml) y escribe el índice `rutas.indice_volcado_artistas`. Imprime los segundos y MB/s de
    cada volcado: es la medida que falta del runner."""
    import time

    from .config import RAIZ, cargar_config, cargar_yaml, ruta
    from .http import Navegador
    config = cargar_config()
    cfg = cargar_yaml("data/volcados.yaml")
    destino = ruta(config["rutas"]["indice_volcado_artistas"])
    nav = Navegador(config, RAIZ)
    ultimo = ultimo_volcado(nav)
    if not forzar and os.path.exists(destino):
        previo = IndiceArtistas.cargar(destino)
        if previo and previo.volcado == ultimo:
            print(f"El índice de artistas ya es del volcado {ultimo}: nada que hacer.", flush=True)
            return 0
    ids, nombres = ids_y_nombres(config)
    print(f"Volcado {ultimo}: {len(ids)} artistas por MBID y {len(nombres)} nombres sin MBID", flush=True)
    if not ids:
        print("!! Sin artistas que buscar (¿falta data/discos.json?): no se construye nada.", flush=True)
        return 1
    return _construir_secuencial(nav, cfg, ultimo, ids, nombres, destino)


class _Medido:
    """Envuelve un flujo para contar los bytes leídos (para dar MB/s)."""

    def __init__(self, f):
        self.f, self.bytes = f, 0

    def read(self, n):
        d = self.f.read(n)
        self.bytes += len(d)
        return d


def _construir_secuencial(nav, cfg, ultimo, ids, nombres, destino) -> int:
    import time
    flujos: dict = {}

    class Perezoso:
        """Abre la descarga cuando `construir_artistas` empieza a leerla y la cierra al acabar (una sola conexión a la vez)."""
        def __init__(self, nombre, spec):
            self.nombre, self.url, self.r, self.t0, self.m = nombre, f"{cfg.get('base', BASE)}{ultimo}/{spec['fichero']}", None, 0.0, None

        def read(self, n):
            if self.r is None:
                self.r, self.t0 = nav.flujo(self.url), time.time()
                self.m = _Medido(self.r.raw)
            d = self.m.read(n)
            if not d:
                self.cerrar()
            return d

        def cerrar(self):
            if self.r is not None:
                seg = max(time.time() - self.t0, 1e-6)
                print(f"  {self.nombre}: {self.m.bytes / 1e6:.0f} MB en {seg:.0f} s ({self.m.bytes / 1e6 / seg:.1f} MB/s)", flush=True)
                self.r.close()
                self.r = None
    for nombre, spec in cfg["volcados"].items():
        flujos[nombre] = Perezoso(nombre, spec)
    try:
        meta = construir_artistas(cfg, flujos, ids, nombres, destino, ultimo)
    except (ValueError, ConnectionError) as e:
        print(f"!! {e}: no se sustituye el índice anterior.", flush=True)
        return 1
    finally:
        for f in flujos.values():
            f.cerrar()
    print(f"Índice de artistas listo: {meta} ({os.path.getsize(destino) / 1e6:.1f} MB)", flush=True)
    return 0


def main(args: list[str]) -> int:
    """descargar [--forzar]   ·   artistas [--forzar] (N9.312)   ·   ultimo   ·   construir <volcado.tar.xz> <salida> [año]   ·   reducir <release-group.tar.xz> <indice.jsonl.gz>   ·   medir <indice.jsonl.gz> <data/cache/musicbrainz.json>
    (medir: de las parejas ya conocidas por la API, cuántas da el índice y con el mismo MBID; no llama a la red)."""
    if args and args[0] == "artistas":
        return descargar_artistas("--forzar" in args)
    if args and args[0] == "descargar":
        return descargar("--forzar" in args)
    if args and args[0] == "ultimo":
        from .config import RAIZ
        from .http import Navegador
        print(ultimo_volcado(Navegador(_cfg()["config"], RAIZ)))
        return 0
    if args and args[0] == "construir" and 3 <= len(args) <= 4:       # el uso de antes: construir <volcado.tar.xz> <salida> [año]
        print(construir(args[1], args[2], int(args[3]) if len(args) > 3 else 2025), "release-groups indexados")
        return 0
    if len(args) == 3 and args[0] == "reducir":
        print(f"{guardar_indice(indexar(lineas_volcado(args[1])), args[2])} release-groups guardados en {args[2]}")
        return 0
    if len(args) == 3 and args[0] == "medir":
        from .musicbrainz import MusicBrainz
        idx, cache = cargar_indice(args[1]), json.load(open(args[2], encoding="utf-8"))
        mb = MusicBrainz.__new__(MusicBrainz)
        mb.umbral = 0.86
        conocidos = [(k, v) for k, v in cache.items() if k.startswith("rg:") and v.get("rg")]
        iguales = sin_pareja = 0
        for k, v in conocidos:
            a, t = k[3:].split("|", 1)
            r = buscar_local(idx, a, t, mb._elegir)
            sin_pareja += r is None
            iguales += bool(r and r["rg"] == v["rg"])
        n = len(conocidos) or 1
        print(f"{len(conocidos)} conocidos · en local {n - sin_pareja} ({100 * (n - sin_pareja) / n:.1f} %) · mismo MBID {iguales} ({100 * iguales / max(n - sin_pareja, 1):.1f} % de los resueltos)")
        return 0
    print(main.__doc__)
    return 2



class Indice:
    """Índice local para `MusicBrainz.buscar` (N9.81-H): solo aciertos exactos por (título, artista) normalizados; la similitud la
    decide después `MusicBrainz._elegir`, igual que con la API. Se guarda como JSON comprimido (una lista de release-group)."""

    def __init__(self, idx: dict[tuple[str, str], list[dict]] | None = None):
        self.idx = idx or {}
        self.formato = FORMATO_INDICE        # N9.310: 1 = índice antiguo (sin etiquetas); se fija al cargar
        self.version: str | None = None      # N9.102-P3: identifica el volcado (tamaño-fecha del fichero); «no encontrado» vale hasta que cambie

    def __len__(self) -> int:
        return sum(len(v) for v in self.idx.values())

    def por_id(self, gid: str) -> dict | None:
        """N9.311: el release-group por su id (el índice se recorre una vez para armar el diccionario)."""
        if not hasattr(self, "_ids"):
            self._ids = {r["id"]: r for v in self.idx.values() for r in v}
        return self._ids.get(gid)

    def candidatos(self, artista: str, titulo: str) -> list[dict]:
        return self.idx.get((normalizar(titulo), normalizar(artista)), [])

    def guardar(self, ruta: str) -> None:
        with gzip.open(ruta, "wt", encoding="utf-8") as f:
            json.dump([r for v in self.idx.values() for r in v], f, ensure_ascii=False)

    @classmethod
    def cargar(cls, ruta: str) -> "Indice":
        """Lee el índice en cualquiera de sus dos formatos: una lista JSON (`Indice.guardar`) o JSONL, una línea por release-group
        (`escribir_reducido`, el que construye `volcados.yml` en streaming)."""
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            primero = f.read(1)
            f.seek(0)
            filas = json.load(f) if primero == "[" else (json.loads(linea) for linea in f if linea.strip())
            ind = cls(indexar(filas))
        # N9.310: el índice dice solo si es del formato con etiquetas (el antiguo no traía `tags` ni `genres` en ninguna fila)
        ind.formato = FORMATO_INDICE if any("tags" in r or "genres" in r for v in ind.idx.values() for r in v) else 1
        st = os.stat(ruta)
        ind.version = f"{st.st_size}-{int(st.st_mtime)}"
        return ind


def construir(volcado: str, salida: str, desde_anio: int = 2025) -> int:
    """`python -m scraper.volcado_mb volcado.tar.xz indice.json.gz [año]`: indexa los release-group con primera fecha ≥ año."""
    rgs = (r for r in lineas_volcado(volcado) if (r.get("first-release-date") or "")[:4].isdigit()
           and int(r["first-release-date"][:4]) >= desde_anio)
    ind = Indice(indexar(rgs))
    ind.guardar(salida)
    return len(ind)


# ---------------------------------------------------------------- N9.312: volcado de artistas como fuente primaria (extractor genérico)
def _valores(rec, ruta: str) -> list:
    """Los valores que hay en `ruta` ('id', 'artist-credit.*.artist.id'…): «*» recorre una lista. Sin dato → []."""
    nodos = [rec]
    for parte in ruta.split("."):
        sig = []
        for n in nodos:
            if parte == "*":
                sig.extend(n if isinstance(n, list) else [])
            elif isinstance(n, dict) and n.get(parte) is not None:
                sig.append(n[parte])
        nodos = sig
    return nodos


def _relacion_corta(r: dict) -> dict:
    """Una relación recortada a lo que leen `artistas.origen` y `relaciones`: tipo, sentido, años y el otro artista o la URL."""
    corta = {k: r[k] for k in ("type", "direction", "begin", "end") if r.get(k)}
    if r.get("artist"):
        corta["artist"] = {"id": r["artist"].get("id"), "name": r["artist"].get("name")}
    if r.get("url"):
        corta["url"] = {"resource": r["url"].get("resource")}
    return corta


def extraer(rgs, spec: dict, ids: set[str], nombres: set[str] | None = None) -> Iterator[dict]:
    """Extractor genérico (configurado en data/volcados.yaml): de las líneas de un volcado devuelve solo las de nuestros `ids`, recortadas a
    `spec['conservar']` (y a las relaciones de `spec['relaciones']['tipos']`). Con `spec['nombres']` activo, los artistas que no están en
    `ids` pero cuyo nombre o alias normalizado está en `nombres` salen como filas pequeñas marcadas `_nombre` (índice para los sin MBID).
    No guarda nada en memoria: es un generador."""
    conservar = spec.get("conservar") or []
    tipos_rel = set((spec.get("relaciones") or {}).get("tipos") or [])
    cfg_nombres = spec.get("nombres") or {}
    por_nombre = bool(cfg_nombres.get("activo")) and bool(nombres)
    for r in rgs:
        propios = {v for v in _valores(r, spec.get("ids", "id")) if v in ids}
        if not propios:
            if not por_nombre:
                continue
            candidatos = {normalizar(r.get("name"))} | {normalizar(a.get("name")) for a in r.get("aliases") or []}
            if not (candidatos & nombres):
                continue
            fila = {k: r[k] for k in cfg_nombres.get("conservar") or ["id", "name"] if k in r}
            fila["aliases"] = [{"name": a.get("name")} for a in r.get("aliases") or [] if a.get("name")]
            fila["_nombre"] = True
            yield fila
            continue
        fila = {k: r[k] for k in conservar if k in r}
        if tipos_rel and r.get("relations"):
            rel = [_relacion_corta(x) for x in r["relations"] if x.get("type") in tipos_rel]
            if rel:
                fila["relations"] = rel
        if cfg_nombres.get("activo") and r.get("aliases"):
            fila["aliases"] = [{"name": a.get("name")} for a in r["aliases"] if a.get("name")]
        if spec.get("ids", "id") != "id":
            fila["_ids"] = sorted(propios)                 # a qué artistas nuestros pertenece la fila (un release-group puede tener varios)
        yield fila


def construir_artistas(cfg: dict, ficheros: dict, ids: set[str], nombres: set[str], salida: str, volcado: str) -> dict:
    """Lee cada volcado de `cfg['volcados']` (ficheros: {nombre: ruta .tar.xz, o un objeto con .read}) y escribe UN fichero JSONL.gz atómico:
    cabecera con el volcado, las filas de cada volcado (marcadas `t`) y una línea de cierre con los recuentos (sin ella el índice está cortado
    y no se carga). Si algún volcado queda por debajo de su `minimo_filas` lanza ValueError y NO toca el índice anterior."""
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    tmp = salida + ".tmp"
    cuentas: dict[str, int] = {}
    try:
        with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as f:
            f.write(json.dumps({"_cabecera": {"volcado": volcado, "fecha": dt.date.today().isoformat(), "version": 1}}) + "\n")
            for nombre, spec in cfg["volcados"].items():
                fuente = ficheros[nombre]
                filas = lineas_volcado(str(fuente)) if isinstance(fuente, (str, os.PathLike)) else lineas_flujo(fuente, exigir_fin=True)
                n = 0
                for fila in extraer(filas, spec, ids, nombres if nombre == "artistas" else set()):
                    f.write(json.dumps({"t": nombre, **fila}, ensure_ascii=False, separators=(",", ":")) + "\n")
                    n += 1
                cuentas[nombre] = n
                if n < int(spec.get("minimo_filas", 1)):
                    raise ValueError(f"{nombre}: solo {n} filas (mínimo {spec.get('minimo_filas')}): no se sustituye el índice anterior")
            f.write(json.dumps({"_fin": cuentas}) + "\n")
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    os.replace(tmp, salida)
    return dict(cuentas, volcado=volcado)


class IndiceArtistas:
    """El índice de `construir_artistas`, cargado: `ficha(mbid)` (con el formato de la API, lo que lee `artistas.origen`),
    `grupos(mbid)` (release-groups del artista) y `por_nombre(nombre)` (MBID por nombre o alias exacto normalizado)."""

    def __init__(self):
        self.fichas: dict[str, dict] = {}
        self._grupos: dict[str, list[dict]] = defaultdict(list)
        self._nombres: dict[str, set[str]] = defaultdict(set)
        self.volcado = ""
        self.fecha = ""

    @classmethod
    def cargar(cls, ruta: str) -> "IndiceArtistas | None":
        """None si no existe, está dañado o cortado (sin línea de cierre): artistas vuelve entonces a la API."""
        ind, cierre = cls(), False
        try:
            with gzip.open(ruta, "rt", encoding="utf-8") as f:
                for linea in f:
                    fila = json.loads(linea)
                    if "_cabecera" in fila:
                        ind.volcado, ind.fecha = fila["_cabecera"].get("volcado", ""), fila["_cabecera"].get("fecha", "")
                    elif "_fin" in fila:
                        cierre = True
                    elif fila.get("t") == "grupos":
                        for a in fila.get("_ids") or []:
                            ind._grupos[a].append({k: v for k, v in fila.items() if k not in ("t", "_ids")})
                    elif fila.get("t") == "artistas" and fila.get("id"):
                        ind.fichas[fila["id"]] = {k: v for k, v in fila.items() if k != "t"}
                        for n in [fila.get("name")] + [a.get("name") for a in fila.get("aliases") or []]:
                            if normalizar(n):
                                ind._nombres[normalizar(n)].add(fila["id"])
        except (OSError, ValueError, EOFError):
            return None
        return ind if cierre else None

    def ficha(self, mbid: str) -> dict | None:
        """La ficha con el formato de la API, solo si el artista es de los que se pidieron por MBID (no las de solo-nombre)."""
        f = self.fichas.get(mbid)
        return None if not f or f.get("_nombre") else f

    def grupos(self, mbid: str) -> list[dict]:
        return self._grupos.get(mbid, [])

    def por_nombre(self, nombre: str) -> list[str]:
        return sorted(self._nombres.get(normalizar(nombre), ()))

    def edad_dias(self, hoy: dt.date | None = None) -> int | None:
        try:
            return ((hoy or dt.date.today()) - dt.date.fromisoformat(self.fecha)).days
        except ValueError:
            return None


def comparar_origen(ind: IndiceArtistas, api: dict[str, dict], tax=None) -> dict:
    """Equivalencia con la API (tarea A9): para cada artista que está en el índice y en `api` ({mbid: ficha de la API}) compara el `origen()` de
    las dos fichas. → {comparados, pais_igual, pct_pais, origen_igual, pct_origen}. El umbral (≥ 99 %) lo pone quien lo mide."""
    from .artistas import origen
    comp = pais = igual = 0
    for m, ficha_api in api.items():
        local = ind.ficha(m)
        if not local:
            continue
        comp += 1
        a, b = origen(ficha_api, tax), origen(local, tax)
        pais += a.get("pais") == b.get("pais")
        igual += a == b
    return {"comparados": comp, "pais_igual": pais, "pct_pais": round(100 * pais / comp, 1) if comp else 0.0,
            "origen_igual": igual, "pct_origen": round(100 * igual / comp, 1) if comp else 0.0}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
