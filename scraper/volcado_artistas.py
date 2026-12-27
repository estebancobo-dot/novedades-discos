"""Los artistas de la copia semanal de MusicBrainz (CC0), en un índice local que se consulta en disco: ficha, discografía y a quién corresponde cada nombre (N9.312).

Lleva a todos los artistas con un disco reciente y a los nuestros, no solo a los que ya teníamos: así un disco nuevo encuentra a su artista sin preguntar. MusicBrainz
contesta «ocupado» a dos de cada tres preguntas; el 26-dic la fase de artistas tardó 2 h 50 min por 458 fichas, y de las 1.667 pedidas esos dos días la copia traía 1.666 (N9.675).
Lo construye .github/workflows/volcados.yml y viaja en la caché de Actions. Ajustes: data/volcados.yaml.

    python -m scraper.volcado_artistas [--forzar]"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import os
import sqlite3
import sys
import threading
import time
import zlib
from collections import defaultdict
from collections.abc import Iterator

from . import candidatos_io
from .util import normalizar
from .volcado_mb import BASE, lineas_flujo, lineas_volcado, ultimo_volcado

FORMATO = 2      # 1 = JSONL en memoria, solo con nuestros artistas (hasta el 26-dic-2026)


def _clave(mbid: str) -> bytes | None:
    try:
        return bytes.fromhex(mbid.replace("-", ""))
    except (ValueError, AttributeError):
        return None


def _mbid(clave: bytes) -> str:
    h = clave.hex()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


def _huella(nombre: str) -> int:
    """El nombre en 8 bytes: hay 3 millones y guardarlos enteros haría el índice el triple de grande."""
    return int.from_bytes(hashlib.blake2b(nombre.encode(), digest_size=8).digest(), "big", signed=True)


def _paquete(x) -> bytes:
    return zlib.compress(json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode(), 6)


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
    """Una relación recortada a lo que leen `artistas_ficha.origen` y `relaciones`: tipo, sentido, años y el otro artista o la URL."""
    corta = {k: r[k] for k in ("type", "direction", "begin", "end", "ended") if r.get(k)}
    if r.get("artist"):
        corta["artist"] = {"id": r["artist"].get("id"), "name": r["artist"].get("name")}
    if r.get("url"):
        corta["url"] = {"resource": r["url"].get("resource")}
    return corta


def extraer(filas, spec: dict, ids: set[str], al_pasar=None) -> Iterator[tuple[list[str], dict]]:
    """(a qué artistas pertenece, la fila recortada a lo que dice `spec`) de cada línea de un volcado que sea de `ids`. `al_pasar(fila)` ve todas, también las ajenas."""
    conservar, tipos = spec.get("conservar") or [], set(spec.get("tipos") or [])
    tipos_rel = set((spec.get("relaciones") or {}).get("tipos") or [])
    for r in filas:
        if al_pasar:
            al_pasar(r)
        propios = sorted({v for v in _valores(r, spec.get("ids", "id")) if v in ids})
        if not propios or (tipos and r.get("primary-type") not in tipos):
            continue
        fila = {k: r[k] for k in conservar if r.get(k) not in (None, "", [], {})}
        rel = [_relacion_corta(x) for x in r.get("relations") or [] if x.get("type") in tipos_rel]
        if rel:
            fila["relations"] = rel
        yield propios, fila


def construir(cfg: dict, ficheros: dict, ids: set[str], salida: str, volcado: str) -> dict:
    """Lee los dos volcados (`ficheros`: ruta .tar.xz o un objeto con .read) y escribe el índice. Se hace aparte y solo sustituye al anterior si salió entero y con las
    filas que pide `minimo_filas`."""
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    tmp = salida + ".nuevo"
    if os.path.exists(tmp):
        os.remove(tmp)
    db = sqlite3.connect(tmp)
    cuentas: dict[str, int] = {}

    def de(nombre: str, al_pasar=None):
        fuente = ficheros[nombre]
        filas = lineas_volcado(str(fuente)) if isinstance(fuente, (str, os.PathLike)) else lineas_flujo(fuente, exigir_fin=True)
        n = 0
        for propios, fila in extraer(filas, cfg["volcados"][nombre], ids, al_pasar):
            n += 1
            yield propios, fila
        cuentas[nombre], minimo = n, int(cfg["volcados"][nombre].get("minimo_filas", 1))
        if n < minimo:
            raise ValueError(f"{nombre}: solo {n} filas (mínimo {minimo}): no se sustituye el índice anterior")
    try:
        for x in ("PRAGMA journal_mode=OFF", "PRAGMA synchronous=OFF", "PRAGMA cache_size=-400000", "CREATE TABLE ficha (id BLOB PRIMARY KEY, v BLOB) WITHOUT ROWID",
                  "CREATE TABLE grupos (id BLOB PRIMARY KEY, v BLOB) WITHOUT ROWID", "CREATE TABLE perfil (id BLOB PRIMARY KEY, v BLOB) WITHOUT ROWID",
                  "CREATE TABLE nombre (h INTEGER, id BLOB, PRIMARY KEY (h, id)) WITHOUT ROWID", "CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)"):
            db.execute(x)

        def nombres(r: dict) -> None:          # los de todo MusicBrainz: si un nombre no está aquí, no está
            if k := _clave(r.get("id")):
                db.executemany("INSERT OR IGNORE INTO nombre VALUES (?, ?)",
                               [(_huella(n), k) for n in {normalizar(x) for x in [r.get("name"), *(a.get("name") for a in r.get("aliases") or [])]} if n])
        for (m,), fila in de("artistas", nombres):
            db.execute("INSERT OR REPLACE INTO ficha VALUES (?, ?)", (_clave(m), _paquete(fila)))
        suyos: dict[str, list[str]] = defaultdict(list)
        for propios, fila in de("grupos"):
            texto = json.dumps(fila, ensure_ascii=False, separators=(",", ":"))
            for m in propios:
                suyos[m].append(texto)
        while suyos:
            m, textos = suyos.popitem()
            db.execute("INSERT INTO grupos VALUES (?, ?)", (_clave(m), zlib.compress(f"[{','.join(textos)}]".encode(), 6)))
        cuentas["nombres"] = db.execute("SELECT count(*) FROM nombre").fetchone()[0]
        db.executemany("INSERT INTO meta VALUES (?, ?)", (("formato", str(FORMATO)), ("volcado", volcado), ("fecha", dt.date.today().isoformat())))
        db.commit()
    except BaseException:
        db.close()
        os.remove(tmp)
        raise
    db.close()
    os.replace(tmp, salida)
    return dict(cuentas, volcado=volcado)


class IndiceArtistas:
    """El índice, para consultar: `ficha(mbid)` (con el formato de la API), `grupos(mbid)` (sus discos), `por_nombre(nombre)` y `mbid in indice`."""

    def __init__(self, camino: str):
        self._db = sqlite3.connect(f"file:{camino}?mode=ro", uri=True, check_same_thread=False)
        self._candado = threading.Lock()
        meta = dict(self._db.execute("SELECT k, v FROM meta"))
        if int(meta.get("formato", 0)) != FORMATO:
            raise ValueError(f"índice de artistas de otro formato ({meta.get('formato')})")
        self.volcado, self.fecha = meta["volcado"], meta["fecha"]
        self._ids = {x[0] for x in self._db.execute("SELECT id FROM ficha")}
        self.perfiles = {_mbid(k): json.loads(zlib.decompress(v)) for k, v in self._db.execute("SELECT id, v FROM perfil")}      # N9.412: {MBID: {t: texto de Discogs, u: su página}}

    @classmethod
    def cargar(cls, camino: str) -> "IndiceArtistas | None":
        """None si no existe, está dañado, cortado o es de otro formato: artistas vuelve entonces a la API."""
        if not os.path.exists(camino):
            return None
        try:
            return cls(camino)
        except (sqlite3.Error, ValueError, KeyError, zlib.error):
            return None

    def __contains__(self, mbid: str) -> bool:
        return _clave(mbid) in self._ids

    def __len__(self) -> int:
        return len(self._ids)

    def _leer(self, tabla: str, mbid: str):
        with self._candado:
            f = self._db.execute(f"SELECT v FROM {tabla} WHERE id = ?", (_clave(mbid),)).fetchone()
        return json.loads(zlib.decompress(f[0])) if f else None

    def ficha(self, mbid: str) -> dict | None:
        return self._leer("ficha", mbid)

    def grupos(self, mbid: str) -> list[dict]:
        return self._leer("grupos", mbid) or []

    def por_nombre(self, nombre: str) -> list[str]:
        """Los artistas de todo MusicBrainz que se llaman así (nombre o alias). [] = no hay ninguno."""
        n = normalizar(nombre)
        if not n:
            return []
        with self._candado:
            return [_mbid(x[0]) for x in self._db.execute("SELECT id FROM nombre WHERE h = ? ORDER BY id", (_huella(n),))]

    def edad_dias(self, hoy: dt.date | None = None) -> int | None:
        try:
            return ((hoy or dt.date.today()) - dt.date.fromisoformat(self.fecha)).days
        except ValueError:
            return None


# ---------------------------------------------------------------- construirlo en GitHub (volcados.yml)
def ids_que_interesan(config: dict) -> set[str]:
    """Los artistas de los discos recientes de MusicBrainz (los del índice semanal de discos) y los nuestros: los publicados, los resueltos por su nombre y los ya guardados."""
    from .config import ruta
    R = config["rutas"]

    def leer(clave):
        try:
            with open(ruta(R[clave]), encoding="utf-8") as f:
                return json.load(f)
        except (KeyError, OSError, ValueError):
            return {}
    ids = {m for d in candidatos_io.leer(ruta(R["discos"]), []) for m in d.get("mbid_artistas") or []}
    ids |= {v["m"] for v in leer("cache_artistas_busqueda").values() if isinstance(v, dict) and v.get("m")}
    ids |= {k for k in leer("cache_artistas") if len(k) == 36}
    propios = len(ids)
    try:
        with gzip.open(ruta(R["indice_volcado_mb"]), "rt", encoding="utf-8") as f:
            ids |= {a["artist"]["id"] for linea in f for a in json.loads(linea).get("artist-credit") or [] if (a.get("artist") or {}).get("id")}
    except (KeyError, OSError, EOFError, ValueError) as e:
        print(f"!! Sin el índice de discos ({type(e).__name__}): solo van los artistas que ya tenemos.", flush=True)
    print(f"{propios} artistas nuestros y {len(ids) - propios} más con un disco reciente", flush=True)
    return ids


class _Descarga:
    """Un volcado que se empieza a bajar al leerlo y se cierra al acabar (una sola conexión a la vez). Dice los MB/s."""

    def __init__(self, nav, nombre: str, url: str):
        self.nav, self.nombre, self.url, self.r, self.t0, self.bytes = nav, nombre, url, None, 0.0, 0

    def read(self, n: int) -> bytes:
        if self.r is None:
            self.r, self.t0 = self.nav.flujo(self.url), time.time()
        d = self.r.raw.read(n)
        self.bytes += len(d)
        if not d:
            self.cerrar()
        return d

    def cerrar(self) -> None:
        if self.r is not None:
            seg = max(time.time() - self.t0, 1e-6)
            print(f"  {self.nombre}: {self.bytes / 1e6:.0f} MB en {seg:.0f} s ({self.bytes / 1e6 / seg:.1f} MB/s)", flush=True)
            self.r.close()
            self.r = None


def bajar_y_construir(nav, cfg: dict, ultimo: str, ids: set[str], destino: str) -> int:
    from .http import Bloqueado, EstadoHTTP, Prohibido
    flujos = {n: _Descarga(nav, n, f"{cfg.get('base', BASE)}{ultimo}/{spec['fichero']}") for n, spec in cfg["volcados"].items()}
    try:
        meta = construir(cfg, flujos, ids, destino, ultimo)
    except (ValueError, ConnectionError) as e:
        print(f"!! {e}: no se sustituye el índice anterior.", flush=True)
        return 1
    finally:
        for f in flujos.values():
            f.cerrar()
    try:                                                   # N9.412: un añadido: sin él, el índice sirve igual
        if (cfg.get("discogs") or {}).get("activo"):
            from .discogs_artistas import completar
            meta["perfiles"] = completar(nav, cfg["discogs"], destino)
    except (Bloqueado, EstadoHTTP, Prohibido, ConnectionError, OSError) as e:
        print(f"!! Discogs: {e}. El índice queda sin sus textos.", flush=True)
    print(f"Índice de artistas listo: {meta} ({os.path.getsize(destino) / 1e6:.0f} MB)", flush=True)
    return 0


def main(args: list[str]) -> int:
    from .config import RAIZ, cargar_config, cargar_yaml, ruta
    from .http import Navegador
    config, cfg = cargar_config(), cargar_yaml("data/volcados.yaml")
    destino, nav = ruta(config["rutas"]["indice_volcado_artistas"]), Navegador(config, RAIZ)
    ultimo = ultimo_volcado(nav)
    if "--forzar" not in args and (previo := IndiceArtistas.cargar(destino)) and previo.volcado == ultimo:
        print(f"El índice de artistas ya es del volcado {ultimo}: nada que hacer.", flush=True)
        return 0
    ids = ids_que_interesan(config)
    if not ids:
        print("!! Sin artistas que buscar: no se construye nada.", flush=True)
        return 1
    return bajar_y_construir(nav, cfg, ultimo, ids, destino)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
